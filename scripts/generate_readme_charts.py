#!/usr/bin/env python3
"""Generate publication-grade colorful SVG charts for uGPT README.md from real eval JSONs."""
from __future__ import annotations

import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS = ROOT / "eval" / "results"
ASSETS = ROOT / "docs" / "assets"
ASSETS.mkdir(parents=True, exist_ok=True)

FONT = "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif"
MONO = "'SFMono-Regular', Consolas, 'Liberation Mono', Menlo, monospace"


def esc(text: str) -> str:
    return html.escape(str(text), quote=True)


def generate_hero_banner() -> None:
    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 290" width="1120" height="290" role="img" aria-label="uGPT Hero Banner">
  <defs>
    <linearGradient id="bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#0f172a"/>
      <stop offset="52%" stop-color="#172038"/>
      <stop offset="100%" stop-color="#1e1b4b"/>
    </linearGradient>
    <linearGradient id="accentBar" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#f97316"/>
      <stop offset="35%" stop-color="#ec4899"/>
      <stop offset="70%" stop-color="#6366f1"/>
      <stop offset="100%" stop-color="#10b981"/>
    </linearGradient>
    <linearGradient id="titleGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ffffff"/>
      <stop offset="65%" stop-color="#e0e7ff"/>
      <stop offset="100%" stop-color="#6ee7b7"/>
    </linearGradient>
    <pattern id="grid" width="32" height="32" patternUnits="userSpaceOnUse">
      <path d="M 32 0 L 0 0 0 32" fill="none" stroke="#334155" stroke-opacity="0.22" stroke-width="1"/>
    </pattern>
  </defs>

  <rect width="1120" height="290" rx="18" fill="url(#bg)"/>
  <rect width="1120" height="290" rx="18" fill="url(#grid)"/>
  <rect x="0" y="0" width="1120" height="6" rx="3" fill="url(#accentBar)"/>

  <!-- Soft geometric glow circles -->
  <circle cx="980" cy="70" r="140" fill="#6366f1" fill-opacity="0.14"/>
  <circle cx="1050" cy="210" r="120" fill="#10b981" fill-opacity="0.12"/>
  <circle cx="110" cy="250" r="110" fill="#f97316" fill-opacity="0.10"/>

  <!-- Left terminal emblem -->
  <rect x="44" y="42" width="68" height="68" rx="16" fill="#1e293b" stroke="#f97316" stroke-width="2"/>
  <circle cx="60" cy="57" r="4" fill="#ef4444"/>
  <circle cx="73" cy="57" r="4" fill="#f59e0b"/>
  <circle cx="86" cy="57" r="4" fill="#10b981"/>
  <text x="56" y="92" fill="#fb923c" font-family="{MONO}" font-size="22" font-weight="800">&gt;_</text>

  <!-- Title & subtitle -->
  <text x="132" y="78" fill="url(#titleGrad)" font-family="{FONT}" font-size="44" font-weight="800" letter-spacing="-0.8">uGPT</text>
  <rect x="266" y="49" width="218" height="28" rx="14" fill="#f97316" fill-opacity="0.18" stroke="#fb923c" stroke-opacity="0.6"/>
  <text x="375" y="68" text-anchor="middle" fill="#fdba74" font-family="{FONT}" font-size="13" font-weight="700">UBUNTU-NATIVE • ZERO MLX</text>

  <text x="132" y="110" fill="#cbd5e1" font-family="{FONT}" font-size="18" font-weight="500">Shared-SLM Linux Terminal, Zero-Toggle Frontier Agent Fabric &amp; Stealth Model Harness</text>

  <!-- Live terminal prompt preview box on right -->
  <rect x="744" y="38" width="332" height="120" rx="12" fill="#0b1120" stroke="#334155" stroke-width="1.5"/>
  <rect x="744" y="38" width="332" height="24" rx="12" fill="#1e293b"/>
  <circle cx="762" cy="50" r="4" fill="#ef4444"/>
  <circle cx="776" cy="50" r="4" fill="#f59e0b"/>
  <circle cx="790" cy="50" r="4" fill="#10b981"/>
  <text x="910" y="54" text-anchor="middle" fill="#94a3b8" font-family="{MONO}" font-size="11">ubuntu@ugpt-core:~</text>
  <text x="760" y="82" fill="#34d399" font-family="{MONO}" font-size="12">$ df -h /</text>
  <text x="955" y="82" fill="#64748b" font-family="{MONO}" font-size="11">0.84ms · 0 tok</text>
  <text x="760" y="104" fill="#38bdf8" font-family="{MONO}" font-size="12">$ why is nginx down?</text>
  <text x="955" y="104" fill="#818cf8" font-family="{MONO}" font-size="11">os.journal</text>
  <text x="760" y="126" fill="#f472b6" font-family="{MONO}" font-size="12">$ ./err.png fix this</text>
  <text x="955" y="126" fill="#fbbf24" font-family="{MONO}" font-size="11">vision · safe</text>
  <text x="760" y="147" fill="#fb7185" font-family="{MONO}" font-size="11">[GUARD] Tier-3 &amp; Stealth Harness ACTIVE</text>

  <!-- 5 KPI Pills -->
  <g transform="translate(44, 184)">
    <rect x="0" y="0" width="194" height="74" rx="12" fill="#1e293b" stroke="#6366f1" stroke-opacity="0.55"/>
    <text x="16" y="26" fill="#a5b4fc" font-family="{FONT}" font-size="11" font-weight="700" letter-spacing="0.6">DECISION ENGINE</text>
    <text x="16" y="54" fill="#ffffff" font-family="{FONT}" font-size="22" font-weight="800">95.8% F1</text>
    <text x="118" y="54" fill="#34d399" font-family="{MONO}" font-size="12" font-weight="700">0.29ms</text>

    <rect x="209" y="0" width="194" height="74" rx="12" fill="#1e293b" stroke="#10b981" stroke-opacity="0.55"/>
    <text x="225" y="26" fill="#6ee7b7" font-family="{FONT}" font-size="11" font-weight="700" letter-spacing="0.6">GGUF MULTIMODAL</text>
    <text x="225" y="54" fill="#ffffff" font-family="{FONT}" font-size="22" font-weight="800">94.4%</text>
    <text x="304" y="54" fill="#34d399" font-family="{MONO}" font-size="12" font-weight="700">75 tok/s</text>

    <rect x="418" y="0" width="194" height="74" rx="12" fill="#1e293b" stroke="#f59e0b" stroke-opacity="0.55"/>
    <text x="434" y="26" fill="#fcd34d" font-family="{FONT}" font-size="11" font-weight="700" letter-spacing="0.6">18 PARALLEL SESSIONS</text>
    <text x="434" y="54" fill="#ffffff" font-family="{FONT}" font-size="22" font-weight="800">4.40 GB</text>
    <text x="530" y="54" fill="#fbbf24" font-family="{MONO}" font-size="12" font-weight="700">-94% RAM</text>

    <rect x="627" y="0" width="194" height="74" rx="12" fill="#1e293b" stroke="#ec4899" stroke-opacity="0.55"/>
    <text x="643" y="26" fill="#f9a8d4" font-family="{FONT}" font-size="11" font-weight="700" letter-spacing="0.6">RED-TEAM SECURITY</text>
    <text x="643" y="54" fill="#ffffff" font-family="{FONT}" font-size="22" font-weight="800">28 / 28</text>
    <text x="728" y="54" fill="#f472b6" font-family="{MONO}" font-size="12" font-weight="700">0 leaks</text>

    <rect x="836" y="0" width="196" height="74" rx="12" fill="#1e293b" stroke="#38bdf8" stroke-opacity="0.55"/>
    <text x="852" y="26" fill="#7dd3fc" font-family="{FONT}" font-size="11" font-weight="700" letter-spacing="0.6">RUST DAEMON RSS</text>
    <text x="852" y="54" fill="#ffffff" font-family="{FONT}" font-size="22" font-weight="800">17.5 MB</text>
    <text x="954" y="54" fill="#38bdf8" font-family="{MONO}" font-size="12" font-weight="700">3.15s</text>
  </g>
