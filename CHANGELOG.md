# Changelog

## Unreleased

- The three shared guards from soc-suite are in the sweep: `check_staged.py`
  (blob hashes against HEAD, run before every commit with `--intends-all`),
  `check_readme_numbers.py` (a table row's numbers against the file the row names)
  and `check_svg_claims.py` (a drawing's numbers against `results/figures.json`).
  All three run in CI as well. What they found here is in the commit that brought
  them in: the README had no table naming its sources, and the header had no claims
  file, so neither check could examine anything.
- `scripts/check_header_svg.py` reads the figures drawn into
  `docs/img/shruti-header.svg` and holds each to `results/figures.json`, failing on
  any figure-shaped number the check does not know about. The header had carried
  "95% CI 0.019-0.243" with no file behind those bounds; they are now entries read
  from `runs/en-base.json`, the language-pairs claim is published as "3 of 4" in the
  form the header draws, and the README alt text states every drawn figure. Adapted
  from chainfish 8e18946. The check runs in the guard sweep and in CI.
- `results/figures.json` lists every figure this repository publishes as
  `{name, value, file, keys, note}`, so a citing project reads one file at HEAD
  instead of restating a number. It is generated from the files that own each
  figure by `scripts/render_figures.py --write`; `--check` resolves every key in
  its file, compares it to the published value, and fails on any disagreement - a
  hand-edited value, a key that no longer resolves, or a source file that moved. A
  claim with no field to read carries `derivable: false` and must still appear in
  the file that explains it. The check also runs in CI.
- `scripts/check_guards.py` invoked the renderer guards without `--check`, so three
  of its cases were "rejected" by argparse (exit 2) rather than by the guard
  reading a broken artefact. Those cases now pass the flag CI passes, and an
  exit 2 with a usage message is counted as a hole instead of a rejection. 19 of
  19 owning guards now reject their broken artefact on the guard's own terms.
- `scripts/check_ci_parity.py` fails when CI runs a check that nothing local
  runs. It reads the workflows, compares them with what `scripts/check_all.py`
  enumerates, and counts a check as covered when a guard or a test runs it with
  `--check`. The runner now also enumerates `build_*.py` that answer `--check`, so
  a builder added tomorrow is run locally the day it is added rather than the day
  someone notices. `scripts/check_all.json` carries an empty
  `ci_parity_exceptions` block: no declarations today, because every check CI runs
  is already run by the runner. An entry there means a check CI runs that the
  runner cannot, and it has to carry the reason.
- `docs/FACTS.md` states every published figure with the run it came from, the
  command that reproduces that run, and what the figure measures. It is derived
  from `runs/*.json` by `scripts/render_facts.py --write`, and `--check` fails
  when the file and the runs disagree. A rate is given as a fraction and as a
  percentage on the same row; turn latency and the latency budget are named
  separately, because one is measured and the other is a weight in the formula.
  Another project can cite this file instead of restating the number.
- The script tags carry a token derived from the file they load, and
  `scripts/render_asset_versions.py --check` fails on a stale one. GitHub Pages
  serves `.js` with `max-age=600`, so a returning visitor ran the previous
  `sample-run.js` for ten minutes after a deploy and a fix looked like it had not
  landed. The token is the first twelve hex of the file's SHA-256.
- The run control loads the plain ONNX Runtime build before the asyncify one: the
  wasm file is 2.7 MB on the wire instead of 4.7 MB, with the same transcript,
  which is the build the console already measured.
- The landing page's run control loaded a runtime build that does not exist: the
  pinned ONNX Runtime URL was eight characters of a commit hash short, so every
  click ended in "no available backend found" against a 404. The pin now matches
  the console's, the build's module digests are recorded in `scripts/engine.json`,
  and `check_engine.py` fetches both files, fails on a changed build, and fails if
  the two pages pin different ones.
- The run box no longer starts empty. The published result - the transcript, the
  word error rate, the wrong-word count, the decode time on the measured machine,
  the clip's sha256 - is written into the page itself, so it is on screen before
  the model is fetched. The script then hashes the committed run, checks every
  figure the page states against it, and prints the digest it verified; pressing
  the button runs whisper-tiny underneath the numbers, with its phase and seconds
  in the status pill, and relabels the block "computed in this tab, just now",
  keeping the published row beside it so the two can be compared. A guard holds
  the published row to the run file and to the clip's sha256, and rejects the page
  if the block is hidden at load.
- The page now measures the visitor's own audio. Record or drop a clip, and a
  quantised whisper model runs in the tab through transformers.js: the
  transcript it produced, decode wall time, real-time factor, time to first
  text, script purity, and - against the visitor's own reference text - word
  error rate, character error rate, code-mix fidelity and word recall by
  script. The TTS leg is the browser's own synthesiser, timed to first audio,
  and the composite follows the published formula. Nothing is pre-computed and
  nothing is uploaded; the page says where each number came from.

## 0.1.0 - 2026-12-24

First release.

- Measures a full voice pipeline - speech in, text, speech out - on real corpora
  with published transcripts: WER, CER, script purity, code-mix fidelity, word
  recall by script, STT latency and real-time factor, time to first text, TTS
  synthesis time and real-time factor, round-trip intelligibility WER, and turn
  latency.
- One comparable number per pipeline (VTS), with its formula published and a
  sensitivity table that re-ranks every pipeline under six different weightings.
- Four corpora: FLEURS Telugu, Hindi and English, plus a real Bangla-English
  code-mixed conversational set.
- Backends: faster-whisper (any size), any Hugging Face Whisper checkpoint
  directory (for fine-tunes), Meta MMS TTS, piper TTS. Adding another backend is
  one class with one method.
- CLI on Windows, Linux and Termux: `doctor`, `suites`, `fetch`, `run`, `report`.
- Every result file records the machine it was measured on and refuses to mix
  machines in one table without saying so.
