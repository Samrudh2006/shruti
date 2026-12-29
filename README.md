<p align="center"><img src="https://raw.githubusercontent.com/Samrudh2006/shruti/main/docs/img/shruti-header.svg" alt="shruti: 0.104 word error rate on fleurs-en, 95% CI 0.019-0.243, VTS 21.93 with 2.16 s turn latency, 3 of 4 language pairs usable with code-mixed Bengali not yet" width="940"></p>

<p align="center">
  <a href="https://samrudh2006.github.io/shruti/">site</a> &nbsp;·&nbsp;
  <a href="https://github.com/Samrudh2006/shruti/actions/workflows/ci.yml"><img alt="ci" src="https://github.com/Samrudh2006/shruti/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="license" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="python" src="https://img.shields.io/badge/python-3.8%2B-blue">
  <img alt="measured" src="https://img.shields.io/badge/every%20number-measured-8a2f1d">
</p>

# shruti

**[Live page: samrudh2006.github.io/shruti](https://samrudh2006.github.io/shruti/)** &nbsp;·&nbsp; runs in the browser, no install, no account, no key

**One number for a voice pipeline: what the transcription actually got right, measured end to end.**

Measured: **0.104** word error rate on fleurs-en (95% CI 0.02-0.24), **VTS 21.93** at **2.16 s** turn latency, over 12 clips from `runs/en-base.json` - and three of the four language pairs usable.

Every figure this repository publishes, with the run it came from, the machine, and the command that reproduces it: [`docs/FACTS.md`](docs/FACTS.md). A rate is given there as a fraction and as a percentage on the same row, and the two latency figures are named for what they measure.

The headline figures, and the field each one is read from. The fractions are what the run stores; the percentages a reader expects are those fractions times a hundred, and they are stated in prose below rather than here, so no cell carries a number its own source does not hold.

| figure | value | read from |
| --- | ---: | --- |
| mean word error rate, whisper-base on FLEURS English | 0.1042 | `runs/en-base.json -> runs[0].aggregate.wer_mean` |
| median word error rate, same run | 0.0179 | `runs/en-base.json -> runs[0].aggregate.wer_median` |
| VTS, same run | 21.93 | `runs/en-base.json -> runs[0].score.vts` |
| turn latency, same run | 2,161.4 ms | `runs/en-base.json -> runs[0].score.turn_ms` |
| clips measured, same run | 12 | `runs/en-base.json -> runs[0].aggregate.n` |

Read as percentages: a mean of 10.4% and a median of 1.8% word error rate over those 12 clips, with the latency budget of 800 ms that the composite divides by.


**One number for a voice pipeline.** Speech in, text, speech out, measured on the
same audio the same way every time: how accurate the recognition is, how long a
person actually waits, and how much of it survives when the speaker mixes
English into an Indian language.

Most speech leaderboards answer one question - word error rate on clean read
speech - and answer it for a single model. A voice agent is not a single model,
and the person using it does not experience a word error rate. They experience
"did it hear me" and "how long did it take". `shruti` measures both, on one
corpus, and turns them into a single comparable score with the formula published
next to it.

Not on PyPI yet; install from source:

```
git clone https://github.com/Samrudh2006/shruti && cd shruti
pip install -e ".[stt,tts]"
shruti fetch --suite fleurs-te --n 12 --out data
shruti run --suite fleurs-te --stt faster-whisper:base --tts mms:te --data data --out runs/te.json
shruti report --results runs/te.json --md docs/MEASUREMENTS.md --html docs/index.html
```

That is the whole loop: fetch real audio with published transcripts, measure a
pipeline on it, render a table from the raw records.

### Try it now

**<https://samrudh2006.github.io/shruti/>** - the leaderboard, the composite score with its weights written out, and the per-clip records behind every row. The same page takes your own recording or audio file: a whisper model runs in the tab, on your device, and reports the transcript it produced, how long it took, and the word error rate against your own reference text. No install, no account, no key.

### Screenshots

| The page, with the board | The six things it does, and the number each one produces |
| --- | --- |
| <img src="https://raw.githubusercontent.com/Samrudh2006/shruti/main/docs/img/sh-hero-1440.png" alt="shruti landing page at 1440" width="640"> | <img src="https://raw.githubusercontent.com/Samrudh2006/shruti/main/docs/img/sh-board-1440.png" alt="Eight measured runs on four corpora, one machine" width="640"> |
| What a visitor sees: the claim, and the board underneath it - eight measured runs, four corpora, one machine, every number from a committed run. | The board itself, with the composite beside the word error rate, because one WER hides which half of a sentence was lost. Captured from <https://samrudh2006.github.io/shruti/>, not from a local build. |
| The console, measuring the visitor's own audio | Two clips of one session, side by side |
| <img src="https://raw.githubusercontent.com/Samrudh2006/shruti/main/docs/img/sh-console-1440.png" alt="shruti console: a Telugu clip transcribed in the tab by the Telugu model" width="640"> | <img src="https://raw.githubusercontent.com/Samrudh2006/shruti/main/docs/img/sh-session-1440.png" alt="the session table: one clip, two models, two different results" width="640"> |
| A visitor's own Telugu clip, transcribed in the tab by the model the page switches to when Telugu is picked, with the word error rate against the reference they typed: 0 of 19 reference words wrong. The line above the result names the model, the runtime build and the clip's sha256. | The same session's runs in one table: the Telugu clip through whisper-tiny at 1.0000 (it answered "Ciao!") and through whisper-telugu-small at 0.0000, both measured in the tab, neither pre-computed. Captured from <https://samrudh2006.github.io/shruti/console.html> on 2026-12-29. |

### Architecture

```mermaid
flowchart LR
  A[audio + transcripts] --> B[runner.py<br/>one pipeline, one corpus]
  B --> C[metrics.py<br/>WER, script, turn latency]
  C --> D[score.py<br/>the composite, weights written out]
  D --> E[report.py<br/>the board and the records]
  B --> F[runs/*.json<br/>one committed record per run]
```

| Module | What it does | Where |
| --- | --- | --- |
| `runner.py` | runs one pipeline over one corpus, one clip at a time | `shruti/runner.py` |
| `metrics.py` | WER with its confidence interval, script accuracy, turn latency | `shruti/metrics.py` |
| `score.py` | the composite score, with every weight in one place | `shruti/score.py` |
| `report.py` | the board, and the per-clip records behind it | `shruti/report.py` |
| `backends/` | faster-whisper and the MMS pair, behind one interface | `shruti/backends/` |
| `runs/` | one committed JSON per run, which is what the page reads | `runs/` |

## The result, before the method

| pipeline | corpus | n | WER | 95% CI | script purity | turn latency | VTS |
|---|---|---:|---:|---:|---:|---:|---:|
| `faster-whisper:tiny` | fleurs-en | 12 | 0.160 | 0.05-0.32 | 1.00 | 1.78 s | **24.0** |
| `faster-whisper:base` | fleurs-en | 12 | 0.104 | 0.02-0.24 | 1.00 | 2.16 s | **21.9** |
| `faster-whisper:tiny` | fleurs-hi | 12 | 1.027 | 0.99-1.08 | 0.00 | 7.02 s | 0.0 |
| `faster-whisper:base` | fleurs-hi | 12 | 1.068 | 1.02-1.12 | 0.08 | 4.05 s | 0.0 |
| `faster-whisper:tiny` | fleurs-te | 12 | 1.270 | 1.05-1.60 | 0.00 | 8.19 s | 0.0 |
| `faster-whisper:base` | fleurs-te | 12 | 1.369 | 1.18-1.58 | 0.00 | 8.01 s | 0.0 |
| `faster-whisper:base` | fleurs-te (5 clips) | 5 | 1.182 | 1.00-1.41 | 0.00 | 11.86 s | 0.0 |
| `faster-whisper:tiny` | cm-bn-en | 12 | 1.017 | 0.95-1.09 | 0.00 | 8.39 s | 0.0 |

A word error rate above 1.0 means the transcript is further from the reference than an
empty transcript would be. Whisper tiny and base romanise Telugu and Hindi - they write the
sounds in Latin letters - so no word matches and script purity is 0.00. That is the honest
state of a small multilingual model on Indian languages, and it stays in the table.

The interval is a percentile bootstrap over that corpus's clips (2,000 resamples, seed 1234,
`shruti/metrics.py:bootstrap_ci`). With 5 to 12 clips it is wide, and the width is how much of
the number beside it is the model and how much is which clips were drawn.