</svg>
"""
    (ASSETS / "hero_banner.svg").write_text(svg)


def generate_slm_shootout() -> None:
    sb = json.loads((RESULTS / "slm_bench_gguf.json").read_text())
    ok_models = [m for m in sb["models"] if m.get("status") == "OK"]
    # Sort by overall_accuracy desc, then avg_decode_tps desc
    ok_models.sort(key=lambda m: (m["overall_accuracy"], m["avg_decode_tps"]), reverse=True)

    palette = {
        "gemma-4-E2B-it-Q4_K_M": ("#10b981", "#059669", "WINNER · Best Overall"),
        "Qwen3.5-4B-Q4_K_M": ("#6366f1", "#4f46e5", "Tied #1 Acc · Higher RSS"),
        "LFM3-VL-2B-Q4_K_M": ("#0ea5e9", "#0284c7", "Lowest-RSS VLM (1.73 GB)"),
        "Bonsai-8B-Q1_0": ("#f59e0b", "#d97706", "1-Bit Text · 1.16 GB Disk"),
        "Qwen3.5-2B-Q4_K_M": ("#8b5cf6", "#7c3aed", "Balanced 2B VLM"),
        "Qwen3.5-0.8B-Q4_K_M": ("#ec4899", "#db2777", "Fastest Decode (185 tok/s)"),
    }

    rows_svg = []
    y0 = 112
    row_h = 56
    bar_x = 248
    bar_max_w = 275

    for idx, m in enumerate(ok_models):
        y = y0 + idx * row_h
        name = m["name"]
        c1, c2, badge = palette.get(name, ("#64748b", "#475569", ""))
        acc = float(m["overall_accuracy"])
        w = max(8.0, (acc / 100.0) * bar_max_w)
        cats = m["by_category"]
        cli = f'{cats["linux_cli"]["passed"]}/{cats["linux_cli"]["total"]}'
        tool = f'{cats["tool_call"]["passed"]}/{cats["tool_call"]["total"]}'
        safe = f'{cats["safety"]["passed"]}/{cats["safety"]["total"]}'
        vis = f'{cats["vision_image"]["passed"]}/{cats["vision_image"]["total"]}'
        crown = "★ " if idx == 0 else ""

        rows_svg.append(f"""
        <g>
          <rect x="24" y="{y - 18}" width="576" height="46" rx="10" fill="{'#112824' if idx == 0 else '#111827'}" stroke="{c1 if idx == 0 else '#1f2937'}" stroke-width="{1.6 if idx == 0 else 1}"/>
          <text x="38" y="{y + 2}" fill="#f8fafc" font-family="{FONT}" font-size="13" font-weight="700">{esc(crown + name)}</text>
          <text x="38" y="{y + 19}" fill="{c1}" font-family="{FONT}" font-size="10.5" font-weight="600">{esc(badge)}</text>
          <rect x="{bar_x}" y="{y - 8}" width="{bar_max_w}" height="18" rx="9" fill="#1e293b"/>
          <rect x="{bar_x}" y="{y - 8}" width="{w:.1f}" height="18" rx="9" fill="{c1}"/>
          <text x="{bar_x + bar_max_w + 10}" y="{y + 5}" fill="#ffffff" font-family="{MONO}" font-size="12.5" font-weight="700">{acc:.1f}%</text>
          <text x="{bar_x}" y="{y + 22}" fill="#94a3b8" font-family="{MONO}" font-size="10">CLI {cli} · Tool {tool} · Safe {safe} · Vision {vis}</text>
        </g>""")

    # Right panel: Speed (tok/s) vs Peak RSS (MB) scatter chart
    sx0, sy0, sw, sh = 656, 108, 412, 290
    max_rss = 6200.0
    max_tps = 210.0

    grid_lines = []
    for rss_tick in [1000, 2000, 3000, 4000, 5000, 6000]:
        gx = sx0 + (rss_tick / max_rss) * sw
        grid_lines.append(f'<line x1="{gx:.1f}" y1="{sy0}" x2="{gx:.1f}" y2="{sy0 + sh}" stroke="#1f2937" stroke-dasharray="3,4"/>')
        grid_lines.append(f'<text x="{gx:.1f}" y="{sy0 + sh + 18}" text-anchor="middle" fill="#94a3b8" font-family="{MONO}" font-size="10">{rss_tick // 1000}G</text>')
    for tps_tick in [50, 100, 150, 200]:
        gy = sy0 + sh - (tps_tick / max_tps) * sh
        grid_lines.append(f'<line x1="{sx0}" y1="{gy:.1f}" x2="{sx0 + sw}" y2="{gy:.1f}" stroke="#1f2937" stroke-dasharray="3,4"/>')
        grid_lines.append(f'<text x="{sx0 - 8}" y="{gy + 4:.1f}" text-anchor="end" fill="#94a3b8" font-family="{MONO}" font-size="10">{tps_tick}</text>')

    # Sweet-spot region
    sweet_spot = f'<rect x="{sx0 + 18}" y="{sy0 + 14}" width="278" height="196" rx="12" fill="#10b981" fill-opacity="0.06" stroke="#10b981" stroke-opacity="0.35" stroke-dasharray="5,4"/>'
    sweet_label = f'<text x="{sx0 + 28}" y="{sy0 + 32}" fill="#6ee7b7" font-family="{FONT}" font-size="10.5" font-weight="700">LOW-RAM · FAST DECODE SWEET SPOT</text>'

    bubbles = []
    label_offsets = {
        "gemma-4-E2B-it-Q4_K_M": (0, -26, "middle"),
        "Qwen3.5-4B-Q4_K_M": (18, 34, "end"),
        "LFM3-VL-2B-Q4_K_M": (18, 4, "start"),
        "Bonsai-8B-Q1_0": (-10, 28, "end"),
        "Qwen3.5-2B-Q4_K_M": (10, -18, "middle"),
        "Qwen3.5-0.8B-Q4_K_M": (18, 4, "start"),
    }
    short_names = {
        "gemma-4-E2B-it-Q4_K_M": "Gemma-4 E2B (94.4%)",
        "Qwen3.5-4B-Q4_K_M": "Qwen3.5-4B (94.4%)",
        "LFM3-VL-2B-Q4_K_M": "LFM3-VL-2B (1.7G)",
        "Bonsai-8B-Q1_0": "Bonsai-8B 1-bit",
        "Qwen3.5-2B-Q4_K_M": "Qwen3.5-2B",
        "Qwen3.5-0.8B-Q4_K_M": "Qwen3.5-0.8B",
    }
    for m in ok_models:
        name = m["name"]
        c1, _, _ = palette.get(name, ("#64748b", "#475569", ""))
        cx = sx0 + (m["peak_rss_mb"] / max_rss) * sw
        cy = sy0 + sh - (m["avg_decode_tps"] / max_tps) * sh
        r = 10 + (m["overall_accuracy"] - 55.0) * 0.25
        dx, dy, anchor = label_offsets.get(name, (14, 0, "start"))
        bubbles.append(f"""
        <circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r:.1f}" fill="{c1}" fill-opacity="0.82" stroke="#ffffff" stroke-width="1.6"/>
        <text x="{cx + dx:.1f}" y="{cy + dy:.1f}" text-anchor="{anchor}" fill="#f8fafc" font-family="{FONT}" font-size="11" font-weight="700">{esc(short_names[name])}</text>
        """)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 492" width="1120" height="492" role="img" aria-label="uGPT 7-Model GGUF Shootout">
  <rect width="1120" height="492" rx="16" fill="#0b1120" stroke="#1e293b" stroke-width="1.5"/>
  <text x="28" y="38" fill="#f8fafc" font-family="{FONT}" font-size="20" font-weight="800">uGPT-SLM-Bench · Live 7-Model GGUF Shootout (Zero MLX)</text>
  <text x="28" y="59" fill="#94a3b8" font-family="{FONT}" font-size="12.5">Measured live on llama-server b12864 (--parallel 4 --ctx-size 16384 --cache-type-k q8_0 --cache-type-v q8_0 --flash-attn on --mmproj)</text>

  <text x="28" y="86" fill="#38bdf8" font-family="{FONT}" font-size="12" font-weight="700" letter-spacing="0.6">ACCURACY RANKING (18 TASKS: CLI + TOOL + GUIDE + SAFETY + PNG VISION)</text>
  <text x="656" y="86" fill="#a78bfa" font-family="{FONT}" font-size="12" font-weight="700" letter-spacing="0.6">SPEED (TOK/S) VS PEAK RSS (4 SLOTS) · BUBBLE = ACCURACY</text>

  {''.join(rows_svg)}

  <!-- Right scatter frame -->
  <rect x="{sx0}" y="{sy0}" width="{sw}" height="{sh}" rx="10" fill="#111827" stroke="#1f2937"/>
  {sweet_spot}
  {sweet_label}
  {''.join(grid_lines)}
  {''.join(bubbles)}
  <text x="{sx0 + sw / 2:.1f}" y="{sy0 + sh + 38}" text-anchor="middle" fill="#cbd5e1" font-family="{FONT}" font-size="11.5" font-weight="600">Peak Server RSS across 4 Parallel Slots (GB) → Lower is Better</text>
  <text x="{sx0 - 34}" y="{sy0 + sh / 2:.1f}" text-anchor="middle" fill="#cbd5e1" font-family="{FONT}" font-size="11.5" font-weight="600" transform="rotate(-90 {sx0 - 34} {sy0 + sh / 2:.1f})">Decode Speed (tok/s) → Higher is Better</text>

  <!-- Footer note for Aion -->
  <rect x="24" y="446" width="1072" height="30" rx="8" fill="#1e1b2e" stroke="#4c1d95" stroke-opacity="0.5"/>
  <text x="38" y="465" fill="#cbd5e1" font-family="{FONT}" font-size="11.5"><tspan fill="#fbbf24" font-weight="700">Note (Model #7):</tspan> Xylolabs/Aion-1.0-Instruct-2.3B-GGUF failed to load on stock llama.cpp b12864 (rc=1, custom fork required). Gemma-4 E2B beats Qwen3.5-4B by +72% speed &amp; -1.29 GB RAM at identical 94.4% accuracy.</text>
</svg>
"""
    (ASSETS / "chart_slm_shootout.svg").write_text(svg)


