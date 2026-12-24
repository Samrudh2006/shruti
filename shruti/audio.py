"""Audio helpers: durations and WAV output, standard library first.

FLAC and MP3 decoding is delegated to PyAV when it is installed (it arrives with
faster-whisper), so the benchmark can measure real corpora without shelling out
to ffmpeg. WAV is handled with the standard library so the scoring path works on
a machine with no audio stack at all.
"""

import os
import struct
import wave

__all__ = ["wav_duration", "write_wav", "duration_any", "read_wav_mono16"]


def wav_duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def write_wav(path, samples, sample_rate):
    """Write mono int16 samples (list or numpy array) to a WAV file."""
    try:
        import numpy as np  # optional
        if isinstance(samples, np.ndarray):
            arr = samples
            if arr.ndim > 1:
                arr = arr.reshape(-1)
            data = (arr * 32767.0).clip(-32768, 32767).astype("int16").tobytes()
        else:
            data = struct.pack("<%dh" % len(samples), *samples)
    except ImportError:
        data = struct.pack("<%dh" % len(samples), *samples)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(int(sample_rate))
        w.writeframes(data)
    return path


def duration_any(path):
    """Duration in seconds for WAV (stdlib) or anything PyAV can open."""
    ext = os.path.splitext(path)[1].lower()
    if ext == ".wav":
        try:
            return wav_duration(path)
        except Exception:
            pass
    try:
        import av
        with av.open(path) as container:
            if container.duration is not None:
                return float(container.duration) / 1_000_000.0
            for stream in container.streams.audio:
                if stream.duration and stream.time_base:
                    return float(stream.duration * stream.time_base)
    except Exception:
        return None
    return None


def read_wav_mono16(path):
    """Return (samples as list of ints, sample_rate)."""
    with wave.open(path, "rb") as w:
        n = w.getnframes()
        raw = w.readframes(n)
        sr = w.getframerate()
        ch = w.getnchannels()
    vals = list(struct.unpack("<%dh" % (len(raw) // 2), raw))
    if ch > 1:
        vals = vals[::ch]
    return vals, sr
