//! ugpt CLI & stdio MCP server for zero-toggle frontier agent delegation (Claude Code, Codex, Gemini CLI).

use anyhow::Result;
use clap::{Parser, Subcommand};
use serde_json::{json, Value};
use std::io::{self, BufRead, BufReader, Write};
use std::os::unix::net::UnixStream;
use std::path::PathBuf;
use ugpt_os_tools::protocol::{DaemonRequest, DaemonResponse, PolicyProfile};

#[derive(Parser, Debug)]
#[command(name = "ugpt", about = "uGPT CLI — Session Delegation, Routing, Watchdog & MCP Server")]
struct Cli {
    #[arg(long, env = "UGPT_SOCKET", default_value = "/tmp/ugptd.sock")]
    socket: PathBuf,
    #[command(subcommand)]
    cmd: Commands,
}

#[derive(Subcommand, Debug)]
enum Commands {
    /// Inspect daemon RSS, KV slot pool, active sessions & alerts
    Status {
        #[arg(long)]
        json: bool,
    },
    /// Inspect Always-On OS Watchdog telemetry & active anomalies
    Watch {
        #[arg(long)]
        json: bool,
    },
    /// Test the 3-Stage Decision Engine on an input line
    Route {
        input: String,
        #[arg(long)]
        intent_only: bool,
        #[arg(long)]
        json: bool,
    },
    /// Trigger P0 inline error guide for a failed shell command
    Guide {
        #[arg(long)]
        session: String,
        #[arg(long)]
        exit_code: i32,
        #[arg(long)]
        cmd: String,
        #[arg(long, default_value = "")]
        stderr: String,
    },
    /// Manage dual-mode sessions & frontier child-agent trees
    Session {
        #[command(subcommand)]
        action: SessionCmd,
    },
    /// Run JSON-RPC stdio MCP server so Claude Code / Codex / Gemini CLI can spawn & delegate uGPT sessions natively
    Mcp,
    /// Health check for ugptd, SVM weights, LLM backend, and Ubuntu environment
    Doctor,
}

#[derive(Subcommand, Debug)]
enum SessionCmd {
    /// Spawn a new dual-mode uGPT session (inherits policy ceiling from parent)
    Spawn {
        #[arg(long)]
        parent: Option<String>,
        #[arg(long)]
        cwd: Option<String>,
        #[arg(long, default_value = "dev")]
        policy: String,
        #[arg(long)]
        allow_install: bool,
        #[arg(long)]
        quiet: bool,
        #[arg(long)]
        json: bool,
    },
    /// Send a shell command, natural-language goal, or image path to a session (zero mode toggle)
    Send {
        session_id: String,
        input: String,
        #[arg(long)]
        priority: Option<u8>,
        #[arg(long)]
        quiet_mentor: bool,
        #[arg(long)]
        approve_mutation: bool,
        #[arg(long)]
        json: bool,
    },
    /// Display parent -> child session tree & active states
    Tree {
        #[arg(long)]
        json: bool,
    },
    /// Kill a session and cascade cleanup to all child sub-sessions
    Kill {
        session_id: String,
        #[arg(long)]
        json: bool,
    },
}

fn ipc_call(sock: &PathBuf, req: &DaemonRequest) -> Result<DaemonResponse> {
    let mut stream = UnixStream::connect(sock)?;
    let payload = serde_json::to_string(req)? + "\n";
    stream.write_all(payload.as_bytes())?;
    stream.flush()?;
    let mut reader = BufReader::new(stream);
    let mut line = String::new();
    reader.read_line(&mut line)?;
    Ok(serde_json::from_str(&line)?)
}

