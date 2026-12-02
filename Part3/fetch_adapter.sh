#!/usr/bin/env bash
# Download the frozen frontend adapter into lora_out/ and check it against lora_out.sha256.
#
#   ADAPTER_URL=<public zip of lora_out> bash fetch_adapter.sh     # public link (for judges)
#   KAGGLE_DATASET=<owner/name> KAGGLE_API_TOKEN=<token> bash fetch_adapter.sh   # team copy on Kaggle (private)
set -euo pipefail
cd "$(dirname "$0")"
FILES=$(awk '{print $2}' lora_out.sha256 | sed 's|^lora_out/||')
mkdir -p lora_out
if [ -n "${ADAPTER_URL:-}" ]; then
    tmp=$(mktemp -d ./.adapter.XXXX); trap 'rm -rf "$tmp"' EXIT
    curl -fL -o "$tmp/lora_out.zip" "$ADAPTER_URL"
    unzip -q "$tmp/lora_out.zip" -d "$tmp/x"
    src=$(dirname "$(find "$tmp/x" -name adapter_model.safetensors | head -1)")
else
    tmp=$(mktemp -d ./.adapter.XXXX); trap 'rm -rf "$tmp"' EXIT
    : "${KAGGLE_DATASET:?set ADAPTER_URL, or KAGGLE_DATASET and KAGGLE_API_TOKEN}"
    kaggle datasets download "$KAGGLE_DATASET" -p "$tmp" --unzip
    src=$tmp
fi
for f in $FILES; do cp "$src/$f" lora_out/; done
sha256sum -c lora_out.sha256
echo "lora_out/ matches the frozen hashes"
