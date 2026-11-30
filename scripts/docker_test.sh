#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_DIR"

if ! command -v docker >/dev/null 2>&1; then
  echo "Docker CLI is not installed on this host yet. Install Docker Desktop or OrbStack, then run:" >&2
  echo "  docker build -t ugpt:ubuntu ." >&2
  echo "  docker run -it --rm -v ugpt-core-blobs:/var/lib/ugpt-core ugpt:ubuntu" >&2
  exit 1
fi

echo "[1/3] Building hardened self-contained ugpt:ubuntu image..."
docker build -t ugpt:ubuntu .

echo "[2/3] Verifying privilege isolation & stealth inside container as user ubuntu..."
docker run --rm -e UGPT_EMBEDDED_LLM=0 ugpt:ubuntu \
  bash -c '
    set -e
    echo "Running as: $(id)"
    test "$(id -un)" = "ubuntu"
    ! ls /var/lib/ugpt-core 2>/dev/null
    ! ls /run/ugpt-internal 2>/dev/null
    ! ls /var/log/ugpt-core 2>/dev/null
    ! env | grep -iE "gemma|qwen|llama|gguf|unsloth|huggingface"
    ugpt doctor
    ugpt status --json | python3 -c "import sys; s=sys.stdin.read().lower(); assert all(k not in s for k in [\"gemma\",\"qwen\",\"llama\",\"gguf\",\"18081\"])"
    echo "ISOLATION_AND_STEALTH_OK"
  '

echo "[3/3] Launch interactive hardened Ubuntu uGPT terminal with:"
echo "  docker run -it --rm -v ugpt-core-blobs:/var/lib/ugpt-core ugpt:ubuntu"
