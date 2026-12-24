"""faster-whisper STT backend (CTranslate2, runs on CPU or GPU)."""

from .base import STTBackend, STTResult

__all__ = ["FasterWhisperSTT"]


class FasterWhisperSTT(STTBackend):
    def __init__(self, model="Systran/faster-whisper-base", device="cpu",
                 compute_type="int8", cpu_threads=1, beam_size=1, vad_filter=False):
        from faster_whisper import WhisperModel  # imported lazily

        self.model_name = model
        self.device = device
        self.compute_type = compute_type
        self.cpu_threads = cpu_threads
        self.beam_size = beam_size
        self.vad_filter = vad_filter
        self.model = WhisperModel(model, device=device, compute_type=compute_type,
                                  cpu_threads=cpu_threads)
        self.spec = "faster-whisper:%s" % model.split("/")[-1].replace("faster-whisper-", "")

    def transcribe(self, audio_path, language=None, task="transcribe"):
        segments, info = self.model.transcribe(
            audio_path,
            language=language,
            task=task,
            beam_size=self.beam_size,
            vad_filter=self.vad_filter,
            condition_on_previous_text=False,
        )
        text = "".join(s.text for s in segments).strip()
        return STTResult(
            text=text,
            duration_s=getattr(info, "duration", None),
            language=getattr(info, "language", None),
            meta={
                "duration_after_vad_s": getattr(info, "duration_after_vad", None),
                "language_probability": getattr(info, "language_probability", None),
            },
        )

    def info(self):
        return {
            "spec": self.spec,
            "model": self.model_name,
            "device": self.device,
            "compute_type": self.compute_type,
            "cpu_threads": self.cpu_threads,
            "beam_size": self.beam_size,
            "vad_filter": self.vad_filter,
            "family": "faster-whisper",
        }
