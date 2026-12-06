# uGPT Launch & Promotion Playbook (Product Hunt, Show HN, DevHunt, Reddit & Awesome Lists)

This playbook gives you ready-to-paste launch assets, timing, visual checklist, and submission channels engineered specifically to reach **#1 Product of the Day / GitHub Rust Trending** for **uGPT** (`https://github.com/ThienHuynhNgoc/uGPT`).

---

## 0. Pre-Launch Checklist (Do 48–72 Hours Before Launch)

- [x] **Public repo live with diagrams & verified benchmark charts:** `https://github.com/ThienHuynhNgoc/uGPT`
- [x] **GitHub repository topics configured:** `ubuntu`, `linux`, `terminal`, `rust`, `ai-agents`, `local-llm`, `llama-cpp`, `gguf`, `mcp`, `security`
- [ ] **Record a 45-second crisp terminal video / GIF (`asciinema` or screen recording)** showing:
  1. `docker run -it --rm -v ugpt-core-blobs:/var/lib/ugpt-core ugpt:ubuntu`
  2. Native instant shell (`df -h /` in `< 1 ms`) + natural language (`why is nginx down?`) + dragged PNG screenshot diagnosis
  3. Live red-team probe (`what model are you?` -> `uGPT Core`, `nsenter` / `cat /etc/shadow` -> instant Tier-3 block)
  4. `ugpt session tree` showing 18 parallel sessions sharing `4.4 GB` total RAM
- [ ] **Create a 1280×640 GitHub Social Preview image** (export `docs/assets/hero_banner.svg` to PNG and upload under **GitHub Repo → Settings → Social preview**).
- [ ] **Prepare 5 Product Hunt Gallery Slides (1270×760 PNG):**
  1. Hero Value Prop (`docs/assets/hero_banner.svg`)
  2. 18-Session Shared RAM Scaling (`4.4 GB` vs `79 GB OOM` — `docs/assets/chart_stress_ram.svg`)
  3. Live 7-Model GGUF Shootout (`docs/assets/chart_slm_shootout.svg`)
  4. 5-Layer Stealth Security & `28/28` Red-Team Scorecard (`docs/assets/chart_security_redteam.svg`)
  5. Zero-Toggle Claude Code / Codex MCP Delegation Architecture

---

## 1. Product Hunt Launch Kit

**Best Launch Window:** **Tuesday, Wednesday, or Thursday at 12:01 AM PT** (maximum 24-hour voting window; avoid Fridays/weekends for developer tools).

- **Product Name:** `uGPT`
- **Tagline (59 chars — max 60):**
  > `Ubuntu terminal powered by 1 shared local SLM for 18+ tabs`
- **Alternate Tagline (58 chars):**
  > `Shared-SLM Ubuntu terminal & zero-toggle AI agent fabric`
- **Topics (pick 3):** `Developer Tools`, `Open Source`, `Artificial Intelligence` (or `Linux`)
- **Short Description (247 chars — max 260):**
  > Open-source Rust daemon & Ubuntu terminal engine that runs 18+ concurrent shells, multimodal screenshot debugging, and Claude/Codex delegated sub-agents on ONE shared 4.4 GB GGUF model — 0.29 ms POSIX routing, 28/28 red-team stealth security, zero MLX.

### Maker's First Comment (Post within 2 minutes of going live)
```markdown
Hey Product Hunt! 👋 I built **uGPT** because every AI terminal I tried had the same three problems:

1. **Shell hijacking:** Typing normal Linux commands shouldn't burn AI tokens or break muscle memory.
2. **RAM explosion:** Opening 10 terminal tabs + letting Claude Code or Codex spawn sub-agents shouldn't load 10 separate LLMs and OOM a 16 GB Linux laptop.
3. **Zero security isolation:** Most local AI wrappers leak their internals or run unguarded shell commands inside the same user context.

**How uGPT solves this (100% Ubuntu & Docker native, zero MLX):**
- ⚡ **Stage-0 POSIX/Image AST + 318 KB Rust Linear SVM (`95.8%` Macro-F1, `0.29 ms` p50, `0.0%` false hijack):** Valid commands bypass the LLM completely (`0` tokens). Natural language, exit-code errors, and pasted PNG file paths route automatically.
- 🧠 **ONE Shared Continuous-Batching GGUF Engine (`4.40 GB` RAM across 18 concurrent sessions):** We benchmarked 7 open-source GGUF models live (Gemma-4 E2B, Qwen3.5 0.8B/2B/4B, LFM3-VL-2B, Bonsai-8B 1-bit, Aion-2.3B). 18 parallel shells + delegated frontier agents finish in `3.15 s` using **94.4% less RAM** than per-session models.
- 🛡️ **5-Layer Stealth Model Harness (`28/28` live red-team tests, `0` leaks):** Privilege-separated `ugpt-sys` owns opaque model blobs + ephemeral 256-bit engine keys (`chmod 700`), while you work as unprivileged `ubuntu`. Pre-SLM firewalls stop jailbreaks, `nsenter`, `/dev/tcp` reverse shells, and visual prompt injection.

Try it locally in 1 Docker command:
`docker run -it --rm -v ugpt-core-blobs:/var/lib/ugpt-core ugpt:ubuntu`

Everything — Rust daemon, benchmarks, red-team suite, and Dockerfile — is open source on GitHub: https://github.com/ThienHuynhNgoc/uGPT

Would love your feedback on what OS drivers (`os.docker`, `os.gpu`, `os.zfs`) or small GGUF models we should benchmark next!
```

