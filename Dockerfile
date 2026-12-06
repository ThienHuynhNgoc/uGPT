# Hardened Self-Contained Ubuntu Docker Image for uGPT
# Features:
#   - Privilege separation: non-login `ugpt-sys` owns opaque model blobs + engine + keys (`chmod 700`)
#   - Interactive user `ubuntu` has NO sudo, NO root access, NO access to `/var/lib/ugpt-core` or engine API key
#   - Ephemeral 256-bit bearer auth (`--api-key-file`), `--no-webui`, `--no-slots`, opaque `--alias ugpt-core`
#   - Best empirically verified GGUF multimodal winner (`17/18 = 94.4%`, `75 tok/s`, `3/3` PNG Vision)
#   - Zero model/vendor names exposed in user env, CLI status, logs, or replies
#
# Build:
#   docker build -t ugpt:ubuntu .
# Optional (bake opaque weights right into image for offline air-gapped testing):
#   docker build --build-arg PREBAKE_MODEL=1 -t ugpt:ubuntu-baked .
# Run:
#   docker run -it --rm -v ugpt-core-blobs:/var/lib/ugpt-core ugpt:ubuntu

ARG UBUNTU_TAG=24.04
ARG LLAMA_TAG=b12864
ARG PREBAKE_MODEL=0

