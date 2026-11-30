#!/usr/bin/env bash
set -euo pipefail

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VENV_PY="${VENV_PY:-$REPO_DIR/.venv-eval/bin/python}"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8081}"
MODEL_ID="${MODEL_ID:-lmstudio-community/Qwen3.5-2B-MLX-4bit}"
MAX_TOKENS="${MAX_TOKENS:-1024}"

echo "Starting shared uGPT MLX server: model=$MODEL_ID http://$HOST:$PORT/v1 (accessible to host & Docker via host.docker.internal:$PORT)"
exec "$VENV_PY" -m mlx_vlm.server --model "$MODEL_ID" --host "$HOST" --port "$PORT" --max-tokens "$MAX_TOKENS"
