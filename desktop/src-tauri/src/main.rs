#![cfg_attr(not(debug_assertions), windows_subsystem = "windows")]

use serde::Deserialize;
use serde_json::{Value, json};
use std::{
    env, fs,
    net::{SocketAddr, TcpStream},
    path::PathBuf,
    process::{Child, Command, Stdio},
    sync::{Arc, Mutex},
    time::Duration,
};
use tauri::{
    Manager, State,
    image::Image,
    menu::{Menu, MenuItem, PredefinedMenuItem},
    tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent},
};

struct GatewayConfig {
    admin_port: u16,
    mcp_port: u16,
}

#[derive(Deserialize)]
struct RawConfig {
    admin_port: u16,
    mcp_port: u16,
}

struct DesktopState {
    home: PathBuf,
    config: Option<GatewayConfig>,
    admin_key: Option<String>,
    error: Option<String>,
    client: reqwest::Client,
    gateway: Mutex<Option<Child>>,
}

fn default_home() -> PathBuf {
    env::var_os("AMCP_HOME")
        .map(PathBuf::from)
        .or_else(|| {
            env::var_os(if cfg!(windows) { "USERPROFILE" } else { "HOME" })
                .map(|home| PathBuf::from(home).join(".anywheremcp"))
        })
        .unwrap_or_else(|| PathBuf::from(".anywheremcp"))
}

fn gateway_reachable(port: u16) -> bool {
    TcpStream::connect_timeout(
        &SocketAddr::from(([127, 0, 0, 1], port)),
        Duration::from_millis(250),
    )
    .is_ok()
}

fn find_gateway() -> Option<PathBuf> {
    if let Some(path) = env::var_os("AMCP_DESKTOP_BIN") {
        let path = PathBuf::from(path);
        if path.is_file() {
            return Some(path);
        }
    }
    let name = if cfg!(windows) {
        "anywheremcp.exe"
    } else {
        "anywheremcp"
    };
    if let Ok(exe) = env::current_exe()
        && let Some(dir) = exe.parent()
    {
        let sibling = dir.join(name);
        if sibling.is_file() {
            return Some(sibling);
        }
    }
    env::var_os("PATH").and_then(|paths| {
        env::split_paths(&paths)
            .map(|dir| dir.join(name))
            .find(|path| path.is_file())
    })
}

impl DesktopState {
    fn load() -> Self {
        let home = default_home();
        let mut error = None;
        let mut config = None;
        let config_path = home.join("config.toml");
        match fs::read_to_string(&config_path) {
            Ok(text) => match toml::from_str::<RawConfig>(&text) {
                Ok(raw)
                    if raw.admin_port != 0
                        && raw.mcp_port != 0
                        && raw.admin_port != raw.mcp_port =>
                {
                    config = Some(GatewayConfig {
                        admin_port: raw.admin_port,
                        mcp_port: raw.mcp_port,
                    });
                }
                Ok(_) => error = Some(format!("Invalid ports in {}", config_path.display())),
                Err(err) => {
                    error = Some(format!(
                        "Invalid config in {}: {err}",
                        config_path.display()
                    ));
                }
            },
            Err(_) => {
                error = Some(format!(
                    "No state in {}. Run anywheremcp init <workspace>, or anywheremcp start --init.",
                    home.display()
                ));
            }
        }
        let key_path = home.join("admin.key");
        let admin_key = match fs::read_to_string(&key_path) {
            Ok(raw) if raw.len() == 64 && raw.bytes().all(|b| b.is_ascii_hexdigit()) => Some(raw),
            Ok(_) => {
                if error.is_none() {
                    error = Some(format!("Invalid owner key in {}", key_path.display()));
                }
                None
            }
            Err(_) => {
                if error.is_none() {
                    error = Some(format!(
                        "Missing owner key at {}. Run anywheremcp admin-key.",
                        key_path.display()
                    ));
                }
                None
            }
        };
        let client = reqwest::Client::builder()
            .no_proxy()
            .redirect(reqwest::redirect::Policy::none())
            .timeout(Duration::from_secs(130))
            .build()
            .unwrap_or_else(|_| reqwest::Client::new());
        Self {
            home,
            config,
            admin_key,
            error,
            client,
            gateway: Mutex::new(None),
        }
    }

