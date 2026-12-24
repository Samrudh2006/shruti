"""Hugging Face Whisper backend: for fine-tunes, including his own.

faster-whisper needs a CTranslate2 conversion, which is a step between training
and measuring that people get wrong. This backend loads a plain transformers
Whisper checkpoint directory (a Kaggle or Colab output folder, a local path, or
a Hub repo) and runs it as-is, so a freshly trained model can be scored the
minute training ends.
"""

import os

from .base import STTBackend, STTResult

__all__ = ["HFWhisperSTT", "load_audio_16k"]


def load_audio_16k(path, sample_rate=16000):
    """Decode any container PyAV understands to mono float32 at 16 kHz."""
    import av
    import numpy as np

    chunks = []
    with av.open(path) as container:
        stream = container.streams.audio[0]
        resampler = av.AudioResampler(format="flt", layout="mono", rate=sample_rate)
        for frame in container.decode(stream):
            for out in resampler.resample(frame):
                chunks.append(out.to_ndarray().reshape(-1))
        for out in resampler.resample(None):
            chunks.append(out.to_ndarray().reshape(-1))
    if not chunks:
        return np.zeros(0, dtype="float32"), sample_rate
    return np.concatenate(chunks).astype("float32"), sample_rate


class HFWhisperSTT(STTBackend):
    def __init__(self, model_path, threads=1, device="cpu"):
        import torch
        from transformers import WhisperForConditionalGeneration, WhisperProcessor

        torch.set_num_threads(threads)
        self._torch = torch
        self.model_path = model_path
        self.processor = WhisperProcessor.from_pretrained(model_path)
        self.model = WhisperForConditionalGeneration.from_pretrained(model_path)
        self.model.eval()
        self.model.to(device)
        self.device = device
        self.spec = "hf:%s" % os.path.basename(str(model_path).rstrip("/")) or "hf:whisper"

    def transcribe(self, audio_path, language=None, task="transcribe"):
        pcm, sr = load_audio_16k(audio_path)
        dur = float(len(pcm)) / sr
        features = self.processor(pcm, sampling_rate=sr, return_tensors="pt").input_features
        forced = None
        if language:
            try:
                forced = self.processor.get_decoder_prompt_ids(language=language, task=task)
            except Exception:
                forced = None
        with self._torch.no_grad():
            ids = self.model.generate(features, forced_decoder_ids=forced, max_new_tokens=440)
        text = self.processor.batch_decode(ids, skip_special_tokens=True)[0].strip()
        return STTResult(text=text, duration_s=dur, language=language)

    def info(self):
        return {"spec": self.spec, "model": str(self.model_path), "family": "transformers-whisper",
                "device": self.device}
