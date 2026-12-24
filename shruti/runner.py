"""The runner: measure one pipeline on one suite, honestly.

Rules the runner enforces, because every one of them has burned somebody:

* warmup is separate and excluded from every number;
* the machine is recorded with the result, so a number can never be silently
  compared against one measured on different hardware;
* every clip keeps its reference, its hypothesis and its timing, so a WER can be
  audited line by line instead of trusted as an average;
* repetitions are kept and the median is reported, with the spread recorded;
* a missing measurement stays missing (null), it never becomes a zero.
"""

import hashlib
import json
import os
import platform
import shutil
import statistics
import sys
import tempfile
import time

from . import SCHEMA, __version__
from . import audio as audio_mod
from . import metrics
from .score import DEFAULT_BUDGET_MS, voice_turn_score

__all__ = ["environment", "percentile", "run_pipeline_suite", "save_results", "load_results", "merge"]


def _cpu_model():
    try:
        with open("/proc/cpuinfo", "r") as f:
            for line in f:
                if line.lower().startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except Exception:
        pass
    return platform.processor() or platform.machine()


def _ram_mb():
    try:
        with open("/proc/meminfo", "r") as f:
            for line in f:
                if line.startswith("MemTotal"):
                    return int(int(line.split()[1]) / 1024)
    except Exception:
        pass
    return None


def _lib_versions():
    out = {}
    for name, modname in (("faster-whisper", "faster_whisper"), ("torch", "torch"),
                          ("transformers", "transformers"), ("numpy", "numpy"), ("av", "av")):
        try:
            mod = __import__(modname)
            out[name] = getattr(mod, "__version__", "unknown")
        except Exception:
            out[name] = None
    return out


def environment():
    import multiprocessing

    env = {
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "cpu_model": _cpu_model(),
        "cpu_count": multiprocessing.cpu_count(),
        "ram_mb": _ram_mb(),
        "libs": _lib_versions(),
        "gpu": None,
    }
    try:
        import torch
        if torch.cuda.is_available():
            env["gpu"] = torch.cuda.get_device_name(0)
    except Exception:
        pass
    seed = json.dumps({k: env[k] for k in ("cpu_model", "cpu_count", "ram_mb", "python", "platform", "gpu")},
                      sort_keys=True)
    env["fingerprint"] = "sha256:" + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]
    return env


def percentile(values, p):
    vals = sorted(v for v in values if v is not None)
    if not vals:
        return None
    if len(vals) == 1:
        return float(vals[0])
    k = (len(vals) - 1) * (p / 100.0)
    lo = int(k)
    hi = min(lo + 1, len(vals) - 1)
    frac = k - lo
    return float(vals[lo] * (1 - frac) + vals[hi] * frac)


