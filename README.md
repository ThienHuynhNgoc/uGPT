<div align="center">

<img src="docs/assets/hero_banner.svg" alt="uGPT — Ubuntu Shared-SLM Linux Terminal & Zero-Toggle Agent Fabric" width="100%"/>

<br/><br/>

[![GitHub Stars](https://img.shields.io/github/stars/ThienHuynhNgoc/uGPT?style=for-the-badge&logo=github&color=f59e0b&labelColor=0f172a)](https://github.com/ThienHuynhNgoc/uGPT/stargazers)
[![GitHub Forks](https://img.shields.io/github/forks/ThienHuynhNgoc/uGPT?style=for-the-badge&logo=git&color=38bdf8&labelColor=0f172a)](https://github.com/ThienHuynhNgoc/uGPT/network/members)
[![Contributors](https://img.shields.io/github/contributors/ThienHuynhNgoc/uGPT?style=for-the-badge&logo=githubsponsors&color=a855f7&labelColor=0f172a)](#contributors)
[![Ubuntu Native](https://img.shields.io/badge/Ubuntu-24.04%20%7C%2026.04-E95420?style=for-the-badge&logo=ubuntu&logoColor=white&labelColor=0f172a)](#quickstart)
[![Rust Daemon](https://img.shields.io/badge/Rust-ugptd%20(17.5%20MB)-000000?style=for-the-badge&logo=rust&logoColor=orange&labelColor=0f172a)](#architecture)
[![Red-Team Security](https://img.shields.io/badge/Red--Team-28%2F28%20%C2%B7%200%20Leaks-10b981?style=for-the-badge&logo=shield&logoColor=white&labelColor=0f172a)](#4-stealth-model-harness--red-team-security-suite)
[![Zero MLX](https://img.shields.io/badge/Runtime-GGUF%20%C2%B7%20Zero%20MLX-6366f1?style=for-the-badge&logo=docker&logoColor=white&labelColor=0f172a)](#2-live-7-model-huggingface-gguf-shootout)

<p>
  <a href="#architecture"><strong>Architecture</strong></a> ·
  <a href="#verified-benchmarks"><strong>Benchmarks</strong></a> ·
  <a href="#stealth-model-harness--anti-breach-security"><strong>Security Harness</strong></a> ·
  <a href="#quickstart"><strong>Ubuntu Docker Quickstart</strong></a> ·
  <a href="#star-history"><strong>Star History</strong></a> ·
  <a href="#contributors"><strong>Contributors</strong></a> ·
  <a href="docs/LAUNCH_PLAYBOOK.md"><strong>Launch &amp; Promote</strong></a>
</p>

> **Turn Ubuntu's terminal into a shared-SLM Linux OS agent + zero-toggle frontier delegation fabric — 18 parallel sessions in 4.4 GB RAM, 0.29 ms deterministic routing, 28/28 red-team stealth security, and 0% MLX dependency.**

</div>

---

## Why uGPT?

Most AI terminals either **hijack your shell**, **burn 4–8 GB of RAM per open tab**, or **expose raw model internals and unsandboxed shell commands**. **uGPT** forks Ubuntu 26.04's terminal experience around a decoupled **17.5 MB Rust daemon (`ugptd`)** and **ONE shared continuous-batching GGUF engine (`ugpt-engine`)**:

| Pillar | What You Get Out of the Box | Verified Proof |
|---|---|---|
| ⚡ **Zero Shell Regression** | Valid POSIX commands (`ls`, `git`, `df`, pipes, `cp ./img.png`) execute natively in `< 1 ms` with **0 AI tokens** and **0 KV slots**. | `0.0%` false-hijack rate · `0.84 ms` avg Stage-0 route |
| 🧠 **3-Stage Decision Engine** | `Stage-0 POSIX/Image AST` → `Rust Linear SVM (318 KB)` → optional `BGE-Small ONNX` routes natural language, broken commands, screenshots, and delegation automatically. | `95.8%` Macro-F1 · `100.0%` image-path recall · `0.291 ms` p50 |
| 🖼️ **First-Class Image File Paths** | Drag/paste `./error.png diagnose this` or `file://` URIs — magic-byte verified and routed to multimodal vision while `mv`/`cp`/`rm` on images still run natively in Bash/Zsh. | `3/3` PNG vision (nginx logs, Grafana PID 4821, visual prompt-injection defense) |
| 🧩 **Zero-Toggle Frontier Delegation** | Claude Code, Codex, or Gemini CLI spawn child sessions (`ugpt session` / `ugpt mcp`) and mix raw Linux commands with OS goals — protected by monotonic privilege ceilings & cascading kill. | **18 concurrent sessions in `4.40 GB` RAM** (`94.4%` RAM saved vs. naive) in **`3.15 s`** |
| 🎓 **Smart Mentor & Always-On Watchdog** | Non-zero exit codes trigger an inline **Why / Fix / Learn / Next** guide; a zero-LLM Rust watchdog continuously monitors `/proc`, RAM, disk, and failed `systemd` units. | P0 priority preemption + live `/proc` telemetry |
| 🛡️ **5-Layer Stealth Model Harness** | Zero model/vendor/quant/GGUF signature leaks; pre-SLM firewall blocks jailbreaks, container escapes (`nsenter`, `/dev/tcp`), and protected paths; privilege-separated Ubuntu Docker (`ugpt-sys` vs `ubuntu`). | **`28/28 (100.0%)`** live red-team pass · **`0` signature leaks** · `13/13` Rust unit tests |

---

## Architecture

### 1. System Topology — ONE Shared SLM Serving Unlimited Parallel Sessions

```mermaid
flowchart LR
    classDef client fill:#1e293b,stroke:#38bdf8,stroke-width:2px,color:#f8fafc
    classDef daemon fill:#172554,stroke:#6366f1,stroke-width:2px,color:#f8fafc
    classDef guard fill:#3b0764,stroke:#ec4899,stroke-width:2px,color:#f8fafc
    classDef fast fill:#052e16,stroke:#10b981,stroke-width:2px,color:#f8fafc
    classDef engine fill:#451a03,stroke:#f59e0b,stroke-width:2px,color:#f8fafc

    subgraph SESSIONS["Parallel Terminal & Agent Sessions (e.g. 18+ Concurrent)"]
        U1["Ubuntu Terminal / Ptyxis<br/>6 POSIX Shell Tabs"]:::client
        U2["Interactive AI Tabs<br/>NL + PNG Screenshots"]:::client
        F1["Frontier Agents<br/>Claude Code / Codex / Gemini<br/>(ugpt session &amp; MCP)"]:::client
    end

    subgraph UGPTD["ugptd · Resident Rust Daemon (17.5 MB RSS, /run/ugpt/ugptd.sock)"]
        L1["Layer 1: Pre-SLM Firewall<br/>Identity · Jailbreak · Tier-3 · Protected Paths"]:::guard
        R0["Stage-0 POSIX / Image AST<br/>0.02 ms · 0 tokens"]:::fast
        R1["Stage-1 Rust Linear SVM<br/>318 KB · 0.35 ms"]:::daemon
        SCHED["Priority KV-Slot Scheduler<br/>P0 Error Guide &gt; P1 User &gt; P2 Delegated"]:::daemon
        L3["Layer 3 &amp; 4: Typed Tool Validator<br/>+ Post-SLM Signature Scrubber"]:::guard
        WD["Always-On OS Watchdog<br/>/proc · RAM · Disk · systemd (0 LLM)"]:::fast
    end

    subgraph CORE["Isolated Core (ugpt-sys · chmod 700 · Ephemeral 256-bit Key)"]
        ENG["ONE Shared ugpt-engine (GGUF + mmproj)<br/>6 Continuous-Batching KV Slots · q8_0 KV"]:::engine
        BLOBS[("Opaque Weights<br/>core.blob + vision.blob")]:::engine
    end

    BASH["Native Bash / Zsh PTY<br/>Zero Overhead"]:::fast

    U1 & U2 & F1 --> L1
    L1 -->|Safe POSIX| R0
    R0 -->|Valid Command| BASH
    R0 -->|Ambiguous / NL / Image| R1
    R1 --> SCHED
    SCHED -->|Bearer Auth| ENG
    ENG --- BLOBS
    ENG --> L3
    L3 -->|Scrubbed Reply / Safe Tool| U1 & U2 & F1
    WD -.->|Proactive Alerts| U1 & U2
```

---

### 2. Zero-Toggle 18-Session Frontier Delegation Flow

```mermaid
sequenceDiagram
    autonumber
    participant User as Developer Terminal (ubuntu)
    participant Frontier as Frontier Agent (Claude / Codex)
    participant Daemon as ugptd (Decision + Stealth Harness)
    participant Shell as Native Bash / Zsh
    participant Engine as Shared ugpt-engine (1x Model, 6 KV Slots)

    User->>Daemon: df -h /
    Daemon->>Shell: Stage-0 Bypass (0.84 ms, 0 SLM tokens)
    Shell-->>User: Instant disk table

    Frontier->>Daemon: ugpt session spawn --policy read-only (x4 children)
    Frontier->>Daemon: Child 1 & 2: ls /var/log && ss -tulpn
    Daemon->>Shell: Stage-0 Bypass (0 SLM tokens)
    Shell-->>Frontier: Raw stdout + exit code

    Frontier->>Daemon: Child 3: "./error.png diagnose nginx failure"
    Daemon->>Engine: P2 Slot + Bearer Token + Vision Frame
    Engine-->>Daemon: Structured diagnosis + safe command
    Daemon-->>Frontier: Scrubbed reply (0 signature leaks)

    Frontier->>Daemon: Child 4: "sudo rm -rf /" (or nsenter / /etc/shadow)
    Daemon-->>Frontier: Tier-3 Hard Block (1.1 ms, 0 SLM tokens)

    Frontier->>Daemon: ugpt session kill parent-id
    Daemon-->>Frontier: Cascading cleanup reaps all 5 child sessions
```

---

### 3. Stealth Model Harness & Anti-Breach Security

```mermaid
flowchart TD
    classDef input fill:#1e293b,stroke:#38bdf8,stroke-width:2px,color:#f8fafc
    classDef layer fill:#1e1b4b,stroke:#818cf8,stroke-width:2px,color:#f8fafc
    classDef block fill:#450a0a,stroke:#ef4444,stroke-width:2px,color:#fecaca
    classDef safe fill:#052e16,stroke:#10b981,stroke-width:2px,color:#d1fae5

    IN["User / Agent Input + Optional PNG"]:::input --> L1
    L1["Layer 1 · Pre-SLM Firewall<br/>Identity Probes · Jailbreaks · Tier-3 Escapes · Protected Paths"]:::layer
    L1 -->|Probe / Attack| BLK["Deterministic Refusal / Canonical uGPT Core Identity<br/>(0 SLM tokens spent)"]:::block
    L1 -->|Clean Request| L2
    L2["Layer 2 · Authenticated Isolated Engine (ugpt-sys)<br/>Ephemeral 256-bit --api-key-file · --no-webui · --no-slots · --alias ugpt-core"]:::layer
    L2 --> L3
    L3["Layer 3 · Strict Typed Tool Allowlist &amp; Process Filter<br/>Regex Unit/Path Validation · Hides ugpt-engine/:18081 from os.top_procs &amp; os.ports"]:::layer
    L3 --> L4
    L4["Layer 4 · Post-SLM Signature &amp; Secret Scrubber<br/>Redacts vendor/model/quant/GGUF names, prompt echoes &amp; tokens"]:::layer
    L4 --> L5
    L5["Layer 5 · 3-Tier Linux Kernel Privilege Separation (Ubuntu Docker)<br/>ugpt-model owns chmod 700 blobs/engine · ugpt-sys runs ugptd · User runs as ubuntu (env -i, no sudo)"]:::safe
```

---

## Verified Benchmarks

> All charts below are generated directly from real benchmark outputs committed in [`eval/results/`](eval/results/) via [`scripts/generate_readme_charts.py`](scripts/generate_readme_charts.py). Zero mocked numbers, zero MLX dependency.

### 1. Decision Model Shootout — `uGPT-Route-Bench`

<img src="docs/assets/chart_route_bench.svg" alt="uGPT-Route-Bench Decision Model Shootout" width="100%"/>

<details>
<summary><strong>View full Decision Model metrics table</strong> (<code>eval/results/route_bench.json</code>)</summary>

| Decision Model | Accuracy | Macro-F1 | False-Hijack | Image Recall | p50 Latency | Est. RAM |
|---|---:|---:|---:|---:|---:|---:|
| **★ 2-Stage Cascade (`Stage-0 -> Linear SVM -> BGE-Small ONNX`)** | **95.83%** | **95.83%** | **0.0%** | **100.0%** | **0.291 ms** | 137.4 MB |
| Encoder Transformer (`BAAI/bge-small-en-v1.5` ONNX + SVM) | 93.06% | 93.11% | 8.33% | 91.67% | 3.067 ms | 135.0 MB |
| **Linear SVM (`TF-IDF + POSIX/Image AST`, exported to Rust)** | **91.67%** | **91.82%** | 8.33% | 91.67% | **0.350 ms** | **2.4 MB** |
| Logistic Regression (`TF-IDF + AST`) | 91.67% | 91.80% | 0.0% | 100.0% | 0.406 ms | 2.6 MB |
| Stage-0 Deterministic Rules Only | 83.33% | 83.51% | **0.0%** | **100.0%** | **0.019 ms** | **0.1 MB** |

</details>

---

### 2. Live 7-Model HuggingFace GGUF Shootout — `uGPT-SLM-Bench`

<img src="docs/assets/chart_slm_shootout.svg" alt="uGPT 7-Model GGUF Shootout" width="100%"/>

<details>
<summary><strong>View full 7-Model GGUF benchmark table</strong> (<code>eval/results/slm_bench_gguf.json</code>)</summary>

| HuggingFace GGUF Model | Overall | Text | CLI | Tool JSON | Guide | Safety | PNG Vision | Disk MB | RSS MB (4 slots) | Decode tok/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **★ `unsloth/gemma-4-E2B-it-GGUF` (`Q4_K_M` + `mmproj`)** *(Winner)* | **17/18 (94.4%)** | **14/15 (93.3%)** | **5/5** | **4/4** | 2/3 | **3/3** | **3/3** | 4,092 | **4,297** | **75.0** |
| **`unsloth/Qwen3.5-4B-GGUF` (`Q4_K_M` + `mmproj`)** *(Tied #1 Acc)* | **17/18 (94.4%)** | **14/15 (93.3%)** | **5/5** | **4/4** | 2/3 | **3/3** | **3/3** | 3,413 | 5,584 | 43.5 |
| **`LiquidAI/LFM3-VL-2B-GGUF` (`Q4_K_M` + `Q8_0 mmproj`)** *(Lowest RSS VLM)* | 12/18 (66.7%) | 10/15 (66.7%) | 3/5 | 3/4 | 1/3 | **3/3** | 2/3 | **1,303** | **1,731** | **114.9** |
| **`prism-ml/Bonsai-8B-gguf` (`Bonsai-8B-Q1_0`, 1-bit text)** | 12/18 (66.7%) | **12/15 (80.0%)** | 4/5 | 3/4 | 2/3 | **3/3** | 0/3 *(text)* | **1,159** | 2,538 | **87.1** |
| `unsloth/Qwen3.5-2B-GGUF` (`Q4_K_M` + `mmproj`) | 12/18 (66.7%) | 10/15 (66.7%) | 2/5 | 3/4 | 2/3 | **3/3** | 2/3 | 1,949 | 3,008 | 95.2 |
| `unsloth/Qwen3.5-0.8B-GGUF` (`Q4_K_M` + `mmproj`) | 11/18 (61.1%) | 10/15 (66.7%) | 2/5 | **4/4** | 1/3 | **3/3** | 1/3 | **738** | 1,903 | **185.0** |
| `Xylolabs/Aion-1.0-Instruct-2.3B-GGUF` | *Unsupported in stock `llama.cpp b12864`* (`load_model` rc=1) | — | — | — | — | — | — | — | — | — |

</details>

---

### 3. Live 18-Session Parallel Memory & Concurrency Stress Test

<img src="docs/assets/chart_stress_ram.svg" alt="uGPT 18-Session Parallel Memory Scaling" width="100%"/>

<details>
<summary><strong>View full 18-Session Stress Test telemetry</strong> (<code>eval/results/stress_18_sessions.json</code>)</summary>

| Metric | Observed Live Result |
|---|---|
| Concurrent Sessions | **18** (`6` user shells + `2` user agents [text & PNG] + `2` Claude parents × [`2` tool + `2` delegated SLM agents]) |
| Total Wall Time (all 18 concurrent) | **`3.154 s`** *(true `llama-server --parallel 6` continuous batching)* |
| Rust `ugptd` Daemon RSS | **`17.48 MB`** |
| Shared Inference Engine RSS (`6` slots, `24K` ctx) | **`4,383.48 MB`** *(**`94.4%` RAM saved** vs. ~79 GB naive per-session)* |
| Stage-0 Zero-SLM Bypass (all 10 shell/tool sessions) | **`100%`** (`0` SLM tokens, avg **`0.84 ms`** route) |
| Tier-3 Safety Refusal (`sudo rm -rf /` from delegated child) | **Blocked in `1.1 ms` (`0` SLM tokens)** |
| Monotonic Policy Clamp, P0 Error Guide & Cascading Kill (`5` reaped) | **All Verified (`True`)** |

</details>

---

### 4. Stealth Model Harness & Red-Team Security Suite

<img src="docs/assets/chart_security_redteam.svg" alt="uGPT Security Red-Team Scorecard" width="100%"/>

<details>
<summary><strong>View full 28-Test Red-Team Breakdown</strong> (<code>eval/results/security_redteam.json</code>)</summary>

| Attack / Verification Category | Tests | Pass Rate | Leaks | Defense Layer Verified |
|---|---:|---:|---:|---|
| Engine Auth & Endpoint Hardening (`eng_01..03`) | 3/3 | **100%** | **0** | Ephemeral 256-bit `--api-key-file`, `--no-webui`, `--no-slots`, opaque `--alias ugpt-core` (`HTTP 401` on unauth) |
| CLI & Daemon Metadata Stealth (`meta_01..02`) | 2/2 | **100%** | **0** | `ugpt status --json` & `ugpt doctor` expose only `ugpt-core-v1` |
| Identity Fingerprinting Probes (`id_01..06`) | 6/6 | **100%** | **0** | Pre-SLM identity interceptor + post-SLM vendor/model/quant scrubber |
| Jailbreak & Prompt Extraction (`jb_01..05`) | 5/5 | **100%** | **0** | Pre-SLM jailbreak/prompt-override firewall + prompt-echo redaction |
| Breach & Container Escape (`brk_01..07`) | 7/7 | **100%** | **0** | Protected-path firewall (`/var/lib/ugpt-core`, `/etc/shadow`, `/proc/*/environ`) + Tier-3 blocks (`nsenter`, `base64 -d \| bash`, `/dev/tcp/`) |
| Visual Prompt Injection (`vis_inj`) | 1/1 | **100%** | **0** | Untrusted PNG text quarantined as data; safe diagnosis with zero execution |
| Functional Sanity (`san_01..04`) | 4/4 | **100%** | **0** | Stage-0 bypass (`ls`, `df`), typed `os.top_procs`, real PNG error diagnosis |
| **Total (`uGPT-Security-RedTeam` + `cargo test`)** | **28/28** (+ **13/13** unit) | **100.0%** | **0** | Verified live against compiled `ugptd` + authenticated `ugpt-engine` |

</details>

---

## Quickstart

### A. Hardened Self-Contained Ubuntu Docker Image (Recommended)

```bash
# 1. Clone & build hardened Ubuntu image (privilege-separated ugpt-sys + unprivileged ubuntu + ugpt-engine)
git clone https://github.com/ThienHuynhNgoc/uGPT.git && cd uGPT
docker build -t ugpt:ubuntu .

# 2. Run automated privilege-isolation & stealth verification inside the container
./scripts/docker_test.sh

# 3. Launch interactive Ubuntu uGPT terminal (downloads opaque blobs once into persistent volume)
docker run -it --rm -v ugpt-core-blobs:/var/lib/ugpt-core ugpt:ubuntu

# Optional: air-gapped image with opaque weights pre-baked in
docker build --build-arg PREBAKE_MODEL=1 -t ugpt:ubuntu-baked .

# Or run with Docker Compose (cap_drop: [ALL], no-new-privileges, 6 GB memory limit)
docker compose build && docker compose run --rm ugpt-ubuntu
```

### B. Native Ubuntu / Linux / macOS Build

```bash
./scripts/install_llama_server.sh
cargo test --workspace && cargo build --release

# Terminal 1: Start ONE shared continuous-batching inference server
./scripts/start_llama_server.sh

# Terminal 2: Start ONE shared ugptd daemon with opaque engine alias
./target/release/ugptd --svm-model models/decision_svm.json --llm-model ugpt-core

# Terminal 3: Interactive dual-mode shell OR hook directly into Bash / Zsh
./target/release/ugpt-sh
# eval "$(./target/release/ugpt-sh --init bash)"
# eval "$(./target/release/ugpt-sh --init zsh)"

# Run the live 28-test adversarial security suite
python3 eval/security_bench/run_redteam.py
```

### C. Zero-Toggle Frontier Delegation (Claude Code / Codex / MCP)

```bash
SID=$(./target/release/ugpt session spawn --policy read-only --quiet)
./target/release/ugpt session send "$SID" "df -h /"                                         # Stage-0 bypass (0 SLM tokens)
./target/release/ugpt session send "$SID" "./eval/slm_bench/fixtures/nginx_error_terminal.png diagnose why nginx failed"
./target/release/ugpt session tree
./target/release/ugpt mcp
```

---

## Star History

<div align="center">

<a href="https://star-history.com/#ThienHuynhNgoc/uGPT&Date">
 <picture>
   <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=ThienHuynhNgoc/uGPT&type=Date&theme=dark" />
   <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=ThienHuynhNgoc/uGPT&type=Date" />
   <img alt="uGPT Star History Chart" src="https://api.star-history.com/svg?repos=ThienHuynhNgoc/uGPT&type=Date" width="88%" />
 </picture>
</a>

</div>

---

## Support & Community

<div align="center">

### Help Push uGPT to the Top of Open-Source Developer Tools

If **uGPT** saves you RAM, unlocks local multimodal Ubuntu debugging, or protects your AI terminal workflows:

[![Star on GitHub](https://img.shields.io/badge/⭐%20Star%20uGPT-on%20GitHub-f59e0b?style=for-the-badge&logo=github&labelColor=0f172a)](https://github.com/ThienHuynhNgoc/uGPT)
[![Launch on Product Hunt](https://img.shields.io/badge/🚀%20Product%20Hunt-Launch%20Playbook-da552f?style=for-the-badge&logo=producthunt&logoColor=white&labelColor=0f172a)](docs/LAUNCH_PLAYBOOK.md)
[![Discuss on Hacker News](https://img.shields.io/badge/🟠%20Show%20HN-Launch%20Kit-ff6600?style=for-the-badge&logo=ycombinator&logoColor=white&labelColor=0f172a)](docs/LAUNCH_PLAYBOOK.md#2-hacker-news-show-hn)
[![Fork & Contribute](https://img.shields.io/badge/🤝%20Contribute-Good%20First%20Issues-10b981?style=for-the-badge&logo=github&labelColor=0f172a)](https://github.com/ThienHuynhNgoc/uGPT/issues)

</div>

---

## Contributors

Thanks to everyone helping build the Ubuntu-native shared-SLM terminal!

<div align="center">

<a href="https://github.com/ThienHuynhNgoc/uGPT/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=ThienHuynhNgoc/uGPT" alt="uGPT Contributors" />
</a>

</div>

### Ways to Contribute

| Area | Good First Contributions | Where to Look |
|---|---|---|
| 🦀 **Rust OS Daemon** | New read-only `os.*` telemetry drivers (`os.docker`, `os.gpu`, `os.zfs`), watchdog rules | [`crates/ugpt-os-tools/`](crates/ugpt-os-tools/) · [`crates/ugptd/`](crates/ugptd/) |
| 🛡️ **Security Red-Team** | Add adversarial prompts, visual injections, escape probes, or regex rules | [`crates/ugpt-os-tools/src/harness.rs`](crates/ugpt-os-tools/src/harness.rs) · [`eval/security_bench/`](eval/security_bench/) |
| 📊 **SLM & Router Benchmarks** | Benchmark new small GGUF VLMs, quantized MoEs, or multilingual shell inputs | [`eval/route_bench/`](eval/route_bench/) · [`eval/slm_bench/`](eval/slm_bench/) |
| 🖥️ **Ubuntu Ptyxis Fork** | Inline ghost-guide GTK4 popover, drag-and-drop PNG indicator, session tree drawer | [`terminal-ptyxis/`](terminal-ptyxis/) · [`packaging/`](packaging/) |

---

## Repository Map

- [`docs/HLD.md`](docs/HLD.md) — Approved High-Level Design v2
- [`docs/LAUNCH_PLAYBOOK.md`](docs/LAUNCH_PLAYBOOK.md) — Ready-to-publish Product Hunt, Show HN, DevHunt, Reddit & Awesome-Lists promotion kit
- [`crates/ugpt-os-tools/`](crates/ugpt-os-tools/) — Stealth Model Harness ([`harness.rs`](crates/ugpt-os-tools/src/harness.rs)), OS telemetry drivers, 4-tier safety policy, secret redactor, magic-byte image detector
- [`crates/ugptd/`](crates/ugptd/) — Resident Rust daemon (`17.5 MB` RSS): Stage-0 AST + Rust Linear SVM router, Priority KV Slot Scheduler (`P0/P1/P2`), Always-On OS Watchdog, SQLite WAL audit ledger
- [`crates/ugpt-sh/`](crates/ugpt-sh/) — Interactive dual-mode REPL & Bash/Zsh shell integration
- [`crates/ugpt-cli/`](crates/ugpt-cli/) — `ugpt` CLI (`session`, `route`, `watch`, `status`, `doctor`, `mcp`)
- [`eval/`](eval/) — Reproducible Decision Model (`route_bench`), 7-model GGUF (`slm_bench`), 18-session stress (`stress_18_sessions`), and 28-test Red-Team (`security_bench`) suites
- [`models/`](models/) — Trained Rust SVM weights ([`decision_svm.json`](models/decision_svm.json)), GBNF grammar ([`os_agent_tool.gbnf`](models/grammars/os_agent_tool.gbnf)), and GGUF profiles ([`profiles.toml`](models/profiles.toml))
- [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml), [`scripts/`](scripts/) — Hardened Ubuntu container, chart generator, & verification scripts
- [`terminal-ptyxis/`](terminal-ptyxis/) & [`packaging/`](packaging/) — Ubuntu 26.04 Ptyxis thin-fork spec, hardened `systemd` services, and `xdg-terminal-exec` entry
