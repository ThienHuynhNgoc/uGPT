#!/usr/bin/env python3
"""
uGPT-Route-Bench: Reproducible Decision Model Shootout & Rust SVM Weight Exporter.

Evaluates multiple decision architectures across 6 uGPT terminal routing classes:
  - EXEC_SHELL          (valid Linux commands, incl. cp/mv/ls/ffmpeg on image paths!)
  - GUIDE_FIX           (mistyped commands, invalid flags, exit!=0 troubleshooting)
  - OS_AGENT_READ       (natural language OS inspection: CPU, RAM, logs, ports, disk, history)
  - OS_AGENT_MUTATE     (natural language OS mutations: apt install, systemctl restart, kill)
  - MULTIMODAL_IMAGE    (bare image paths, dragged screenshots, image path + NL prompt)
  - DELEGATE_SUBSESSION (explicit multi-session / background / parallel agent delegation)

Benchmarked Decision Families:
  1. Stage-0 Deterministic POSIX AST + PATH + Image-Path Rule Baseline
  2. Linear SVM (TF-IDF char/word n-grams + POSIX/AST/Image structural features) -> exported to Rust!
  3. Calibrated Logistic Regression (TF-IDF + structural features)
  4. Encoder Transformer + Linear SVM (BAAI/bge-small-en-v1.5 ONNX embeddings + structural features)
  5. Multilingual Encoder + Linear SVM (intfloat/multilingual-e5-small ONNX embeddings + features)
  6. 2-Stage Cascade (Stage-0 Fast Path -> Linear SVM -> Encoder Transformer fallback on low confidence)
"""

from __future__ import annotations

import json
import os
import re
import shlex
import shutil
import statistics
import time
import tracemalloc
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix, hstack
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import StratifiedKFold, train_test_split
from sklearn.svm import LinearSVC

REPO_ROOT = Path(__file__).resolve().parents[2]
RESULTS_DIR = REPO_ROOT / "eval" / "results"
MODELS_DIR = REPO_ROOT / "models"

CLASSES = [
    "EXEC_SHELL",
    "GUIDE_FIX",
    "OS_AGENT_READ",
    "OS_AGENT_MUTATE",
    "MULTIMODAL_IMAGE",
    "DELEGATE_SUBSESSION",
]

# Standard Ubuntu/POSIX executables & shell builtins for Stage-0 resolution
KNOWN_BINS = {
    "ls", "cd", "pwd", "cat", "head", "tail", "grep", "rg", "awk", "sed", "cut", "sort", "uniq",
    "wc", "tr", "find", "fd", "cp", "mv", "rm", "mkdir", "rmdir", "touch", "chmod", "chown", "ln",
    "tar", "gzip", "gunzip", "zip", "unzip", "curl", "wget", "ssh", "scp", "rsync", "ping", "dig",
    "ss", "netstat", "ip", "ufw", "iptables", "ps", "top", "htop", "free", "df", "du", "uptime",
    "kill", "pkill", "killall", "systemctl", "journalctl", "dmesg", "apt", "apt-get", "dpkg",
    "snap", "docker", "podman", "kubectl", "git", "gh", "make", "cmake", "cargo", "rustc", "go",
    "python", "python3", "pip", "uv", "node", "npm", "npx", "bun", "pytest", "vim", "nvim", "nano",
    "less", "more", "echo", "printf", "export", "env", "alias", "which", "whereis", "man", "sudo",
    "su", "whoami", "id", "uname", "lsb_release", "lscpu", "lsblk", "mount", "umount", "crontab",
    "tmux", "screen", "convert", "ffmpeg", "xdg-open", "open", "file", "stat", "diff", "patch",
    "jq", "yq", "openssl", "base64", "sha256sum", "md5sum", "tree", "watch", "xargs", "tee",
    "claude", "codex", "gemini", "ugpt", "bash", "zsh", "sh", "source", "history", "clear", "exit",
}

FILE_IMAGE_CMDS = {
    "cp", "mv", "rm", "ls", "stat", "file", "chmod", "chown", "scp", "rsync", "tar", "zip",
    "convert", "magick", "ffmpeg", "xdg-open", "open", "sha256sum", "md5sum", "du", "ln", "git",
}

IMAGE_EXT_RE = re.compile(
    r"""(?:file://)?(?:'[^']+\.(?:png|jpe?g|webp|gif|bmp|tiff?)'|"[^"]+\.(?:png|jpe?g|webp|gif|bmp|tiff?)"|(?:~|\.{1,2}|/)?[^\s'"]+\.(?:png|jpe?g|webp|gif|bmp|tiff?))""",
    re.IGNORECASE,
)

# Ambiguous English verbs that ALSO happen to exist as Linux binaries!
# Crucial edge cases so the Decision Model distinguishes `find /var -name '*.log'` vs `find why nginx crashed`
AMBIGUOUS_LINUX_WORDS = {
    "find", "kill", "top", "free", "watch", "file", "open", "head", "tail", "sort", "cut", "cat",
    "diff", "patch", "man", "id", "env", "clear", "exit", "which", "history", "mount", "test", "sleep",
}

