#!/usr/bin/env bash
# Commit and push Part3 progress to the part3 branch every hour while run_test_baseline.sh runs,
# then make one last commit when it finishes.
# Usage (detached):  setsid nohup bash auto_push.sh > outputs/auto_push.log 2>&1 < /dev/null &
set -uo pipefail

REPO=/kaggle/working/rime-inter-iit
BRANCH=part3
OUT=Part3/part3_v6/part3_baseline/outputs
INTERVAL=${INTERVAL:-3600}

cd "$REPO"

count() { [ -f "$1" ] && grep -c . "$1" || echo 0; }
wavs()  { ls "$1"/*.wav 2>/dev/null | wc -l; }

# Short message describing how far the run has got.
message() {
  local rw maya omni maya_asr omni_asr
  rw=$(count $OUT/test_baseline_rewrites.jsonl)
  maya=$(wavs $OUT/test_baseline_maya_wavs); omni=$(wavs $OUT/test_baseline_omnivoice_wavs)
  maya_asr=$(count $OUT/test_baseline_maya_asr.jsonl); omni_asr=$(count $OUT/test_baseline_omnivoice_asr.jsonl)
  if [ -f $OUT/test_baseline_omnivoice_audio_summary.csv ]; then echo "part3: test baseline results (maya, omnivoice)"
  elif [ "$maya_asr$omni_asr" != "00" ]; then echo "part3: test baseline asr maya $maya_asr/100, omnivoice $omni_asr/100"
  elif [ "$omni" -gt 0 ]; then echo "part3: test baseline omnivoice audio $omni/100"
  elif [ "$maya" -gt 0 ]; then echo "part3: test baseline maya audio $maya/100"
  else echo "part3: test baseline rewrites $rw/100"
  fi
}

push_once() {
  git checkout -q "$BRANCH" || { echo "not on $BRANCH, skipping"; return; }
  git add Part3/part3_v6 Part3/Rime_Baseline_with_audio
  if git diff --cached --quiet; then echo "$(date '+%F %T') nothing new"; return; fi
  local msg; msg=$(message)
  git commit -q -m "$msg" && echo "$(date '+%F %T') committed: $msg"
  git pull -q --rebase origin "$BRANCH" || { git rebase --abort 2>/dev/null; echo "pull failed, will retry next hour"; return; }
  git push -q origin "$BRANCH" && echo "$(date '+%F %T') pushed" || echo "push failed, will retry next hour"
}

running() { pgrep -f "bash run_test_baseline.sh" >/dev/null; }

while running; do
  sleep "$INTERVAL" & wait $!
  push_once
done
push_once            # final results once the run has finished
echo "$(date '+%F %T') run finished, auto_push stopped"
