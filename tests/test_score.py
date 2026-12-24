from shruti import score


def test_lower_wer_scores_higher():
    good = score.voice_turn_score(0.10, 0.10, 300, 300)
    bad = score.voice_turn_score(0.50, 0.10, 300, 300)
    assert good["vts"] > bad["vts"]


def test_higher_latency_scores_lower():
    fast = score.voice_turn_score(0.10, 0.10, 200, 200)
    slow = score.voice_turn_score(0.10, 0.10, 900, 900)
    assert fast["vts"] > slow["vts"]


def test_latency_credit_half_at_budget():
    assert abs(score.latency_credit(800, 800) - 0.5) < 1e-9


def test_missing_tts_leg_scores_stt_only():
    s = score.voice_turn_score(0.2, None, 500, 0)
    assert s["quality_tts"] is None
    assert abs(s["quality"] - 0.8) < 1e-9


def test_sensitivity_reports_rank_range():
    rows = [
        {"model": "fast-but-rough", "wer_stt": 0.40, "wer_tts": 0.40,
         "stt_finalize_ms": 100, "tts_ttfa_ms": 100},
        {"model": "slow-but-clean", "wer_stt": 0.05, "wer_tts": 0.05,
         "stt_finalize_ms": 1200, "tts_ttfa_ms": 1200},
    ]
    out = score.sensitivity(rows)
    assert {e["model"] for e in out} == {"fast-but-rough", "slow-but-clean"}
    for e in out:
        assert 1 <= e["rank_min"] <= e["rank_max"] <= 2
        assert len(e["scores"]) == len(score.SENSITIVITY_GRID)
