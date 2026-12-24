#!/usr/bin/env bash
# The published measurement matrix. One invocation per pipeline so a failure
# loses one row, not the run.
set -u
cd "$(dirname "$0")/.."
LOG=bench/run.log
: > "$LOG"
run() {
  name="$1"; shift
  echo "=== $(date -u +%H:%M:%S) $name" | tee -a "$LOG"
  python3 -m shruti run "$@" --data data --out "runs/$name.json" >>"$LOG" 2>&1
  echo "--- exit $? $(date -u +%H:%M:%S)" | tee -a "$LOG"
}
COMMON="--limit 12 --reps 1 --warmup 1 --probe 2 --tts-clips 6"
run te-tiny  --suite fleurs-te --stt faster-whisper:tiny --tts mms:te $COMMON
run te-base  --suite fleurs-te --stt faster-whisper:base --tts mms:te $COMMON
run hi-tiny  --suite fleurs-hi --stt faster-whisper:tiny --tts mms:hi $COMMON
run hi-base  --suite fleurs-hi --stt faster-whisper:base --tts mms:hi $COMMON
run en-tiny  --suite fleurs-en --stt faster-whisper:tiny --tts mms:en $COMMON
run en-base  --suite fleurs-en --stt faster-whisper:base --tts mms:en $COMMON
run cm-tiny  --suite cm-bn-en --stt faster-whisper:tiny --tts mms:bn $COMMON
run cm-base  --suite cm-bn-en --stt faster-whisper:base --tts mms:bn $COMMON
run te-small --suite fleurs-te --stt faster-whisper:small --tts mms:te --limit 12 --reps 1 --warmup 1 --probe 1 --tts-clips 4
# repetition study: is the noise floor smaller than the differences we report?
run te-base-reps5 --suite fleurs-te --stt faster-whisper:base --tts mms:te --limit 5 --reps 5 --warmup 1 --probe 0 --tts-clips 3
echo "ALL DONE $(date -u +%H:%M:%S)" | tee -a "$LOG"