    fn status(&self) -> Value {
        let running = self
            .config
            .as_ref()
            .is_some_and(|cfg| gateway_reachable(cfg.admin_port));
        json!({
            "ready": self.error.is_none() && self.config.is_some() && self.admin_key.is_some(),
            "error": self.error,
            "home": self.home.to_string_lossy(),
            "admin_port": self.config.as_ref().map(|cfg| cfg.admin_port),
            "mcp_port": self.config.as_ref().map(|cfg| cfg.mcp_port),
            "gateway_running": running,
        })
    }

    fn ensure_gateway(&self) {
        let (Some(cfg), Some(_)) = (&self.config, &self.admin_key) else {
            return;
        };
        if gateway_reachable(cfg.admin_port) {
            return;
        }
        let Some(binary) = find_gateway() else {
            return;
        };
        let mut command = Command::new(binary);
        command
            .arg("--home")
            .arg(&self.home)
            .args(["start", "--no-dashboard"])
            .env_clear()
            .env("AMCP_HOME", &self.home)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null());
        if let Some(path) = env::var_os("PATH") {
            command.env("PATH", path);
        }
        if cfg!(windows) {
            if let Some(root) = env::var_os("SYSTEMROOT") {
                command.env("SYSTEMROOT", root);
            }
            if let Some(profile) = env::var_os("USERPROFILE") {
                command.env("USERPROFILE", profile);
            }
        } else if let Some(home) = env::var_os("HOME") {
            command.env("HOME", home);
        }
        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            command.creation_flags(0x0800_0000);
        }
        if let Ok(child) = command.spawn() {
            if let Ok(mut slot) = self.gateway.lock() {
                *slot = Some(child);
            }
            for _ in 0..60 {
                if gateway_reachable(cfg.admin_port) {
                    break;
                }
                std::thread::sleep(Duration::from_millis(100));
            }
        }
    }

    fn stop_gateway(&self) {
        if let Ok(mut slot) = self.gateway.lock()
            && let Some(mut child) = slot.take()
        {
            let _ = child.kill();
            let _ = child.wait();
        }
    }

    async fn owner_request(&self, op: &str, args: Value) -> Result<Value, String> {
        if op.is_empty()
            || op.len() > 48
            || !op.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'_')
        {
            return Err("Unknown operation".into());
        }
        let Some(cfg) = &self.config else {
            return Err(self
                .error
                .clone()
                .unwrap_or_else(|| "State directory is not initialized".into()));
        };
        let Some(key) = &self.admin_key else {
            return Err(self
                .error
                .clone()
                .unwrap_or_else(|| "Owner key is missing".into()));
        };
        let response = self
            .client
            .post(format!("http://127.0.0.1:{}/api/{op}", cfg.admin_port))
            .bearer_auth(key)
            .json(&args)
            .send()
            .await
            .map_err(|_| {
                format!(
                    "Cannot reach the gateway on 127.0.0.1:{}. Start it with anywheremcp start.",
                    cfg.admin_port
                )
            })?;
        let status = response.status();
        if status == reqwest::StatusCode::UNAUTHORIZED {
            return Err("Check your owner key and try again.".into());
        }
        if !status.is_success() {
            let text = response.text().await.unwrap_or_default();
            let message = serde_json::from_str::<Value>(&text)
                .ok()
                .and_then(|body| body.get("error").and_then(Value::as_str).map(str::to_owned))
                .filter(|message| !message.is_empty())
                .unwrap_or_else(|| {
                    if text.is_empty() {
                        format!("Request failed (HTTP {})", status.as_u16())
                    } else {
                        text
                    }
                });
            return Err(message);
        }
        response
            .json::<Value>()
            .await
            .map_err(|_| "The gateway returned an invalid response.".into())
    }
}

