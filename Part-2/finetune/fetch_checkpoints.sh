#!/usr/bin/env bash
# Download the two frozen OmniVoice fine-tunes into checkpoints/{v1,baseline}/checkpoint-600 and check them against
# omnivoice_{v1,baseline}.sha256 (weights, config, tokenizer and the copied audio tokenizer; no optimizer state).
#
#   V1_URL=<link to omnivoice_v1.zip> BASELINE_URL=<link to omnivoice_baseline.zip> bash fetch_checkpoints.sh
# v1 = our system (Parts 1-3 voice), baseline = the Part 1 voice-gain baseline. Links are in Part-2/finetune/README.md.
set -euo pipefail
cd "$(dirname "$0")"
for r in v1 baseline; do
    var=$( [ $r = v1 ] && echo V1_URL || echo BASELINE_URL )
    url=${!var:?set $var to the download link of omnivoice_$r.zip}
    mkdir -p checkpoints/$r
    curl -fL -o checkpoints/omnivoice_$r.zip "$url"
    unzip -q -o checkpoints/omnivoice_$r.zip -d checkpoints/$r
    rm checkpoints/omnivoice_$r.zip
    sha256sum -c omnivoice_$r.sha256
done
echo "checkpoints/{v1,baseline}/checkpoint-600 match the frozen hashes"
