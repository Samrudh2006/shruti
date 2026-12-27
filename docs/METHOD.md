# Method

Everything in this file is a decision that changes a number. Each one is stated
so a reader can disagree with it and recompute.

## 1. What a run is

One run = one STT backend + one TTS backend + one corpus + one machine. The
runner records:

- the machine (CPU model, core count, RAM, GPU, library versions) and a
  fingerprint hash of it;
- the exact backend settings (model id, compute type, threads, beam size);
- every clip: its reference, its hypothesis, its duration, its wall time, and
  every derived metric;
- every synthesised clip: the text, the audio duration, the synthesis time, and
  the transcript that came back when it was fed to the STT leg again.

Averages are computed from those per-clip records at report time. Nothing in the
published table is typed by hand, and any row can be recomputed from the JSON.

## 2. Warmup

Every backend runs once on the first clip before measurement, and that run is
excluded. The first call of a CTranslate2 model loads weights and allocates
buffers; including it inflates the p50 by a factor of ten on a short corpus.
The number of warmup runs is recorded in the results file.

## 3. Repetitions

`--reps` runs each clip N times and the median is reported; all samples are kept
in the clip record. The published table uses `--reps 1` for breadth and one
separate run at `--reps 5` on five clips to measure the noise floor, so a reader
can see whether a reported difference is larger than run-to-run variation.

## 4. Text normalisation

Applied before any error rate is computed:

1. Unicode NFKC.
2. Zero-width characters removed.
3. Lower-cased. This only affects Latin script; Indic scripts have no case.
4. Punctuation and symbols removed (Unicode categories P* and S*), replaced by a
   space. Indic combining marks (categories Mn/Mc) are kept, because removing
   them would change the word.
5. Whitespace collapsed.

Not applied: inverse text normalisation. "20" and "twenty" are different tokens,
so a model that writes digits where the reference has words is charged for it.
That is why every table also carries `WER excluding numerals` - the same score
with digit-bearing tokens dropped from both sides - so a reader can separate a
genuine recognition failure from a formatting convention.

No stemming, no transliteration, no language model. Normalisation is deliberately
dumb so that it cannot favour one model's output style.

## 5. Confidence intervals

Per-clip WERs are resampled with replacement 2000 times (fixed seed) and the 2.5th
and 97.5th percentiles are reported. With twelve clips the interval is wide, and
it is printed next to the point estimate for exactly that reason: a difference
smaller than the interval is not a difference.

## 6. Time to first text

A true streaming measurement needs a streaming engine. faster-whisper is a batch
engine, so instead the runner transcribes growing prefixes of the clip - 0.5 s,
1.0 s, 1.5 s ... up to 3.0 s - and reports the wall time of the first prefix that
produces any text.

Bias, stated plainly: a real streaming engine can emit before the prefix has been
fully processed, so this number is an upper bound on what a streaming
implementation could achieve, and it is higher than the whole-clip time for short
clips. It is a comparative instrument, not a promise about any particular
product.

## 7. TTS measurement

Each corpus supplies its own reference sentences, so speech out is measured on
the same content as speech in. For every reference:

- synthesis wall time;
- audio duration and real-time factor (`synth_ms / audio_ms`);
- time to first audio. For the VITS models measured here, synthesis is not
  streaming, so time to first audio equals total synthesis time; the results file
  records `"streaming": false` so this cannot be mistaken for a streaming figure;
- round-trip WER: the synthesised audio is transcribed by the same STT backend and
  scored against the text that produced it. This measures intelligibility, which
  is what breaks a voice agent. It is not a MOS and is not presented as one.

## 8. The composite

```
quality_stt = 1 - min(1, WER)
quality_tts = 1 - min(1, round_trip_WER)
quality     = sqrt(quality_stt * quality_tts)
turn_ms     = p50(STT finalise) + p50(TTS time to first audio)
VTS         = 100 * quality * (budget_ms / (budget_ms + turn_ms))
```

Why geometric rather than arithmetic: a pipeline with perfect recognition and
unintelligible speech output is not half-good, it is unusable, and the geometric
mean punishes the weaker leg. Why this latency curve: it is 1.0 at zero, 0.5 at
the budget, and never reaches zero, so latency degrades a score smoothly instead
of clipping.

When the TTS leg was not measured for a run, quality falls back to the STT leg
alone and the report says so; a missing measurement is never written as a zero.

The default budget is 800 ms. That is a choice, not a law, so
`shruti` re-scores every pipeline under six weightings (400/800/1500 ms budgets;
geometric, arithmetic, STT-only, TTS-only quality) and reports each pipeline's
best and worst rank. A conclusion that only holds at one weighting is flagged as
unstable rather than published as a result.

## 9. Code-mixed speech

Three numbers, because one is not enough:

- **WER** on the code-mixed corpus;
- **English-word retention**: the share of Latin-script words in the reference
  that appear in the hypothesis. This is the failure that breaks a voice agent -
  the product name, the number, the medicine - and it can be lost while WER still
  looks acceptable;
- **word recall by script**: recall computed separately over Indic words and over
  English words inside the same sentences, so a reader can see which half of a
  mixed sentence the model drops.

## 10. What is excluded

- Synthetic audio. No TTS output is ever used as benchmark input for the STT leg;
  the STT leg is measured on human recordings only. TTS output is used solely for
  the round-trip intelligibility check, and is labelled as such.
- Runs from the `fake` backends. They exist for tests and CI; the report drops
  them unless explicitly asked, and stamps them `synthetic`.
- Results from different machines in one table. The report warns when merged
  results carry more than one hardware fingerprint.

## 11. The in-browser measurement on the page

The page has a second mode that is not a published run and is not in the
results files: the visitor's own audio, measured in their own tab. It exists
because a reader who cannot run a Python harness should still be able to put a
number on a pipeline, and because "pick one of our committed runs" is not a
measurement of anything they care about.

What it does, and where each number comes from:

- The clip is decoded by the browser's own decoder to mono at 16 kHz. Audio never
  leaves the device; the weights are fetched from the Hugging Face CDN once and
  cached by the browser.
- The model is a quantised ONNX build of whisper-tiny, base or small, run through
  transformers.js in WebAssembly in the same tab. Latency is therefore the
  visitor's device and browser, not the one-core box in section 1, and the page
  says so beside the number.
- WER, CER, script purity, code-mix fidelity and word recall by script use the
  same definitions as sections 4 and 9, ported to JavaScript line for line from
  `shruti/metrics.py`. WER and CER need the visitor's own reference text; a
  transcript cannot be scored against itself, so the page asks for it and says
  what is missing when it is absent.
- Time to first text is measured from the first streamed token, not the prefix
  probe of section 6, because a streamer exists in the browser. The two are not
  the same measurement and are never compared.
- The TTS leg is the browser's speech synthesiser, timed from the call to the
  moment audio starts. That is a proxy for time to first audio, not MMS or piper
  on a measured machine. When the browser has no voice, the synthesiser fails or
  nothing starts within five seconds, the page reports the leg as unmeasured
  rather than showing a number.
- The composite uses the formula of section 8 unchanged, with the two legs it has.
  A visitor run is never written to `runs/` and never appears in the published
  table.
- The run files the console checks are the ones the site ships, at `docs/runs/`,
  read same-origin. `scripts/check_runs_copy.py` fails if that copy stops being
  byte-identical to `runs/`, so the page can never check a reader's numbers
  against a later commit fetched past the page.
- The engine is a version-pinned third-party release imported at run time.
  `scripts/check_engine.py` fetches exactly that URL and fails on any change to
  its bytes, so the page cannot silently execute a build nobody reviewed.