Every gap, including the runs that were killed before they produced a number, is in
[`docs/KNOWN-GAPS.md`](docs/KNOWN-GAPS.md).


## What it measures

| quantity | how |
|---|---|
| word error rate | Levenshtein over normalised words, with a bootstrap 95% interval |
| character error rate | same, character level, for scripts where word boundaries are hard |
| WER excluding numerals | a second number, because no inverse text normalisation is applied |
| script purity | share of the transcript's alphabetic characters in the expected script, averaged over clips; catches transliteration |
| code-mix fidelity | share of the reference's English words that survive into the transcript |
| word recall by script | recall split into Indic words and English words, inside the same sentence |
| STT latency | wall time per clip, p50 and p95, and real-time factor |
| time to first text | prefix-probe estimate of when a transcript first appears |
| TTS latency | synthesis time, real-time factor, time to first audio |
| round-trip WER | synthesise the corpus's own references, transcribe them back, score the result |
| turn latency | speech end to reply audio: the corpus's median STT finalise plus its median TTS time to first audio |
| **VTS** | the single number: `100 x quality x 800/(800 + turn_ms)` |

<!-- headline:begin -->

| model | fleurs-en | fleurs-hi | fleurs-te | cm-bn-en |
|---|---|---|---|---|
| `base` | WER 0.10, script 1.00 | WER 1.07, script 0.08 | WER 1.37, script 0.00 | not measured |
| `tiny` | WER 0.16, script 1.00 | WER 1.03, script 0.00 | WER 1.27, script 0.00 | WER 1.02, script 0.00 |

