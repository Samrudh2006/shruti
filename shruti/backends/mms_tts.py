"""Meta MMS TTS backend (VITS, official Facebook weights, CPU-friendly)."""

import os
import time

from .. import audio as audio_mod
from .base import TTSBackend, TTSResult

__all__ = ["MMSTTS", "MMS_LANGS"]

MMS_LANGS = {
    "te": "facebook/mms-tts-tel",
    "hi": "facebook/mms-tts-hin",
    "en": "facebook/mms-tts-eng",
    "bn": "facebook/mms-tts-ben",
    "ta": "facebook/mms-tts-tam",
    "kn": "facebook/mms-tts-kan",
    "ml": "facebook/mms-tts-mal",
    "gu": "facebook/mms-tts-guj",
    "mr": "facebook/mms-tts-mar",
    "pa": "facebook/mms-tts-pan",
}


class MMSTTS(TTSBackend):
    def __init__(self, lang="te", threads=1, model_id=None):
        import torch
        from transformers import AutoTokenizer, VitsModel

        torch.set_num_threads(threads)
        self._torch = torch
        self.lang = lang
        self.threads = threads
        self.model_id = model_id or MMS_LANGS.get(lang)
        if not self.model_id:
            raise ValueError("no MMS voice known for language %r" % lang)
        self.model = VitsModel.from_pretrained(self.model_id)
        self.model.eval()
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_id)
        self.sample_rate = int(self.model.config.sampling_rate)
        self.spec = "mms:%s" % lang

    def synthesize(self, text, out_path):
        with self._torch.no_grad():
            inputs = self.tokenizer(text, return_tensors="pt")
            waveform = self.model(**inputs).waveform
        arr = waveform.squeeze().numpy()
        dur = float(len(arr)) / self.sample_rate
        os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
        audio_mod.write_wav(out_path, arr, self.sample_rate)
        return TTSResult(out_path, self.sample_rate, dur, meta={"model": self.model_id})

    def info(self):
        return {
            "spec": self.spec,
            "model": self.model_id,
            "family": "mms-tts",
            "lang": self.lang,
            "sample_rate": self.sample_rate,
            "torch_threads": self.threads,
            "streaming": False,
        }