fn show_console(app: &tauri::AppHandle) {
    if let Some(window) = app.get_webview_window("main") {
        let _ = window.show();
        let _ = window.set_focus();
    }
}

fn spawn_tray_action(app: &tauri::AppHandle, action: &str) {
    let state = app.state::<Arc<DesktopState>>().inner().clone();
    let action = action.to_owned();
    tauri::async_runtime::spawn(async move {
        match action.as_str() {
            "kill" => {
                let _ = state.owner_request("kill_switch", json!({})).await;
            }
            "pause" | "resume" => {
                if let Ok(mut snapshot) = state.owner_request("state", json!({})).await
                    && let Some(policy) = snapshot.get_mut("policy").and_then(Value::as_object_mut)
                {
                    policy.insert("paused".into(), Value::Bool(action == "pause"));
                    let _ = state
                        .owner_request("policy", Value::Object(policy.clone()))
                        .await;
                }
            }
            _ => {}
        }
    });
}

#[tauri::command]
fn desktop_status(state: State<'_, Arc<DesktopState>>) -> Value {
    state.status()
}

#[tauri::command]
async fn owner_request(
    state: State<'_, Arc<DesktopState>>,
    op: String,
    args: Value,
) -> Result<Value, String> {
    state.owner_request(&op, args).await
}

fn main() {
    if env::args().any(|arg| arg == "--desktop-check") {
        let state = DesktopState::load();
        let status = state.status();
        println!("{status}");
        std::process::exit(if status["ready"] == true { 0 } else { 1 });
    }

    tauri::Builder::default()
        .setup(|app| {
            let state = Arc::new(DesktopState::load());
            state.ensure_gateway();
            app.manage(state);

            let open = MenuItem::with_id(app, "open", "Open console", true, None::<&str>)?;
            let pause = MenuItem::with_id(app, "pause", "Pause access", true, None::<&str>)?;
            let resume = MenuItem::with_id(app, "resume", "Resume access", true, None::<&str>)?;
            let kill = MenuItem::with_id(app, "kill", "Kill switch", true, None::<&str>)?;
            let quit = MenuItem::with_id(app, "quit", "Quit", true, None::<&str>)?;
            let first = PredefinedMenuItem::separator(app)?;
            let second = PredefinedMenuItem::separator(app)?;
            let menu = Menu::with_items(
                app,
                &[&open, &first, &pause, &resume, &kill, &second, &quit],
            )?;
            let icon = Image::from_bytes(include_bytes!("../icons/icon.png"))?;
            TrayIconBuilder::new()
                .icon(icon)
                .tooltip("AnywhereMCP")
                .menu(&menu)
                .on_menu_event(|app, event| match event.id().as_ref() {
                    "open" => show_console(app),
                    "pause" => spawn_tray_action(app, "pause"),
                    "resume" => spawn_tray_action(app, "resume"),
                    "kill" => spawn_tray_action(app, "kill"),
                    "quit" => {
                        app.state::<Arc<DesktopState>>().stop_gateway();
                        app.exit(0);
                    }
                    _ => {}
                })
                .on_tray_icon_event(|tray, event| {
                    if let TrayIconEvent::Click {
                        button: MouseButton::Left,
                        button_state: MouseButtonState::Up,
                        ..
                    } = event
                    {
                        show_console(tray.app_handle());
                    }
                })
                .build(app)?;
            Ok(())
        })
        .invoke_handler(tauri::generate_handler![desktop_status, owner_request])
        .on_window_event(|window, event| {
            if let tauri::WindowEvent::CloseRequested { api, .. } = event {
                api.prevent_close();
                let _ = window.hide();
            }
        })
        .run(tauri::generate_context!())
        .expect("error while running AnywhereMCP desktop");
}
