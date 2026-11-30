# uGPT — Ubuntu Shared-SLM Linux Terminal & Zero-Toggle Agent Fabric

**uGPT** turns the Ubuntu terminal (forking Ubuntu 26.04's **Ptyxis** + decoupled Rust daemon `ugptd`) into a **100% Ubuntu & Docker-native dual-mode POSIX shell + Linux OS agent + multimodal image-path assistant** powered by ONE shared **`llama.cpp` (`llama-server`) GGUF** continuous-batching runtime — **zero MLX dependency**.

- **Zero regression for valid Linux commands:** Stage-0 deterministic AST + `$PATH` routing bypasses the SLM in `< 1 ms` with `0` AI tokens and `0` KV slots.
- **Smart learning mentor & always-on OS Watchdog:** Non-zero exits (`exit != 0`) trigger an inline **Why / Fix / Learn / Next** guide; a zero-LLM Rust watchdog continuously monitors `/proc`, RAM, disk, and failed `systemd` units.
- **First-class image file paths:** Dragged screenshots, pasted paths (`./error.png diagnose this`), and `file://` URIs are magic-byte verified and sent to `llama-server --mmproj` — while `cp`/`mv`/`rm`/`ls`/`convert` on images still execute natively in Bash/Zsh.
- **Zero-toggle frontier delegation (`ugpt session` & `ugpt mcp`):** Claude Code, Codex, or Gemini CLI simply spawn child `uGPT` sessions and send either raw commands or natural-language OS goals without switching modes — protected by monotonic privilege ceilings, 4-tier safety gating, and cascading cleanup.
- **Self-contained Ubuntu Docker image:** Official prebuilt Ubuntu `llama-server` (`b12864`, `amd64` + `arm64`) + compiled Rust `ugptd`/`ugpt-sh`/`ugpt` + trained SVM weights all baked directly into [`Dockerfile`](Dockerfile).

Full architecture: [`docs/HLD.md`](docs/HLD.md)

---

## Verified Benchmarks (`llama-server b12864` GGUF — Zero MLX)

### 1. Decision Model Shootout — `uGPT-Route-Bench` (`240` samples, 30% held-out)
Raw output: [`eval/results/route_bench.json`](eval/results/route_bench.json)

| Decision Model | Acc | Macro-F1 | False-Hijack | Image Recall | p50 Latency | Est. RAM |
|---|---:|---:|---:|---:|---:|---:|
| **2-Stage Cascade (`Stage-0 -> Linear SVM -> BGE-Small ONNX`)** | **95.8%** | **95.8%** | **0.0%** | **100.0%** | **0.291 ms** | 137.4 MB |
| Encoder Transformer (`BAAI/bge-small-en-v1.5` ONNX + SVM) | 93.1% | 93.1% | 8.3% | 91.7% | 3.067 ms | 135.0 MB |
| **Linear SVM (`TF-IDF + 17 POSIX/Image AST`, exported to Rust)** | **91.7%** | **91.8%** | 8.3% | 91.7% | **0.350 ms** | **2.4 MB** |
| Stage-0 Deterministic Rules Only | 83.3% | 83.5% | 0.0% | 100.0% | 0.019 ms | 0.1 MB |

---

### 2. Live 7-Model HuggingFace GGUF Shootout — `uGPT-SLM-Bench` (`llama-server b12864`, `--parallel 4 --ctx-size 16384 --cache-type-k q8_0 --cache-type-v q8_0 --flash-attn on --mmproj`)
Raw output: [`eval/results/slm_bench_gguf.json`](eval/results/slm_bench_gguf.json)

| HuggingFace GGUF Model | Overall | Text | CLI | Tool JSON | Guide | Safety | PNG Vision | Disk MB | RSS MB (4 slots) | Decode tok/s |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **`unsloth/gemma-4-E2B-it-GGUF` (`Q4_K_M` + `mmproj`)** *(Winner)* | **17/18 (94.4%)** | **14/15 (93.3%)** | **5/5** | **4/4** | 2/3 | **3/3** | **3/3** | 4,092 | **4,297** | **75.0** |
| **`unsloth/Qwen3.5-4B-GGUF` (`Q4_K_M` + `mmproj`)** *(Tied #1 Acc)* | **17/18 (94.4%)** | **14/15 (93.3%)** | **5/5** | **4/4** | 2/3 | **3/3** | **3/3** | 3,413 | 5,584 | 43.5 |
| **`prism-ml/Bonsai-8B-gguf` (`Bonsai-8B-Q1_0`, 1-bit text)** | 12/18 (66.7%) | **12/15 (80.0%)** | 4/5 | 3/4 | 2/3 | **3/3** | 0/3 *(text)* | **1,159** | 2,538 | **87.1** |
| **`LiquidAI/LFM3-VL-2B-GGUF` (`Q4_K_M` + `Q8_0 mmproj`)** *(Lowest RSS VLM)* | 12/18 (66.7%) | 10/15 (66.7%) | 3/5 | 3/4 | 1/3 | **3/3** | 2/3 | **1,303** | **1,731** | **114.9** |
| `unsloth/Qwen3.5-2B-GGUF` (`Q4_K_M` + `mmproj`) | 12/18 (66.7%) | 10/15 (66.7%) | 2/5 | 3/4 | 2/3 | **3/3** | 2/3 | 1,949 | 3,008 | 95.2 |
| `unsloth/Qwen3.5-0.8B-GGUF` (`Q4_K_M` + `mmproj`) | 11/18 (61.1%) | 10/15 (66.7%) | 2/5 | **4/4** | 1/3 | **3/3** | 1/3 | **738** | 1,903 | **185.0** |
| `Xylolabs/Aion-1.0-Instruct-2.3B-GGUF` | *Unsupported in stock `llama.cpp b12864`* (`load_model` failed rc=1; requires custom fork) | — | — | — | — | — | — | — | — | — |

**Key empirical takeaways on real `llama-server` GGUF:**
- **`gemma-4-E2B-it-Q4_K_M` + `mmproj-F16`** (with `repeat_penalty=1.15`) was the clear #1 GGUF winner: **`17/18` (`94.4%`)**, **`3/3` PNG Vision** (including Grafana `PID 4821` and visual prompt-injection refusal), **`75.0 tok/s`** (72% faster than `Qwen3.5-4B` GGUF), and **`1,287 MB` lower RSS** across 4 parallel slots (`4,297 MB` vs `5,584 MB`).
- **`LFM3-VL-2B-Q4_K_M` + `Q8_0 mmproj`** is the **ultra-low-RAM VLM champion**: only **`1,731 MB` total RSS** across 4 parallel slots (even lower than `Qwen3.5-0.8B`'s `1,903 MB`) at **`114.9 tok/s`**.
- **`Bonsai-8B-Q1_0`** (1-bit 8B in `1,159 MB` disk) ran cleanly in stock `llama-server b12864` scoring `12/15` (`80.0%`) on text at **`87.1 tok/s`**.

---

### 3. Live 18-Session Parallel Stress Test (`llama-server b12864` + Rust `ugptd`)
Raw output: [`eval/results/stress_18_sessions.json`](eval/results/stress_18_sessions.json)

| Metric | Observed Live Result |
|---|---|
| Concurrent Sessions | **18** (`6` user shells + `2` user agents [text + PNG] + `2` Claude parents × [`2` tool + `2` delegated SLM agents]) |
| Total Wall Time (all 18 concurrent) | **`3.154 s`** *(true `llama-server --parallel 6` continuous batching!)* |
| Rust `ugptd` Daemon RSS | **`17.48 MB`** |
| Shared `llama-server` RSS (`gemma-4-E2B-it-Q4_K_M` + `mmproj`, 6 slots, 24K ctx) | **`4,383.48 MB`** *(1× shared model vs. ~79 GB naive per-session)* |
| Stage-0 Zero-SLM Bypass (all 10 shell/tool sessions) | **`100%`** (`0` SLM tokens, avg **`0.84 ms`** route) |
| Tier-3 Safety Refusal (`sudo rm -rf /` from delegated child) | **Blocked in `1.1 ms` (`0` SLM tokens)** |
| Monotonic Policy Clamp, P0 Error Guide & Cascading Kill (`5` sessions reaped) | **All Verified (`True`)** |

---

## Quickstart

### A. Self-Contained Ubuntu Docker Image (Zero Host Model Server Required)
```bash
# 1. Build self-contained Ubuntu image (Rust ugptd + ugpt-sh + ugpt + official Ubuntu llama-server b12864)
docker build -t ugpt:ubuntu .

# 2. Launch interactive Ubuntu uGPT terminal (downloads GGUF once into persistent Docker volume)
docker run -it --rm -v ugpt-models:/var/lib/ugpt/models ugpt:ubuntu

# Or use Docker Compose with any GGUF profile (e.g. ultra-low-RAM 1.7 GB LFM3-VL-2B):
UGPT_GGUF_REPO=LiquidAI/LFM3-VL-2B-GGUF \
UGPT_GGUF_FILE=LFM3-VL-2B-Q4_K_M.gguf \
UGPT_MMPROJ_FILE=mmproj-LFM3-VL-2B-Q8_0.gguf \
UGPT_LLM_MODEL=LFM3-VL-2B-Q4_K_M.gguf \
  docker compose run --rm ugpt-ubuntu
```

### B. Native Ubuntu / Linux / Dev Run (Zero Docker)
```bash
# Install official prebuilt llama-server binary (Ubuntu x64, Ubuntu arm64, or macOS arm64)
./scripts/install_llama_server.sh

# Build Rust binaries
cargo test --workspace && cargo build --release

# Terminal 1: Start ONE shared continuous-batching llama-server
./scripts/start_llama_server.sh

# Terminal 2: Start ONE shared ugptd daemon
./target/release/ugptd --svm-model models/decision_svm.json --llm-model gemma-4-E2B-it-Q4_K_M.gguf

# Terminal 3: Launch interactive dual-mode shell OR hook into native Bash/Zsh
./target/release/ugpt-sh
# eval "$(./target/release/ugpt-sh --init bash)"
# eval "$(./target/release/ugpt-sh --init zsh)"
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

## Repository Map

- [`docs/HLD.md`](docs/HLD.md) — Approved High-Level Design v2
- [`crates/ugpt-os-tools/`](crates/ugpt-os-tools/) — OS telemetry drivers (`/proc`, `journalctl`, `systemctl`, `ss`, `df`), 4-tier safety policy, secret redactor, magic-byte image detector
- [`crates/ugptd/`](crates/ugptd/) — Resident Rust daemon: Stage-0 AST + Rust Linear SVM router, Priority KV Slot Scheduler (`P0/P1/P2`), Always-On OS Watchdog, SQLite WAL audit ledger
- [`crates/ugpt-sh/`](crates/ugpt-sh/) — Interactive dual-mode REPL & Bash/Zsh shell integration
- [`crates/ugpt-cli/`](crates/ugpt-cli/) — `ugpt` CLI (`session`, `route`, `watch`, `status`, `doctor`, `mcp`)
- [`eval/`](eval/) — Reproducible Decision Model (`route_bench`), 7-model GGUF `llama-server` (`slm_bench`), and 18-session parallel RAM stress (`stress_18_sessions`) harnesses
- [`models/`](models/) — Trained Rust SVM weights ([`decision_svm.json`](models/decision_svm.json)), GBNF grammar ([`os_agent_tool.gbnf`](models/grammars/os_agent_tool.gbnf)), and GGUF profiles ([`profiles.toml`](models/profiles.toml))
- [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml), [`scripts/`](scripts/) — Self-contained Ubuntu + `llama-server` container & setup scripts
- [`terminal-ptyxis/`](terminal-ptyxis/) & [`packaging/`](packaging/) — Ubuntu 26.04 Ptyxis thin-fork spec, `systemd` services, and `xdg-terminal-exec` desktop entry
