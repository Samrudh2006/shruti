"""The single number, and how stable it is.

Every composite hides a judgement. This module makes the judgement explicit,
publishes the formula, and then re-computes the ranking under different
judgements so a reader can see which conclusions survive a change of weights and
which are artefacts of the default.
"""

import math

__all__ = ["turn_latency_ms", "quality", "latency_credit", "voice_turn_score", "sensitivity"]

DEFAULT_BUDGET_MS = 800.0


def turn_latency_ms(stt_finalize_ms, tts_ttfa_ms):
    """What the user waits: from end of speech to first reply audio."""
    return float(stt_finalize_ms or 0.0) + float(tts_ttfa_ms or 0.0)


def quality(wer_stt, wer_tts, mode="geometric"):
    """Recognition quality of the STT leg and intelligibility of the TTS leg."""
    q_stt = 1.0 - min(1.0, max(0.0, wer_stt if wer_stt is not None else 1.0))
    if wer_tts is None:
        # The TTS leg was not measured for this run. Score the leg that exists
        # rather than inventing a zero for the one that does not.
        return q_stt, q_stt, None
    q_tts = 1.0 - min(1.0, max(0.0, wer_tts))
    if mode == "geometric":
        return math.sqrt(max(0.0, q_stt) * max(0.0, q_tts)), q_stt, q_tts
    if mode == "arithmetic":
        return 0.5 * (q_stt + q_tts), q_stt, q_tts
    if mode == "stt":
        return q_stt, q_stt, q_tts
    if mode == "tts":
        return q_tts, q_stt, q_tts
    raise ValueError("unknown quality mode: %s" % mode)


def latency_credit(turn_ms, budget_ms=DEFAULT_BUDGET_MS):
    """1.0 at zero latency, 0.5 at the budget, falling smoothly after it."""
    t = max(0.0, float(turn_ms))
    return float(budget_ms) / (float(budget_ms) + t)


def voice_turn_score(wer_stt, wer_tts, stt_finalize_ms, tts_ttfa_ms,
                     budget_ms=DEFAULT_BUDGET_MS, mode="geometric"):
    """Voice Turn Score: 100 * quality * latency_credit."""
    q, q_stt, q_tts = quality(wer_stt, wer_tts, mode=mode)
    turn = turn_latency_ms(stt_finalize_ms, tts_ttfa_ms)
    lc = latency_credit(turn, budget_ms)
    return {
        "vts": 100.0 * q * lc,
        "quality": q,
        "quality_stt": q_stt,
        "quality_tts": q_tts,
        "turn_ms": turn,
        "latency_credit": lc,
        "budget_ms": float(budget_ms),
        "quality_mode": mode,
    }


SENSITIVITY_GRID = [
    {"budget_ms": 400.0, "mode": "geometric"},
    {"budget_ms": 800.0, "mode": "geometric"},
    {"budget_ms": 1500.0, "mode": "geometric"},
    {"budget_ms": 800.0, "mode": "arithmetic"},
    {"budget_ms": 800.0, "mode": "stt"},
    {"budget_ms": 800.0, "mode": "tts"},
]


def sensitivity(rows, grid=None):
    """Rank every model under each weighting and report the rank range.

    `rows` is a list of dicts with keys: model, wer_stt, wer_tts,
    stt_finalize_ms, tts_ttfa_ms. Returns a list of dicts with per-setting
    scores, per-setting ranks, and a stability verdict.
    """
    grid = grid or SENSITIVITY_GRID
    out = []
    for setting in grid:
        scored = []
        for r in rows:
            s = voice_turn_score(r["wer_stt"], r["wer_tts"], r["stt_finalize_ms"],
                                 r["tts_ttfa_ms"], budget_ms=setting["budget_ms"],
                                 mode=setting["mode"])
            scored.append((s["vts"], r["model"]))
        scored.sort(reverse=True)
        rank = {name: i + 1 for i, (_, name) in enumerate(scored)}
        for vts, name in scored:
            entry = next((e for e in out if e["model"] == name), None)
            if entry is None:
                entry = {"model": name, "scores": [], "ranks": [], "settings": []}
                out.append(entry)
            entry["scores"].append(round(vts, 2))
            entry["ranks"].append(rank[name])
            entry["settings"].append("%dms/%s" % (setting["budget_ms"], setting["mode"]))
    for e in out:
        e["rank_min"] = min(e["ranks"])
        e["rank_max"] = max(e["ranks"])
        e["stable"] = e["rank_min"] == e["rank_max"]
        e["best_rank_share"] = e["ranks"].count(e["rank_min"]) / float(len(e["ranks"]))
    out.sort(key=lambda e: (e["rank_min"], e["rank_max"]))
    return out
