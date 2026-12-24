"""piper TTS backend (ONNX, very fast on CPU).

Optional: only used when piper-tts is installed. English voices ship upstream;
Telugu has no piper voice, which is one more reason the benchmark measures the
MMS family for Indic languages.
"""

import os
import wave

from .base import TTSBackend, TTSResult

__all__ = ["PiperTTS"]


class PiperTTS(TTSBackend):
    def __init__(self, voice="en_US-lessac-medium", models_dir=None, **kwargs):
        from piper import PiperVoice

        self.voice_name = voice
        path = voice
        if not os.path.exists(path):
            base = models_dir or os.environ.get("PIPER_MODELS_DIR", "")
            candidate = os.path.join(base, voice + ".onnx") if base else None
            if candidate and os.path.exists(candidate):
                path = candidate
        if not os.path.exists(path):
            raise FileNotFoundError(
                "piper voice %r not found; download the .onnx and .onnx.json from "
                "huggingface.co/rhasspy/piper-voices and pass the path" % voice)
        self.voice = PiperVoice.load(path)
        self.sample_rate = self.voice.config.sample_rate
        self.spec = "piper:%s" % os.path.basename(voice)

    def synthesize(self, text, out_path):
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        with wave.open(out_path, "wb") as wf:
            self.voice.synthesize_wav(text, wf)
        with wave.open(out_path, "rb") as wf:
            dur = wf.getnframes() / float(wf.getframerate())
            sr = wf.getframerate()
        return TTSResult(out_path, sr, dur, meta={"voice": self.voice_name})

    def info(self):
        return {"spec": self.spec, "family": "piper", "sample_rate": self.sample_rate,
                "streaming": True}
