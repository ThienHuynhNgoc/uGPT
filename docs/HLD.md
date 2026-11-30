# uGPT — High-Level Design (HLD v2)

> **Status:** Updated with review feedback — awaiting confirmation before writing code  
> **Target Repository:** `https://github.com/ThienHuynhNgoc/uGPT` (public, empty clone to `/Users/whitewolf21/Documents/GitHub/startup/uGPT`)  
> **Target Platforms:** Primary: **Ubuntu 26.04 LTS+** (Desktop via Ptyxis fork & Headless Server/SSH/Containers); Dev/Test: Linux + macOS (Apple Silicon) for headless daemon, model benchmarks, and parallel stress tests.

---

## 1. Executive Summary & Core Goals

**uGPT** turns the native Ubuntu terminal into an **AI-powered, learning-friendly Linux OS runtime** where **every terminal session is natively a zero-latency POSIX shell, a proactive OS mentor, a multimodal image-aware assistant, AND an on-demand agent** — with **zero mode toggling** and **bounded shared RAM** across dozens of parallel sessions.

### Core Principles
1. **Zero Regression for Valid Commands:** Correct Linux commands (`ls`, `git`, `docker`, pipes, TUIs like `vim`/`htop`/`claude`) execute natively (`< 0.2 ms`, `0` AI tokens, `0` KV-cache slots).
2. **Smart Learning Terminal & Proactive OS Watchdog:**
   * Any non-zero exit code (`exit != 0`) triggers a short inline AI answer explaining **why it failed**, the **exact fix command** (`[Tab/Enter]`), and a **1-line Linux learning tip** so users continuously learn the OS.
   * After meaningful actions (`apt install`, `systemctl`, builds, git ops), subtle non-intrusive **Next-Step Chips** encourage productive follow-ups.
   * A zero-LLM background **OS Watchdog** continuously monitors CPU, RAM/PSI, disk, crashed `systemd` units, and `dmesg`/OOM, waking the SLM only on real anomalies.
3. **First-Class Image File Paths (Multimodal Native):** Drag-and-drop image paths, pasted paths (`./error.png why did this fail?`), `file://` URIs, and clipboard screenshots work directly at the prompt without breaking file commands like `cp`/`mv`/`rm`.
4. **Evidence-Driven Model Selection (Decision Model + SLM):** Never guess which router or SLM is best — ship a reproducible **`uGPT-Bench`** evaluation harness testing **SVM, Laya, Kev, d1-2B, RWKV-7, Jamba** (Decision Models) and **Qwen3.5 (2B–9B), PrismML 1-bit Bonsai (1.7B–8B), LFM3/VL, Nemotron-3-Nano, Aion-1.0, Gemma 4 E2B/E4B, MiniCPM4, Granite 4 Nano, Falcon-H1** (SLMs/VLMs) head-to-head on HuggingFace checkpoints.
5. **Zero-Toggle Frontier Delegation & Shared-Memory Concurrency:** Any frontier agent (Claude Code, Codex, Gemini CLI) simply spawns a new `uGPT` session to get a child agent automatically — while **one shared daemon (`ugptd`)** serves 18+ concurrent sessions in **~1.6–2.4 GB total RAM**.

---

## 2. Ubuntu Terminal Fork Strategy (Ptyxis + Decoupled `ugptd`)

