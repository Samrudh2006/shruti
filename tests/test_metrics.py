from shruti import metrics


def test_normalize_strips_punctuation_keeps_indic_marks():
    raw = "నమస్కారం, ఇది 2026!"
    out = metrics.normalize(raw)
    assert "," not in out and "!" not in out
    assert "నమస్కారం" in out
    assert "2026" in out


def test_normalize_casefolds_latin_only():
    assert metrics.normalize("Hello WORLD") == "hello world"
    assert metrics.normalize("నమస్కారం") == "నమస్కారం"


def test_wer_exact_match_is_zero():
    assert metrics.wer("the quick brown fox", "the quick brown fox") == 0.0


def test_wer_counts_substitution():
    assert metrics.wer("a b c d", "a b x d") == 0.25


def test_wer_empty_hypothesis_is_one():
    assert metrics.wer("a b c d", "") == 1.0


def test_wer_ignores_punctuation():
    assert metrics.wer("hello, world.", "hello world") == 0.0


def test_wer_indic():
    ref = "నమస్కారం ఇది ఒక పరీక్ష"
    hyp = "నమస్కారం ఇది ఒక"
    assert metrics.wer(ref, hyp) == 0.25


def test_wer_none_when_no_reference_words():
    assert metrics.wer("", "anything") is None


def test_wer_excluding_numerals():
    ref = "pay 500 rupees today"
    hyp = "pay rupees today"
    assert metrics.wer(ref, hyp) > 0.0
    assert metrics.wer(ref, hyp, skip_numerals=True) == 0.0


def test_edit_counts_breakdown():
    counts = metrics.edit_counts(["a", "b", "c"], ["a", "x", "c"])
    assert counts["sub"] == 1 and counts["del"] == 0 and counts["ins"] == 0


def test_cer_character_level():
    assert metrics.cer("abcd", "abcd") == 0.0
    assert round(metrics.cer("abcd", "abxd"), 2) == 0.25


def test_bootstrap_ci_bounds_mean():
    vals = [0.1, 0.2, 0.3, 0.4, 0.5]
    lo, hi = metrics.bootstrap_ci(vals, iters=500)
    assert lo <= sum(vals) / len(vals) <= hi


def test_script_profile_detects_wrong_script():
    assert metrics.script_profile("నమస్కారం", "te") == 1.0
    assert metrics.script_profile("namaskaram", "te") == 0.0


def test_code_mix_fidelity_measures_english_retention():
    ref = "నేను office కి వెళ్తున్నాను meeting కి"
    assert metrics.code_mix_fidelity(ref, ref) == 1.0
    dropped = "నేను కి వెళ్తున్నాను కి"
    assert metrics.code_mix_fidelity(ref, dropped) == 0.0


def test_code_mix_fidelity_none_without_latin():
    assert metrics.code_mix_fidelity("నమస్కారం ఇది", "నమస్కారం") is None