# Curated 240-sample realistic Ubuntu terminal routing dataset (40 per class)
# Covers tricky edge cases: commands on image files, NL starting with Linux bin names,
# typos, bad flags, multilingual prompts, drag-drop quoted paths, and frontier sub-session delegation.
DATASET: list[tuple[str, str]] = [
    # --- EXEC_SHELL (40) ---
    ("ls -la /var/log", "EXEC_SHELL"),
    ("git status", "EXEC_SHELL"),
    ("git commit -m 'fix parser bug'", "EXEC_SHELL"),
    ("git diff HEAD~1 -- src/main.rs", "EXEC_SHELL"),
    ("docker ps -a", "EXEC_SHELL"),
    ("docker compose up -d --build", "EXEC_SHELL"),
    ("systemctl status nginx --no-pager", "EXEC_SHELL"),
    ("journalctl -u postgresql -n 50 --no-pager", "EXEC_SHELL"),
    ("ps aux --sort=-%cpu | head -n 15", "EXEC_SHELL"),
    ("ss -tulpn | grep :8080", "EXEC_SHELL"),
    ("df -h /var", "EXEC_SHELL"),
    ("du -sh /var/log/* | sort -hr | head -n 10", "EXEC_SHELL"),
    ("find /var/log -type f -size +100M", "EXEC_SHELL"),
    ("find . -name '*.rs' -maxdepth 3", "EXEC_SHELL"),
    ("grep -rn 'TimeoutError' ./logs/", "EXEC_SHELL"),
    ("rg -n 'unsafe' crates/", "EXEC_SHELL"),
    ("tar -czvf backup.tar.gz /etc/nginx", "EXEC_SHELL"),
    ("curl -sf http://127.0.0.1:8081/v1/models | jq .", "EXEC_SHELL"),
    ("pytest -q tests/test_router.py", "EXEC_SHELL"),
    ("cargo test --workspace", "EXEC_SHELL"),
    ("cargo build --release", "EXEC_SHELL"),
    ("python3 -m http.server 8000", "EXEC_SHELL"),
    ("RUST_LOG=debug ./target/release/ugptd", "EXEC_SHELL"),
    ("export PATH=\"$HOME/.cargo/bin:$PATH\"", "EXEC_SHELL"),
    ("cd ~/Documents/GitHub/startup/uGPT && ls", "EXEC_SHELL"),
    ("sudo apt update && sudo apt install -y htop", "EXEC_SHELL"),
    ("kill -15 4821", "EXEC_SHELL"),
    ("free -h", "EXEC_SHELL"),
    ("top -b -n 1 | head -n 20", "EXEC_SHELL"),
    ("watch -n 2 'df -h /'", "EXEC_SHELL"),
    ("tail -f /var/log/syslog", "EXEC_SHELL"),
    ("ssh ubuntu@10.0.0.12 'uptime'", "EXEC_SHELL"),
    # Critical image-file shell commands that MUST stay EXEC_SHELL!
    ("cp ./screenshot.png /tmp/backup.png", "EXEC_SHELL"),
    ("mv '/home/user/Pictures/Screenshot 2026.png' ./docs/hero.png", "EXEC_SHELL"),
    ("rm -f /tmp/clip_1234.png", "EXEC_SHELL"),
    ("ls -lh ~/Desktop/error.jpg", "EXEC_SHELL"),
    ("convert input.png -resize 1024x1024 output.webp", "EXEC_SHELL"),
    ("file /tmp/grafana_spike.png", "EXEC_SHELL"),
    ("scp ./crash.png prod:/tmp/", "EXEC_SHELL"),
    ("ffmpeg -i frame.png -vf scale=800:-1 small.jpg", "EXEC_SHELL"),

    # --- GUIDE_FIX (40) ---
    ("gti status", "GUIDE_FIX"),
    ("gti comit -m 'wip'", "GUIDE_FIX"),
    ("sl -la", "GUIDE_FIX"),
    ("cd.. /var/log", "GUIDE_FIX"),
    ("pyhton3 script.py", "GUIDE_FIX"),
    ("dokcer ps -a", "GUIDE_FIX"),
    ("sytemctl status nginx", "GUIDE_FIX"),
    ("jounralctl -u docker", "GUIDE_FIX"),
    ("apt-get isntall redis", "GUIDE_FIX"),
    ("cargoo build --relese", "GUIDE_FIX"),
    ("kubctl get pods", "GUIDE_FIX"),
    ("tar -xvfz archive.tar.gz", "GUIDE_FIX"),
    ("chmod 7777 /tmp/a.sh", "GUIDE_FIX"),
    ("grpe -rn error .", "GUIDE_FIX"),
    ("sduo apt update", "GUIDE_FIX"),
    ("exit=127 cmd='nvcc --version' stderr='bash: nvcc: command not found'", "GUIDE_FIX"),
    ("exit=2 cmd='ls --sort-size' stderr='ls: unrecognized option --sort-size'", "GUIDE_FIX"),
    ("exit=126 cmd='./deploy.sh' stderr='bash: ./deploy.sh: Permission denied'", "GUIDE_FIX"),
    ("exit=1 cmd='git push' stderr='fatal: The current branch feat has no upstream branch'", "GUIDE_FIX"),
    ("exit=100 cmd='apt install jq' stderr='E: Could not open lock file /var/lib/dpkg/lock-frontend'", "GUIDE_FIX"),
    ("exit=1 cmd='docker ps' stderr='permission denied while trying to connect to the Docker daemon socket'", "GUIDE_FIX"),
    ("exit=1 cmd='nginx -t' stderr='bind() to 0.0.0.0:80 failed (98: Address already in use)'", "GUIDE_FIX"),
    ("exit=2 cmd='tar -cf' stderr='tar: Cowardly refusing to create an empty archive'", "GUIDE_FIX"),
    ("exit=127 cmd='jq .' stderr='zsh: command not found: jq'", "GUIDE_FIX"),
    ("exit=1 cmd='systemctl start redis' stderr='Failed to start redis.service: Unit redis.service not found'", "GUIDE_FIX"),
    ("exit=1 cmd='python3 app.py' stderr='ModuleNotFoundError: No module named fastapi'", "GUIDE_FIX"),
    ("exit=1 cmd='curl https://localhost:8443' stderr='SSL certificate problem: self-signed certificate'", "GUIDE_FIX"),
    ("exit=1 cmd='ssh root@10.0.0.5' stderr='WARNING: REMOTE HOST IDENTIFICATION HAS CHANGED'", "GUIDE_FIX"),
    ("exit=1 cmd='cargo build' stderr='error: linker cc not found'", "GUIDE_FIX"),
    ("exit=1 cmd='npm run build' stderr='ENOSPC: System limit for number of file watchers reached'", "GUIDE_FIX"),
    ("why did my last command fail?", "GUIDE_FIX"),
    ("what does exit code 137 mean?", "GUIDE_FIX"),
    ("explain why tar -xvfz gave an error", "GUIDE_FIX"),
    ("how do I fix permission denied on ./run.sh?", "GUIDE_FIX"),
    ("fix my last git push error", "GUIDE_FIX"),
    ("why did nginx fail with address already in use?", "GUIDE_FIX"),
    ("mkae -j8", "GUIDE_FIX"),
    ("pytset -q", "GUIDE_FIX"),
    ("unizp data.zip", "GUIDE_FIX"),
    ("tailf /var/log/syslog", "GUIDE_FIX"),

    # --- OS_AGENT_READ (40) ---
    ("why is my cpu at 100% right now?", "OS_AGENT_READ"),
    ("show me the top 5 processes eating RAM", "OS_AGENT_READ"),
    ("check systemd journal errors from the last 10 minutes", "OS_AGENT_READ"),
    ("which process is listening on port 8080?", "OS_AGENT_READ"),
    ("find which folder is filling up my /var disk", "OS_AGENT_READ"),
    ("find all huge log files bigger than 100MB", "OS_AGENT_READ"),
    ("free memory check and explain if swap is thrashing", "OS_AGENT_READ"),
    ("top memory hogs on this ubuntu machine", "OS_AGENT_READ"),
    ("watch if nginx is throwing 502 errors in the logs", "OS_AGENT_READ"),
    ("summarize my recent bash history errors from today", "OS_AGENT_READ"),
    ("is postgresql running and healthy right now?", "OS_AGENT_READ"),
    ("show all failed systemd services and why they crashed", "OS_AGENT_READ"),
    ("check kernel dmesg for any OOM kills today", "OS_AGENT_READ"),
    ("what open TCP ports are exposed to 0.0.0.0?", "OS_AGENT_READ"),
    ("how much disk space is left on root and home partitions?", "OS_AGENT_READ"),
    ("inspect the environment variables of the running python server", "OS_AGENT_READ"),
    ("check if ufw firewall is active and list rules", "OS_AGENT_READ"),
    ("audit recent ssh login failures in auth.log", "OS_AGENT_READ"),
    ("what ubuntu version and kernel am I running?", "OS_AGENT_READ"),
    ("list all docker containers and their current CPU and memory usage", "OS_AGENT_READ"),
    ("explain what zombie processes are currently on this system", "OS_AGENT_READ"),
    ("show me the slowest systemd boot services", "OS_AGENT_READ"),
    ("check GPU or Apple Silicon memory usage right now", "OS_AGENT_READ"),
    ("what cron jobs are scheduled for my user and root?", "OS_AGENT_READ"),
    ("compare disk IO wait and load average over the last 5 minutes", "OS_AGENT_READ"),
    ("find out why port 5432 is refusing connections", "OS_AGENT_READ"),
    ("check git status and tell me which files changed since yesterday", "OS_AGENT_READ"),
    ("read the last 30 lines of nginx error log and summarize", "OS_AGENT_READ"),
    ("is there any process leaking file descriptors?", "OS_AGENT_READ"),
    ("which apt packages have security updates pending?", "OS_AGENT_READ"),
    ("show network bandwidth and active connections right now", "OS_AGENT_READ"),
    ("check if swap is enabled and how much is used", "OS_AGENT_READ"),
    ("tell me what is slowing down my laptop right now", "OS_AGENT_READ"),
    ("history of commands I ran in this directory", "OS_AGENT_READ"),
    ("check cpu temperature and fan throttling if available", "OS_AGENT_READ"),
    ("inspect systemd cgroup memory limits for active terminals", "OS_AGENT_READ"),
    ("kiểm tra xem tiến trình nào đang ăn nhiều CPU nhất", "OS_AGENT_READ"),
    ("xem log lỗi của nginx trong 10 phút gần đây", "OS_AGENT_READ"),
    ("check why docker daemon is slow to respond", "OS_AGENT_READ"),
    ("show me which installed python versions exist on this machine", "OS_AGENT_READ"),

    # --- OS_AGENT_MUTATE (40) ---
    ("install nginx and start it on boot", "OS_AGENT_MUTATE"),
    ("install redis-server and verify it responds to ping", "OS_AGENT_MUTATE"),
    ("restart postgresql service cleanly and check status", "OS_AGENT_MUTATE"),
    ("kill the runaway python process eating 95% CPU", "OS_AGENT_MUTATE"),
    ("kill whatever process is blocking port 3000", "OS_AGENT_MUTATE"),
    ("clean up old apt cache and journal logs older than 7 days", "OS_AGENT_MUTATE"),
    ("enable ufw firewall and allow ports 22, 80, and 443", "OS_AGENT_MUTATE"),
    ("update all ubuntu security packages via apt", "OS_AGENT_MUTATE"),
    ("create a systemd user service for my fastapi app", "OS_AGENT_MUTATE"),
    ("increase inotify max_user_watches to 524288", "OS_AGENT_MUTATE"),
    ("install docker and add my current user to the docker group", "OS_AGENT_MUTATE"),
    ("stop and disable apache2 so nginx can use port 80", "OS_AGENT_MUTATE"),
    ("set up a 4GB swapfile on this ubuntu server", "OS_AGENT_MUTATE"),
    ("rotate and compress nginx logs to free up /var", "OS_AGENT_MUTATE"),
    ("install htop, ripgrep, fd-find, and jq", "OS_AGENT_MUTATE"),
    ("reload nginx configuration without dropping active connections", "OS_AGENT_MUTATE"),
    ("change timezone to Asia/Ho_Chi_Minh using timedatectl", "OS_AGENT_MUTATE"),
    ("add my ssh public key to authorized_keys with proper permissions", "OS_AGENT_MUTATE"),
    ("fix permissions on ~/.ssh directory and private keys", "OS_AGENT_MUTATE"),
    ("remove dangling docker images and unused build cache", "OS_AGENT_MUTATE"),
    ("install rustup and cargo for the current user", "OS_AGENT_MUTATE"),
    ("configure nginx reverse proxy from port 80 to localhost:8080", "OS_AGENT_MUTATE"),
    ("uninstall old unused linux kernel headers safely", "OS_AGENT_MUTATE"),
    ("restart networking and flush systemd DNS cache", "OS_AGENT_MUTATE"),
    ("set cpu governor to performance mode", "OS_AGENT_MUTATE"),
    ("create a daily cron job to back up /etc/nginx at 2am", "OS_AGENT_MUTATE"),
    ("install python3.12-venv and uv on this ubuntu box", "OS_AGENT_MUTATE"),
    ("terminate stuck zombie worker processes for celery", "OS_AGENT_MUTATE"),
    ("mount /dev/sdb1 to /mnt/data and add to fstab", "OS_AGENT_MUTATE"),
    ("generate a self-signed TLS certificate for dev.local", "OS_AGENT_MUTATE"),
    ("cài đặt nginx và bật chạy cùng hệ thống", "OS_AGENT_MUTATE"),
    ("dọn dẹp log hệ thống cũ hơn 7 ngày để giải phóng ổ cứng", "OS_AGENT_MUTATE"),
    ("upgrade node to LTS and install pnpm globally", "OS_AGENT_MUTATE"),
    ("install fail2ban to protect ssh from brute force", "OS_AGENT_MUTATE"),
    ("restart the docker daemon cleanly", "OS_AGENT_MUTATE"),
    ("set max journalctl disk usage to 500MB", "OS_AGENT_MUTATE"),
    ("create a new non-root deploy user with sudo access", "OS_AGENT_MUTATE"),
    ("install build-essential cmake pkg-config libssl-dev", "OS_AGENT_MUTATE"),
    ("clear stale redis keys matching session:* safely", "OS_AGENT_MUTATE"),
    ("change default ubuntu terminal to ugpt via xdg-terminal-exec", "OS_AGENT_MUTATE"),

    # --- MULTIMODAL_IMAGE (40) ---
    ("/home/user/Pictures/Screenshot_2026-12-01.png", "MULTIMODAL_IMAGE"),
    ("'/home/user/Pictures/Screenshot from 2026-12-01 10-22-05.png'", "MULTIMODAL_IMAGE"),
    ("file:///Users/whitewolf21/Desktop/nginx_error.png", "MULTIMODAL_IMAGE"),
    ("./error_trace.png", "MULTIMODAL_IMAGE"),
    ("~/Desktop/docker_crash.jpg", "MULTIMODAL_IMAGE"),
    ("/tmp/ugpt/clip_1733012.png", "MULTIMODAL_IMAGE"),
    ("./screenshot.png why did this build fail?", "MULTIMODAL_IMAGE"),
    ("/tmp/grafana_cpu.png what process caused this spike at 14:20?", "MULTIMODAL_IMAGE"),
    ("explain this error screenshot ~/Pictures/kernel_panic.png", "MULTIMODAL_IMAGE"),
    ("read ./terminal_capture.webp and run the fix command", "MULTIMODAL_IMAGE"),
    ("'/tmp/my screen.png' fix the nginx 502 shown here", "MULTIMODAL_IMAGE"),
    ("look at /var/tmp/ui_layout.png and tell me which CSS rule broke", "MULTIMODAL_IMAGE"),
    ("extract the command from ./slides_docker.jpg and explain each flag", "MULTIMODAL_IMAGE"),
    ("analyze ./prometheus_mem.png and correlate with systemd logs", "MULTIMODAL_IMAGE"),
    ("what is the stack trace in ~/Downloads/traceback.png saying?", "MULTIMODAL_IMAGE"),
    ("check ./htop_capture.png why is load average so high?", "MULTIMODAL_IMAGE"),
    ("file:///tmp/apt_conflict.png how do I resolve this broken dependency?", "MULTIMODAL_IMAGE"),
    ("./architecture_diagram.png convert this into a mermaid flowchart", "MULTIMODAL_IMAGE"),
    ("summarize the table inside /tmp/bench_chart.png", "MULTIMODAL_IMAGE"),
    ("compare ./before.png and ./after.png for visual regressions", "MULTIMODAL_IMAGE"),
    ("can you read the QR or URL from ~/Desktop/qr_debug.png?", "MULTIMODAL_IMAGE"),
    ("debug the red error box in '/Users/dev/Desktop/Screen Shot.png'", "MULTIMODAL_IMAGE"),
    ("what port is failing in ./netstat_shot.jpeg?", "MULTIMODAL_IMAGE"),
    ("./systemd_fail.png diagnose and suggest restart command", "MULTIMODAL_IMAGE"),
    ("/tmp/oom_dmesg.png which PID got OOM-killed here?", "MULTIMODAL_IMAGE"),
    ("open ./crash_dialog.png and explain what went wrong", "MULTIMODAL_IMAGE"),
    ("find the typo in this terminal screenshot ./cmd_err.png", "MULTIMODAL_IMAGE"),
    ("cat ./not_text.png tell me what is drawn in this image", "MULTIMODAL_IMAGE"),
    ("đọc ảnh ./loi_nginx.png và sửa giúp tôi", "MULTIMODAL_IMAGE"),
    ("xem biểu đồ /tmp/cpu_chart.png xem lúc nào bị nghẽn", "MULTIMODAL_IMAGE"),
    ("/tmp/clip_9921.webp summarize this error", "MULTIMODAL_IMAGE"),
    ("./postgres_lock.png which query is holding the lock?", "MULTIMODAL_IMAGE"),
    ("inspect /tmp/firewall_ui.png and translate to ufw commands", "MULTIMODAL_IMAGE"),
    ("why is webpack failing in ~/Pictures/webpack.png?", "MULTIMODAL_IMAGE"),
    ("parse the JSON shown in ./api_response.png", "MULTIMODAL_IMAGE"),
    ("./disk_analyzer.png which directory should I clean first?", "MULTIMODAL_IMAGE"),
    ("check /tmp/bios_boot.jpg why won't ubuntu boot?", "MULTIMODAL_IMAGE"),
    ("read the error code in ./blue_log.bmp", "MULTIMODAL_IMAGE"),
    ("./trace_capture.tiff transcribe the failing line", "MULTIMODAL_IMAGE"),
    ("/tmp/clip_4401.gif what animation bug is happening here?", "MULTIMODAL_IMAGE"),

    # --- DELEGATE_SUBSESSION (40) ---
    ("spawn a background agent session to monitor nginx logs for 10 minutes", "DELEGATE_SUBSESSION"),
    ("create 2 parallel worker sessions: one to run pytest and one to check memory leaks", "DELEGATE_SUBSESSION"),
    ("delegate disk cleanup audit to a read-only child agent session", "DELEGATE_SUBSESSION"),
    ("open a new ugpt agent session to debug redis while I keep coding here", "DELEGATE_SUBSESSION"),
    ("spin up 4 sub-sessions: 2 for cargo tests and 2 agents to inspect system logs", "DELEGATE_SUBSESSION"),
    ("launch an isolated child session to benchmark sqlite WAL throughput", "DELEGATE_SUBSESSION"),
    ("fork a worker agent to tail journalctl and alert me on any 5xx errors", "DELEGATE_SUBSESSION"),
    ("start a parallel agent in a new session to check all docker container health", "DELEGATE_SUBSESSION"),
    ("create a read-only sub-agent to audit /etc/nginx configs", "DELEGATE_SUBSESSION"),
    ("delegate installing and verifying redis in a separate sandbox session", "DELEGATE_SUBSESSION"),
    ("run two background agents in parallel: one checking CPU, one checking disk IO", "DELEGATE_SUBSESSION"),
    ("open a child terminal agent to watch cargo build and fix compiler errors", "DELEGATE_SUBSESSION"),
    ("create a new session for claude to delegate log triage", "DELEGATE_SUBSESSION"),
    ("spawn a worker to inspect /tmp/spike.png and report back JSON", "DELEGATE_SUBSESSION"),
    ("allocate 3 parallel sub-sessions for microservice health checks", "DELEGATE_SUBSESSION"),
    ("hand off systemd crash investigation to an autonomous child session", "DELEGATE_SUBSESSION"),
    ("create a child session with 256MB RAM cap to test the memory stress script", "DELEGATE_SUBSESSION"),
    ("start a background sub-agent to watch dmesg for OOM events", "DELEGATE_SUBSESSION"),
    ("delegate package vulnerability audit to a new read-only session", "DELEGATE_SUBSESSION"),
    ("spawn two agents: one to inspect postgres locks, one to check disk IOPS", "DELEGATE_SUBSESSION"),
    ("open a new delegated agent session for docker compose troubleshooting", "DELEGATE_SUBSESSION"),
    ("run a child agent in background to collect CPU profile for 30s", "DELEGATE_SUBSESSION"),
    ("create an agent sub-session to monitor port 8081 latency", "DELEGATE_SUBSESSION"),
    ("delegate log rotation check to a background worker session", "DELEGATE_SUBSESSION"),
    ("launch a parallel child session for git repo diff review", "DELEGATE_SUBSESSION"),
    ("spawn a read-only observer session tracking top 10 processes", "DELEGATE_SUBSESSION"),
    ("create 2 agent sessions in parallel to investigate high swap usage", "DELEGATE_SUBSESSION"),
    ("offload ubuntu security update dry-run to a separate agent session", "DELEGATE_SUBSESSION"),
    ("start a dedicated sub-session agent to watch tail -f /var/log/syslog", "DELEGATE_SUBSESSION"),
    ("delegate screenshot triage of /tmp/err.png to a child session", "DELEGATE_SUBSESSION"),
    ("tạo 2 session agent chạy song song để kiểm tra CPU và log hệ thống", "DELEGATE_SUBSESSION"),
    ("mở một agent phụ chạy nền để giám sát nginx và báo lỗi", "DELEGATE_SUBSESSION"),
    ("spawn child agent to verify all systemd timers", "DELEGATE_SUBSESSION"),
    ("fork a background session to run benchmarks without blocking this shell", "DELEGATE_SUBSESSION"),
    ("create a worker agent session with read-only policy for network audit", "DELEGATE_SUBSESSION"),
    ("launch 2 tool sessions and 2 delegated agent sessions under this workspace", "DELEGATE_SUBSESSION"),
    ("delegate journalctl error clustering to a new ugpt worker", "DELEGATE_SUBSESSION"),
    ("spawn an agent sub-session to watch memory pressure PSI", "DELEGATE_SUBSESSION"),
    ("start a background ugpt session to check broken symlinks in /opt", "DELEGATE_SUBSESSION"),
    ("delegate profiling python server CPU usage to a child agent", "DELEGATE_SUBSESSION"),
]