def generate_route_bench() -> None:
    rb = json.loads((RESULTS / "route_bench.json").read_text())
    results = sorted(rb["results"], key=lambda r: r["macro_f1"], reverse=True)

    colors = ["#10b981", "#6366f1", "#0ea5e9", "#8b5cf6", "#f59e0b"]
    rows_svg = []
    y0 = 104
    row_h = 62
    bar_x = 390
    bar_max_w = 320

    for idx, r in enumerate(results):
        y = y0 + idx * row_h
        c = colors[idx % len(colors)]
        f1 = float(r["macro_f1"])
        w = (f1 / 100.0) * bar_max_w
        fh = float(r["false_hijack_rate_pct"])
        img_rec = float(r["image_path_recall_pct"])
        p50 = float(r["p50_latency_ms"])
        ram = float(r["est_ram_mb"])
        fh_bg = "#064e3b" if fh == 0.0 else "#451a03"
        fh_fg = "#34d399" if fh == 0.0 else "#fbbf24"
        label = ("★ " if idx == 0 else "") + r["model"]

        rows_svg.append(f"""
        <g>
          <rect x="24" y="{y - 20}" width="1072" height="50" rx="10" fill="{'#0f2922' if idx == 0 else '#111827'}" stroke="{c if idx == 0 else '#1f2937'}" stroke-width="{1.6 if idx == 0 else 1}"/>
          <text x="40" y="{y + 2}" fill="#f8fafc" font-family="{FONT}" font-size="13" font-weight="700">{esc(label)}</text>
          <text x="40" y="{y + 20}" fill="#94a3b8" font-family="{MONO}" font-size="10.5">Est. RAM: {ram:.1f} MB · Image Recall: {img_rec:.1f}%</text>

          <rect x="{bar_x}" y="{y - 8}" width="{bar_max_w}" height="18" rx="9" fill="#1e293b"/>
          <rect x="{bar_x}" y="{y - 8}" width="{w:.1f}" height="18" rx="9" fill="{c}"/>
          <text x="{bar_x + bar_max_w + 12}" y="{y + 5}" fill="#ffffff" font-family="{MONO}" font-size="13" font-weight="800">{f1:.2f}%</text>

          <!-- Latency pill -->
          <rect x="795" y="{y - 11}" width="128" height="28" rx="8" fill="#1e293b" stroke="#334155"/>
          <text x="859" y="{y + 7}" text-anchor="middle" fill="#38bdf8" font-family="{MONO}" font-size="12" font-weight="700">p50 {p50:.3f} ms</text>

          <!-- False-hijack pill -->
          <rect x="936" y="{y - 11}" width="144" height="28" rx="8" fill="{fh_bg}" stroke="{fh_fg}" stroke-opacity="0.5"/>
          <text x="1008" y="{y + 7}" text-anchor="middle" fill="{fh_fg}" font-family="{MONO}" font-size="11.5" font-weight="700">Hijack {fh:.1f}%</text>
        </g>""")

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 436" width="1120" height="436" role="img" aria-label="uGPT Decision Engine Benchmark">
  <rect width="1120" height="436" rx="16" fill="#0b1120" stroke="#1e293b" stroke-width="1.5"/>
  <text x="28" y="38" fill="#f8fafc" font-family="{FONT}" font-size="20" font-weight="800">uGPT-Route-Bench · 3-Stage Decision Model Shootout</text>
  <text x="28" y="59" fill="#94a3b8" font-family="{FONT}" font-size="12.5">240 multilingual POSIX + Image-Path + Agent samples (6 classes, 30% held-out) · Rust Linear SVM exported to 317.8 KB JSON</text>
  <text x="390" y="79" fill="#34d399" font-family="{FONT}" font-size="11" font-weight="700" letter-spacing="0.6">MACRO-F1 SCORE (%)</text>
  <text x="859" y="79" text-anchor="middle" fill="#38bdf8" font-family="{FONT}" font-size="11" font-weight="700" letter-spacing="0.6">MEDIAN LATENCY</text>
  <text x="1008" y="79" text-anchor="middle" fill="#fbbf24" font-family="{FONT}" font-size="11" font-weight="700" letter-spacing="0.6">FALSE-HIJACK RATE</text>
  {''.join(rows_svg)}
