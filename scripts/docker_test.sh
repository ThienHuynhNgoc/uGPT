#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker CLI is not installed on this host yet. Install Docker Desktop or OrbStack, then run:" >&2
  echo "  docker build -t ugpt:ubuntu ." >&2
  echo "  docker run -it --rm -v ugpt-models:/var/lib/ugpt/models ugpt:ubuntu" >&2
  exit 1
fi

echo "[1/3] Building self-contained Ubuntu + llama-server ugpt:ubuntu image..."
docker build -t ugpt:ubuntu .

echo "[2/3] Running smoke check inside Ubuntu container (Stage-0 + SVM + Watchdog + MCP)..."
docker run --rm -e UGPT_EMBEDDED_LLM=0 ugpt:ubuntu \
  bash -lc '
    llama-server --version &&
    ugpt doctor &&
    ugpt route "ls -la /var/log" &&
    ugpt route "why is cpu high right now?" &&
    ugpt route "/opt/ugpt/fixtures/nginx_error_terminal.png diagnose this" &&
    ugpt route "cp ./a.png /tmp/b.png" &&
    ugpt watch
  '

echo "[3/3] Launch interactive self-contained Ubuntu uGPT terminal with:"
echo "  docker run -it --rm -v ugpt-models:/var/lib/ugpt/models ugpt:ubuntu"
