# Changelog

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
