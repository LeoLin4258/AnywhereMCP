# AnywhereMCP

[![Checks](https://github.com/farrashaykar/AnywhereMCP/actions/workflows/checks.yml/badge.svg)](https://github.com/farrashaykar/AnywhereMCP/actions/workflows/checks.yml)
[![Release](https://img.shields.io/github/v/release/farrashaykar/AnywhereMCP)](https://github.com/farrashaykar/AnywhereMCP/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Rust](https://img.shields.io/badge/rust-stable-orange?logo=rust)](https://www.rust-lang.org/)

**English** | [Bahasa Indonesia](README.id.md)

**Code from anywhere. Stay in control.**

Run a Rust gateway on the machine that holds your checkout: a desktop, a
development server or a VPS. Connect a web-based assistant that supports
custom MCP servers and Bearer tokens, or use a local stdio client. The
assistant needs no companion app. You control the gateway from the local
browser console or the CLI.

Give a reviewer access to Git summaries, let a coding agent request edits,
and leave a handoff for tomorrow's session. Each client gets its own token.

![Reviewing an agent request in the local console](docs/overview.png)

## What's inside

- **Scoped access.** Every client gets its own Bearer token with a lifetime
  and access scope. Tool rules, shared limits and concurrency caps are
  enforced by the gateway. Executable jobs start denied until the owner
  registers a fixed command and changes its rule. See
  [Access and approvals](docs/access.md).
- **Approvals from console or phone.** Requests marked Ask wait for a human
  decision in the console or CLI, or through Telegram, WhatsApp Business,
  a signed webhook or ntfy. An agent cannot approve its own request. See
  [Approval channels](docs/approvals.md).
- **Memory across sessions.** Notes and handoffs live in the workspace's
  private SQLite database, with keyword, semantic or hybrid search and
  optional local models. Chat stays in your browser tab. See
  [Models and memory](docs/models.md).
- **Jobs and integrations.** Schedule fixed-argument jobs, expose narrow
  SQLite or repository views through native connectors, add adapters with
  the Rust SDK, or enable an optional Linux virtual desktop. See
  [Jobs and workflows](docs/workflows.md) and
  [Connectors and integrations](docs/integrations.md).

## Why this exists

The design starts from a threat model where a remote assistant has no
direct shell on your machine. [The repository audit](docs/AUDIT.md)
records the feature inventory, gaps and the fixes landed since the
baseline. [The architecture](docs/ARCHITECTURE.md) describes the trust
boundaries and data flow, and [Security](SECURITY.md) lists what is
enforced today.

[The competitor analysis](docs/COMPETITOR-ANALYSIS.md) compares
AnywhereMCP with Obot, Docker MCP Gateway, IBM ContextForge, Bifrost and
Composio using official sources. [Evaluations](docs/EVALUATION.md)
publishes measured numbers tied to commits and CI runs, with raw JSON
under `docs/evaluation/`. Weak numbers stay in the table; the fix goes
into the product or the test.

## Install

### Linux x86-64

Install the latest release with checksum verification:

```sh
curl -fsSL https://raw.githubusercontent.com/farrashaykar/AnywhereMCP/main/packaging/install-web.sh | sh
```

The script downloads the release bundle, verifies its SHA-256 against the
release manifest and installs `anywheremcp` into `~/.local/bin`. Add that
directory to `PATH` if needed. The offline bundle needs glibc 2.39 or
newer. The console and its assets are embedded. Rollback and systemd setup
are in [Linux installation](docs/linux.md).

You can also download the bundle from
[Releases](https://github.com/farrashaykar/AnywhereMCP/releases/latest),
verify the signed manifest with the steps in
[Linux installation](docs/linux.md) and run `./install.sh` from the
extracted bundle.

### Windows, macOS and Linux ARM64

The `v1.0.0` release page carries the Linux x86-64 bundle and a source
archive. Build from source below on other platforms. The Checks workflow
builds and tests source on Windows, macOS (Apple Silicon and Intel) and
Linux ARM64; see [compatibility](docs/COMPATIBILITY.md) for the matrix.
The release workflow defines assets for those targets for future tags.
[Deployment options](docs/DEPLOYMENT.md) covers every path per platform.

### Build from source

Use current stable Rust with Cargo, a C compiler for bundled SQLite, and
Node.js 24 with npm. Build the dashboard first. Cargo embeds those assets
in the executable, so running the gateway needs no Node.js process.

```sh
npm ci --prefix web
npm run build --prefix web
cargo build --locked --release
```

The binary is `target/release/anywheremcp` (or `anywheremcp.exe` on
Windows). Local check commands are in [CONTRIBUTING.md](CONTRIBUTING.md).

## Quickstart

These commands assume the Linux x86-64 install and a POSIX shell. Use a
fresh directory for the trial.

```sh
mkdir -p "$HOME/anywheremcp-trial"
echo 'Hello from the workspace' > "$HOME/anywheremcp-trial/hello.txt"
anywheremcp init "$HOME/anywheremcp-trial"
anywheremcp start
```

`start` prints the console URL (`http://127.0.0.1:8932/`) and opens it
when a terminal is attached. In a second terminal, print the owner key:

```sh
anywheremcp admin-key
```

1. Sign in to the console with that key. The same key is the single line
   of `admin.key` in the default state directory `~/.anywheremcp`.
2. Open **Connections** and add an agent. Keep the read-only, 60 minute
   default for this test. Copy the new agent token while it is visible.
3. In a client that supports Streamable HTTP and Bearer credentials, set
   the endpoint to `http://127.0.0.1:8931/mcp` and use the agent token in
   the `Authorization` header. Keep the owner key out of client settings.
4. Ask the client to call `read_file` with `{"path":"hello.txt"}`. Review
   the request in **Approvals** and select **Approve once**.
5. Have the same agent call `approval_resume` with the returned request
   ID. The result includes the file text and its SHA-256 revision.
6. Revoke the token in **Connections** and stop the gateway with Ctrl+C.

For a local stdio client, run the same binary with the argument `stdio`,
the same `AMCP_HOME` and the agent token in `AMCP_TOKEN`. The daemon must
already be running. Use `start --no-dashboard` to administer it through
the CLI without serving the console.

## Use it

### Console

The local console at `http://127.0.0.1:8932/` covers Connections,
Approvals, Policies, Memory, Chat, Workflows, Models, Activity and
Settings. **Pause access** blocks new calls and clears approvals. The
**kill switch** revokes every token, cancels managed jobs, stops the
virtual desktop and disables schedules, channels and native connectors.
The lock persists across restart. Recovery steps are in
[Access and approvals](docs/access.md#emergency-stop).

### CLI

Run `anywheremcp --help` for grouped commands: Setup, Daily, Access and
Advanced. Common commands:

```sh
anywheremcp status
anywheremcp approvals
anywheremcp approve <request-id>
anywheremcp issue reviewer --read-only --minutes 15
anywheremcp revoke <agent-id>
```

`issue` creates a token with the requested scope. `--no-lease` removes
the expiry; use it only when you manage revocation yourself.

### Connect a client

| Client | Endpoint | Credential |
| --- | --- | --- |
| Local stdio client | `anywheremcp stdio` | `AMCP_TOKEN` |
| Local Streamable HTTP client | `http://127.0.0.1:8931/mcp` | Bearer agent token |
| Remote HTTP client | Your HTTPS hostname plus `/mcp` | Bearer agent token |
| Owner | `http://127.0.0.1:8932/` or CLI | Owner key |

Both listeners bind to loopback by default. Remote clients reach the MCP
listener through a tunnel you control. The owner API stays local. See
[Connect a client](docs/access.md) for tunnel registration, OAuth routes
and token scopes, and [Deployment](docs/DEPLOYMENT.md) for VPS setups.

### Approvals away from the desk

Open **Approvals** to connect [Telegram or WhatsApp Business](docs/approvals.md).
Channels start disabled. A signed webhook and ntfy are also available.
The first decision wins across console, CLI and channels.

![Approval settings in the local console](docs/approval-channels.png)

### More

| Task | Start here |
| --- | --- |
| Review an edit | Choose **Compare versions** on a write request. Enable file recovery in **Activity** before the edit if you need rollback. |
| Hand work to another agent | Save a handoff in **Memory**. Let the next client call `handoff_read`. |
| Search notes by meaning | [Select an embedding model](docs/models.md) and use semantic or hybrid search. |
| Chat with a local model | Choose a chat model and opt into memory or tool suggestions per conversation. |
| Run a repeatable build | [Register jobs](docs/workflows.md), order them and choose manual runs or an interval. |
| Read a reporting view | [Enable a connector](docs/integrations.md) for a SQLite view or a repository. |
| Drive a test application | Start a [virtual desktop](docs/desktop.md) and take control when needed. |
| Extend the gateway | Use the [Rust SDK](sdk/README.md) or a fixed adapter. |

## Limits and deployment

This build serves one owner and one trusted checkout. It accepts
Streamable HTTP POST requests on loopback and supports a separate,
operator-managed HTTPS proxy. Keep the console on loopback. The project
operates no public relay. See [Deployment options](docs/DEPLOYMENT.md).

Shared defaults: 8 concurrent agents, 8 concurrent calls and 8 HTTP
requests in flight. Bodies over 256 KiB are rejected with 413. Directory
listings return at most 500 entries. Text reads stop at 128 KiB. Shared
memory holds up to 10,000 notes and activity keeps the latest 1,000
events. [Reliability](docs/RELIABILITY.md) lists the limits and tests.

## Docs

- [Offline demo](docs/index.html) (open from an extracted copy of the repository)
- [Architecture](docs/ARCHITECTURE.md)
- [Access and approvals](docs/access.md)
- [Approval channels](docs/approvals.md)
- [Models and memory](docs/models.md)
- [Jobs and workflows](docs/workflows.md)
- [Connectors and integrations](docs/integrations.md)
- [Virtual desktop](docs/desktop.md)
- [Linux installation](docs/linux.md)
- [Deployment options](docs/DEPLOYMENT.md)
- [Compatibility](docs/COMPATIBILITY.md)
- [Evaluation](docs/EVALUATION.md)
- [Reliability](docs/RELIABILITY.md)
- [Performance methodology](docs/PERFORMANCE.md)
- [Roadmap](docs/ROADMAP.md)
- [Audit](docs/AUDIT.md) and [competitor analysis](docs/COMPETITOR-ANALYSIS.md)
- [Security](SECURITY.md)
- [Changelog](CHANGELOG.md)

## Contribute

[Open an issue or propose a change](CONTRIBUTING.md). The maintainer reviews
pull requests before merging.

## License and credit

Copyright (c) 2026 AnywhereMCP contributors. The project's original code
and documentation are available under [MIT](LICENSE), including commercial
use. Keep the copyright and permission notices in copies or substantial
portions of the software. Third-party components retain their own licenses.

We support small and medium-sized enterprises (SMEs) and social initiatives.
We invite only large companies to consider voluntary sponsorship.

[Corporate sponsorship](SPONSORS.md) | [Branding guidance](BRANDING.md)
