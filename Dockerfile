# Multi-stage Ubuntu container for uGPT (Shared-SLM OS Terminal Daemon + Dual Shell)
# Build: docker build -t ugpt:ubuntu .
# Run (connecting to host MLX/Ollama on :8081):
#   docker run -it --rm --add-host=host.docker.internal:host-gateway \
#     -e UGPT_LLM_URL=http://host.docker.internal:8081/v1 ugpt:ubuntu
# Override Ubuntu release if desired:
#   docker build --build-arg UBUNTU_TAG=26.04 -t ugpt:ubuntu26 .

ARG UBUNTU_TAG=24.04

FROM rust:1.86-slim-bookworm AS builder
WORKDIR /src
RUN apt-get update && apt-get install -y --no-install-recommends \
    pkg-config ca-certificates && rm -rf /var/lib/apt/lists/*

COPY Cargo.toml ./
COPY crates/ ./crates/
RUN cargo build --release --workspace

FROM ubuntu:${UBUNTU_TAG} AS runtime
ENV DEBIAN_FRONTEND=noninteractive \
    UGPT_SOCKET=/tmp/ugptd.sock \
    UGPT_LLM_URL=http://host.docker.internal:8081/v1 \
    UGPT_LLM_MODEL=lmstudio-community/Qwen3.5-2B-MLX-4bit \
    UGPT_SVM_MODEL=/opt/ugpt/models/decision_svm.json \
    UGPT_LEDGER_DB=/var/lib/ugpt/ledger.db \
    UGPT_MAX_SLOTS=6 \
    TERM=xterm-256color

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash zsh ca-certificates curl jq htop procps iproute2 net-tools \
    file sqlite3 vim-tiny less lsof dnsutils sudo python3 \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /opt/ugpt/models /var/lib/ugpt /workspace

COPY --from=builder /src/target/release/ugptd /usr/local/bin/ugptd
COPY --from=builder /src/target/release/ugpt-sh /usr/local/bin/ugpt-sh
COPY --from=builder /src/target/release/ugpt /usr/local/bin/ugpt
COPY models/ /opt/ugpt/models/
COPY eval/slm_bench/fixtures/ /opt/ugpt/fixtures/
COPY scripts/docker_entrypoint.sh /usr/local/bin/ugpt-entrypoint

RUN chmod +x /usr/local/bin/ugpt-entrypoint \
    && echo 'eval "$(ugpt-sh --init bash)"' >> /etc/bash.bashrc \
    && echo 'eval "$(ugpt-sh --init zsh)"' >> /etc/zsh/zshrc || true

WORKDIR /workspace
ENTRYPOINT ["/usr/local/bin/ugpt-entrypoint"]
CMD ["ugpt-sh"]