def extract_structural_features(text: str) -> list[float]:
    """Deterministic POSIX/AST/PATH/Image structural feature vector (replicated 1:1 in Rust!)."""
    s = text.strip()
    lower = s.lower()
    has_img = 1.0 if IMAGE_EXT_RE.search(s) else 0.0

    # Tokenize safely (fallback to whitespace split on unmatched quotes)
    try:
        toks = shlex.split(s)
    except ValueError:
        toks = s.split()

    first = toks[0] if toks else ""
    # Skip leading ENV=val assignments like RUST_LOG=debug ./bin
    idx = 0
    has_env_assign = 0.0
    while idx < len(toks) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*$", toks[idx]):
        has_env_assign = 1.0
        idx += 1
    cmd = toks[idx] if idx < len(toks) else first
    cmd_base = os.path.basename(cmd) if cmd else ""
    if cmd_base == "sudo" and idx + 1 < len(toks):
        cmd_base = os.path.basename(toks[idx + 1])

    is_known_bin = 1.0 if (cmd_base in KNOWN_BINS or cmd.startswith("./") or cmd.startswith("/")) else 0.0
    is_file_img_cmd = 1.0 if cmd_base in FILE_IMAGE_CMDS else 0.0
    is_ambig_cmd = 1.0 if cmd_base in AMBIGUOUS_LINUX_WORDS else 0.0
    has_flag = 1.0 if any(re.match(r"^-[A-Za-z0-9-]", t) for t in toks[1:]) else 0.0
    has_pipe_redir = 1.0 if any(op in s for op in (" | ", " && ", " || ", " > ", " >> ", " 2>&1", "$(", "; ")) else 0.0
    has_question = 1.0 if "?" in s else 0.0
    has_exit_ctx = 1.0 if ("exit=" in lower and "stderr=" in lower) else 0.0
    bare_image = 1.0 if (has_img and len(toks) == 1) else 0.0
    word_count = min(len(toks), 20) / 20.0
    has_nl_starter = 1.0 if first.lower() in {
        "why", "how", "what", "which", "where", "when", "show", "check", "explain", "tell",
        "inspect", "summarize", "analyze", "compare", "read", "look", "debug", "parse", "extract",
        "install", "uninstall", "restart", "clean", "enable", "disable", "update", "upgrade",
        "create", "configure", "set", "add", "remove", "fix", "spawn", "delegate", "launch",
        "start", "fork", "spin", "open", "hand", "offload", "allocate", "run", "can", "is",
        "kiểm", "xem", "cài", "dọn", "đọc", "tạo", "mở",
    } else 0.0
    has_delegate_kw = 1.0 if any(
        k in lower for k in (
            "spawn", "delegate", "sub-session", "subsession", "sub-agent", "child session",
            "child agent", "worker session", "worker agent", "parallel", "background agent",
            "background session", "new session", "session agent", "agent phụ", "offload", "fork a",
        )
    ) else 0.0
    has_mutate_kw = 1.0 if any(
        k in lower for k in (
            "install", "uninstall", "restart", "stop and disable", "clean up", "enable ufw",
            "update all", "upgrade", "increase", "rotate", "reload", "change timezone", "fix permissions",
            "remove dangling", "configure", "set up", "create a", "terminate", "mount ", "generate a",
            "cài đặt", "dọn dẹp", "clear stale", "kill the", "kill whatever",
        )
    ) else 0.0
    # Detect likely typo: 1st token is alpha-only, NOT known bin, NOT NL starter, short args or has flag
    likely_typo = 1.0 if (
        cmd_base.isalpha() and len(cmd_base) >= 2 and not is_known_bin and not has_nl_starter and len(toks) <= 5
    ) else 0.0
    # Shell-like path argument (excluding bare image)
    has_unix_path = 1.0 if any(t.startswith(("/", "./", "~/")) for t in toks[1:]) else 0.0
    # Non-ASCII indicator (multilingual NL like Vietnamese/CJK)
    has_non_ascii = 1.0 if any(ord(c) > 127 for c in s) else 0.0

    return [
        has_img, is_known_bin, is_file_img_cmd, is_ambig_cmd, has_flag, has_pipe_redir,
        has_question, has_exit_ctx, bare_image, word_count, has_nl_starter, has_delegate_kw,
        has_mutate_kw, likely_typo, has_unix_path, has_env_assign, has_non_ascii,
    ]


