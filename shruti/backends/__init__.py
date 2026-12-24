"""Backend registry: parse a spec string into a backend instance.

    stt:  faster-whisper:base      faster-whisper:small@int8      hf:/path/to/finetune
    tts:  mms:te                   piper:en_US-lessac-medium
    fake: fake:stt / fake:tts      smoke tests only, never published
"""

from .base import STTBackend, TTSBackend

__all__ = ["make_stt", "make_tts", "available"]


def make_stt(spec, **kwargs):
    kind, _, arg = spec.partition(":")
    if kind == "faster-whisper":
        from .faster_whisper import FasterWhisperSTT

        model = arg or "base"
        if not model.startswith("Systran/") and "/" not in model:
            model = "Systran/faster-whisper-%s" % model
        return FasterWhisperSTT(model=model, **kwargs)
    if kind == "hf":
        from .hf_whisper import HFWhisperSTT

        if not arg:
            raise ValueError("hf backend needs a model path, e.g. hf:/workspace/ckpt-800")
        return HFWhisperSTT(arg, **kwargs)
    if kind == "fake":
        from .fake import FakeSTT

        return FakeSTT(**kwargs)
    raise ValueError("unknown STT backend %r (try faster-whisper:base, hf:<path>, fake:stt)" % spec)


def make_tts(spec, **kwargs):
    kind, _, arg = spec.partition(":")
    if kind == "mms":
        from .mms_tts import MMSTTS

        return MMSTTS(lang=arg or "te", **kwargs)
    if kind == "piper":
        from .piper_tts import PiperTTS

        return PiperTTS(voice=arg or "en_US-lessac-medium", **kwargs)
    if kind == "fake":
        from .fake import FakeTTS

        return FakeTTS(**kwargs)
    raise ValueError("unknown TTS backend %r (try mms:te, piper:en_US-lessac-medium, fake:tts)" % spec)


def available():
    """Which optional backends can actually be constructed on this machine."""
    out = {}
    for name, mod in (("faster-whisper", "faster_whisper"), ("transformers", "transformers"),
                      ("torch", "torch"), ("piper", "piper")):
        try:
            __import__(mod)
            out[name] = True
        except Exception:
            out[name] = False
    return out
