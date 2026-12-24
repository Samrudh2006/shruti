# Known gaps in the published measurement

A measurement is only worth what its gaps are worth. These are the ones in the
current published table.

## Runs that did not complete

- **whisper-small on FLEURS Telugu**: killed by the OOM killer (exit 137) on the
  1-core, 2 GB machine used for these measurements. No number is published for
  it. Run it on a machine with more RAM (or a GPU) to fill that row.
- **whisper-base on the code-mixed corpus**: same cause, same treatment. The
  code-mixed clips are longer (up to 80 s), and base plus the TTS model exceeded
  the box. Only tiny is published for that corpus.

Neither failure was written up as a number. A killed run is a missing
measurement, not a bad score.

## Things this table does not measure

- **Telugu-English code-mixed speech.** No openly licensed corpus with audio and
  transcripts was found; the code-mixed row here is Bengali-English. See
  `docs/CODE-MIXED.md`.
- **Naturalness.** Round-trip WER measures intelligibility. It is not a MOS and
  no listening panel was run. `shruti mos` produces the sheet for one.
- **GPU latency.** Every latency number here is from one CPU core. A GPU will be
  faster, and the results file records the machine so the two are never blended
  silently.
- **Streaming latency.** Time to first text is a prefix-probe estimate, not a
  streaming engine's real figure. See `docs/METHOD.md` section 6.
- **More than 12 clips per corpus.** Enough to see a large effect (a model that
  romanises versus one that transcribes), not enough to resolve a small one.
  The confidence interval is printed beside every WER for exactly this reason.

## Reproducing

```
pip install -e ".[stt,tts]"
shruti fetch --suite fleurs-te,fleurs-hi,fleurs-en,cm-bn-en --n 12 --out data
bash bench/run_all.sh          # the published matrix
shruti report --results 'runs/*.json' --md docs/MEASUREMENTS.md --html docs/index.html
```

On a 1-core box this takes about 25 minutes; the driver writes one result file
per pipeline so a failure costs one row, not the run.
