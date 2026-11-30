#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker CLI is not installed on this host. Install Docker Desktop or OrbStack, then re-run:" >&2
  echo "  docker build -t ugpt:ubuntu ." >&2
  echo "  docker run -it --rm --add-host=host.docker.internal:host-gateway ugpt:ubuntu" >&2
  exit 1
fi

echo "[1/3] Building ugpt:ubuntu Docker image..."
docker build -t ugpt:ubuntu .

echo "[2/3] Running headless smoke verification inside Ubuntu container..."
docker run --rm --add-host=host.docker.internal:host-gateway ugpt:ubuntu \
  bash -lc '
    ugpt doctor &&
    ugpt route "ls -la /var/log" &&
    ugpt route "why is cpu high right now?" &&
    ugpt route "/opt/ugpt/fixtures/nginx_error_terminal.png diagnose this" &&
    ugpt route "cp ./a.png /tmp/b.png" &&
    ugpt watch
  '

echo "[3/3] Done! Launch interactive Ubuntu uGPT terminal with:"
echo "  docker run -it --rm --add-host=host.docker.internal:host-gateway ugpt:ubuntu"