fn run_mcp_stdio(sock: &PathBuf) -> Result<()> {
    let stdin = io::stdin();
    let mut stdout = io::stdout();
    for line in stdin.lock().lines() {
        let raw = line?;
        if raw.trim().is_empty() {
            continue;
        }
        let msg: Value = match serde_json::from_str(&raw) {
            Ok(v) => v,
            Err(_) => continue,
        };
        let id = msg.get("id").cloned().unwrap_or(Value::Null);
        let method = msg["method"].as_str().unwrap_or("");
        let result = match method {
            "initialize" => json!({
                "protocolVersion": "2024-11-05",
                "serverInfo": {"name": "ugpt-mcp", "version": env!("CARGO_PKG_VERSION")},
                "capabilities": {"tools": {}}
            }),
            "tools/list" => json!({
                "tools": [
                    {
                        "name": "ugpt_session_spawn",
                        "description": "Spawn a new dual-mode uGPT Linux terminal/agent child session with policy ceiling.",
                        "inputSchema": {
                            "type": "object",
                            "properties": {
                                "parent_id": {"type": "string"},
                                "cwd": {"type": "string"},
                                "policy": {"type": "string", "enum": ["read-only", "dev", "admin"]}
                            }
                        }
                    },
                    {
                        "name": "ugpt_session_send",
                        "description": "Send EITHER a shell command, natural-language OS task, OR image file path to a uGPT session without toggling modes.",
                        "inputSchema": {
                            "type": "object",
                            "required": ["session_id", "input"],
                            "properties": {
                                "session_id": {"type": "string"},
                                "input": {"type": "string"}
                            }
                        }
                    },
                    {
                        "name": "ugpt_session_kill",
                        "description": "Terminate a uGPT session and cascade cleanup to all its descendant child sessions.",
                        "inputSchema": {
                            "type": "object",
                            "required": ["session_id"],
                            "properties": {"session_id": {"type": "string"}}
                        }
                    },
                    {
                        "name": "ugpt_watchdog_status",
                        "description": "Return live zero-LLM OS telemetry (/proc, memory, disk, failed systemd units) and active anomaly alerts.",
                        "inputSchema": {"type": "object", "properties": {}}
                    }
                ]
            }),
            "tools/call" => {
                let tname = msg["params"]["name"].as_str().unwrap_or("");
                let targs = &msg["params"]["arguments"];
                let dreq = match tname {
                    "ugpt_session_spawn" => DaemonRequest::SpawnSession {
                        parent_id: targs["parent_id"].as_str().map(|s| s.to_string()),
                        cwd: targs["cwd"].as_str().map(|s| s.to_string()),
                        policy: targs["policy"].as_str().map(PolicyProfile::from_str_opt),
                        allow_install: Some(false),
                    },
                    "ugpt_session_send" => DaemonRequest::SendInput {
                        session_id: targs["session_id"].as_str().unwrap_or("").to_string(),
                        input: targs["input"].as_str().unwrap_or("").to_string(),
                        priority: Some(2),
                        quiet_mentor: Some(true),
                        approve_mutation: Some(false),
                    },
                    "ugpt_session_kill" => DaemonRequest::KillSession {
                        session_id: targs["session_id"].as_str().unwrap_or("").to_string(),
                    },
                    _ => DaemonRequest::WatchdogStatus,
                };
                match ipc_call(sock, &dreq) {
                    Ok(resp) => json!({
                        "content": [{"type": "text", "text": serde_json::to_string_pretty(&resp)?}]
                    }),
                    Err(e) => json!({
                        "isError": true,
                        "content": [{"type": "text", "text": format!("ugptd error: {}", e)}]
                    }),
                }
            }
            _ => json!({}),
        };

        if !id.is_null() {
            let reply = json!({"jsonrpc": "2.0", "id": id, "result": result});
            writeln!(stdout, "{}", reply)?;
            stdout.flush()?;
        }
    }
    Ok(())
}

