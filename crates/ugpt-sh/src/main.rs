//! ugpt-sh: Interactive dual-mode Ubuntu shell REPL + Bash/Zsh native hook generator.
//!
//! Modes:
//!   - `ugpt-sh`             : Interactive dual shell + AI OS companion REPL (works inside Docker & SSH)
//!   - `ugpt-sh --init bash` : Print native Bash prompt/command-not-found + error-guide hook
//!   - `ugpt-sh --init zsh`  : Print native Zsh ZLE dual-routing + error-guide hook

use anyhow::Result;
use clap::Parser;
use std::io::{self, BufRead, BufReader, Write};
use std::os::unix::net::UnixStream;
use std::path::PathBuf;
use ugpt_os_tools::protocol::{DaemonRequest, DaemonResponse, PolicyProfile};

#[derive(Parser, Debug)]
#[command(name = "ugpt-sh", about = "uGPT Dual Command + AI OS Companion Shell")]
struct Args {
    #[arg(long, env = "UGPT_SOCKET", default_value = "/tmp/ugptd.sock")]
    socket: PathBuf,
    #[arg(long, help = "Print native shell integration script for `bash` or `zsh`")]
    init: Option<String>,
    #[arg(long, default_value = "dev")]
    policy: String,
    #[arg(long, help = "Execute a single command or natural-language prompt non-interactively")]
    c: Option<String>,
}

fn ipc_call(sock: &PathBuf, req: &DaemonRequest) -> Result<DaemonResponse> {
    let mut stream = UnixStream::connect(sock)?;
    let line = serde_json::to_string(req)? + "\n";
    stream.write_all(line.as_bytes())?;
    stream.flush()?;
    let mut reader = BufReader::new(stream);
    let mut resp_line = String::new();
    reader.read_line(&mut resp_line)?;
    Ok(serde_json::from_str(&resp_line)?)
}

fn print_init_script(shell: &str) {
    match shell {
        "bash" => {
            println!(
                r#"# uGPT Bash Integration — Add `eval "$(ugpt-sh --init bash)"` to ~/.bashrc
export UGPT_SOCKET="${{UGPT_SOCKET:-/tmp/ugptd.sock}}"
export UGPT_SESSION_ID="${{UGPT_SESSION_ID:-$(ugpt session spawn --quiet 2>/dev/null || echo ugpt_bash_$$)}}"

command_not_found_handle() {{
  local full="$*"
  ugpt session send "$UGPT_SESSION_ID" "$full"
}}

__ugpt_prompt_cmd() {{
  local rc=$?
  if [ "$rc" -ne 0 ] && [ -n "${{__UGPT_LAST_CMD:-}}" ]; then
    ugpt guide --session "$UGPT_SESSION_ID" --exit-code "$rc" --cmd "$__UGPT_LAST_CMD" 2>/dev/null || true
  fi
  __UGPT_LAST_CMD=""
}}
trap '__UGPT_LAST_CMD="$BASH_COMMAND"' DEBUG
PROMPT_COMMAND="__ugpt_prompt_cmd${{PROMPT_COMMAND:+;$PROMPT_COMMAND}}"
"#
            );
        }
        "zsh" => {
            println!(
                r#"# uGPT Zsh Integration — Add `eval "$(ugpt-sh --init zsh)"` to ~/.zshrc
export UGPT_SOCKET="${{UGPT_SOCKET:-/tmp/ugptd.sock}}"
export UGPT_SESSION_ID="${{UGPT_SESSION_ID:-$(ugpt session spawn --quiet 2>/dev/null || echo ugpt_zsh_$$)}}"

__ugpt_accept_line() {{
  local line="$BUFFER"
  if [[ -z "${{line// /}}" ]]; then
    zle .accept-line
    return
  fi
  local route
  route="$(ugpt route "$line" --intent-only 2>/dev/null || echo EXEC_SHELL)"
  if [[ "$route" != "EXEC_SHELL" ]]; then
    BUFFER="ugpt session send '$UGPT_SESSION_ID' $(printf '%q' "$line")"
  fi
  zle .accept-line
}}
zle -N accept-line __ugpt_accept_line

__ugpt_preexec() {{ __UGPT_LAST_CMD="$1"; }}
__ugpt_precmd() {{
  local rc=$?
  if [[ $rc -ne 0 && -n "${{__UGPT_LAST_CMD:-}}" ]]; then
    ugpt guide --session "$UGPT_SESSION_ID" --exit-code "$rc" --cmd "$__UGPT_LAST_CMD" 2>/dev/null || true
  fi
  __UGPT_LAST_CMD=""
}}
autoload -Uz add-zsh-hook
add-zsh-hook preexec __ugpt_preexec
add-zsh-hook precmd __ugpt_precmd
"#
            );
        }
        _ => eprintln!("Unsupported shell `{}`. Use `bash` or `zsh`.", shell),
    }
}