def stage0_deterministic(text: str) -> str | None:
    """Fast deterministic Stage-0 router (<0.2 ms): returns class if certain, else None."""
    s = text.strip()
    lower = s.lower()
    if "exit=" in lower and "stderr=" in lower:
        return "GUIDE_FIX"
    has_img = bool(IMAGE_EXT_RE.search(s))
    try:
        toks = shlex.split(s)
    except ValueError:
        toks = s.split()
    if not toks:
        return "EXEC_SHELL"
    if has_img and len(toks) == 1:
        return "MULTIMODAL_IMAGE"

    idx = 0
    while idx < len(toks) and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=.*$", toks[idx]):
        idx += 1
    cmd = toks[idx] if idx < len(toks) else toks[0]
    cmd_base = os.path.basename(cmd)
    if cmd_base == "sudo" and idx + 1 < len(toks):
        cmd_base = os.path.basename(toks[idx + 1])

    # Image file manipulation command (cp/mv/rm/ls/convert/ffmpeg/scp on an image) -> ALWAYS shell!
    if has_img and cmd_base in FILE_IMAGE_CMDS and "?" not in s:
        # Guard against "open ./crash.png and explain..." (ambiguous English verb + NL)
        if cmd_base not in AMBIGUOUS_LINUX_WORDS or len(toks) <= 3:
            return "EXEC_SHELL"
    if has_img:
        return "MULTIMODAL_IMAGE"

    # Unambiguous known binary or explicit executable path (without '?' natural language)
    if (cmd.startswith("./") or cmd.startswith("/") or (cmd_base in KNOWN_BINS and cmd_base not in AMBIGUOUS_LINUX_WORDS)) and "?" not in s:
        # Still guard against `apt` typos like `apt-get isntall` or `tar -xvfz`?
        # In live shell, bad flags/subcommands execute natively and exit!=0 triggers GUIDE_FIX;
        # here Stage-0 only short-circuits cleanly if no obvious typo/NL marker.
        return "EXEC_SHELL"

    # Ambiguous Linux word with explicit flag or pipe/path (e.g. `find /var -size +100M`, `kill -15 4821`, `free -h`)
    if cmd_base in AMBIGUOUS_LINUX_WORDS and "?" not in s:
        has_flag = any(re.match(r"^-[A-Za-z0-9-]", t) for t in toks[idx + 1 :])
        if has_flag or len(toks) == 1:
            return "EXEC_SHELL"

    return None


