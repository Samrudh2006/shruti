"""Text normalisation and error-rate metrics.

Standard library only, so the scoring half of the benchmark installs anywhere
Python runs (Windows cmd, Linux, Termux) with no model dependencies.

The normalisation policy is deliberately narrow and is documented in
docs/METHOD.md: NFKC, case folding, punctuation and symbols dropped, zero-width
characters removed, whitespace collapsed. Indic combining marks are preserved.
No inverse text normalisation is applied, so "20" and "twenty" are different
tokens; that is reported separately as WER excluding numeral tokens rather than
hidden inside the main number.
"""

import math
import random
import re
import unicodedata

__all__ = [
    "normalize",
    "script_token_recall",
    "tokens",
    "wer",
    "cer",
    "edit_counts",
    "bootstrap_ci",
    "script_profile",
    "code_mix_fidelity",
    "SCRIPT_RANGES",
]

SCRIPT_RANGES = {
    "te": [(0x0C00, 0x0C7F)],
    "hi": [(0x0900, 0x097F)],
    "bn": [(0x0980, 0x09FF)],
    "ta": [(0x0B80, 0x0BFF)],
    "kn": [(0x0C80, 0x0CFF)],
    "ml": [(0x0D00, 0x0D7F)],
    "gu": [(0x0A80, 0x0AFF)],
    "pa": [(0x0A00, 0x0A7F)],
    "or": [(0x0B00, 0x0B7F)],
    "ar": [(0x0600, 0x06FF)],
    "en": [(0x0041, 0x005A), (0x0061, 0x007A)],
}

_ZERO_WIDTH = dict.fromkeys(map(ord, "\u200b\u200c\u200d\u200e\u200f\ufeff"), None)


def normalize(text):
    """Normalise a transcript for scoring."""
    if not text:
        return ""
    s = unicodedata.normalize("NFKC", text).translate(_ZERO_WIDTH)
    s = s.lower()
    out = []
    for ch in s:
        cat = unicodedata.category(ch)
        if cat[0] in ("P", "S"):  # punctuation, symbols (currency, math, emoji)
            out.append(" ")
        elif cat in ("Cc", "Cf"):
            out.append(" ")
        else:
            out.append(ch)
    s = "".join(out)
    return re.sub(r"\s+", " ", s).strip()


def tokens(text):
    return normalize(text).split()


def _has_digit(tok):
    return any(ch.isdigit() for ch in tok)


def edit_counts(ref_toks, hyp_toks):
    """Levenshtein alignment returning (substitutions, deletions, insertions)."""
    n, m = len(ref_toks), len(hyp_toks)
    # Each cell holds (cost, subs, dels, inss)
    prev = [(j, 0, 0, j) for j in range(m + 1)]
    for i in range(1, n + 1):
        cur = [(i, 0, i, 0)] + [None] * m
        for j in range(1, m + 1):
            diag = prev[j - 1]
            up = prev[j]
            left = cur[j - 1]
            if ref_toks[i - 1] == hyp_toks[j - 1]:
                cur[j] = diag
                continue
            sub = (diag[0] + 1, diag[1] + 1, diag[2], diag[3])
            dele = (up[0] + 1, up[1], up[2] + 1, up[3])
            ins = (left[0] + 1, left[1], left[2], left[3] + 1)
            cur[j] = min(sub, dele, ins)
        prev = cur
    cost, subs, dels, inss = prev[m]
    return {"cost": cost, "sub": subs, "del": dels, "ins": inss}


def wer(ref, hyp, skip_numerals=False):
    """Word error rate. Returns None when the reference has no scorable words."""
    r = tokens(ref)
    h = tokens(hyp)
    if skip_numerals:
        r = [t for t in r if not _has_digit(t)]
        h = [t for t in h if not _has_digit(t)]
    if not r:
        return None
    if not h:
        return 1.0
    return edit_counts(r, h)["cost"] / float(len(r))


def cer(ref, hyp):
    """Character error rate over normalised characters (spaces removed)."""
    r = normalize(ref).replace(" ", "")
    h = normalize(hyp).replace(" ", "")
    if not r:
        return None
    if not h:
        return 1.0
    return edit_counts(list(r), list(h))["cost"] / float(len(r))


def bootstrap_ci(values, iters=2000, alpha=0.05, seed=1234):
    """Percentile bootstrap confidence interval for the mean of `values`."""
    vals = [v for v in values if v is not None and not (isinstance(v, float) and math.isnan(v))]
    if not vals:
        return None
    if len(vals) == 1:
        return [vals[0], vals[0]]
    rng = random.Random(seed)
    n = len(vals)
    means = []
    for _ in range(iters):
        means.append(sum(vals[rng.randrange(n)] for _ in range(n)) / n)
    means.sort()
    lo = means[int((alpha / 2) * iters)]
    hi = means[min(iters - 1, int((1 - alpha / 2) * iters))]
    return [lo, hi]


def _in_ranges(ch, ranges):
    cp = ord(ch)
    for lo, hi in ranges:
        if lo <= cp <= hi:
            return True
    return False


def script_profile(text, lang):
    """Share of alphabetic characters that fall in the expected script.

    A model that transliterates Telugu into Latin, or answers in the wrong
    language entirely, shows up here before it shows up in WER.
    """
    ranges = SCRIPT_RANGES.get(lang)
    if not ranges:
        return None
    total = 0
    hit = 0
    for ch in text or "":
        if ch.isalpha():
            total += 1
            if _in_ranges(ch, ranges):
                hit += 1
    if not total:
        return None
    return hit / float(total)


def _is_latin_token(tok):
    letters = [c for c in tok if c.isalpha()]
    if not letters:
        return False
    return all(_in_ranges(c, SCRIPT_RANGES["en"]) for c in letters)


def code_mix_fidelity(ref, hyp):
    """Share of the reference's Latin-script words that survive in the hypothesis.

    In code-mixed speech the English words carry the named entities, numbers and
    product names. A model can post a decent WER while dropping every one of
    them, which is the failure that actually breaks a voice agent. Returns None
    when the reference contains no Latin tokens.
    """
    r = tokens(ref)
    h = set(tokens(hyp))
    latin = [t for t in r if _is_latin_token(t)]
    if not latin:
        return None
    kept = sum(1 for t in latin if t in h)
    return kept / float(len(latin))


INDIC_SCRIPTS = ["te", "hi", "bn", "ta", "kn", "ml", "gu", "pa", "or"]


def _is_indic_token(tok):
    letters = [c for c in tok if c.isalpha()]
    if not letters:
        return False
    return all(any(_in_ranges(c, SCRIPT_RANGES[s]) for s in INDIC_SCRIPTS) for c in letters)


def script_token_recall(ref, hyp):
    """Word recall split by script.

    In code-mixed speech the English words are the names, numbers and products.
    Splitting recall by script shows whether a model loses the Indic words or the
    English ones, which a single WER number hides.
    """
    r = tokens(ref)
    h = tokens(hyp)
    budget = {}
    for t in h:
        budget[t] = budget.get(t, 0) + 1
    out = {"indic": {"n": 0, "kept": 0}, "latin": {"n": 0, "kept": 0}}
    for t in r:
        if _is_latin_token(t):
            cls = "latin"
        elif _is_indic_token(t):
            cls = "indic"
        else:
            continue
        out[cls]["n"] += 1
        if budget.get(t, 0) > 0:
            budget[t] -= 1
            out[cls]["kept"] += 1
    for cls in out:
        n = out[cls]["n"]
        out[cls]["recall"] = (out[cls]["kept"] / float(n)) if n else None
    return out
