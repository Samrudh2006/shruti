# Changelog

## Unreleased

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