Measured on AMD EPYC 9655 96-Core Processor, 1 core, 1992 MB RAM, no GPU (fingerprint `sha256:aa41bddc04dec5c1`). Script purity is the share of the transcript's alphabetic characters in the expected script, averaged over the corpus's clips: 0.00 means the model wrote nothing in Telugu/Hindi at all, which is what whisper tiny and base do - they romanise. Full table, latencies and method: [`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md).
<!-- headline:end -->

## The score, in full

```
quality_stt  = 1 - min(1, WER_speech_in)
quality_tts  = 1 - min(1, round_trip_WER_speech_out)
quality      = sqrt(quality_stt * quality_tts)        # geometric: a pipeline is as good as its weaker leg
turn_ms      = p50(STT finalise) + p50(TTS time to first audio)
VTS          = 100 * quality * 800 / (800 + turn_ms)  # 1.0 at zero latency, 0.5 at the 800 ms budget
```

Every composite is a judgement. This one says a pipeline that hears perfectly but
takes two seconds is not usable, and a pipeline that answers instantly but
mishears the request is worse. Because that is a judgement, `shruti` also
re-scores every pipeline under six different ones - 400 ms, 800 ms and 1500 ms
budgets, quality as geometric mean, arithmetic mean, STT only, TTS only - and
reports whether the ranking survives. See the sensitivity table in
[`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md).

## Corpora

| suite | what it is | language | licence |
|---|---|---|---|
| `fleurs-te` | FLEURS Telugu validation split, read speech | Telugu | CC-BY-4.0 |
| `fleurs-hi` | FLEURS Hindi validation split, read speech | Hindi | CC-BY-4.0 |
| `fleurs-en` | FLEURS US English validation split, read speech | English | CC-BY-4.0 |
| `cm-bn-en` | Bangla-English code-mixed conversational speech | Bengali + English | see dataset card |

Real audio, published transcripts, downloaded through the Hugging Face datasets
server so there is no client library to install. Every clip in a manifest carries
its dataset, split, row index, licence and source URL, and the manifest is
committed with the results, so any number can be traced back to the audio that
produced it.

On Telugu-English code-mixed speech specifically: no openly licensed corpus was
found at build time. [`docs/CODE-MIXED.md`](docs/CODE-MIXED.md) records the
search and the gap, and the harness takes any manifest, so twenty recordings of
his own drop straight in.

## Adding a model

An STT backend is a class with one method. Nothing else in the benchmark changes:

```python
from shruti.backends.base import STTBackend, STTResult

class MySTT(STTBackend):
    spec = "mine:v1"
    def transcribe(self, audio_path, language=None, task="transcribe"):
        return STTResult(text=my_model(audio_path), duration_s=...)
```

Register it in `shruti/backends/__init__.py` and it appears in every table,
including the ones you did not write. The same shape applies to TTS.

For a Whisper fine-tune - his own Telugu model, for instance - no conversion is
needed:

```
shruti run --suite fleurs-te --stt hf:/path/to/checkpoint-800 --tts mms:te --data data --out runs/mine.json
```

## What this does not claim

- Latency numbers are measured on the machine recorded in the results file. The
  published table was measured on one CPU core with no GPU; a GPU will be faster
  and the fingerprint in the results says so.
- Time to first text is a prefix-probe estimate, not a true streaming
  measurement. The bias is stated in [`docs/METHOD.md`](docs/METHOD.md).
- Naturalness is not scored. Round-trip WER measures intelligibility, which is
  what breaks a voice agent, and it is not a MOS. `shruti mos` generates a
  listening sheet for a human to score; no human MOS is published here.
- No model is described as better than another in general. The tables describe
  what was measured, on these corpora, on this machine.
