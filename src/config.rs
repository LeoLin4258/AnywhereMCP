use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::{
    fs,
    path::{Path, PathBuf},
};

#[derive(Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Config {
    pub workspace: PathBuf,
    pub admin_port: u16,
    pub mcp_port: u16,
    #[serde(default)]
    pub public_host: Option<String>,
}

pub fn secret() -> String {
    hex::encode(rand::random::<[u8; 32]>())
}

pub fn digest(data: impl AsRef<[u8]>) -> String {
    hex::encode(Sha256::digest(data))
}

#[cfg(unix)]
fn private_mode(path: &Path, mode: u32) -> Result<()> {
    use std::os::unix::fs::PermissionsExt;
    fs::set_permissions(path, fs::Permissions::from_mode(mode))?;
    Ok(())
}

fn write_private(path: &Path, content: &[u8]) -> Result<()> {
    #[cfg(unix)]
    {
        use std::io::Write as _;
        use std::os::unix::fs::OpenOptionsExt;
        fs::OpenOptions::new()
            .write(true)
            .create_new(true)
            .mode(0o600)
            .open(path)?
            .write_all(content)?;
        private_mode(path, 0o600)?;
    }
    #[cfg(not(unix))]
    fs::write(path, content)?;
    Ok(())
}

impl Config {
    pub fn check(&self, home: &Path) -> Result<()> {
        ensure!(
            self.workspace.is_absolute() && self.workspace.is_dir(),
            "Choose an existing absolute workspace directory"
        );
        let root = self.workspace.canonicalize()?;
        let state = home.canonicalize()?;
        ensure!(
            root.parent().is_some() && !root.starts_with(&state) && !state.starts_with(&root),
            "Keep the state directory and workspace separate. A filesystem root cannot be a workspace"
        );
        ensure!(
            self.mcp_port != 0 && self.admin_port != 0 && self.mcp_port != self.admin_port,
            "Specify two different nonzero ports"
        );
        Ok(())
    }

    pub fn init(&self, home: &Path) -> Result<()> {
        let mut builder = fs::DirBuilder::new();
        #[cfg(unix)]
        {
            use std::os::unix::fs::DirBuilderExt;
            builder.mode(0o700);
        }
        builder.recursive(true).create(home)?;
        self.check(home)?;
        ensure!(
            fs::read_dir(home)?.next().is_none(),
            "Choose an empty state directory. Existing settings were left intact"
        );
        #[cfg(unix)]
        private_mode(home, 0o700)?;
        write_private(
            &home.join("config.toml"),
            toml::to_string_pretty(self)?.as_bytes(),
        )?;
        write_private(&home.join("admin.key"), secret().as_bytes())?;
        Ok(())
    }

    pub fn load(home: &Path) -> Result<Self> {
        let content =
            fs::read_to_string(home.join("config.toml")).context("Run anywheremcp init first")?;
        let cfg: Self = toml::from_str(&content)?;
        cfg.check(home)?;
        Self::protect(home)?;
        Ok(cfg)
    }

    fn protect(home: &Path) -> Result<()> {
        #[cfg(unix)]
        {
            private_mode(home, 0o700)?;
            for name in ["config.toml", "admin.key", "service.env"] {
                let path = home.join(name);
                if path.is_file() {
                    private_mode(&path, 0o600)?;
                }
            }
        }
        #[cfg(not(unix))]
        let _ = home;
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn setup() -> (tempfile::TempDir, PathBuf, Config) {
        let root = tempfile::tempdir().unwrap();
        let workspace = root.path().join("workspace");
        fs::create_dir(&workspace).unwrap();
        let home = root.path().join("state");
        let config = Config {
            workspace: workspace.canonicalize().unwrap(),
            admin_port: 18932,
            mcp_port: 18931,
            public_host: None,
        };
        (root, home, config)
    }

    #[test]
    fn init_writes_private_state_files() {
        let (_root, home, config) = setup();
        config.init(&home).unwrap();
        assert!(home.join("config.toml").is_file());
        assert!(home.join("admin.key").is_file());
        assert_eq!(
            fs::read_to_string(home.join("admin.key")).unwrap().len(),
            64
        );
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let mode = |path: &Path| fs::metadata(path).unwrap().permissions().mode() & 0o777;
            assert_eq!(mode(&home), 0o700);
            assert_eq!(mode(&home.join("config.toml")), 0o600);
            assert_eq!(mode(&home.join("admin.key")), 0o600);
        }
    }

    #[test]
    fn load_tightens_loose_state_permissions() {
        let (_root, home, config) = setup();
        config.init(&home).unwrap();
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            fs::set_permissions(&home, fs::Permissions::from_mode(0o755)).unwrap();
            fs::set_permissions(home.join("admin.key"), fs::Permissions::from_mode(0o644)).unwrap();
        }
        let loaded = Config::load(&home).unwrap();
        assert_eq!(loaded.mcp_port, 18931);
        #[cfg(unix)]
        {
            use std::os::unix::fs::PermissionsExt;
            let mode = |path: &Path| fs::metadata(path).unwrap().permissions().mode() & 0o777;
            assert_eq!(mode(&home), 0o700);
            assert_eq!(mode(&home.join("admin.key")), 0o600);
            assert_eq!(mode(&home.join("config.toml")), 0o600);
        }
    }
}