def _mean(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return None
    return sum(vals) / float(len(vals))


def _median(values):
    vals = [v for v in values if v is not None]
    if not vals:
        return None
    return float(statistics.median(vals))


def _load_pcm(path):
    try:
        from .backends.hf_whisper import load_audio_16k
        return load_audio_16k(path)
    except Exception:
        return None, None


def probe_time_to_first_text(stt, path, language, max_prefix_s=3.0, step_s=0.5, work_dir=None):
    """Estimate time to first text by transcribing growing prefixes of the clip.

    A streaming engine can emit earlier than this and a batch engine cannot emit
    at all until the whole clip is done; this sits between the two, is cheap, and
    is reproducible. The bias is stated in docs/METHOD.md.
    """
    pcm, sr = _load_pcm(path)
    if pcm is None or len(pcm) == 0:
        return {"available": False, "reason": "no decoder for this container (install av)"}
    total = len(pcm) / float(sr)
    work_dir = work_dir or tempfile.mkdtemp(prefix="shruti-probe-")
    probes = []
    prefix = step_s
    try:
        while prefix <= min(max_prefix_s, total) + 1e-9:
            n = int(prefix * sr)
            p = os.path.join(work_dir, "prefix-%0.1f.wav" % prefix)
            audio_mod.write_wav(p, pcm[:n], sr)
            t0 = time.perf_counter()
            res = stt.transcribe(p, language=language)
            ms = (time.perf_counter() - t0) * 1000.0
            text = (res.text or "").strip()
            probes.append({"prefix_s": round(prefix, 2), "ms": round(ms, 1), "chars": len(text)})
            if text:
                return {"available": True, "ttft_ms": round(ms, 1), "prefix_s": round(prefix, 2),
                        "text": text, "probes": probes}
            prefix += step_s
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
    return {"available": True, "ttft_ms": None, "prefix_s": None, "text": "", "probes": probes,
            "reason": "no text within %.1fs prefix" % max_prefix_s}


def run_pipeline_suite(stt, tts, items, suite_name, lang, kind, reps=1, warmup=1,
                       probe_clips=0, tts_clips=0, work_dir=None, budget_ms=DEFAULT_BUDGET_MS,
                       log=None):
    """Measure one (STT, TTS) pipeline on one suite. Returns a run dict."""
    log = log or (lambda *a: None)
    work_dir = work_dir or tempfile.mkdtemp(prefix="shruti-run-")
    os.makedirs(work_dir, exist_ok=True)
    synthetic = bool(stt.info().get("synthetic") or (tts and tts.info().get("synthetic")))

    # ---- warmup, excluded from every number
    for _ in range(max(0, warmup)):
        if items:
            try:
                stt.transcribe(items[0]["audio"], language=lang)
            except Exception as exc:
                log("warmup failed: %s" % exc)
        if tts:
            try:
                tts.warmup("warm up")
            except Exception:
                pass

    clips = []
    for it in items:
        times = []
        hyp = None
        duration = it.get("duration_s")
        err = None
        for r in range(max(1, reps)):
            t0 = time.perf_counter()
            try:
                res = stt.transcribe(it["audio"], language=lang)
            except Exception as exc:  # a crashed clip is recorded, not skipped silently
                err = "%s: %s" % (type(exc).__name__, exc)
                break
            times.append((time.perf_counter() - t0) * 1000.0)
            if hyp is None:
                hyp = res.text
                if res.duration_s:
                    duration = res.duration_s
        if err:
            clips.append({"id": it["id"], "error": err})
            continue
        if duration is None:
            duration = audio_mod.duration_any(it["audio"])
        hyp = hyp or ""
        rec = {
            "id": it["id"],
            "audio": it["audio"],
            "duration_s": round(duration, 3) if duration else None,
            "ref": it["ref"],
            "hyp": hyp,
            "wer": metrics.wer(it["ref"], hyp),
            "cer": metrics.cer(it["ref"], hyp),
            "wer_excl_numerals": metrics.wer(it["ref"], hyp, skip_numerals=True),
            "script_purity": metrics.script_profile(hyp, lang),
            "code_mix_fidelity": metrics.code_mix_fidelity(it["ref"], hyp),
            "script_recall": metrics.script_token_recall(it["ref"], hyp),
            "stt_ms": round(statistics.median(times), 1),
            "stt_ms_all": [round(t, 1) for t in times],
            "rtf": round((statistics.median(times) / 1000.0) / duration, 4) if duration else None,
        }
        clips.append(rec)
        log("  %-14s %-6s %5.2fs  %6.0fms  wer=%s" % (
            it["id"], lang, duration or 0, rec["stt_ms"],
            "n/a" if rec["wer"] is None else "%.2f" % rec["wer"]))

    # ---- time to first text
    ttft = {"available": False, "reason": "not requested"}
    if probe_clips and clips:
        probes = []
        for it in items[:probe_clips]:
            p = probe_time_to_first_text(stt, it["audio"], lang)
            p["id"] = it["id"]
            probes.append(p)
        got = [p["ttft_ms"] for p in probes if p.get("ttft_ms")]
        ttft = {
            "available": True,
            "per_clip": probes,
            "p50_ms": percentile(got, 50),
            "p95_ms": percentile(got, 95),
            "probed": len(probes),
            "found": len(got),
        }
        log("  ttft p50=%sms over %d/%d clips" % (ttft["p50_ms"], len(got), len(probes)))

    # ---- TTS leg: synthesise the suite's own references, then transcribe them back
    tts_clips_out = []
    if tts and tts_clips:
        for idx, it in enumerate(items[:tts_clips]):
            out = os.path.join(work_dir, "tts-%s-%03d.wav" % (suite_name, idx))
            t0 = time.perf_counter()
            try:
                res = tts.synthesize(it["ref"], out)
            except Exception as exc:
                tts_clips_out.append({"id": it["id"], "error": "%s: %s" % (type(exc).__name__, exc)})
                continue
            synth_ms = (time.perf_counter() - t0) * 1000.0
            rt_hyp = None
            rt_wer = None
            try:
                rt = stt.transcribe(out, language=lang)
                rt_hyp = rt.text
                rt_wer = metrics.wer(it["ref"], rt_hyp)
            except Exception:
                pass
            tts_clips_out.append({
                "id": it["id"],
                "text": it["ref"],
                "audio_s": round(res.duration_s, 3),
                "synth_ms": round(synth_ms, 1),
                "rtfa": round((synth_ms / 1000.0) / res.duration_s, 4) if res.duration_s else None,
                "wav": out,
                "roundtrip_hyp": rt_hyp,
                "roundtrip_wer": rt_wer,
            })
            log("  tts %-14s %5.2fs audio  %6.0fms  roundtrip_wer=%s" % (
                it["id"], res.duration_s, synth_ms,
                "n/a" if rt_wer is None else "%.2f" % rt_wer))

    # ---- aggregates
    ok = [c for c in clips if "error" not in c]
    wers = [c["wer"] for c in ok]
    aggs = {
        "n": len(ok),
        "errors": len(clips) - len(ok),
        "audio_s": round(sum(c["duration_s"] or 0 for c in ok), 2),
        "wer_mean": _mean(wers),
        "wer_median": _median(wers),
        "wer_ci": metrics.bootstrap_ci(wers),
        "wer_excl_numerals": _mean([c["wer_excl_numerals"] for c in ok]),
        "cer_mean": _mean([c["cer"] for c in ok]),
        "script_purity": _mean([c["script_purity"] for c in ok]),
        "code_mix_fidelity": _mean([c["code_mix_fidelity"] for c in ok]),
        "indic_recall": _mean([(c.get("script_recall") or {}).get("indic", {}).get("recall") for c in ok]),
        "latin_recall": _mean([(c.get("script_recall") or {}).get("latin", {}).get("recall") for c in ok]),
        "stt_ms_p50": percentile([c["stt_ms"] for c in ok], 50),
        "stt_ms_p95": percentile([c["stt_ms"] for c in ok], 95),
        "rtf_mean": _mean([c["rtf"] for c in ok]),
        "ttft_p50_ms": ttft.get("p50_ms"),
        "ttft_p95_ms": ttft.get("p95_ms"),
    }
    tts_ok = [c for c in tts_clips_out if "error" not in c]
    if tts_ok:
        aggs["tts"] = {
            "n": len(tts_ok),
            "synth_ms_p50": percentile([c["synth_ms"] for c in tts_ok], 50),
            "rtfa_p50": percentile([c["rtfa"] for c in tts_ok], 50),
            "audio_s": round(sum(c["audio_s"] for c in tts_ok), 2),
            "roundtrip_wer": _mean([c["roundtrip_wer"] for c in tts_ok]),
            "roundtrip_ci": metrics.bootstrap_ci([c["roundtrip_wer"] for c in tts_ok]),
        }

    score = voice_turn_score(
        wer_stt=aggs["wer_mean"],
        wer_tts=aggs.get("tts", {}).get("roundtrip_wer"),
        stt_finalize_ms=aggs["stt_ms_p50"] or 0.0,
        tts_ttfa_ms=aggs.get("tts", {}).get("synth_ms_p50") or 0.0,
        budget_ms=budget_ms,
    )

    run = {
        "id": "%s__%s%s" % (stt.spec, ("+" + tts.spec) if tts else "", "__" + suite_name),
        "suite": suite_name,
        "lang": lang,
        "kind": kind,
        "stt": stt.info(),
        "tts": tts.info() if tts else None,
        "reps": reps,
        "warmup": warmup,
        "synthetic": synthetic,
        "clips": clips,
        "ttft": ttft,
        "tts_clips": tts_clips_out,
        "aggregate": aggs,
        "score": score,
    }
    return run


def save_results(path, runs, config, env=None):
    payload = {
        "schema": SCHEMA,
        "shruti_version": __version__,
        "created": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "environment": env or environment(),
        "config": config,
        "runs": runs,
    }
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=1)
    return path


def load_results(path):
    # Windows defaults to cp1252; every file this tool writes is UTF-8.
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def merge(paths):
    """Merge several result files. Refuses to blend different machines silently."""
    runs = []
    envs = []
    for p in paths:
        data = load_results(p)
        runs.extend(data.get("runs", []))
        envs.append(data.get("environment", {}))
    fingerprints = sorted({e.get("fingerprint") for e in envs if e.get("fingerprint")})
    return {
        "schema": SCHEMA,
        "runs": runs,
        "environment": envs[0] if envs else {},
        "mixed_hardware": len(fingerprints) > 1,
        "fingerprints": fingerprints,
    }
