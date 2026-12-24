"""Deterministic fake backends.

These exist so the test suite and CI can exercise the whole pipeline - manifest,
timing, scoring, report - in two seconds on any machine. A run that uses them is
stamped ``"synthetic": true`` and the report refuses to put it in a published
table. They are never used for a measurement.
"""

import os

from .. import audio as audio_mod
from .base import STTBackend, STTResult, TTSBackend, TTSResult

__all__ = ["FakeSTT", "FakeTTS"]


class FakeSTT(STTBackend):
    spec = "fake:stt"

    def __init__(self, text="fake transcript", duration_s=3.0, **kwargs):
        self.text = text
        self.duration_s = duration_s

    def transcribe(self, audio_path, language=None, task="transcribe"):
        return STTResult(text=self.text, duration_s=self.duration_s, language=language)

    def info(self):
        return {"spec": self.spec, "family": "fake", "synthetic": True}


class FakeTTS(TTSBackend):
    spec = "fake:tts"
    sample_rate = 16000

    def __init__(self, seconds=1.0, **kwargs):
        self.seconds = seconds

    def synthesize(self, text, out_path):
        n = int(self.sample_rate * self.seconds)
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        audio_mod.write_wav(out_path, [0] * n, self.sample_rate)
        return TTSResult(out_path, self.sample_rate, self.seconds)

    def info(self):
        return {"spec": self.spec, "family": "fake", "synthetic": True}
