# Self-Contained Ubuntu Docker Image for uGPT (Rust ugptd + ugpt-sh + ugpt + official Ubuntu llama-server)
# ZERO MLX — 100% standard Ubuntu Linux + GGUF + continuous-batching llama.cpp!
#
# Build:
#   docker build -t ugpt:ubuntu .
#
# Run (100% self-contained! Downloads GGUF once into mounted volume, starts llama-server + ugptd, drops into ugpt-sh):
#   docker run -it --rm -v ugpt-models:/var/lib/ugpt/models ugpt:ubuntu
#
# Or connect to an external llama-server / Ollama container without launching local llama-server:
#   docker run -it --rm -e UGPT_EMBEDDED_LLM=0 -e UGPT_LLM_URL=http://llama-server:8081/v1 ugpt:ubuntu

ARG UBUNTU_TAG=24.04
ARG LLAMA_TAG=b12864

FROM rust:1.86-slim-bookworm AS builder
WORKDIR /src
RUN apt-get update && apt-get install -y --no-install-recommends \
    pkg-config ca-certificates && rm -rf /var/lib/apt/lists/*

COPY Cargo.toml Cargo.lock ./
COPY crates/ ./crates/
RUN cargo build --release --workspace

FROM ubuntu:${UBUNTU_TAG} AS runtime
ARG TARGETARCH
ARG LLAMA_TAG=b12864

ENV DEBIAN_FRONTEND=noninteractive \
    UGPT_SOCKET=/tmp/ugptd.sock \
    UGPT_EMBEDDED_LLM=1 \
    UGPT_LLM_URL=http://127.0.0.1:8081/v1 \
    UGPT_GGUF_REPO=unsloth/gemma-4-E2B-it-GGUF \
    UGPT_GGUF_FILE=gemma-4-E2B-it-Q4_K_M.gguf \
    UGPT_MMPROJ_FILE=mmproj-F16.gguf \
    UGPT_LLM_MODEL=gemma-4-E2B-it-Q4_K_M.gguf \
    UGPT_MODELS_DIR=/var/lib/ugpt/models \
    UGPT_SVM_MODEL=/opt/ugpt/models/decision_svm.json \
    UGPT_LEDGER_DB=/var/lib/ugpt/ledger.db \
    UGPT_MAX_SLOTS=6 \
    UGPT_CTX_SIZE=24576 \
    LD_LIBRARY_PATH=/opt/llama \
    TERM=xterm-256color

RUN apt-get update && apt-get install -y --no-install-recommends \
    bash zsh ca-certificates curl jq htop procps iproute2 net-tools \
    file sqlite3 vim-tiny less lsof dnsutils sudo python3 libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /opt/ugpt/models /opt/llama /var/lib/ugpt/models /workspace

# Install official prebuilt Ubuntu llama-server (works on both amd64 and arm64 Docker hosts!)
RUN set -eux; \
    if [ "${TARGETARCH}" = "arm64" ]; then \
      ASSET="llama-${LLAMA_TAG}-bin-ubuntu-arm64.tar.gz"; \
    else \
      ASSET="llama-${LLAMA_TAG}-bin-ubuntu-x64.tar.gz"; \
    fi; \
    curl -fL "https://github.com/ggml-org/llama.cpp/releases/download/${LLAMA_TAG}/${ASSET}" -o /tmp/llama.tar.gz; \
    tar -xzf /tmp/llama.tar.gz -C /opt/llama --strip-components=1; \
    rm -f /tmp/llama.tar.gz; \
    ln -sf /opt/llama/llama-server /usr/local/bin/llama-server; \
    llama-server --version || true

COPY --from=builder /src/target/release/ugptd /usr/local/bin/ugptd
COPY --from=builder /src/target/release/ugpt-sh /usr/local/bin/ugpt-sh
COPY --from=builder /src/target/release/ugpt /usr/local/bin/ugpt
COPY models/decision_svm.json models/profiles.toml /opt/ugpt/models/
COPY models/grammars/ /opt/ugpt/models/grammars/
COPY eval/slm_bench/fixtures/ /opt/ugpt/fixtures/
COPY scripts/start_llama_server.sh /usr/local/bin/ugpt-llama-server
COPY scripts/docker_entrypoint.sh /usr/local/bin/ugpt-entrypoint

RUN chmod +x /usr/local/bin/ugpt-entrypoint /usr/local/bin/ugpt-llama-server \
    && echo 'eval "$(ugpt-sh --init bash)"' >> /etc/bash.bashrc \
    && (echo 'eval "$(ugpt-sh --init zsh)"' >> /etc/zsh/zshrc || true)

VOLUME ["/var/lib/ugpt/models"]
WORKDIR /workspace
ENTRYPOINT ["/usr/local/bin/ugpt-entrypoint"]
CMD ["ugpt-sh"]
