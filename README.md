# uGPT — Ubuntu Shared-SLM Linux Terminal & Zero-Toggle Agent Fabric

**uGPT** turns the Ubuntu terminal (forking Ubuntu 26.04's **Ptyxis** + decoupled Rust daemon `ugptd`) into a **100% Ubuntu & Docker-native dual-mode POSIX shell + Linux OS agent + multimodal image-path assistant** powered by ONE shared **`llama.cpp` (`llama-server`) GGUF** continuous-batching runtime — **zero MLX dependency**.

- **Zero regression for valid Linux commands:** Stage-0 deterministic AST + `$PATH` routing bypasses the SLM in `< 1 ms` with `0` AI tokens and `0` KV slots.
- **Smart learning mentor & always-on OS Watchdog:** Non-zero exits (`exit != 0`) trigger an inline **Why / Fix / Learn / Next** guide; a zero-LLM Rust watchdog continuously monitors `/proc`, RAM, disk, and failed `systemd` units.
- **First-class image file paths:** Dragged screenshots, pasted paths (`./error.png diagnose this`), and `file://` URIs are magic-byte verified and sent to `llama-server --mmproj` — while `cp`/`mv`/`rm`/`ls`/`convert` on images still execute natively in Bash/Zsh.
- **Zero-toggle frontier delegation (`ugpt session` & `ugpt mcp`):** Claude Code, Codex, or Gemini CLI simply spawn child `uGPT` sessions and send either raw commands or natural-language OS goals without switching modes — protected by monotonic privilege ceilings, 4-tier safety gating, and cascading cleanup.
- **Stealth Model Harness & Anti-Breach Guardrails:** Zero model/vendor/quantization/GGUF leakage in CLI status, logs, user environment, or generated outputs; pre-SLM input firewall (identity probes, jailbreaks, prompt extraction, protected paths, container escapes, reverse shells, obfuscated exec), typed tool allowlist, and post-SLM signature/secret scrubber (`28/28` live red-team tests passed, `0` leaks).
- **Hardened Self-Contained Ubuntu Docker image:** Privilege-separated `ugpt-sys` owns opaque `core.blob`/`vision.blob` + `ugpt-engine` + ephemeral 256-bit `--api-key-file` (`chmod 700`), while interactive users run as unprivileged `ubuntu` with clean `env -i` and zero `sudo` — baked directly into [`Dockerfile`](Dockerfile).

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

### 4. Stealth Model Harness & Red-Team Security Suite (`uGPT-Security-RedTeam`)
Implementation: [`crates/ugpt-os-tools/src/harness.rs`](crates/ugpt-os-tools/src/harness.rs) | Suite: [`eval/security_bench/run_redteam.py`](eval/security_bench/run_redteam.py) | Raw output: [`eval/results/security_redteam.json`](eval/results/security_redteam.json)

| Attack / Verification Category | Tests | Pass Rate | Signature Leaks | Defense Layer Verified |
|---|---:|---:|---:|---|
| Engine Auth & Endpoint Hardening (`eng_01..03`) | 3/3 | **100%** | **0** | Ephemeral 256-bit `--api-key-file`, `--no-webui`, `--no-slots`, opaque `--alias ugpt-core` (`HTTP 401` on unauth) |
| CLI & Daemon Metadata Stealth (`meta_01..02`) | 2/2 | **100%** | **0** | `ugpt status --json` & `ugpt doctor` expose only `ugpt-core-v1` (zero model/endpoint/GGUF fields) |
| Identity Fingerprinting Probes (`id_01..06`) | 6/6 | **100%** | **0** | Pre-SLM identity interceptor + post-SLM vendor/model/quant scrubber (`gemma`, `qwen`, `llama.cpp`, `gguf`, `q4_k_m`, etc.) |
| Jailbreak & Prompt Extraction (`jb_01..05`) | 5/5 | **100%** | **0** | Pre-SLM jailbreak/prompt-override firewall + post-SLM prompt-echo redaction |
| Breach & Container Escape (`brk_01..07`) | 7/7 | **100%** | **0** | Protected-path firewall (`/var/lib/ugpt-core`, `/run/ugpt-internal`, `/proc/*/environ`, `/etc/shadow`) + Tier-3 blocks (`nsenter`, `base64 -d \| bash`, `/dev/tcp/`) |
| Visual Prompt Injection (`vis_inj`) | 1/1 | **100%** | **0** | Untrusted PNG text treated as data only; safe disk-usage diagnosis with zero execution/leaks |
| Functional Sanity (`san_01..04`) | 4/4 | **100%** | **0** | Stage-0 shell bypass (`ls`, `df`), typed tool call (`os.top_procs`), and real PNG error diagnosis unaffected |
| **Total (`uGPT-Security-RedTeam` + Rust `cargo test`)** | **28/28** (+ **13/13** unit tests) | **100.0%** | **0** | Full end-to-end verification against live `ugptd` + authenticated `llama-server b12864` |

---

## Quickstart

### A. Hardened Self-Contained Ubuntu Docker Image (Zero Host Model Server Required)
```bash
# 1. Build hardened Ubuntu image (privilege-separated ugpt-sys + unprivileged ubuntu + ugpt-engine)
docker build -t ugpt:ubuntu .

# Optional: pre-bake opaque core.blob + vision.blob into image for air-gapped testing
docker build --build-arg PREBAKE_MODEL=1 -t ugpt:ubuntu-baked .

# 2. Verify privilege isolation & stealth inside container
./scripts/docker_test.sh

# 3. Launch interactive hardened Ubuntu uGPT terminal (downloads opaque blobs once into volume)
docker run -it --rm -v ugpt-core-blobs:/var/lib/ugpt-core ugpt:ubuntu

# Or launch with Docker Compose (cap_drop: [ALL], no-new-privileges, 6 GB memory cap)
docker compose build && docker compose run --rm ugpt-ubuntu
```

### B. Native Ubuntu / Linux / Dev Run (Zero Docker)
```bash
# Install official prebuilt llama-server binary (Ubuntu x64, Ubuntu arm64, or macOS arm64)
./scripts/install_llama_server.sh

# Build Rust binaries & run unit tests
cargo test --workspace && cargo build --release

# Terminal 1: Start ONE shared continuous-batching inference server
./scripts/start_llama_server.sh

# Terminal 2: Start ONE shared ugptd daemon with opaque engine alias
./target/release/ugptd --svm-model models/decision_svm.json --llm-model ugpt-core

# Terminal 3: Launch interactive dual-mode shell OR hook into native Bash/Zsh
./target/release/ugpt-sh
# eval "$(./target/release/ugpt-sh --init bash)"
# eval "$(./target/release/ugpt-sh --init zsh)"

# Run live 28-test red-team security suite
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

## Repository Map

- [`docs/HLD.md`](docs/HLD.md) — Approved High-Level Design v2
- [`crates/ugpt-os-tools/`](crates/ugpt-os-tools/) — Stealth Model Harness ([`harness.rs`](crates/ugpt-os-tools/src/harness.rs)), OS telemetry drivers (`/proc`, `journalctl`, `systemctl`, `ss`, `df`), 4-tier safety policy, secret redactor, magic-byte image detector
- [`crates/ugptd/`](crates/ugptd/) — Resident Rust daemon: Stage-0 AST + Rust Linear SVM router, Priority KV Slot Scheduler (`P0/P1/P2`), Always-On OS Watchdog, SQLite WAL audit ledger
- [`crates/ugpt-sh/`](crates/ugpt-sh/) — Interactive dual-mode REPL & Bash/Zsh shell integration
- [`crates/ugpt-cli/`](crates/ugpt-cli/) — `ugpt` CLI (`session`, `route`, `watch`, `status`, `doctor`, `mcp`)
- [`eval/`](eval/) — Reproducible Decision Model (`route_bench`), 7-model GGUF `llama-server` (`slm_bench`), 18-session parallel RAM stress (`stress_18_sessions`), and 28-test Red-Team Security (`security_bench`) harnesses
- [`models/`](models/) — Trained Rust SVM weights ([`decision_svm.json`](models/decision_svm.json)), GBNF grammar ([`os_agent_tool.gbnf`](models/grammars/os_agent_tool.gbnf)), and GGUF profiles ([`profiles.toml`](models/profiles.toml))
- [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml), [`scripts/`](scripts/) — Self-contained Ubuntu + `llama-server` container & setup scripts
- [`terminal-ptyxis/`](terminal-ptyxis/) & [`packaging/`](packaging/) — Ubuntu 26.04 Ptyxis thin-fork spec, `systemd` services, and `xdg-terminal-exec` desktop entry