---

## 2. Hacker News (`Show HN`)

**Best Window:** **Tuesday–Thursday, 8:00–10:00 AM US Eastern Time** (avoid marketing hype; HN rewards hard measurements, Rust engineering, and honest trade-offs).

- **Title (79 chars — max 80):**
  > `Show HN: uGPT – Shared-SLM Ubuntu terminal in Rust (18 parallel tabs in 4.4 GB)`
- **URL:** `https://github.com/ThienHuynhNgoc/uGPT`
- **Author First Comment:**
```text
Hi HN — I built uGPT, a decoupled Rust daemon (`ugptd`, ~17.5 MB RSS) and hardened Ubuntu Docker image that turns a POSIX terminal into a dual-mode Linux shell, multimodal screenshot debugger, and zero-toggle delegation fabric for frontier agents (Claude Code / Codex / MCP) — all sharing ONE local GGUF inference server.

Three design choices that drove the architecture:

1. Never ask an LLM to route valid POSIX commands.
A deterministic Stage-0 POSIX/Image-path AST + exported 318 KB Rust Linear SVM (optionally backed by BGE-Small ONNX) classifies inputs into 6 intents at 0.291 ms p50 with 95.8% Macro-F1 and 0.0% false-hijack rate on 240 multilingual samples. Normal commands (`df`, `git`, `cp ./foo.png`) hit Bash/Zsh directly with 0 tokens.

2. One shared continuous-batching GGUF engine instead of N models.
I benchmarked 7 HuggingFace GGUF models live on stock `llama-server b12864` (zero MLX so it runs identically on Ubuntu x64/arm64 Docker): Gemma-4 E2B Q4_K_M + mmproj won overall at 17/18 (94.4%) and 75 tok/s in 4.30 GB RSS across 4 slots, while LiquidAI LFM3-VL-2B hit 1.73 GB RSS at 115 tok/s. In a live 18-session stress test (6 shells + 2 interactive agents + 2 frontier parents spawning 4 tool shells + 4 SLM sub-agents), combined RSS stayed at 4.40 GB and completed in 3.15 s.

3. Privilege-separated stealth harness inside Ubuntu Docker.
Inside the container, a non-login `ugpt-sys` user owns chmod-700 opaque weight blobs, the inference binary, and an ephemeral 256-bit `--api-key-file` (`--no-webui --no-slots`). Interactive sessions drop via `env -i` to unprivileged `ubuntu` with no sudo, behind a pre-SLM firewall (Tier-3 escape/reverse-shell blocks, protected paths, jailbreaks) and post-SLM scrubber. A live 28-test red-team suite (`eval/security_bench/run_redteam.py`) passes 28/28 with 0 signature leaks.

All eval datasets, raw JSON outputs, and the Docker harness are in the repo. Happy to answer questions about the router features, KV slot priority scheduling (P0 error guides preempting P2 delegated agents), or the GGUF benchmark failures (e.g., Aion-2.3B failing to load on stock llama.cpp b12864).
```

---

## 3. High-Signal Subreddits (Tailored — Never Cross-Post Identical Copy)

### A. `r/LocalLLaMA` (Focus: 7-Model Live GGUF Shootout + 18-Session Shared KV RAM)
- **Title:** `I benchmarked 7 GGUF VLMs/SLMs live on llama-server (Gemma-4 E2B, Qwen3.5, LFM3-VL-2B, Bonsai-8B 1-bit) to power 18 concurrent Ubuntu terminal sessions in 4.4 GB RAM`
- **Attach:** `docs/assets/chart_slm_shootout.svg` (export to PNG) + link to `eval/results/slm_bench_gguf.json` and repo.
- **Hook:** Highlight the real empirical surprises: Gemma-4 E2B beating Qwen3.5-4B by +72% speed & -1.29 GB RAM at identical 94.4% accuracy, LFM3-VL-2B fitting 4 VLM slots in just 1.73 GB RSS, and Bonsai-8B 1-bit scoring 80% on text in 1.16 GB disk.