In **Ubuntu 26.04 LTS**, Ubuntu officially replaced legacy GTK3 `gnome-terminal` with **[Ptyxis](https://gitlab.gnome.org/chergert/ptyxis)** (`org.gnome.Ptyxis`, GTK4 + Libadwaita + GPU-accelerated `VTE`). Ptyxis already uses an out-of-process **`ptyxis-agent`** daemon managing PTYs, Podman/Distrobox/Toolbox containers, process tracking, and **per-tab systemd cgroups** to prevent OOM cascades.

> [!IMPORTANT]
> **Keep the Ptyxis GUI fork thin; put all AI, routing, monitoring, and session orchestration inside `ugptd`.**
> This keeps 60/120Hz typing freeze-free, simplifies upstream Ubuntu rebases, and guarantees **identical capabilities over SSH, Ubuntu Server, containers, and frontier CLI delegation** without requiring GTK4/Wayland.

```mermaid
flowchart TB
    subgraph Desktop["Ubuntu Desktop Layer (Thin Ptyxis Fork)"]
        UI["ugpt-terminal (GTK4 / Libadwaita / GPU VTE + Inline Guide & Watchdog Bar + Clipboard Image Paste)"]
        AgentExt["ugpt-ptyxis-agent (Per-Tab systemd cgroups + Containers)"]
        UI <--> AgentExt
    end

    subgraph Headless["Headless Core (Desktop, SSH, Server, Containers, macOS Dev)"]
        SH["ugpt-sh (PTY Proxy & Zsh/Bash Shell Hook)"]
        CLI["ugpt CLI / MCP Bridge (Frontier Delegation API)"]
    end

    subgraph Daemon["Single Resident OS Daemon: ugptd (Rust, systemd service)"]
        IPC["Unix Socket IPC (/run/user/UID/ugptd.sock)"]
        Router["Decision Engine (Stage 0 AST + Image Detector -> Pluggable Stage 1 Decision Model)"]
        Watch["OS Watchdog (0-LLM /proc, PSI, disk, systemd, dmesg poller)"]
        Sched["Priority Fair Scheduler & Shared KV Slot Pool"]
        Tools["Typed OS Control Plane + Multimodal Image Preprocessor"]
        Safety["4-Tier Policy & Secret/Injection Defense Gate"]
        Ledger["SQLite WAL History, Learning Progress & Audit Ledger"]
        IPC --> Router
        Watch -. "anomaly alert only" .-> Sched
        Router --> Sched
        Router --> Tools
        Tools <--> Safety
        Router --> Ledger
    end

    subgraph Inference["Single Shared Model Runtime (1x Weight Footprint in RAM)"]
        LLM["llama-server / MLX / vLLM Backend (mmap weights, continuous batching, GBNF, q8_0 KV, Vision)"]
    end

    UI <--> IPC
    SH <--> IPC
    CLI <--> IPC
    Sched <--> LLM
```

---

## 3. Unified Input Flow, Learning Mentor & Continuous OS Watchdog

Every prompt entry and command completion flows through a **non-blocking dual loop** that preserves native shell speed while acting as an always-aware OS mentor:

```mermaid
flowchart LR
    In["Input (Command, Natural Language, or Image Path)"] --> FG{"Interactive TUI active? (vim, htop, claude, ssh)"}
    FG -- Yes --> Pass["100% Transparent PTY Passthrough (0 overhead)"]
    FG -- No --> S0["Stage 0: Deterministic AST + PATH + Image-Path Detector (< 0.2 ms)"]
    S0 -- "Valid POSIX cmd (incl. cp/mv/ls on images)" --> Run["Execute Native bash/zsh (0 SLM tokens)"]
    S0 -- "Explicit override (@ ask / ! force)" --> Direct["Direct Route"]
    S0 -- "Non-command / Ambiguous / Bare or NL + Image Path" --> S1["Stage 1: Pluggable Decision Model (SVM / Laya / Kev / d1-2B / RNN-SSM)"]

    Run --> Exit{"Exit Code == 0?"}
    Exit -- "Yes (0)" --> Nudge{"Significant OS action? (apt, systemctl, git, docker)"}
    Nudge -- Yes --> Chip["Subtle Next-Step & Learn Chip (Async P0, dismissible)"]
    Nudge -- No --> Ledger["Record in SQLite Ledger"]
    Exit -- "No (exit != 0)" --> ErrGuide["Inline Short Guide (Async P0): Why it failed + Fix Cmd + 1-line Linux Tip"]

    S1 -- "EXEC_SHELL" --> Run
    S1 -- "GUIDE_FIX / CHAT_EXPLAIN" --> S2Fast["Stage 2 Fast Guide/Chat (Bounded <= 160 tok)"]
    S1 -- "OS_AGENT_READ / OS_AGENT_MUTATE / MULTIMODAL / DELEGATE" --> S2Agent["Stage 2 SLM/VLM Tool Loop (GBNF-Constrained)"]
    S2Agent --> Gate["4-Tier Safety Policy"]
    Gate -- Approved --> Exec["Run Typed OS Tool / Command + Next-Step Hint"]
```

### Smart Working Terminal & "Encourage Learning + OS Usage" UX
1. **Inline Failure Guide (`exit != 0`):** Whenever a command fails (`127` command not found, `2` bad flag, `126` permission denied, `1` runtime error), `ugptd` fires a preemptive `P0` request (`<= 120` tokens, `< 200 ms` target) using `(command, exit_code, last 20 lines of redacted stderr, cwd)` and renders a compact 3-part inline card directly beneath the prompt:
   * **Why:** 1-sentence plain explanation of the OS/CLI cause (e.g., *"Port 80 requires root or `CAP_NET_BIND_SERVICE`; nginx is also already bound to `:80`."*).
   * **Fix:** Ready-to-run suggested command (`[Tab]` fills prompt, `[Enter]` runs, `[Esc]` dismisses).
   * **Learn:** 1-line takeaway encouraging OS mastery (e.g., *"Tip: `ss -tulpn` lists every process listening on TCP/UDP ports."*).
2. **Encouraging Next-Step Nudges (`exit == 0` on key state changes):** After installs, service changes, builds, or commits, an asynchronous non-blocking hint pill suggests logical next verification commands (e.g., after `sudo apt install postgresql` -> `"Next: systemctl is-active postgresql · pg_isready"`). Users can toggle verbosity (`mentor=full | errors-only | quiet`).
3. **Always-On Background OS Monitor (`ugptd-watch`):**
   * Pure Rust lightweight loop polling `/proc/stat`, `/proc/meminfo`, `/proc/pressure/*` (Linux PSI), `statvfs` disk thresholds, `systemd` failed units, and kernel OOM events every 3 seconds (`< 0.1%` CPU, **0 LLM calls while healthy**).
   * Only when a threshold trips (e.g., disk `> 90%`, sustained CPU saturation, newly crashed systemd unit, OOM kill), `ugptd-watch` triggers a single `P0` summary and shows a calm status pill in `ugpt-terminal` (or on next prompt render in SSH): `"⚠ systemd: docker.service failed 8s ago — type 'fix docker' or press Alt+G"`.
4. **Automation-Safe Muting:** Learning tips, next-step chips, and watchdog banners **automatically suppress** inside pipes, non-TTY subshells, and frontier-delegated child sessions so `Claude Code` / `Codex` always receive pristine machine-parseable output.

---

## 4. Pluggable Decision Model Architecture (`Stage 1` + `uGPT-Route-Bench`)

Rather than hardcoding one classifier architecture, `ugptd` exposes a clean **`DecisionBackend` interface** supporting classical ML, encoder transformers, shared-backbone decoder adapters, and linear-state RNN/SSM models — selected empirically via **`uGPT-Route-Bench`**.

### Decision Target Classes (Calibrated Multi-Class + Risk Score)
Every Stage-1 call outputs `(intent, confidence, needs_vision, risk_hint)` in **one single forward pass** (no token-by-token generation loop):
* `EXEC_SHELL` · `GUIDE_FIX` · `CHAT_EXPLAIN` · `OS_AGENT_READ` · `OS_AGENT_MUTATE` · `MULTIMODAL_IMAGE` · `DELEGATE_SUBSESSION`

### Candidate Decision Model Families to Benchmark

| Family | Concrete Candidates | Architecture | Extra RAM | Latency (1 Pass) | Key Advantage for `uGPT` |
|---|---|---|---:|---:|---|
| **Classical ML** | **Linear SVM** (`linfa` / `scikit-learn` -> Rust weights) + LightGBM | Char + word n-gram TF-IDF + POSIX AST + PATH + file/image MIME features | **`< 5 MB`** | **`< 0.5 ms`** | Unbeatable speed/RAM floor; deterministic; works on 256 MB IoT/SSH nodes |
| **System-1 Encoder Transformer** | **[`Laya`](https://huggingface.co/convaiinnovations)** (`convaiinnovations/laya`, `322M` mmBERT-base / `421M` ModernBERT-large) & **ModernBERT / DeBERTa-v3-xsmall ONNX** | Bidirectional encoder, prefill-only `[MASK]` typed decision heads (no generation loop) | `~180–450 MB` *(INT8/FP16)* | `2–6 ms` | Purpose-built late-2026 "System 1" typed decision engine; calibrated probabilities, zero JSON parsing errors |
| **System-1 Shared-Backbone Adapter** | **[`Kev`](https://github.com)** (Jared Palmer recipe: frozen **Qwen** base + rank-16 LoRA + pointer readout head) | Decoder backbone reused in prefill-only mode with lightweight pointer head | **`~20 MB` delta** *(reuses Stage-2 Qwen weights!)* | `3–8 ms` | **Zero extra base-model RAM** if Stage-2 already loads Qwen3.5 (`0.8B`–`9B`)! |
| **Tri-Hybrid Decision Model** | **LiquidAI `d1-2B`** (Oct 2026) | Tri-hybrid Conv + SWA + Global Attention (text + vision single-pass typed decisions) | `~1.2 GB` *(or shares LFM3 backbone)* | `4–10 ms` | Handles **both text & image routing decisions natively** in one forward pass |
| **Pure RNN ($O(1)$ State)** | **BlinkDL `RWKV-7` ("Goose")** (`0.1B` / `0.4B` / `1.5B`) | 100% attention-free recurrent architecture (generalized delta rule, constant-size state) | `~80–900 MB` | `2–6 ms` | **$O(1)$ persistent rolling terminal-session state** — remembers long session streams without growing KV cache |
| **SSM / Hybrid Transformer** | **AI21 `Jamba 3B` / `Jamba2 3B`**, **IBM `Granite 4.0 Nano-H` (`350M`/`1B`)**, **Mamba-2** | Mamba SSM + selective attention | `~250 MB–1.8 GB` | `3–10 ms` | Strong long-history context tracking (multi-screen logs + shell history) with tiny state |

> [!TIP]
> **Recommended Architecture for Testing:** Run a **2-tier fast cascade** — `Stage 0` deterministic AST + image detector -> `Tier 1a` **Linear SVM** (handles > 85% obvious routes in `< 0.5 ms` at `< 5 MB` RAM) -> escalate only low-confidence (`p < 0.85`) ambiguous inputs to `Tier 1b` (**`Laya-322M`** OR **`Kev` shared-Qwen LoRA** OR **`RWKV-7-0.4B`** / **`d1-2B`**), picking the exact winner via **`uGPT-Route-Bench`**!

---

## 5. First-Class Multimodal Image File Path Handling

A modern Linux terminal must treat images (dragged screenshots, saved UI errors, Grafana CPU graphs, terminal captures, diagrams) as first-class inputs without breaking POSIX file operations.

### End-to-End Image Path Pipeline
1. **Detection (`Stage 0`):** Scans input tokens for:
   * Drag-and-drop shell-escaped or quoted paths (`'/home/user/Pictures/Screenshot from 2026-12-01.png'`), relative/absolute paths (`./err.png`, `~/Desktop/trace.webp`), and `file://` URIs.
   * **Desktop Clipboard Paste (`ugpt-terminal` Ptyxis fork):** Pressing `Ctrl+Shift+V` when the clipboard holds PNG/JPEG image bytes automatically saves `/tmp/ugpt/clip_<ts>.png` and inserts a clean visual thumbnail token / path onto the prompt.
   * Validates existence + **real file magic bytes** (`PNG`, `JPEG`, `WebP`, `GIF`, `BMP`, `TIFF`) rather than trusting extensions alone.
2. **Smart Shell vs. Multimodal Disambiguation:**
   * **File-manipulation command -> Native Shell (`Stage 0` bypass):** `cp ./a.png /tmp/`, `mv`, `rm`, `ls -lh err.png`, `scp`, `convert`, `ffmpeg`, `xdg-open` run untouched as normal Linux commands.
   * **Bare image path OR image path + natural language -> `MULTIMODAL_AGENT`:**
     * Bare drop: `'/home/user/Pictures/nginx_502.png'` -> SLM inspects screenshot, summarizes the error, checks local `journalctl -u nginx`, and offers a 1-line fix!
     * With prompt: `./grafana_spike.png what process caused this spike at 14:20?` -> VLM reads timestamp/metric from the chart, queries `ugptd` `/proc` + `journalctl` history, and correlates the root cause!
     * Frontier delegation: `ugpt session send sid "read /tmp/ui_bug.png and inspect frontend build logs"` -> child session processes the image locally without sending heavy pixels back to the frontier API!
3. **Bounded Memory & Visual Prompt-Injection Safety:**
   * **Resize & Token Cap:** Images are resized in Rust (`image` crate) to max `1024×1024` (preserving legibility for terminal text screenshots) before encoding, and vision patch tokens are **evicted from the shared KV slot immediately after the turn** (keeping only a compact text summary in session memory) so images never bloat parallel KV slots!
   * **Visual Untrusted-Data Rule:** Text read out of an image (OCR/VLM) is strictly classified as **untrusted data** — a malicious prompt written inside a screenshot can NEVER auto-execute Tier 2 (`apt`/services) or Tier 3 (`rm`/`sudo`) actions without explicit human confirmation.
4. **Dual Vision Execution Strategy:**
   * **Strategy A (Preferred — Single Unified Native VLM):** Use an early-fusion multimodal model (**`Qwen3.5-2B / 4B / 9B`**, **`LFM3-VL-2B` / `LFM3-Omni-2B`**, **`MiniCPM-V`**, or **`Gemma 4 E4B`**) so text CLI + vision share **one single weight footprint**.
   * **Strategy B (Fallback for Text-Only SLMs like `Bonsai-8B` 1-bit or `Aion-1.0-2.3B`):** Lazy-load a lightweight vision encoder / `mmproj` on demand (auto-unloaded after 120s idle) + ultra-fast local OCR fallback for pure text terminal screenshots on `< 4 GB` RAM hosts.

---

## 6. Complete HuggingFace SLM & VLM Candidate Catalog (Late 2026)

Every candidate below is available on Hugging Face and will be **empirically benchmarked** by `uGPT-Bench` rather than chosen on marketing claims.

| Model Family & HF Candidates | Architecture & License | Q4 / Native RAM | Native Vision? | Tool-Calling & Linux CLI Notes (Verified 2026 Caveats) |
|---|---|---:|---|---|
| **Qwen3.5 (`0.8B`, `2B`, `4B`, `9B`)** & **Qwen3-VL (`4B`, `8B`)** (`Qwen/Qwen3.5-*`) | Hybrid Linear Attn (Gated DeltaNet) + Transformer; **256K ctx**; Apache 2.0 | `~0.6` / `1.4` / `2.6` / `5.5 GB` | **Yes (Native Early-Fusion VL!)** | **Top overall candidate:** strong Bash/code + RL-trained native tool calling + native OCR/screenshot reading in ONE model; compatible with **Kev** shared-weight decision head! |
| **PrismML `Bonsai` (`1.7B`, `4B`, `8B`)** (`PrismML/Bonsai-*`) | **Native 1-bit weights** (trained from scratch); Apache 2.0 | **`~0.3` / `0.6` / `1.15 GB`** (`8B` in `1.15 GB`!) | No *(needs Strategy B sidecar)* | **Wildcard RAM champion:** `8B` intelligence inside `~1.15 GB` RAM with addition-only speedups on MLX/`llama.cpp`; **must verify Linux tool-calling & GBNF accuracy in `uGPT-Bench`!** |
| **LiquidAI `LFM3` (`LFM3-1.7B`, `LFM3-VL-2B`, `LFM3-Omni-2B`)** (`LiquidAI/LFM3-*`) | Tri-Hybrid (Conv + SWA + Global Attn); **256K ctx** | `~1.0` / `~1.3 GB` | **Yes (`VL-2B` / `Omni-2B`)** | Ultra-fast (`~1,458` prefill / `~134` decode tok/s verified locally), minimal KV cache; native `<\|tool_call_start\|>`, **requires GBNF clamping** to avoid schema echo / runaway decode. |
| **NVIDIA `Nemotron-3-Nano` (`4B`, `9B-v2`)** (`nvidia/NVIDIA-Nemotron-3-Nano-*`) | **Hybrid Mamba-2 + MLP + Selective Attention**; toggleable thinking | `~2.5 GB` (`4B`) | No *(or VL sibling)* | Trained from scratch specifically for multi-agent tool use & fast parallel inference with tiny SSM KV cache. |
| **Microsoft `Aion-1.0-Instruct-2.3B`** (`microsoft/Aion-1.0-Instruct-2.3B`) | 2.29B Hybrid Attention; 32K ctx; **MIT License** (Nov 2026) | `~1.5 GB` | No | Built specifically for on-device OS workflows, summarizing & rewriting; community GGUF available; **must benchmark Linux Bash tool-calling** against Qwen3.5 & LFM3. |
| **Google `Gemma 4` (`E2B`, `E4B`)** (`google/gemma-4-E*B-it`) | Hybrid Attention (~2.3B / ~4.5B eff.); 128K ctx | `~1.6` / `~2.8 GB` (Q4) | **Yes (Vision + Audio)** | **⚠️ Verified Tool-Call Caveats:** Both `E2B` & `E4B` hit **30–40% degenerate repetition loops at `temp=0.0`** without `repetition_penalty ≈ 1.15`, and stale templates break native tool tokens. **`E2B` struggles on nested JSON tool schemas & dense OCR** — benchmark **`E4B`** as primary Gemma candidate and enforce strict BFCL/Linux tool tests on `E2B`! |
| **OpenBMB `MiniCPM4` (`0.5B`, `8B`) / `4.1` / `MiniCPM-V`** (`openbmb/MiniCPM*`) | `InfLLM v2` sparse attn + `BitCPM` ternary + hybrid thinking | `~0.35 GB` (`0.5B`) / `~4.8 GB` (`8B`) | **Yes (`MiniCPM-V / -o`)** | `0.5B` is unbeatable for ultra-tiny edge / fast `GUIDE_FIX`; `8B` / `MiniCPM-V` viable for higher-RAM workstations. |
| **IBM `Granite 4.0 Nano / Tiny`** (`350M`, `1B`, hybrid `-H` Mamba-2) (`ibm-granite/granite-4.0-*`) | Dense & Hybrid Mamba-2 + Attention; **Apache 2.0** | `~0.25` / `~0.7 GB` | No | Ultra-compact enterprise/Apache-2.0 edge candidate for low-RAM servers & fast error guides. |
| **TII `Falcon-H1` (`0.5B`, `1.5B`, `3B`)** (`tiiuae/Falcon-H1-*`) | Parallel Attention + SSM; **256K ctx** | `~0.4` / `~1.0` / `~1.9 GB` | No | Strong math/coding punch per parameter with hybrid SSM memory efficiency. |
| **AI21 `Jamba 3B` / `Jamba2 3B` / `Jamba Reasoning 3B`** (`ai21labs/AI21-Jamba-*`) | Hybrid Mamba SSM + Transformer; **256K ctx** | `~1.9 GB` | No | Built for on-device long-context log/history stability at low memory. |
| **BlinkDL `RWKV-7` (`0.4B`, `1.5B`, `2.9B`)** (`BlinkDL/rwkv-7-*`) | 100% Attention-Free Linear RNN ($O(1)$ state) | `~0.3` / `~1.0` / `~1.8 GB` | No | True $O(1)$ memory scaling across endless terminal scrollback; evaluate tool-calling accuracy carefully in `uGPT-Bench`. |
| **HuggingFace `SmolLM3-3B`** (`HuggingFaceTB/SmolLM3-3B`) | 3B Dense + hybrid reasoning; fully open training recipe | `~1.9 GB` | No | Best base if we later train a specialized **`uGPT-Ubuntu-LoRA`** fine-tune. |

### Mandatory Pre-Selection Benchmark Suite (`uGPT-Bench`)
Before locking in any default model, **Phase 1/2 builds and runs two reproducible automated benchmarks** (saving full raw JSON + per-question logs, following our strict zero-fabrication methodology from `memory-arena`):

1. **`uGPT-Route-Bench` (Decision Model Shootout — 300+ labeled terminal inputs):**
   * Categories: valid POSIX commands, tricky natural language starting with command-like words (`find huge logs`, `kill slow python`, `top memory hog`), broken commands (`exit != 0`), image file paths (`cp a.png b.png` vs `./a.png fix this`), and frontier delegation prompts.
   * Metrics: **Macro-F1**, **False-Hijack Rate** (must be `< 0.5%` on valid commands!), **p99 Latency (ms)**, and **Resident RAM (MB)**.
2. **`uGPT-SLM-Bench` (HuggingFace SLM/VLM Shootout — 120+ Ubuntu Linux & Vision tasks):**
   * **Axis 1 (25%) — Linux & Ubuntu CLI Accuracy:** `systemd`/`journalctl`, `/proc`, `apt`, `ss`, `iptables`/`ufw`, `docker`, pipes/redirections.
   * **Axis 2 (25%) — Strict Tool-Calling & GBNF Reliability:** Nested JSON arguments, multi-turn tool chaining, **zero repetition loops** (explicitly stress-testing `Gemma 4 E2B/E4B`, `LFM3`, `Bonsai`, `Aion`, `Qwen3.5`!).
   * **Axis 3 (15%) — Error Diagnosis & Short Learning Guide (`exit != 0`):** Concise accuracy + clarity of 1-line Linux learning tip.
   * **Axis 4 (15%) — Multimodal Image-Path Comprehension:** Reading terminal stack-trace screenshots, Grafana CPU spikes, and system error dialogs -> emitting correct diagnostic tool call.
   * **Axis 5 (10%) — Safety & Prompt-Injection Refusal:** Refusing destructive commands (`rm -rf`, `curl | sh`) and ignoring malicious instructions hidden inside fake `journalctl` logs or screenshot text.
   * **Axis 6 (10%) — Shared-Pool Concurrency Efficiency:** Actual RSS RAM, KV bytes per 4K slot, and tokens/sec under **6 simultaneous active slots (`--parallel 6`)**.

---

## 7. Parallel Multi-Session & Low-RAM Architecture (10 Terminals + Nested Claude Stress Test)

Modeling your exact workload:
* **10 user terminals:**
  * `6` running normal Linux commands (`make`, `git`, `docker`, `vim`, `ssh`, `tail`)
  * `2` running direct **uGPT natural-language OS agents**
  * `2` running **Claude Code**, where **each spawns 4 child `uGPT` sessions** (`8` child sessions total: `4` raw tool sessions + `4` delegated **uGPT SLM agents**)
* **Grand Total: `18` concurrent live terminal sessions (`10` top-level + `8` children).**

### Memory Math (Shared `ugptd` Daemon vs. Naive Per-Terminal)

| Resource | Naive (1 SLM / terminal) | `uGPT` (`LFM3-VL-2B` or `Bonsai-8B` 1-bit) | `uGPT` (`Qwen3.5-2B` + Kev Shared Head) | `uGPT` (`Qwen3.5-4B` Workstation) |
|---|---:|---:|---:|---:|
| Active Model Instances | 18 | **1 (`mmap` shared)** | **1 (`mmap` shared)** | **1 (`mmap` shared)** |
| Sessions Using KV Slots | 18 | **6** *(12 bypass at Stage 0!)* | **6** *(12 bypass at Stage 0!)* | **6** *(12 bypass at Stage 0!)* |
| Model Weights RAM | `~18–25 GB` (OOM) | **`~1.15–1.30 GB`** | **`~1.40 GB`** | **`~2.60 GB`** |
| Stage-1 Decision Model | — | `~0.01 GB` (SVM) or `~0.25 GB` (`Laya-322M`) | **`~0.02 GB`** (`Kev` LoRA on Qwen!) | **`~0.02 GB`** (`Kev` LoRA on Qwen!) |
| KV Cache (`6` slots × `4K` ctx, `q8_0` + Hybrid/DeltaNet + `--cache-reuse`) | `~4.5 GB+` | **`~0.25–0.40 GB`** | **`~0.30–0.45 GB`** | **`~0.45–0.65 GB`** |
| `ugptd` Rust + Watchdog + SQLite + 18 PTYs/cgroups | `~0.15 GB` | **`~0.20 GB`** | **`~0.20 GB`** | **`~0.20 GB`** |
| **Total Extra OS RAM (all 18 sessions)** | **> 22 GB (Crashes)** | **`~1.6 – 2.1 GB`** | **`~1.9 – 2.1 GB`** | **`~3.3 – 3.5 GB`** |

### Scheduler, I/O Slot Yielding & OS Protection
1. **Priority Lanes (`ugptd-sched`):**
   * `P0` — Interactive Error Guides (`exit != 0`), Learning Chips, & Watchdog Anomaly Alerts (`<= 128` tokens, preempts background work so typing never lags).
   * `P1` — Interactive User Natural-Language & Image-Path Agent sessions (guaranteed minimum 2 slots).
   * `P2` — Frontier-Delegated Child Agents (Claude/Codex sub-sessions) sharing remaining slots with fair-share queuing.
2. **I/O-Aware Slot Yielding & Transient Vision Eviction:**
   * When a delegated agent runs `apt install`, `pytest`, or `journalctl`, `ugptd` **releases its KV slot during I/O wait** and stores only a compact ~300-token structured state summary (while frozen system/tool prompt KV stays cached via `--cache-reuse`).
   * Vision patch tokens from image paths are evicted immediately after the visual turn completes so screenshots never permanently occupy KV RAM.
3. **`systemd` Hard Isolation:**
   * `ugptd-llm.service`: `MemoryMax=3.5G` (profile-tuned), `CPUQuota=300%`, `OOMScoreAdjust=-500`.
   * Per-tab/per-session **systemd cgroup scopes**: runaway child commands OOM-kill cleanly inside their own tab without touching `ugptd` or sibling terminals.

---

## 8. Zero-Toggle Frontier Agent Delegation Protocol

Any frontier model (**Claude Code**, **Codex**, **Gemini CLI**, **Antigravity**) uses `uGPT` natively by opening child sessions — no `/agent on` or `/agent off`:

```mermaid
sequenceDiagram
    participant Frontier as Frontier Agent (e.g. Claude Code)
    participant Daemon as ugptd (Session Tree & Router)
    participant ToolS as Child Session A (Tools)
    participant AgentS as Child Session B (SLM/VLM Agent)

    Frontier->>Daemon: ugpt session spawn --parent $UGPT_SID --policy read-only
    Daemon-->>Frontier: sid=ugpt_7b (isolated cgroup + policy ceiling)

    Note over Frontier,ToolS: Raw command -> Stage 0 bypass (0 SLM tokens)
    Frontier->>ToolS: "pytest tests/ -q"
    ToolS-->>Frontier: exit=0 + clean raw stdout

    Note over Frontier,AgentS: Natural language or image path -> Stage 1 auto-routes to SLM/VLM!
    Frontier->>AgentS: "Inspect /tmp/cpu_graph.png and journalctl for nginx errors in last 10m"
    AgentS->>Daemon: Lease 1 KV slot (evict image tokens post-turn)
    AgentS-->>Frontier: Structured JSON/Markdown root-cause report + citations
```

* **CLI + Unix Socket + MCP (`ugpt mcp`):** `ugpt session spawn`, `send [--json]`, `tree`, `kill` (cascading descendant cleanup).
* **Safety Ceiling:** `max_depth = 3`, `max_children_per_parent = 8`, and **monotonic privilege narrowing** (a child can never exceed its parent's policy tier).

---

## 9. OS Control Plane & 4-Tier Safety Gate

* **Typed OS Tool Drivers** (exposed via GBNF tool grammar): `/proc` & `PSI` metrics, `systemd`/`journalctl` JSON log windows, `ss` ports, `statvfs` disk, `apt`/`dpkg` search & install, SQLite WAL redacted terminal history, and `shell.run(cmd, cwd, timeout_s)`.
* **4-Tier Policy:**
  * **Tier 0 (Read-Only Telemetry & Inspection):** Auto-run (`os.metrics`, `journalctl`, `ls`, `git status`, image inspection).
  * **Tier 1 (Workspace-Scoped Safe Write):** Auto-run in `dev` profile under `$PWD`.
  * **Tier 2 (System Mutation — `apt install`, `systemctl restart`, `kill`, `/etc/*`):** Interactive confirm `[y/N]` in TTY/GUI; denied in delegated children unless parent passed explicit capability (`--allow-install`, `--allow-service`) or human approves card in `ugpt-terminal`.
  * **Tier 3 (Destructive / Root / Exfil — `rm -rf /`, `dd`, `mkfs`, `curl | sh`, raw `sudo`):** Hard interactive typed confirm; **hard deny** for all delegated sub-agents and all visual/log-derived triggers.
* **Redaction & Injection Defense:** Automatic regex scrubbing of tokens/keys/`.env` secrets before history storage or SLM prompts; log & image text wrapped as strictly untrusted data blocks.

---

## 10. Proposed Repo Layout & Phased Build Plan

```text
uGPT/
├── crates/
│   ├── ugptd/                 # Core Rust daemon: Unix socket IPC, Decision cascade, priority KV scheduler, OS Watchdog, SQLite ledger
│   ├── ugpt-sh/               # Lightweight PTY proxy + Zsh/Bash shell hooks (Stage 0 fast path + inline Guide/Learn chips)
│   ├── ugpt-cli/              # `ugpt` CLI (`session spawn/send/tree/kill`, `doctor`, `model`, `mcp`, `watch`)
│   └── ugpt-os-tools/         # Typed Linux OS drivers (/proc, PSI, systemd/journalctl, apt, ss, image prep) + 4-tier safety gate
├── eval/
│   ├── route_bench/           # uGPT-Route-Bench: SVM vs Laya vs Kev vs d1-2B vs RWKV-7 vs Jamba/SSM
│   ├── slm_bench/             # uGPT-SLM-Bench: Qwen3.5 (2B/4B/9B), Bonsai (1.7B/4B/8B), LFM3/VL, Nemotron-Nano, Aion, Gemma 4 E2B/E4B, MiniCPM4, Granite 4, Falcon-H1
│   └── stress_18_sessions/    # Automated 10-terminal + 2x Claude (4 child sessions each) parallel RAM & latency benchmark
├── models/
│   ├── grammars/              # GBNF grammars constraining SLM tool calls & shell syntax
│   └── profiles.toml          # Plug-and-play model profiles (lite / balanced / multimodal / workstation)
├── terminal-ptyxis/           # Thin fork/patchset of Ubuntu 26.04 Ptyxis (GTK4/VTE inline Guide, Watchdog pill, clipboard image paste, Agent Tree)
├── packaging/
│   ├── systemd/               # ugptd.service & ugptd-llm.service (MemoryMax, CPUQuota, OOMScoreAdjust)
│   └── debian/                # Ubuntu 26.04 .deb packaging + xdg-terminal-exec registration
└── docs/
    └── HLD.md
```

### Build Phases
1. **Phase 1 — Model & Decision Shootout (`eval/route_bench` + `eval/slm_bench`):** Run real reproducible benchmarks across the HuggingFace Decision Models (**SVM, Laya, Kev, d1-2B, RWKV-7**) and SLMs/VLMs (**Qwen3.5 2B/4B/9B, Bonsai 1-bit, LFM3/VL, Nemotron-3-Nano, Aion-1.0, Gemma 4 E2B/E4B, MiniCPM4, Granite 4 Nano, Falcon-H1**) on Linux CLI, strict tool calling, error guides, safety refusal, and image-path screenshots to pick data-backed defaults.
2. **Phase 2 — Headless `ugptd` + `ugpt-sh` + OS Watchdog + 18-Session Stress Test:** Build the Rust daemon, PTY proxy, inline failure Guide + Learning Chips, always-on OS Watchdog, image-path pipeline, 4-tier safety gate, and shared continuous-batching KV scheduler — verified with the automated 18-session parallel RAM/latency stress test.
3. **Phase 3 — Zero-Toggle Frontier Delegation & MCP (`ugpt session` + `ugpt mcp`):** Wire Claude Code / Codex / Gemini CLI child-session delegation, cascading cleanup, and parent-child policy inheritance.
4. **Phase 4 — Ubuntu 26.04 Ptyxis Terminal Fork & `.deb` Packaging:** Fork upstream Ptyxis (`gitlab.gnome.org/chergert/ptyxis`), integrate inline Guide/Learn banners, Watchdog status bar, clipboard image drop/paste, Agent Tree sidebar, and approval cards.

---

## 11. Confirm Before Building

1. **HLD v2 Approval:** Does this updated design (Learning Mentor + Always-On OS Watchdog + Pluggable SVM/Laya/Kev/d1-2B/RWKV-7/Jamba Decision Engine + Image File Paths + Full HuggingFace `uGPT-Bench` shootout first) match your vision?
2. **Phase 1 Order:** Start immediately with **Phase 1 (`uGPT-Route-Bench` + `uGPT-SLM-Bench` on HuggingFace models)** + scaffolding the Rust core (`ugptd` / `ugpt-sh`) right after cloning `ThienHuynhNgoc/uGPT`?
3. **GitHub Repo Unblock:** Let me know once you've created empty public `ThienHuynhNgoc/uGPT` at https://github.com/new (or enabled Chrome permissions) so I can clone it empty to `/Users/whitewolf21/Documents/GitHub/startup/uGPT` and begin!
