#!/usr/bin/env bash
set -euo pipefail

# Download official ggml-org/llama.cpp prebuilt llama-server binary (Ubuntu x64, Ubuntu arm64, or macOS arm64)
REPO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LLAMA_TAG="${LLAMA_TAG:-b12864}"
DEST_DIR="${DEST_DIR:-$REPO_DIR/.bin/llama}"

OS="$(uname -s)"
ARCH="$(uname -m)"

case "${OS}:${ARCH}" in
  Linux:x86_64)  ASSET="llama-${LLAMA_TAG}-bin-ubuntu-x64.tar.gz" ;;
  Linux:aarch64) ASSET="llama-${LLAMA_TAG}-bin-ubuntu-arm64.tar.gz" ;;
  Darwin:arm64)  ASSET="llama-${LLAMA_TAG}-bin-macos-arm64.tar.gz" ;;
  *)
    echo "Unsupported platform ${OS}:${ARCH}; compile llama.cpp from source." >&2
    exit 1
    ;;
esac

mkdir -p "$DEST_DIR"
URL="https://github.com/ggml-org/llama.cpp/releases/download/${LLAMA_TAG}/${ASSET}"
echo "Downloading ${URL} -> ${DEST_DIR}"
curl -fL "$URL" -o "${DEST_DIR}/${ASSET}"
tar -xzf "${DEST_DIR}/${ASSET}" -C "$DEST_DIR"
rm -f "${DEST_DIR}/${ASSET}"

BIN="$(find "$DEST_DIR" -type f -name llama-server | head -n 1)"
if [ -z "$BIN" ]; then
  echo "ERROR: llama-server binary not found after extraction" >&2
  exit 1
fi
chmod +x "$BIN"
echo "READY: $BIN"
"$BIN" --version | head -n 5 || true