fn render_response(resp: DaemonResponse) {
    match resp {
        DaemonResponse::InputResult(r) => {
            if !r.stdout.is_empty() {
                print!("{}", r.stdout);
                if !r.stdout.ends_with('\n') {
                    println!();
                }
            }
            if !r.stderr.is_empty() {
                eprint!("{}", r.stderr);
                if !r.stderr.ends_with('\n') {
                    eprintln!();
                }
            }
            if let Some(block) = r.blocked_by_policy {
                println!("\x1b[1;31m[uGPT Safety Gate]\x1b[0m {}", block);
            }
            if let Some(reply) = r.agent_reply {
                println!(
                    "\x1b[1;36m[uGPT {:?} | {} | {:.1}ms]\x1b[0m\n{}",
                    r.route.intent, r.route.stage, r.total_ms, reply
                );
            }
            if let Some(g) = r.guide {
                println!("\x1b[1;33m[uGPT Guide]\x1b[0m Why: {}", g.why);
                println!("  \x1b[1;32mFix:\x1b[0m   {}", g.fix_cmd);
                println!("  \x1b[2mLearn:\x1b[0m {}", g.learn_tip);
                if !g.next_step.is_empty() {
                    println!("  \x1b[2mNext:\x1b[0m  {}", g.next_step);
                }
            }
            if let Some(nudge) = r.next_step_nudge {
                println!("\x1b[2;36m[uGPT] {}\x1b[0m", nudge);
            }
        }
        DaemonResponse::Error { message } => eprintln!("\x1b[31m[uGPT Error]\x1b[0m {}", message),
        other => println!("{:?}", other),
    }
}

fn main() -> Result<()> {
    let args = Args::parse();
    if let Some(sh) = args.init {
        print_init_script(&sh);
        return Ok(());
    }

    let cwd = std::env::current_dir()?.display().to_string();
    let policy = PolicyProfile::from_str_opt(&args.policy);
    let sid = match ipc_call(
        &args.socket,
        &DaemonRequest::SpawnSession {
            parent_id: std::env::var("UGPT_SESSION_ID").ok(),
            cwd: Some(cwd.clone()),
            policy: Some(policy),
            allow_install: Some(false),
        },
    ) {
        Ok(DaemonResponse::Session(info)) => info.id,
        _ => "ugpt_local".into(),
    };

    if let Some(one_shot) = args.c {
        let resp = ipc_call(
            &args.socket,
            &DaemonRequest::SendInput {
                session_id: sid.clone(),
                input: one_shot,
                priority: Some(1),
                quiet_mentor: Some(false),
                approve_mutation: Some(false),
            },
        )?;
        render_response(resp);
        return Ok(());
    }

    println!("\x1b[1;36muGPT Terminal\x1b[0m (session={} | policy={:?})", sid, policy);
    println!("Type any Linux command, natural-language OS request, or image path (`exit` to quit; `!` forces shell, `@` forces agent).\n");

    let stdin = io::stdin();
    let mut stdout = io::stdout();
    let mut buf = String::new();
    loop {
        // Show compact watchdog alert pill if any anomaly is active
        if let Ok(DaemonResponse::Watchdog { alerts, .. }) =
            ipc_call(&args.socket, &DaemonRequest::WatchdogStatus)
        {
            if let Some(first) = alerts.first() {
                println!(
                    "\x1b[1;33m[OS Watchdog {}]\x1b[0m {} — ask: `{}`",
                    first.severity, first.message, first.suggested_prompt
                );
            }
        }
        let cur_dir = std::env::current_dir()
            .map(|p| p.display().to_string())
            .unwrap_or_else(|_| "~".into());
        print!("\x1b[1;32mugpt\x1b[0m:\x1b[1;34m{}\x1b[0m$ ", cur_dir);
        stdout.flush()?;
        buf.clear();
        if stdin.read_line(&mut buf)? == 0 {
            break;
        }
        let line = buf.trim();
        if line.is_empty() {
            continue;
        }
        if line == "exit" || line == "quit" {
            let _ = ipc_call(
                &args.socket,
                &DaemonRequest::KillSession {
                    session_id: sid.clone(),
                },
            );
            break;
        }
        if let Some(dir) = line.strip_prefix("cd ") {
            let target = dir.trim().replace('~', &std::env::var("HOME").unwrap_or_default());
            if let Err(e) = std::env::set_current_dir(&target) {
                eprintln!("cd: {}", e);
            }
            continue;
        }
        match ipc_call(
            &args.socket,
            &DaemonRequest::SendInput {
                session_id: sid.clone(),
                input: line.to_string(),
                priority: Some(1),
                quiet_mentor: Some(false),
                approve_mutation: Some(false),
            },
        ) {
            Ok(resp) => render_response(resp),
            Err(e) => eprintln!("ugptd unreachable at {}: {}", args.socket.display(), e),
        }
    }
    Ok(())
}