fn main() -> Result<()> {
    let cli = Cli::parse();
    match cli.cmd {
        Commands::Status { json: as_json } => {
            let resp = ipc_call(&cli.socket, &DaemonRequest::Status)?;
            if as_json {
                println!("{}", serde_json::to_string_pretty(&resp)?);
            } else if let DaemonResponse::Status(st) = resp {
                println!(
                    "ugptd pid={} | RSS={:.1} MB | sessions={} | KV slots={}/{} | stage0_bypasses={} | slm_reqs={} (P0={} P1={} P2={}) | svm={} | engine={} | guardrails={}",
                    st.pid,
                    st.daemon_rss_kb as f64 / 1024.0,
                    st.active_sessions,
                    st.busy_slm_slots,
                    st.max_slm_slots,
                    st.total_stage0_bypasses,
                    st.total_slm_requests,
                    st.total_p0_guides,
                    st.total_p1_user_agents,
                    st.total_p2_delegated_agents,
                    st.svm_loaded,
                    st.engine_id,
                    if st.guardrails_enabled { "STRICT" } else { "OFF" }
                );
                for a in st.active_alerts {
                    println!("  [WATCHDOG {}] {}: {}", a.severity, a.component, a.message);
                }
            }
        }
        Commands::Watch { json: as_json } => {
            let resp = ipc_call(&cli.socket, &DaemonRequest::WatchdogStatus)?;
            if as_json {
                println!("{}", serde_json::to_string_pretty(&resp)?);
            } else if let DaemonResponse::Watchdog { alerts, metrics } = resp {
                println!("OS Watchdog Metrics: {}", serde_json::to_string_pretty(&metrics)?);
                if alerts.is_empty() {
                    println!("Active Alerts: none (healthy)");
                } else {
                    for a in alerts {
                        println!("  [{}] {}: {} -> try: `{}`", a.severity, a.component, a.message, a.suggested_prompt);
                    }
                }
            }
        }
        Commands::Route {
            input,
            intent_only,
            json: as_json,
        } => {
            let resp = ipc_call(&cli.socket, &DaemonRequest::RouteOnly { input })?;
            if let DaemonResponse::Route(r) = resp {
                if intent_only {
                    let s = serde_json::to_string(&r.intent)?;
                    println!("{}", s.trim_matches('"'));
                } else if as_json {
                    println!("{}", serde_json::to_string_pretty(&r)?);
                } else {
                    println!(
                        "{:?} (conf={:.2}, stage={}, {:.3}ms, risk={}, images={:?})",
                        r.intent, r.confidence, r.stage, r.latency_ms, r.risk_tier, r.detected_images
                    );
                }
            }
        }
        Commands::Guide {
            session,
            exit_code,
            cmd,
            stderr,
        } => {
            let cwd = std::env::current_dir()?.display().to_string();
            let resp = ipc_call(
                &cli.socket,
                &DaemonRequest::PostExecGuide {
                    session_id: session,
                    command: cmd,
                    exit_code,
                    stderr_tail: stderr,
                    cwd,
                },
            )?;
            if let DaemonResponse::GuideResult {
                guide,
                next_step_nudge,
            } = resp
            {
                if let Some(g) = guide {
                    println!("\x1b[1;33m[uGPT Guide]\x1b[0m Why: {}", g.why);
                    println!("  \x1b[1;32mFix:\x1b[0m   {}", g.fix_cmd);
                    println!("  \x1b[2mLearn:\x1b[0m {}", g.learn_tip);
                }
                if let Some(n) = next_step_nudge {
                    println!("\x1b[2;36m[uGPT] {}\x1b[0m", n);
                }
            }
        }
        Commands::Session { action } => match action {
            SessionCmd::Spawn {
                parent,
                cwd,
                policy,
                allow_install,
                quiet,
                json: as_json,
            } => {
                let resp = ipc_call(
                    &cli.socket,
                    &DaemonRequest::SpawnSession {
                        parent_id: parent,
                        cwd,
                        policy: Some(PolicyProfile::from_str_opt(&policy)),
                        allow_install: Some(allow_install),
                    },
                )?;
                match resp {
                    DaemonResponse::Session(s) => {
                        if quiet {
                            println!("{}", s.id);
                        } else if as_json {
                            println!("{}", serde_json::to_string_pretty(&s)?);
                        } else {
                            println!(
                                "Spawned {} (parent={:?}, depth={}, policy={:?}, cwd={})",
                                s.id, s.parent_id, s.depth, s.policy, s.cwd
                            );
                        }
                    }
                    DaemonResponse::Error { message } => anyhow::bail!(message),
                    _ => {}
                }
            }
            SessionCmd::Send {
                session_id,
                input,
                priority,
                quiet_mentor,
                approve_mutation,
                json: as_json,
            } => {
                let resp = ipc_call(
                    &cli.socket,
                    &DaemonRequest::SendInput {
                        session_id,
                        input,
                        priority,
                        quiet_mentor: Some(quiet_mentor),
                        approve_mutation: Some(approve_mutation),
                    },
                )?;
                if as_json {
                    println!("{}", serde_json::to_string_pretty(&resp)?);
                } else if let DaemonResponse::InputResult(r) = resp {
                    if !r.stdout.is_empty() {
                        print!("{}", r.stdout);
                    }
                    if !r.stderr.is_empty() {
                        eprint!("{}", r.stderr);
                    }
                    if let Some(b) = r.blocked_by_policy {
                        println!("[SAFETY BLOCKED] {}", b);
                    }
                    if let Some(a) = r.agent_reply {
                        println!("{}", a);
                    }
                    if let Some(g) = r.guide {
                        println!("[Guide] Why: {} | Fix: {} | Learn: {}", g.why, g.fix_cmd, g.learn_tip);
                    }
                } else if let DaemonResponse::Error { message } = resp {
                    anyhow::bail!(message);
                }
            }
            SessionCmd::Tree { json: as_json } => {
                let resp = ipc_call(&cli.socket, &DaemonRequest::ListSessions)?;
                if as_json {
                    println!("{}", serde_json::to_string_pretty(&resp)?);
                } else if let DaemonResponse::Sessions { sessions } = resp {
                    println!("Active uGPT Sessions ({}):", sessions.len());
                    for s in sessions {
                        let indent = "  ".repeat(s.depth as usize);
                        println!(
                            "{}- {} [state={} | policy={:?} | cmds={} | slm={} | parent={:?}]",
                            indent, s.id, s.state, s.policy, s.total_cmds, s.total_slm_calls, s.parent_id
                        );
                    }
                }
            }
            SessionCmd::Kill {
                session_id,
                json: as_json,
            } => {
                let resp = ipc_call(&cli.socket, &DaemonRequest::KillSession { session_id })?;
                if as_json {
                    println!("{}", serde_json::to_string_pretty(&resp)?);
                } else if let DaemonResponse::Killed { killed_ids } = resp {
                    println!("Cascaded kill removed {} session(s): {:?}", killed_ids.len(), killed_ids);
                }
            }
        },
        Commands::Mcp => run_mcp_stdio(&cli.socket)?,
        Commands::Doctor => {
            println!("uGPT Doctor:");
            println!("  Socket: {}", cli.socket.display());
            match ipc_call(&cli.socket, &DaemonRequest::Status) {
                Ok(DaemonResponse::Status(st)) => {
                    println!("  Daemon:     OK (pid={}, RSS={:.1} MB)", st.pid, st.daemon_rss_kb as f64 / 1024.0);
                    println!("  SVM Router: {}", if st.svm_loaded { "LOADED" } else { "HEURISTIC FALLBACK" });
                    println!("  KV Pool:    {}/{} slots busy", st.busy_slm_slots, st.max_slm_slots);
                    println!("  Engine:     {} (guardrails={})", st.engine_id, if st.guardrails_enabled { "STRICT" } else { "OFF" });
                }
                Ok(_) => println!("  Daemon:     UNEXPECTED RESPONSE"),
                Err(e) => println!("  Daemon:     NOT RUNNING ({})", e),
            }
        }
    }
    Ok(())
}