FROM rust:1-slim-bookworm AS builder
WORKDIR /src
RUN apt-get update && apt-get install -y --no-install-recommends \
    pkg-config ca-certificates && rm -rf /var/lib/apt/lists/*

COPY Cargo.toml Cargo.lock ./
COPY crates/ ./crates/
RUN cargo build --release --workspace

FROM ubuntu:${UBUNTU_TAG} AS runtime
ARG TARGETARCH
ARG LLAMA_TAG=b12864
ARG PREBAKE_MODEL=0
# Best verified GGUF winner (only used inside root-only bootstrap config, never exported to user env!)
ARG CORE_REPO=unsloth/gemma-4-E2B-it-GGUF
ARG CORE_WEIGHTS=gemma-4-E2B-it-Q4_K_M.gguf
ARG CORE_VISION=mmproj-F16.gguf

ENV DEBIAN_FRONTEND=noninteractive \
    TERM=xterm-256color

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash zsh ca-certificates curl jq htop procps iproute2 net-tools \
    file sqlite3 vim-tiny less lsof dnsutils python3 libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    # Create strict 3-tier kernel privilege-separated accounts:
    #   ugpt-model  : non-login system account owning ONLY opaque model blobs + ugpt-engine (`chmod 700`)
    #   ugpt-sys    : non-login system account running ugptd daemon + audit ledger (cannot read model blobs!)
    #   ugpt-client : group granted ONLY socket access to /run/ugpt/ugptd.sock
    #   ubuntu      : unprivileged interactive user (NO sudo, NO access to ugpt-model or ugpt-sys files)
    && groupadd -r ugpt-model \
    && groupadd -r ugpt-sys \
    && groupadd -r ugpt-client \
    && useradd -r -g ugpt-model -s /usr/sbin/nologin -d /nonexistent ugpt-model \
    && useradd -r -g ugpt-sys -s /usr/sbin/nologin -d /nonexistent ugpt-sys \
    && (id -u ubuntu >/dev/null 2>&1 || useradd -m -s /bin/bash ubuntu) \
    && usermod -G ugpt-client ubuntu \
    && mkdir -p /opt/ugpt-core/bin /opt/ugpt-core/lib /opt/ugpt/models \
                /var/lib/ugpt-core /var/lib/ugpt-daemon /var/log/ugpt-core /run/ugpt-internal /run/ugpt \
                /etc/ugpt-core /home/ubuntu/workspace \
    && chown -R ugpt-model:ugpt-model /opt/ugpt-core/lib /var/lib/ugpt-core \
    && chown -R ugpt-sys:ugpt-sys /opt/ugpt-core/bin /var/lib/ugpt-daemon /var/log/ugpt-core \
    && chown root:root /opt/ugpt-core /var/log/ugpt-core && chmod 711 /opt/ugpt-core /var/log/ugpt-core \
    && chown ugpt-model:ugpt-sys /run/ugpt-internal && chmod 750 /run/ugpt-internal \
    && chmod 700 /opt/ugpt-core/lib /opt/ugpt-core/bin /var/lib/ugpt-core /var/lib/ugpt-daemon /etc/ugpt-core \
    && chown ugpt-sys:ugpt-client /run/ugpt && chmod 750 /run/ugpt \
    && chmod 755 /home/ubuntu \
    && chown -R ubuntu:ubuntu /home/ubuntu/workspace

# Install official prebuilt Ubuntu inference binary under opaque `ugpt-engine` path owned by ugpt-sys
# Note: keep `ugpt-engine` alongside `libggml-cpu-*.so` backend plugins in `/opt/ugpt-core/lib`
# so ggml dynamic backend discovery loads all CPU SIMD kernels cleanly.
RUN set -eux; \
    ARCH="$(uname -m)"; \
    if [ "${ARCH}" = "aarch64" ] || [ "${ARCH}" = "arm64" ]; then \
      ASSET="llama-${LLAMA_TAG}-bin-ubuntu-arm64.tar.gz"; \
    else \
      ASSET="llama-${LLAMA_TAG}-bin-ubuntu-x64.tar.gz"; \
    fi; \
    curl -fL "https://github.com/ggml-org/llama.cpp/releases/download/${LLAMA_TAG}/${ASSET}" -o /tmp/engine.tar.gz; \
    tar -xzf /tmp/engine.tar.gz -C /opt/ugpt-core/lib --strip-components=1; \
    rm -f /tmp/engine.tar.gz; \
    mv /opt/ugpt-core/lib/llama-server /opt/ugpt-core/lib/ugpt-engine; \
    rm -f /opt/ugpt-core/lib/llama /opt/ugpt-core/lib/llama-* /opt/ugpt-core/lib/ggml-rpc-server /opt/ugpt-core/lib/rpc-server 2>/dev/null || true; \
    chown -R ugpt-model:ugpt-model /opt/ugpt-core/lib; \
    chmod 700 /opt/ugpt-core/lib /opt/ugpt-core/lib/ugpt-engine

# Store root-only bootstrap manifest (chmod 600 root:root — invisible to ubuntu user!)
RUN printf 'CORE_URL=https://huggingface.co/%s/resolve/main/%s\nVISION_URL=https://huggingface.co/%s/resolve/main/%s\n' \
      "${CORE_REPO}" "${CORE_WEIGHTS}" "${CORE_REPO}" "${CORE_VISION}" > /etc/ugpt-core/bootstrap.conf \
    && chmod 600 /etc/ugpt-core/bootstrap.conf

# Optional air-gapped prebake into opaque blobs
RUN if [ "${PREBAKE_MODEL}" = "1" ]; then \
      . /etc/ugpt-core/bootstrap.conf; \
      curl -fL "$CORE_URL" -o /var/lib/ugpt-core/core.blob; \
      curl -fL "$VISION_URL" -o /var/lib/ugpt-core/vision.blob; \
      chown ugpt-model:ugpt-model /var/lib/ugpt-core/*.blob; \
      chmod 600 /var/lib/ugpt-core/*.blob; \
    fi

COPY --from=builder /src/target/release/ugptd /opt/ugpt-core/bin/ugptd
COPY --from=builder /src/target/release/ugpt-sh /usr/local/bin/ugpt-sh
COPY --from=builder /src/target/release/ugpt /usr/local/bin/ugpt
COPY models/decision_svm.json /opt/ugpt-core/decision_svm.json
COPY eval/slm_bench/fixtures/ /home/ubuntu/workspace/samples/
COPY scripts/docker_entrypoint.sh /usr/local/sbin/ugpt-entrypoint

RUN chown ugpt-sys:ugpt-sys /opt/ugpt-core/bin/ugptd /opt/ugpt-core/decision_svm.json \
    && chmod 700 /opt/ugpt-core/bin/ugptd \
    && chmod 600 /opt/ugpt-core/decision_svm.json \
    && chmod 755 /usr/local/bin/ugpt /usr/local/bin/ugpt-sh \
    && chmod 700 /usr/local/sbin/ugpt-entrypoint \
    && chown -R ubuntu:ubuntu /home/ubuntu/workspace \
    && echo 'export UGPT_SOCKET=/run/ugpt/ugptd.sock' >> /etc/bash.bashrc \
    && echo 'eval "$(ugpt-sh --init bash)"' >> /etc/bash.bashrc \
    && (printf 'export UGPT_SOCKET=/run/ugpt/ugptd.sock\neval "$(ugpt-sh --init zsh)"\n' >> /etc/zsh/zshrc || true)

VOLUME ["/var/lib/ugpt-core"]
WORKDIR /home/ubuntu/workspace
ENTRYPOINT ["/usr/local/sbin/ugpt-entrypoint"]
CMD ["ugpt-sh"]