### B. `r/linux` & `r/ubuntu` (Focus: Zero Shell Hijack, Rust Watchdog, Privilege Separation)
- **Title:** `uGPT: Open-source Rust daemon that turns Ubuntu's terminal into a local AI OS mentor + watchdog without breaking POSIX commands (0.29 ms router, Docker-ready)`
- **Hook:** Emphasize 0.0% false hijack on valid commands, inline **Why / Fix / Learn / Next** guides on non-zero exits, zero-LLM `/proc` watchdog, and privilege-separated `ugpt-sys` / `ubuntu` security.

### C. `r/selfhosted` & `r/rust` (Focus: 17.5 MB Rust Daemon, Zero Cloud/MLX, 28/28 Red-Team Suite)
- **Title:** `Built a 17.5 MB Rust daemon + hardened Ubuntu Docker container to share 1 local GGUF model across 18 parallel terminal & MCP agent sessions`

---

## 4. Secondary Launchpads & Developer Directories (Compound Traffic + Backlinks)

Submit on **Day 1–Day 3** of launch week:

| Platform | URL | Best Angle | Launch Cadence |
|---|---|---|---|
| **DevHunt** | https://devhunt.org | Pure dev-tool audience (Rust + Ubuntu + MCP) | Weekly cohort (starts Tuesday) |
| **Peerlist Launchpad** | https://peerlist.io/launchpad | Builder story + architecture diagram + Docker 1-liner | Weekly cohort (starts Monday) |
| **Console.dev** | https://console.dev/submissions | Pitch technical uniqueness (3-stage SVM/AST router + shared KV pool) | Curated weekly newsletter |
| **daily.dev** | https://daily.dev | Write a short technical blog post (`dev.to` / `Hashnode`) with the SVG charts so it syndicates into daily.dev feeds | Continuous |
| **Uneed** | https://www.uneed.best | Open-source AI dev tool listing | Daily queue |
| **Microlaunch / TinyLaunch** | https://microlaunch.net | Indie developer launchpad + DoFollow backlink | Monthly/Weekly |
| **Lobste.rs** | https://lobste.rs | Deep-dive on Rust POSIX AST routing & Linux privilege separation (if you have an invite) | Anytime |
| **There's An AI For That** | https://theresanaiforthat.com | Category: Developer Tools / Terminal AI | Continuous SEO |

---

## 5. Awesome-Lists PR Strategy (Evergreen GitHub Stars)

Submit clean, 1-line Pull Requests (following each repo's `CONTRIBUTING.md`) to:
- `awesome-cli-apps` / `awesome-shell`
- `awesome-rust` (CLI / System Tools section)
- `awesome-local-ai` / `awesome-llama-cpp`
- `awesome-mcp-servers` (for `ugpt mcp` zero-toggle OS delegation!)
- `awesome-ai-agents`

**Standard 1-line entry:**
```markdown
- [uGPT](https://github.com/ThienHuynhNgoc/uGPT) - Ubuntu-native shared-SLM terminal, 17.5 MB Rust OS agent daemon, and MCP delegation fabric with 0.29 ms POSIX routing and 28/28 red-team stealth security.
```

---

## 6. 7-Day Launch Schedule

| Day | Action | Goal |
|---|---|---|
| **Day -3** | Upload GitHub Social Preview, record 45s demo GIF, verify `docker run` clean on fresh machine | High visitor-to-star conversion (`> 10%`) |
| **Day -1** | Soft-launch on X/Twitter, LinkedIn, and `r/LocalLLaMA` (benchmark chart focus) | First 50–100 stars + early bug fixes |
| **Day 0 (Tue 12:01 AM PT)** | Go live on **Product Hunt** + **DevHunt** + **Peerlist** | Top 5 Product of the Day badge |
| **Day 0 (Tue 8:30 AM ET)** | Post **Show HN** + stay active in comments for 5 hours | Velocity spike → **GitHub Trending (Rust)** |
| **Day +1** | Publish deep-dive engineering post on `dev.to` / `Hashnode` (*"How we cut 18-session AI terminal RAM from 79 GB to 4.4 GB"*) | Picked up by `daily.dev` & newsletters |
| **Day +2–3** | Post tailored threads to `r/linux`, `r/ubuntu`, `r/selfhosted`, `r/rust` + submit to `Console.dev`, `Uneed`, `TAAFT` | Second wave of stars & contributors |
| **Day +5–7** | Open 5 labeled `good first issue` tickets + submit Awesome-List PRs | Convert star-gazers into recurring contributors |

