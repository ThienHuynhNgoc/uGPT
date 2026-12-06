#!/usr/bin/env bash
set -euo pipefail

# Root-only bootstrap script:
#   1. Ensures opaque core/vision blobs exist inside chmod-700 /var/lib/ugpt-core
#   2. Generates fresh ephemeral 256-bit bearer key in /run/ugpt-internal/engine.key (chmod 600 ugpt-sys)
#   3. Starts hardened `ugpt-engine` (--api-key-file --no-webui --no-slots --alias ugpt-core) as `ugpt-sys`
#   4. Starts hardened `ugptd` as `ugpt-sys` exposing ONLY `/run/ugpt/ugptd.sock` (0660 ugpt-sys:ugpt-client)
#   5. Scrubs ALL internal env vars and drops permanently to unprivileged user `ubuntu`!

chown ugpt-model:ugpt-model /var/lib/ugpt-core
chmod 700 /var/lib/ugpt-core
chown ugpt-sys:ugpt-sys /var/lib/ugpt-daemon
chmod 700 /var/lib/ugpt-daemon
chown root:root /var/log/ugpt-core
chmod 711 /var/log/ugpt-core
touch /var/log/ugpt-core/daemon.log
chown ugpt-sys:ugpt-sys /var/log/ugpt-core/daemon.log
chmod 600 /var/log/ugpt-core/daemon.log
chown ugpt-model:ugpt-sys /run/ugpt-internal
chmod 750 /run/ugpt-internal
chown ugpt-sys:ugpt-client /run/ugpt
chmod 750 /run/ugpt

# Generate ephemeral 256-bit per-boot API key (readable only by ugpt-model & ugpt-sys, never ubuntu)
umask 077
od -vAn -N32 -tx1 /dev/urandom | tr -d ' \n' > /run/ugpt-internal/engine.key
chown ugpt-model:ugpt-sys /run/ugpt-internal/engine.key
chmod 640 /run/ugpt-internal/engine.key

if [ "${UGPT_EMBEDDED_LLM:-1}" = "1" ]; then
  # Load root-only opaque download manifest (never exported to user shell)
  if [ -f /etc/ugpt-core/bootstrap.conf ]; then
    # shellcheck disable=SC1091
    . /etc/ugpt-core/bootstrap.conf
  fi
  if [ ! -f /var/lib/ugpt-core/core.blob ]; then
    echo "[uGPT Core] Initializing opaque core runtime weights (first run only)..."
    curl -fSL "$CORE_URL" -o /var/lib/ugpt-core/core.blob.tmp
    mv /var/lib/ugpt-core/core.blob.tmp /var/lib/ugpt-core/core.blob
  fi
  if [ -n "${VISION_URL:-}" ] && [ ! -f /var/lib/ugpt-core/vision.blob ]; then
    echo "[uGPT Core] Initializing opaque vision module (first run only)..."
    curl -fSL "$VISION_URL" -o /var/lib/ugpt-core/vision.blob.tmp
    mv /var/lib/ugpt-core/vision.blob.tmp /var/lib/ugpt-core/vision.blob
  fi
  chown ugpt-model:ugpt-model /var/lib/ugpt-core/*.blob
  chmod 600 /var/lib/ugpt-core/*.blob

  VISION_FLAG=""
  if [ -f /var/lib/ugpt-core/vision.blob ]; then
    VISION_FLAG="--mmproj /var/lib/ugpt-core/vision.blob"
  fi

  touch /var/log/ugpt-core/engine.log
  chown ugpt-model:ugpt-model /var/log/ugpt-core/engine.log
  chmod 600 /var/log/ugpt-core/engine.log

  su -s /bin/sh ugpt-model -c "
    export LD_LIBRARY_PATH=/opt/ugpt-core/lib
    exec /opt/ugpt-core/lib/ugpt-engine \
      --model /var/lib/ugpt-core/core.blob \
      $VISION_FLAG \
      --alias ugpt-core \
      --host 127.0.0.1 \
      --port 18081 \
      --api-key-file /run/ugpt-internal/engine.key \
      --no-webui \
      --no-slots \
      --parallel ${UGPT_MAX_SLOTS:-6} \
      --ctx-size ${UGPT_CTX_SIZE:-16384} \
      --batch-size 1024 \
      --ubatch-size 512 \
      --cache-type-k q8_0 \
      --cache-type-v q8_0 \
      --cache-reuse 512 \
      --flash-attn on \
      --jinja \
      --reasoning-budget 0 \
      >/var/log/ugpt-core/engine.log 2>&1
  " &

  for _ in $(seq 1 90); do
    if curl -sf http://127.0.0.1:18081/health >/dev/null 2>&1; then
      break
    fi
    sleep 1
  done
fi

# Start hardened ugptd as ugpt-sys (cannot read /var/lib/ugpt-core model blobs!)
su -s /bin/sh ugpt-sys -c "
  exec /opt/ugpt-core/bin/ugptd \
    --socket /run/ugpt/ugptd.sock \
    --socket-mode 660 \
    --llm-url http://127.0.0.1:18081/v1 \
    --llm-model ugpt-core \
    --llm-api-key-file /run/ugpt-internal/engine.key \
    --svm-model /opt/ugpt-core/decision_svm.json \
    --ledger-db /var/lib/ugpt-daemon/ledger.db \
    --max-slots ${UGPT_MAX_SLOTS:-6} \
    >/var/log/ugpt-core/daemon.log 2>&1
" &

for _ in $(seq 1 50); do
  if [ -S /run/ugpt/ugptd.sock ]; then
    chgrp ugpt-client /run/ugpt/ugptd.sock
    chmod 660 /run/ugpt/ugptd.sock
    break
  fi
  sleep 0.1
done

# Permanently scrub ALL bootstrap secrets/URLs and drop privileges to non-root user `ubuntu`
unset CORE_URL VISION_URL UGPT_EMBEDDED_LLM UGPT_MAX_SLOTS UGPT_CTX_SIZE

if [ "$#" -eq 0 ]; then
  set -- ugpt-sh
fi

exec env -i \
  HOME=/home/ubuntu \
  USER=ubuntu \
  LOGNAME=ubuntu \
  PATH=/usr/local/bin:/usr/bin:/bin \
  TERM="${TERM:-xterm-256color}" \
  UGPT_SOCKET=/run/ugpt/ugptd.sock \
  su -s /bin/bash ubuntu -c 'cd /home/ubuntu/workspace && exec "$@"' -- _ "$@"