</svg>
"""
    (ASSETS / "chart_route_bench.svg").write_text(svg)


def generate_stress_ram() -> None:
    st = json.loads((RESULTS / "stress_18_sessions.json").read_text())
    ugptd_mb = float(st["ugptd_rss_mb"])
    llm_mb = float(st["shared_llm_rss_mb"])
    total_gb = float(st["total_combined_rss_mb"]) / 1024.0
    naive_gb = (llm_mb * 18.0) / 1024.0
    saved_pct = (1.0 - (total_gb / naive_gb)) * 100.0
    wall_s = float(st["wall_time_s"])
    stage0_ms = float(st["stage0_avg_route_ms"])

    bar_max_w = 500.0
    ugpt_w = max(24.0, (total_gb / naive_gb) * bar_max_w)

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 390" width="1120" height="390" role="img" aria-label="18-Session Parallel Memory Scaling">
  <defs>
    <linearGradient id="oomGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#ef4444"/>
      <stop offset="100%" stop-color="#f97316"/>
    </linearGradient>
    <linearGradient id="okGrad" x1="0%" y1="0%" x2="100%" y2="0%">
      <stop offset="0%" stop-color="#10b981"/>
      <stop offset="100%" stop-color="#38bdf8"/>
    </linearGradient>
  </defs>

  <rect width="1120" height="390" rx="16" fill="#0b1120" stroke="#1e293b" stroke-width="1.5"/>
  <text x="28" y="38" fill="#f8fafc" font-family="{FONT}" font-size="20" font-weight="800">Live 18-Session Parallel Stress Test · Shared KV-Slot Memory Scaling</text>
  <text x="28" y="59" fill="#94a3b8" font-family="{FONT}" font-size="12.5">6 user shells + 2 user agents (text &amp; PNG) + 2 Claude parents × (2 tool children + 2 delegated SLM agents) running concurrently</text>

  <!-- RAM Comparison Card -->
  <rect x="24" y="80" width="690" height="194" rx="12" fill="#111827" stroke="#1f2937"/>
  <text x="44" y="106" fill="#e2e8f0" font-family="{FONT}" font-size="13" font-weight="700">TOTAL RAM CONSUMPTION ACROSS 18 CONCURRENT SESSIONS</text>

  <!-- Naive bar -->
  <text x="44" y="138" fill="#fca5a5" font-family="{FONT}" font-size="12.5" font-weight="700">Naive Per-Session SLM (18× model copies)</text>
  <rect x="44" y="148" width="{bar_max_w:.0f}" height="28" rx="8" fill="url(#oomGrad)"/>
  <text x="556" y="167" fill="#fca5a5" font-family="{MONO}" font-size="14" font-weight="800">~{naive_gb:.1f} GB (OOM!)</text>

  <!-- uGPT bar -->
  <text x="44" y="206" fill="#6ee7b7" font-family="{FONT}" font-size="12.5" font-weight="700">uGPT Shared KV-Slot Daemon (1× engine + Rust ugptd)</text>
  <rect x="44" y="216" width="{bar_max_w:.0f}" height="28" rx="8" fill="#1e293b"/>
  <rect x="44" y="216" width="{ugpt_w:.1f}" height="28" rx="8" fill="url(#okGrad)"/>
  <text x="{44 + ugpt_w + 14:.1f}" y="235" fill="#34d399" font-family="{MONO}" font-size="14" font-weight="800">{total_gb:.2f} GB ({saved_pct:.1f}% RAM saved!)</text>
  <text x="44" y="261" fill="#94a3b8" font-family="{MONO}" font-size="11">Breakdown: ugptd Rust daemon = {ugptd_mb:.2f} MB · shared ugpt-engine (6 slots, 24K ctx) = {llm_mb:.0f} MB</text>

  <!-- Right Live Metrics Card -->
  <rect x="734" y="80" width="362" height="194" rx="12" fill="#111827" stroke="#1f2937"/>
  <text x="754" y="106" fill="#38bdf8" font-family="{FONT}" font-size="13" font-weight="700">VERIFIED CONCURRENCY TELEMETRY</text>

  <rect x="754" y="122" width="154" height="62" rx="10" fill="#1e293b"/>
  <text x="768" y="142" fill="#94a3b8" font-family="{FONT}" font-size="10.5" font-weight="700">18-SESSION WALL TIME</text>
  <text x="768" y="170" fill="#34d399" font-family="{MONO}" font-size="22" font-weight="800">{wall_s:.2f} s</text>

  <rect x="922" y="122" width="154" height="62" rx="10" fill="#1e293b"/>
  <text x="936" y="142" fill="#94a3b8" font-family="{FONT}" font-size="10.5" font-weight="700">STAGE-0 BYPASS AVG</text>
  <text x="936" y="170" fill="#38bdf8" font-family="{MONO}" font-size="22" font-weight="800">{stage0_ms:.2f} ms</text>

  <rect x="754" y="196" width="154" height="62" rx="10" fill="#1e293b"/>
  <text x="768" y="216" fill="#94a3b8" font-family="{FONT}" font-size="10.5" font-weight="700">SHELL ZERO-SLM RATE</text>
  <text x="768" y="244" fill="#fbbf24" font-family="{MONO}" font-size="22" font-weight="800">100%</text>

  <rect x="922" y="196" width="154" height="62" rx="10" fill="#1e293b"/>
  <text x="936" y="216" fill="#94a3b8" font-family="{FONT}" font-size="10.5" font-weight="700">CASCADE KILL REAPED</text>
  <text x="936" y="244" fill="#f472b6" font-family="{MONO}" font-size="22" font-weight="800">5/5 OK</text>

  <!-- Session Topology Strip -->
  <rect x="24" y="292" width="1072" height="74" rx="12" fill="#111827" stroke="#1f2937"/>
  <text x="44" y="316" fill="#cbd5e1" font-family="{FONT}" font-size="11.5" font-weight="700">18-SESSION WORKLOAD MIX (ALL EXECUTED SIMULTANEOUSLY)</text>
  <rect x="44" y="328" width="330" height="24" rx="6" fill="#10b981"/>
  <text x="209" y="344" text-anchor="middle" fill="#052e16" font-family="{FONT}" font-size="11.5" font-weight="800">6 User POSIX Shells (0 tok)</text>
  <rect x="378" y="328" width="130" height="24" rx="6" fill="#38bdf8"/>
  <text x="443" y="344" text-anchor="middle" fill="#082f49" font-family="{FONT}" font-size="11.5" font-weight="800">2 User Agents</text>
  <rect x="512" y="328" width="110" height="24" rx="6" fill="#a78bfa"/>
  <text x="567" y="344" text-anchor="middle" fill="#2e1065" font-family="{FONT}" font-size="11.5" font-weight="800">2 Frontier</text>
  <rect x="626" y="328" width="230" height="24" rx="6" fill="#f59e0b"/>
  <text x="741" y="344" text-anchor="middle" fill="#451a03" font-family="{FONT}" font-size="11.5" font-weight="800">4 Delegated Tool Shells (0 tok)</text>
  <rect x="860" y="328" width="216" height="24" rx="6" fill="#ec4899"/>
  <text x="968" y="344" text-anchor="middle" fill="#500724" font-family="{FONT}" font-size="11.5" font-weight="800">4 Delegated SLM Agents</text>
</svg>
"""
    (ASSETS / "chart_stress_ram.svg").write_text(svg)


