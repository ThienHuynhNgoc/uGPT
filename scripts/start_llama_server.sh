#!/usr/bin/env bash
set -euo pipefail

# Start ONE shared continuous-batching llama-server (GGUF + optional mmproj vision projector).
# 100% Ubuntu/Docker native — ZERO MLX dependency.

REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
MODELS_DIR="${UGPT_MODELS_DIR:-$REPO_DIR/models/gguf}"
HOST="${HOST:-0.0.0.0}"
PORT="${PORT:-8081}"
PARALLEL="${UGPT_MAX_SLOTS:-6}"
CTX_SIZE="${UGPT_CTX_SIZE:-24576}"
MODEL_REPO="${UGPT_GGUF_REPO:-unsloth/gemma-4-E2B-it-GGUF}"
MODEL_FILE="${UGPT_GGUF_FILE:-gemma-4-E2B-it-Q4_K_M.gguf}"
MMPROJ_FILE="${UGPT_MMPROJ_FILE:-mmproj-F16.gguf}"

# Locate llama-server binary (system PATH or local .bin/llama)
LLAMA_BIN="${LLAMA_SERVER_BIN:-$(command -v llama-server || find "$REPO_DIR/.bin/llama" -type f -name llama-server 2>/dev/null | head -n 1 || true)}"
if [ -z "$LLAMA_BIN" ] || [ ! -x "$LLAMA_BIN" ]; then
  echo "llama-server not found; installing official prebuilt binary..."
  "$REPO_DIR/scripts/install_llama_server.sh"
  LLAMA_BIN="$(find "$REPO_DIR/.bin/llama" -type f -name llama-server | head -n 1)"
fi

mkdir -p "$MODELS_DIR"
MODEL_PATH="$MODELS_DIR/$MODEL_FILE"
if [ ! -f "$MODEL_PATH" ]; then
  echo "Downloading GGUF: ${MODEL_REPO}/${MODEL_FILE} -> ${MODEL_PATH}"
  curl -fL "https://huggingface.co/${MODEL_REPO}/resolve/main/${MODEL_FILE}" -o "${MODEL_PATH}.tmp"
  mv "${MODEL_PATH}.tmp" "$MODEL_PATH"
fi

EXTRA_ARGS=()
if [ -n "$MMPROJ_FILE" ]; then
  MMPROJ_PATH="$MODELS_DIR/${MODEL_REPO//\//_}_${MMPROJ_FILE}"
  if [ ! -f "$MMPROJ_PATH" ]; then
    echo "Downloading Vision mmproj: ${MODEL_REPO}/${MMPROJ_FILE} -> ${MMPROJ_PATH}"
    curl -fL "https://huggingface.co/${MODEL_REPO}/resolve/main/${MMPROJ_FILE}" -o "${MMPROJ_PATH}.tmp"
    mv "${MMPROJ_PATH}.tmp" "$MMPROJ_PATH"
  fi
  EXTRA_ARGS+=(--mmproj "$MMPROJ_PATH")
fi

LLAMA_DIR="$(dirname "$LLAMA_BIN")"
export LD_LIBRARY_PATH="${LLAMA_DIR}:${LD_LIBRARY_PATH:-}"
export DYLD_LIBRARY_PATH="${LLAMA_DIR}:${DYLD_LIBRARY_PATH:-}"

echo "Starting shared llama-server: model=$MODEL_FILE parallel=$PARALLEL ctx=$CTX_SIZE http://$HOST:$PORT/v1"
exec "$LLAMA_BIN" \
  --model "$MODEL_PATH" \
  --alias "$MODEL_FILE" \
  --host "$HOST" \
  --port "$PORT" \
  --parallel "$PARALLEL" \
  --ctx-size "$CTX_SIZE" \
  --batch-size 2048 \
  --ubatch-size 512 \
  --cache-type-k q8_0 \
  --cache-type-v q8_0 \
  --cache-reuse 512 \
  --flash-attn on \
  --jinja \
  --reasoning-budget 0 \
  "${EXTRA_ARGS[@]}"