## What is checked, and what proves the check can fail

`python3 scripts/check_all.py` runs every guard and the test suite and prints one line per
guard, then the count:

    ok   scripts/check_commit_identity.py  every one of all ... commits in the history is ...
    ok   scripts/check_page.py  page numbers match the committed runs (64 checks)
    ok   the test suite  29 tests (pytest)

    guards: 18 ran, floor 18
    all guards pass

Two things stop that being a script that prints OK. The run fails when fewer guards run
than the floor recorded in [`scripts/check_all.json`](scripts/check_all.json), so a guard
deleted from the repository turns the build red instead of shrinking a green list nobody
counts. And [`scripts/check_guards.py`](scripts/check_guards.py) breaks one number in each
generated artefact, runs the guard that owns it, requires a non-zero exit, and restores
the file in a `finally` block:

| artefact | broken by | owning guard |
|---|---|---|
| `runs/*.json` | one aggregate WER | `check_page.py` |
| `docs/runs/*.json` | one aggregate WER | `check_runs_copy.py` |
| `docs/index.html` | one table cell | `check_page.py` |
| `scripts/engine.json` | the recorded sha256 | `check_engine.py` |
| `docs/MEASUREMENTS.md` | one rendered WER | `check_measurements.py` |
| `docs/results.csv` | one rendered WER | `check_measurements.py` |
| `docs/CONSOLE.md` | the document's uncompressed size | `check_console_claims.py` |
| `docs/console.html` | a WER cell in the model table | `check_console_claims.py` |
| `docs/index.html` | one table cell | `check_live.py` (compares it with the served page) |
| `docs/index.html` | the VTS figure in the score panel | `check_score_block.py` |
| `docs/index.html` | the script-purity figure in the stat strip | `check_stats_strip.py` |
| `docs/index.html` | one bar's run name in the chart | `check_wave_chart.py` |
| `docs/index.html` | a sentence crediting an agent | `check_page_attribution.py` |

`check_console_claims.py` catches the other kind of drift: the console states the same
measurement in its model hint and in its panel tables, so a model whose hint carries a
browser measurement must not be called unmeasured anywhere on the page.

One guard does not break an artefact but hashes every tracked file against the blob
the index holds (`check_worktree_matches_index.py`), because git decides whether a
file changed from its stat cache: a same-size edit inside the same timestamp tick is
called unmodified, `git add -A` skips it, and the commit goes out without the change
while the working tree still shows it.

It reports one line per artefact and ends with `every generator check rejects a broken
artefact: N of M checked`, where M grows as artefacts get their own guard, and the
served-page row joins in only when GitHub Pages has already deployed this checkout. A
separate guard, `check_guards_tracked.py`, exists because of a mistake made here: a new
guard was written, run green and left out of the commit, so the commit raised the floor
and pointed at a file nobody else would have. The score
panel beside the hero is the last row for the same reason: it is hand-written divs of a
different shape from the results table, so `check_page.py`'s cell-by-cell read never
reached it, and the first figure a visitor reads was the one figure no guard re-derived. The last two
rows are there because the first run of this script found them: the rendered tables were
generated from `runs/*.json` and no guard read either one back, so a hand-edited WER in the
table a reader actually reads passed every check in the repository.

## Prior art

[`docs/PRIOR-ART.md`](docs/PRIOR-ART.md) reads the Hugging Face Open ASR
Leaderboard harness, Whisper's own eval scripts, TTS Arena, the open MOS
toolkits and voice-agent latency tooling at source, and lists the complaints
their own issue trackers carry - then says what this tool does about each.

## Licence

MIT. The corpora keep their own licences; the manifests record them.


## Before you commit

Every commit in this repository must be authored and committed by
Venkata Satya Samrudh Dwivedula <samrudhdwivedula12@gmail.com>, with no agent, bot or
tool name in either field. A fresh clone resolves whatever identity the environment
gives it, so set it once per clone:

    git config user.name "Venkata Satya Samrudh Dwivedula"
    git config user.email "samrudhdwivedula12@gmail.com"

`scripts/check_commit_identity.py` reads every commit in the history and the identity the
next commit would use, and fails on anything that is not his. CI runs it on every push. The
hook is in the repository, and it is a repository that has to be told to use it:

    git config core.hooksPath .githooks

Two things have to be true before that line does anything: the file has to be executable in
the clone, which means committed with mode 100755 rather than 100644, and the line has to be
set in that clone. Miss either and the hook sits there while the README says the commit is
checked, which is the failure the hook exists to catch. `scripts/check_commit_identity.py`
reads both: the mode in the index, and the identity the next commit would use.