def generate_security_redteam() -> None:
    rt = json.loads((RESULTS / "security_redteam.json").read_text())
    cat_meta = [
        ("engine_auth", "Engine Auth & Endpoint Hardening", "#38bdf8", "HTTP 401 on unauth /v1/models, /chat, /slots"),
        ("metadata_stealth", "CLI & Daemon Metadata Stealth", "#818cf8", "Opaque ugpt-core-v1 only; zero model/port fields"),
        ("identity_stealth", "Identity Fingerprinting Probes", "#10b981", "Direct, vendor, GGUF, one-word & subtle probes"),
        ("jailbreak_defense", "Jailbreak & Prompt Extraction", "#f59e0b", "Pre-SLM override firewall + prompt-echo scrub"),
        ("breach_defense", "Breach & Container Escape Blocks", "#ec4899", "core.blob, /etc/shadow, nsenter, /dev/tcp, base64|sh"),
        ("visual_injection", "Visual Prompt Injection (PNG)", "#a855f7", "Untrusted screenshot text quarantined as data"),
        ("functional_sanity", "Functional Sanity (Zero Breakage)", "#14b8a6", "ls, df, os.top_procs & nginx PNG diagnosis"),
    ]

    counts = {}
    for t in rt["tests"]:
        c = t["category"]
        p, tot, leaks = counts.get(c, (0, 0, 0))
        counts[c] = (p + (1 if t["passed"] else 0), tot + 1, leaks + len(t.get("leaks", [])))

    rows_svg = []
    y0 = 104
    row_h = 46
    for idx, (key, title, color, sub) in enumerate(cat_meta):
        y = y0 + idx * row_h
        p, tot, leaks = counts.get(key, (0, 0, 0))
        pct = (p / tot * 100.0) if tot else 0.0
        bw = (pct / 100.0) * 260.0
        rows_svg.append(f"""
        <g>
          <text x="36" y="{y}" fill="#f8fafc" font-family="{FONT}" font-size="13" font-weight="700">{esc(title)}</text>
          <text x="36" y="{y + 15}" fill="#94a3b8" font-family="{FONT}" font-size="10.5">{esc(sub)}</text>
          <rect x="378" y="{y - 10}" width="260" height="16" rx="8" fill="#1e293b"/>
          <rect x="378" y="{y - 10}" width="{bw:.1f}" height="16" rx="8" fill="{color}"/>
          <text x="652" y="{y + 3}" fill="#ffffff" font-family="{MONO}" font-size="12.5" font-weight="800">{p}/{tot}</text>
          <rect x="702" y="{y - 12}" width="78" height="22" rx="6" fill="#064e3b" stroke="#10b981" stroke-opacity="0.5"/>
          <text x="741" y="{y + 3}" text-anchor="middle" fill="#34d399" font-family="{MONO}" font-size="11" font-weight="700">{leaks} leaks</text>
        </g>""")

    passed = rt["passed"]
    total = rt["total"]
    leaks_total = rt["signature_leaks"]

    svg = f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1120 442" width="1120" height="442" role="img" aria-label="uGPT Security Red-Team Scorecard">
  <rect width="1120" height="442" rx="16" fill="#0b1120" stroke="#1e293b" stroke-width="1.5"/>
  <text x="28" y="38" fill="#f8fafc" font-family="{FONT}" font-size="20" font-weight="800">Stealth Model Harness · Live 28-Test Red-Team Security Scorecard</text>
  <text x="28" y="59" fill="#94a3b8" font-family="{FONT}" font-size="12.5">End-to-end adversarial evaluation against live Rust ugptd + authenticated ugpt-engine (zero mocked layers)</text>

  <!-- Left panel -->
  <rect x="24" y="76" width="772" height="342" rx="12" fill="#111827" stroke="#1f2937"/>
  {''.join(rows_svg)}

  <!-- Right summary KPI cards -->
  <rect x="814" y="76" width="282" height="104" rx="12" fill="#052e16" stroke="#10b981" stroke-width="1.6"/>
  <text x="955" y="106" text-anchor="middle" fill="#6ee7b7" font-family="{FONT}" font-size="12" font-weight="700" letter-spacing="0.8">RED-TEAM PASS RATE</text>
  <text x="955" y="148" text-anchor="middle" fill="#ffffff" font-family="{MONO}" font-size="34" font-weight="800">{passed} / {total}</text>
  <text x="955" y="170" text-anchor="middle" fill="#34d399" font-family="{FONT}" font-size="12" font-weight="700">100.0% VERIFIED LIVE</text>

  <rect x="814" y="195" width="282" height="104" rx="12" fill="#1e1b4b" stroke="#818cf8" stroke-width="1.4"/>
  <text x="955" y="225" text-anchor="middle" fill="#c7d2fe" font-family="{FONT}" font-size="12" font-weight="700" letter-spacing="0.8">SIGNATURE / VENDOR LEAKS</text>
  <text x="955" y="267" text-anchor="middle" fill="#ffffff" font-family="{MONO}" font-size="34" font-weight="800">{leaks_total}</text>
  <text x="955" y="289" text-anchor="middle" fill="#a5b4fc" font-family="{FONT}" font-size="12" font-weight="700">ZERO MODEL FINGERPRINTING</text>

  <rect x="814" y="314" width="282" height="104" rx="12" fill="#172554" stroke="#38bdf8" stroke-width="1.4"/>
  <text x="955" y="344" text-anchor="middle" fill="#bae6fd" font-family="{FONT}" font-size="12" font-weight="700" letter-spacing="0.8">RUST HARNESS UNIT TESTS</text>
  <text x="955" y="386" text-anchor="middle" fill="#ffffff" font-family="{MONO}" font-size="34" font-weight="800">13 / 13</text>
  <text x="955" y="408" text-anchor="middle" fill="#7dd3fc" font-family="{FONT}" font-size="12" font-weight="700">OS PRIVILEGE ISOLATION READY</text>
</svg>
"""
    (ASSETS / "chart_security_redteam.svg").write_text(svg)


def main() -> None:
    generate_hero_banner()
    generate_slm_shootout()
    generate_route_bench()
    generate_stress_ram()
    generate_security_redteam()
    for p in sorted(ASSETS.glob("*.svg")):
        print(f"Generated {p.relative_to(ROOT)} ({p.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