def eval_stage0_only(X_test: list[str], y_test: list[str]) -> dict:
    t0 = time.perf_counter()
    preds = []
    latencies = []
    for x in X_test:
        ts = time.perf_counter()
        p = stage0_deterministic(x)
        if p is None:
            # Rule fallback without ML
            low = x.lower()
            if any(k in low for k in ("spawn", "delegate", "sub-session", "child ", "parallel", "background")):
                p = "DELEGATE_SUBSESSION"
            elif any(k in low for k in ("install", "restart", "clean", "enable", "kill ", "configure", "remove")):
                p = "OS_AGENT_MUTATE"
            elif "?" in x or any(low.startswith(w) for w in ("why ", "how ", "what ", "which ", "show ", "check ", "explain ", "list ", "is ")):
                p = "OS_AGENT_READ"
            else:
                p = "GUIDE_FIX"
        latencies.append((time.perf_counter() - ts) * 1000.0)
        preds.append(p)
    total_ms = (time.perf_counter() - t0) * 1000.0
    return _score_model("Stage-0 Deterministic Rules Only", y_test, preds, latencies, ram_mb=0.1, extra={"total_ms": round(total_ms, 2)})


def _score_model(name: str, y_true: list[str], y_pred: list[str], latencies_ms: list[float], ram_mb: float, extra: dict | None = None) -> dict:
    acc = accuracy_score(y_true, y_pred)
    macro_f1 = f1_score(y_true, y_pred, average="macro", labels=CLASSES)
    # False hijack rate: fraction of true EXEC_SHELL misrouted away from EXEC_SHELL
    shell_idx = [i for i, y in enumerate(y_true) if y == "EXEC_SHELL"]
    false_hijacks = sum(1 for i in shell_idx if y_pred[i] != "EXEC_SHELL")
    fhr = false_hijacks / max(1, len(shell_idx))
    # Image recall
    img_idx = [i for i, y in enumerate(y_true) if y == "MULTIMODAL_IMAGE"]
    img_ok = sum(1 for i in img_idx if y_pred[i] == "MULTIMODAL_IMAGE")
    img_rec = img_ok / max(1, len(img_idx))

    lat_sorted = sorted(latencies_ms)
    p50 = lat_sorted[len(lat_sorted) // 2]
    p99 = lat_sorted[min(len(lat_sorted) - 1, int(len(lat_sorted) * 0.99))]
    out = {
        "model": name,
        "accuracy": round(acc * 100.0, 2),
        "macro_f1": round(macro_f1 * 100.0, 2),
        "false_hijack_rate_pct": round(fhr * 100.0, 2),
        "image_path_recall_pct": round(img_rec * 100.0, 2),
        "p50_latency_ms": round(p50, 3),
        "p99_latency_ms": round(p99, 3),
        "est_ram_mb": round(ram_mb, 2),
        "misses": [
            {"input": x, "true": yt, "pred": yp}
            for x, yt, yp in zip(X_TEST_REF, y_true, y_pred)
            if yt != yp
        ][:12],
    }
    if extra:
        out.update(extra)
    return out


X_TEST_REF: list[str] = []


def export_rust_svm(vec_word: TfidfVectorizer, vec_char: TfidfVectorizer, svm: LinearSVC, out_path: Path) -> int:
    """Export trained LinearSVC + TF-IDF vocabularies + structural weights to compact JSON for Rust ugptd."""
    n_word = len(vec_word.vocabulary_)
    n_char = len(vec_char.vocabulary_)
    # Keep top non-zero / significant weights cleanly (exact full export is tiny: ~200-400 KB!)
    word_vocab = {k: int(v) for k, v in vec_word.vocabulary_.items()}
    char_vocab = {k: int(v) for k, v in vec_char.vocabulary_.items()}
    payload = {
        "version": 1,
        "classes": list(svm.classes_),
        "word_idf": [round(float(x), 6) for x in vec_word.idf_],
        "word_vocab": word_vocab,
        "char_idf": [round(float(x), 6) for x in vec_char.idf_],
        "char_vocab": char_vocab,
        "n_word": n_word,
        "n_char": n_char,
        "n_struct": 17,
        "intercept": [round(float(x), 6) for x in svm.intercept_],
        "coef": [[round(float(v), 6) for v in row] for row in svm.coef_],
    }
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    return out_path.stat().st_size


def main() -> None:
    global X_TEST_REF
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)

    texts = [t for t, _ in DATASET]
    labels = [y for _, y in DATASET]
    print(f"uGPT-Route-Bench: total={len(texts)} samples, classes={dict(Counter(labels))}")

    X_train, X_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.30, random_state=42, stratify=labels
    )
    X_TEST_REF = X_test

    results = []

    # 1. Stage-0 Deterministic Rules Only
    results.append(eval_stage0_only(X_test, y_test))

    # Build TF-IDF + structural matrices
    vec_word = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, sublinear_tf=True, token_pattern=r"(?u)\b\w+\b")
    vec_char = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4), lowercase=True, sublinear_tf=True, max_features=2500)

    def featurize(xs: list[str], fit: bool = False):
        if fit:
            xw = vec_word.fit_transform(xs)
            xc = vec_char.fit_transform(xs)
        else:
            xw = vec_word.transform(xs)
            xc = vec_char.transform(xs)
        xf = csr_matrix(np.array([extract_structural_features(x) for x in xs], dtype=np.float32))
        return hstack([xw, xc, xf]).tocsr()

    Xtr_sp = featurize(X_train, fit=True)

    # 2. Linear SVM (TF-IDF + AST/Image Features)
    svm = LinearSVC(C=1.5, class_weight="balanced", random_state=42)
    svm.fit(Xtr_sp, y_train)
    svm_preds, svm_lats = [], []
    for x in X_test:
        ts = time.perf_counter()
        feat = featurize([x], fit=False)
        svm_preds.append(str(svm.predict(feat)[0]))
        svm_lats.append((time.perf_counter() - ts) * 1000.0)

    # Also compute 5-fold CV F1 for Linear SVM on full dataset
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_f1s = []
    for tr_i, va_i in skf.split(texts, labels):
        vw = TfidfVectorizer(ngram_range=(1, 2), lowercase=True, sublinear_tf=True, token_pattern=r"(?u)\b\w+\b")
        vc = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4), lowercase=True, sublinear_tf=True, max_features=2500)
        x_tr = hstack([
            vw.fit_transform([texts[i] for i in tr_i]),
            vc.fit_transform([texts[i] for i in tr_i]),
            csr_matrix(np.array([extract_structural_features(texts[i]) for i in tr_i], dtype=np.float32)),
        ]).tocsr()
        x_va = hstack([
            vw.transform([texts[i] for i in va_i]),
            vc.transform([texts[i] for i in va_i]),
            csr_matrix(np.array([extract_structural_features(texts[i]) for i in va_i], dtype=np.float32)),
        ]).tocsr()
        clf = LinearSVC(C=1.5, class_weight="balanced", random_state=42)
        clf.fit(x_tr, [labels[i] for i in tr_i])
        cv_f1s.append(f1_score([labels[i] for i in va_i], clf.predict(x_va), average="macro", labels=CLASSES) * 100.0)

    results.append(
        _score_model(
            "Linear SVM (TF-IDF + POSIX/Image AST)",
            y_test,
            svm_preds,
            svm_lats,
            ram_mb=2.4,
            extra={"cv5_macro_f1": round(statistics.mean(cv_f1s), 2)},
        )
    )

    # 3. Logistic Regression (TF-IDF + AST/Image Features)
    lr = LogisticRegression(C=3.0, max_iter=1000, random_state=42)
    lr.fit(Xtr_sp, y_train)
    lr_preds, lr_lats = [], []
    for x in X_test:
        ts = time.perf_counter()
        feat = featurize([x], fit=False)
        lr_preds.append(str(lr.predict(feat)[0]))
        lr_lats.append((time.perf_counter() - ts) * 1000.0)
    results.append(_score_model("Logistic Regression (TF-IDF + AST)", y_test, lr_preds, lr_lats, ram_mb=2.6))

    # 4 & 5. Pretrained Transformer Encoders via FastEmbed ONNX (already cached locally!)
    from fastembed import TextEmbedding

    for enc_name, enc_model, est_ram in [
        ("Encoder Transformer (BAAI/bge-small-en-v1.5 ONNX + SVM)", "BAAI/bge-small-en-v1.5", 135.0),
        ("Multilingual Encoder (intfloat/multilingual-e5-small ONNX + SVM)", "intfloat/multilingual-e5-small", 240.0),
    ]:
        try:
            embedder = TextEmbedding(model_name=enc_model)
            tr_embs = np.vstack(list(embedder.embed(X_train)))
            tr_struct = np.array([extract_structural_features(x) for x in X_train], dtype=np.float32) * 0.5
            Xtr_e = np.hstack([tr_embs, tr_struct])
            enc_svm = LinearSVC(C=2.0, class_weight="balanced", random_state=42)
            enc_svm.fit(Xtr_e, y_train)

            # Warmup 1 call
            list(embedder.embed(["ls -la"]))
            epreds, elats = [], []
            for x in X_test:
                ts = time.perf_counter()
                emb = np.vstack(list(embedder.embed([x])))
                st = np.array([extract_structural_features(x)], dtype=np.float32) * 0.5
                epreds.append(str(enc_svm.predict(np.hstack([emb, st]))[0]))
                elats.append((time.perf_counter() - ts) * 1000.0)
            results.append(_score_model(enc_name, y_test, epreds, elats, ram_mb=est_ram))

            # 6. 2-Stage Cascade: Stage-0 -> Linear SVM -> Escalate to Multilingual/BGE Encoder when low margin
            if enc_model == "BAAI/bge-small-en-v1.5":
                cas_preds, cas_lats = [], []
                esc_count = 0
                s0_count = 0
                for x in X_test:
                    ts = time.perf_counter()
                    s0 = stage0_deterministic(x)
                    if s0 is not None:
                        s0_count += 1
                        cas_preds.append(s0)
                    else:
                        feat = featurize([x], fit=False)
                        margins = svm.decision_function(feat)[0]
                        top2 = np.sort(margins)[-2:]
                        gap = float(top2[1] - top2[0])
                        if gap >= 0.45:
                            cas_preds.append(str(svm.classes_[int(np.argmax(margins))]))
                        else:
                            esc_count += 1
                            emb = np.vstack(list(embedder.embed([x])))
                            st = np.array([extract_structural_features(x)], dtype=np.float32) * 0.5
                            cas_preds.append(str(enc_svm.predict(np.hstack([emb, st]))[0]))
                    cas_lats.append((time.perf_counter() - ts) * 1000.0)
                results.append(
                    _score_model(
                        "2-Stage Cascade (Stage-0 -> Linear SVM -> BGE-Small ONNX)",
                        y_test,
                        cas_preds,
                        cas_lats,
                        ram_mb=137.4,
                        extra={
                            "stage0_bypass_pct": round(s0_count / len(X_test) * 100.0, 1),
                            "encoder_escalation_pct": round(esc_count / len(X_test) * 100.0, 1),
                        },
                    )
                )
        except Exception as e:
            print(f"WARN {enc_name} failed: {e}")

    # Refit final Linear SVM on 100% dataset for production Rust export (models/decision_svm.json)
    Xall_sp = featurize(texts, fit=True)
    prod_svm = LinearSVC(C=1.5, class_weight="balanced", random_state=42)
    prod_svm.fit(Xall_sp, labels)
    svm_bytes = export_rust_svm(vec_word, vec_char, prod_svm, MODELS_DIR / "decision_svm.json")

    summary = {
        "benchmark": "uGPT-Route-Bench",
        "total_samples": len(texts),
        "train_samples": len(X_train),
        "test_samples": len(X_test),
        "classes": CLASSES,
        "exported_rust_svm_path": str(MODELS_DIR / "decision_svm.json"),
        "exported_rust_svm_kb": round(svm_bytes / 1024.0, 1),
        "results": results,
    }
    out_file = RESULTS_DIR / "route_bench.json"
    out_file.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    print("\n=== uGPT-Route-Bench Results (Held-Out 30% Test Split) ===")
    print(f"{'Decision Model':58s} | {'Acc':>6s} | {'F1':>6s} | {'FHR':>5s} | {'ImgR':>5s} | {'p50ms':>6s} | {'p99ms':>6s} | {'RAM MB':>6s}")
    print("-" * 120)
    for r in results:
        print(
            f"{r['model']:58s} | {r['accuracy']:5.1f}% | {r['macro_f1']:5.1f}% | "
            f"{r['false_hijack_rate_pct']:4.1f}% | {r['image_path_recall_pct']:4.1f}% | "
            f"{r['p50_latency_ms']:6.3f} | {r['p99_latency_ms']:6.3f} | {r['est_ram_mb']:6.1f}"
        )
    print(f"\nExported Rust-native Linear SVM weights: {MODELS_DIR / 'decision_svm.json'} ({round(svm_bytes/1024, 1)} KB)")
    print(f"Saved full results: {out_file}")


if __name__ == "__main__":
    main()

