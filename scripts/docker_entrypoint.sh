#!/usr/bin/env bash
set -euo pipefail

# 1. Optionally launch ONE embedded shared llama-server (GGUF + optional vision mmproj) inside Ubuntu container
if [ "${UGPT_EMBEDDED_LLM:-1}" = "1" ]; then
  echo "[ugpt] Starting embedded shared llama-server (${UGPT_GGUF_REPO}/${UGPT_GGUF_FILE})..."
  HOST=127.0.0.1 PORT=8081 ugpt-llama-server >/tmp/llama-server.log 2>&1 &
  # Wait for model download/load up to 120s (first run downloads GGUF into /var/lib/ugpt/models volume)
  for i in $(seq 1 120); do
    if curl -sf http://127.0.0.1:8081/health >/dev/null 2>&1; then
      echo "[ugpt] Shared llama-server ready on :8081"
      break
    fi
    sleep 1
  done
fi

# 2. Launch single resident ugptd daemon
ugptd \
  --socket "${UGPT_SOCKET:-/tmp/ugptd.sock}" \
  --llm-url "${UGPT_LLM_URL:-http://127.0.0.1:8081/v1}" \
  --llm-model "${UGPT_LLM_MODEL:-Qwen3.5-2B-Q4_K_M.gguf}" \
  --svm-model "${UGPT_SVM_MODEL:-/opt/ugpt/models/decision_svm.json}" \
  --ledger-db "${UGPT_LEDGER_DB:-/var/lib/ugpt/ledger.db}" \
  --max-slots "${UGPT_MAX_SLOTS:-6}" >/tmp/ugptd.log 2>&1 &

for _ in $(seq 1 50); do
  [ -S "${UGPT_SOCKET:-/tmp/ugptd.sock}" ] && break
  sleep 0.1
done

exec "$@"
