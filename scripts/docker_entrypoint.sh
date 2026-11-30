#!/usr/bin/env bash
set -euo pipefail

# Start single shared ugptd daemon inside the Ubuntu container
ugptd \
  --socket "${UGPT_SOCKET:-/tmp/ugptd.sock}" \
  --llm-url "${UGPT_LLM_URL:-http://host.docker.internal:8081/v1}" \
  --llm-model "${UGPT_LLM_MODEL:-lmstudio-community/Qwen3.5-2B-MLX-4bit}" \
  --svm-model "${UGPT_SVM_MODEL:-/opt/ugpt/models/decision_svm.json}" \
  --ledger-db "${UGPT_LEDGER_DB:-/var/lib/ugpt/ledger.db}" \
  --max-slots "${UGPT_MAX_SLOTS:-6}" >/tmp/ugptd.log 2>&1 &

# Wait up to 5s for Unix socket
for _ in $(seq 1 50); do
  [ -S "${UGPT_SOCKET:-/tmp/ugptd.sock}" ] && break
  sleep 0.1
done

exec "$@"
