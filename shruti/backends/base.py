"""Backend interfaces.

An STT backend turns an audio file into text and reports how long it took. A TTS
backend turns text into a WAV file and reports how long it took and how much
audio it produced. Nothing else is required, which is why a new model can be
added in about thirty lines and why the scoring half of the benchmark has no
model dependencies at all.
"""

__all__ = ["STTResult", "TTSResult", "STTBackend", "TTSBackend"]


class STTResult(object):
    def __init__(self, text, duration_s=None, language=None, segments=None, meta=None):
        self.text = text or ""
        self.duration_s = duration_s
        self.language = language
        self.segments = segments or []
        self.meta = meta or {}


class TTSResult(object):
    def __init__(self, path, sample_rate, duration_s, meta=None):
        self.path = path
        self.sample_rate = sample_rate
        self.duration_s = duration_s
        self.meta = meta or {}


class STTBackend(object):
    spec = "base"
    language_agnostic = False

    def transcribe(self, audio_path, language=None, task="transcribe"):
        raise NotImplementedError

    def warmup(self, audio_path=None, language=None):
        return None

    def info(self):
        return {"spec": self.spec}


class TTSBackend(object):
    spec = "base"
    sample_rate = 16000

    def synthesize(self, text, out_path):
        raise NotImplementedError

    def warmup(self, text="warm up"):
        return None

    def info(self):
        return {"spec": self.spec}
