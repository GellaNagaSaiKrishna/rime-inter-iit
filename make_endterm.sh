#!/usr/bin/env bash
# Assemble the end-term submission in ../submission and, once report.pdf is there, zip exactly the seven components.
#
#   bash make_endterm.sh                      # refresh evaluation.zip, data_manifest.csv, summary.md, check every file
#   bash make_endterm.sh --final              # also build the archive (needs submission/report.pdf)
#   ARCHIVE=3089_endterm.zip ZIP_PASSWORD=... bash make_endterm.sh --final   # name and optional password
#
# outputs.zip is copied unchanged and must hash to outputs_hash.txt. code.zip is built separately
# (evidence/checks/code_zip_build.txt) and only checked here.
set -euo pipefail
cd "$(dirname "$0")"
SUB=$(realpath ../submission)
ARCHIVE=${ARCHIVE:-3089_endterm.zip}
LOCKED=$(cat outputs_hash.txt)
CODE_SHA=7bb15a344c261d5fb8dc8546358f51c0f54cb04f3b553627c8b570e27fa66323
mkdir -p "$SUB"

# evaluation.zip: required measurements and the additional comparisons cited in the report, results only
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
E=evidence; D=$tmp/evaluation
mkdir -p $D/{part2_automatic_measures,part2_language_id_checks,part2_posthoc_frontend,part4_label_free_checks}
cp submission_src/evaluation_README.md $D/README.md
cp $E/part2/scores_endterm/{summary.csv,points.json,per_item.csv,command.sh,run.log} $D/part2_automatic_measures/
cp $E/part2/checks_endterm/{checks.json,per_item_checks.csv,command.sh,run.log,make_figure.py} $D/part2_language_id_checks/
cp -r $E/part2/frontend_posthoc/{README.md,digit_split.csv,scores_vs_v1,scores_vs_stock,commands.sh} $D/part2_posthoc_frontend/
cp $E/part4/metadata_summary/{summary.csv,summary_ci.csv,summary.json,analyze.py,run.log} $D/part4_label_free_checks/
find $D -exec touch -d '2026-12-06 12:00:00 UTC' {} +
rm -f "$SUB/evaluation.zip"
(cd $tmp && find evaluation -type f | sort | TZ=UTC zip -q -X -D "$SUB/evaluation.zip" -@)

cp submission_src/data_manifest.csv submission_src/summary.md "$SUB/"
[ -f "$SUB/outputs.zip" ] || cp outputs.zip "$SUB/outputs.zip"

# checks
fail=0
chk() { if eval "$2"; then echo "ok    $1"; else echo "FAIL  $1"; fail=1; fi; }
chk "outputs.zip hash = $LOCKED" '[ "$(sha256sum "$SUB/outputs.zip" | cut -d" " -f1)" = "$LOCKED" ]'
chk "code.zip hash = ${CODE_SHA:0:12}..." '[ "$(sha256sum "$SUB/code.zip" | cut -d" " -f1)" = "$CODE_SHA" ]'
chk "demo.mp4 at most 240 s" '[ "$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$SUB/demo.mp4" | cut -d. -f1)" -le 240 ]'
chk "summary.md has no semicolons" '! grep -q ";" "$SUB/summary.md"'
chk "data_manifest.csv parses, 7 columns" 'python3 -c "import csv,sys; r=list(csv.reader(open(sys.argv[1]))); assert len({len(x) for x in r})==1 and len(r[0])==7" "$SUB/data_manifest.csv"'
chk "report.pdf present" '[ -f "$SUB/report.pdf" ]'
[ "${1:-}" = "--final" ] || { echo "(no archive built; run with --final)"; exit $fail; }
[ $fail = 0 ] || { echo "checks failed, archive not built"; exit 1; }

FILES="report.pdf code.zip outputs.zip evaluation.zip data_manifest.csv demo.mp4 summary.md"
OUT=$(realpath ..)/$ARCHIVE
rm -f "$OUT"
if [ -n "${ZIP_PASSWORD:-}" ]; then
    (cd "$SUB" && zip -q -X -0 -P "$ZIP_PASSWORD" "$OUT" $FILES)
else
    (cd "$SUB" && zip -q -X -0 "$OUT" $FILES)
fi
# verify in a clean folder: seven files, nothing else, outputs hash
v=$(mktemp -d); (cd $v && unzip -q ${ZIP_PASSWORD:+-P "$ZIP_PASSWORD"} "$OUT")
[ "$(ls -A $v | sort | tr '\n' ' ')" = "$(echo $FILES | tr ' ' '\n' | sort | tr '\n' ' ')" ] || { echo "FAIL archive contents"; ls -A $v; exit 1; }
[ "$(sha256sum $v/outputs.zip | cut -d' ' -f1)" = "$LOCKED" ] || { echo "FAIL outputs.zip hash in archive"; exit 1; }
rm -rf $v
echo "built $OUT ($(du -h "$OUT" | cut -f1)), seven files, outputs.zip hash matches"
