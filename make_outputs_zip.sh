#!/usr/bin/env bash
# Zip outputs/ into outputs.zip (sorted, no timestamps from the filesystem) and write outputs_hash.txt.
set -euo pipefail
cd "$(dirname "$0")"
rm -f outputs.zip
(cd outputs && find . -type f | sort | sed 's|^\./||' | TZ=UTC zip -q -X -D ../outputs.zip -@)
sha256sum outputs.zip | awk '{print $1}' > outputs_hash.txt
echo "outputs.zip $(cat outputs_hash.txt)"
