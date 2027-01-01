#!/usr/bin/env python3
"""Prove that the guards can fail.

A guard that cannot fail is a script that prints OK. Every number in this
repository comes from a file some script generated, and each of those files has a
guard meant to notice when it drifts. This script tests that claim the only way
it can be tested: break one number in each artefact, run the guard that owns it,
require a non-zero exit, and put the file back exactly as it was.

The alternative - trusting that check_page.py would catch a stale number because
it reads one - is the mistake loghawk's meta-guard found on its first run: a
check that rebuilt the artefact in memory and validated that, never reading the
committed file, so a hand-edited export passed forever.

    python3 scripts/check_guards.py

Exit status is non-zero when an artefact's owning guard accepts a broken file.
Artefacts with no owning guard at all are printed as NOT COVERED, because a hole
that is named is a hole someone can close, and a hole that is silent is not.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _read(rel: str) -> bytes:
    with open(os.path.join(ROOT, rel), "rb") as fh:
        return fh.read()


def _write(rel: str, data: bytes) -> None:
    with open(os.path.join(ROOT, rel), "wb") as fh:
        fh.write(data)


def _bump_json_number(rel: str, path: tuple) -> None:
    """Add 0.01 to one number deep inside a committed JSON artefact."""
    full = os.path.join(ROOT, rel)
    with open(full, encoding="utf-8") as fh:
        data = json.load(fh)
    node = data
    for key in path[:-1]:
        node = node[key]
    node[path[-1]] = round(float(node[path[-1]]) + 0.01, 6)
    with open(full, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)


def _bump_page_cell(rel: str) -> None:
    """Change one WER cell the page presents, leaving everything else alone."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    pattern = re.compile(r'(data-label="WER"[^>]*>)(\d\.\d+)')
    match = pattern.search(text)
    if not match:
        raise SystemExit("no WER cell found in %s to break" % rel)
    broken = pattern.sub(lambda m: m.group(1) + ("%.2f" % (float(m.group(2)) + 0.01)), text, count=1)
    open(full, "w", encoding="utf-8").write(broken)


def _bump_engine_digest(rel: str) -> None:
    full = os.path.join(ROOT, rel)
    with open(full, encoding="utf-8") as fh:
        rec = json.load(fh)
    rec["sha256"] = "0" * 64
    with open(full, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, indent=2)
        fh.write("\n")


def _bump_markdown_wer_cell(rel: str) -> None:
    """Change the WER cell of the first per-run row in the rendered table."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    row = re.compile(r"^(\|\s*`faster-whisper:[^`]+`\s*\|[^\n]*)$", re.M)
    match = row.search(text)
    if not match:
        raise SystemExit("no per-run row found in %s to break" % rel)
    cells = match.group(1).split("|")
    # cells[0] is empty (text before the leading pipe); the WER is the 4th cell.
    cells[4] = " %s " % ("%.3f" % (float(cells[4].strip()) + 0.01))
    open(full, "w", encoding="utf-8").write(text[:match.start(1)] + "|".join(cells) + text[match.end(1):])


def _bump_csv_wer(rel: str) -> None:
    """Change the WER column of the first data row in the rendered CSV."""
    import csv as _csv
    full = os.path.join(ROOT, rel)
    with open(full, encoding="utf-8", newline="") as fh:
        rows = list(_csv.reader(fh))
    column = rows[0].index("wer")
    rows[1][column] = "%.6f" % (float(rows[1][column]) + 0.01)
    with open(full, "w", encoding="utf-8", newline="") as fh:
        _csv.writer(fh).writerows(rows)


def _bump_score_block(rel: str) -> None:
    """Change the VTS figure in the score panel beside the hero, nothing else."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    pattern = re.compile(r'(<div class="big(?: zero)?">)(\d+\.\d)')
    match = pattern.search(text)
    if not match:
        raise SystemExit("no score-panel figure found in %s to break" % rel)
    new = "%.1f" % (float(match.group(2)) + 1.0)
    open(full, "w", encoding="utf-8").write(
        text[:match.start(2)] + new + text[match.end(2):])


def _bump_stat_tile(rel: str) -> None:
    """Change the script-purity figure in the stat strip under the hero."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    pattern = re.compile(r'(<div class="stat"><b>)(\d+\.\d+)(</b><span>at most: script purity)')
    match = pattern.search(text)
    if not match:
        raise SystemExit("no script-purity tile found in %s to break" % rel)
    new = "%.2f" % (float(match.group(2)) + 0.01)
    open(full, "w", encoding="utf-8").write(
        text[:match.start(2)] + new + text[match.end(2):])


def _bump_console_bytes(rel: str) -> None:
    """Change the uncompressed document size CONSOLE.md states."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    pattern = re.compile(r"(the same document, uncompressed \| )([\d,]+)( \|)")
    match = pattern.search(text)
    if not match:
        raise SystemExit("no uncompressed document size found in %s to break" % rel)
    new = "{:,}".format(int(match.group(2).replace(",", "")) + 1000)
    open(full, "w", encoding="utf-8").write(
        text[:match.start(2)] + new + text[match.end(2):])


def _bump_wave_title(rel: str) -> None:
    """Rename one bar's run in the landing page's chart."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    pattern = re.compile(r"<title>(\w+) on (fleurs-en) · WER ([\d.]+)</title>")
    match = pattern.search(text)
    if not match:
        raise SystemExit("no chart bar found in %s to break" % rel)
    new = "<title>%s on %s · WER %s</title>" % ("nonsense", match.group(2), match.group(3))
    open(full, "w", encoding="utf-8").write(
        text[:match.start()] + new + text[match.end():])


def _bump_header_figure(rel: str) -> None:
    """Change a figure drawn into the README header."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    if ">0.104<" not in text:
        raise SystemExit("no word error rate drawn in %s to break" % rel)
    open(full, "w", encoding="utf-8").write(text.replace(">0.104<", ">0.114<", 1))


def _bump_figure_value(rel: str) -> None:
    """Publish a figure that its own source file does not support."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    broken, count = re.subn(r'("value": ")0\.1042(")', r'\g<1>0.2042\g<2>', text, count=1)
    if not count:
        raise SystemExit("no mean word error rate figure in %s to break" % rel)
    open(full, "w", encoding="utf-8").write(broken)


def _plant_ci_only_check(rel: str) -> None:
    """Add a CI step that runs a check the local runner does not run."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    if "python scripts/" not in text:
        raise SystemExit("no script step in %s to add one after" % rel)
    planted = text.rstrip("\n") + "\n          python scripts/check_planted_by_the_self_test.py --check\n"
    open(full, "w", encoding="utf-8").write(planted)


def _bump_facts_percent(rel: str) -> None:
    """Change one percentage in the derived facts file."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    match = re.search(r"(\| median word error rate \| )(\d+\.\d)%( \|)", text)
    if not match:
        raise SystemExit("no median word error rate row in %s to break" % rel)
    new = "%.1f" % (float(match.group(2)) + 0.1)
    open(full, "w", encoding="utf-8").write(
        text[:match.start(2)] + new + text[match.end(2):])


def _stale_script_token(rel: str) -> None:
    """Give a script tag a token that is not the digest of the file it loads."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    pattern = re.compile(r'(sample-run\.js\?v=)([0-9a-f]+)')
    match = pattern.search(text)
    if not match:
        raise SystemExit("no versioned script tag in %s to break" % rel)
    open(full, "w", encoding="utf-8").write(
        text[:match.start(2)] + "deadbeef1234" + text[match.end(2):])


def _shorten_ort_pin(rel: str) -> None:
    """Drop a character from the runtime build the landing page pins, as it once was."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    match = re.search(r'(ORT_BASE\s*=\s*"https://cdn\.jsdelivr\.net/npm/onnxruntime-web@[\d.]+-dev\.\d+-)([0-9a-f]+)(/dist/")', text)
    if not match:
        raise SystemExit("no ONNX Runtime pin in %s to break" % rel)
    short = match.group(2)[:-1]
    open(full, "w", encoding="utf-8").write(
        text[:match.start(2)] + short + text[match.end(2):])


def _bump_sample_wer(rel: str) -> None:
    """Change the published word error rate the run box states before the model loads."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    pattern = re.compile(r'(<b id="sample-wer">)([\d.]+)(</b>)')
    match = pattern.search(text)
    if not match:
        raise SystemExit("no published WER in the run box of %s to break" % rel)
    new = "%.4f" % (float(match.group(2)) + 0.1)
    open(full, "w", encoding="utf-8").write(
        text[:match.start(2)] + new + text[match.end(2):])


def _plant_attribution(rel: str) -> None:
    """Put a sentence on the page that credits an agent with the work."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    marker = "</body>"
    if marker not in text:
        raise SystemExit("no </body> in %s to plant a sentence before" % rel)
    planted = "<p>This page was generated by an agent.</p>\n"
    open(full, "w", encoding="utf-8").write(text.replace(marker, planted + marker, 1))


def _bump_console_table_cell(rel: str) -> None:
    """Change one WER cell in the console's own model table."""
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    pattern = re.compile(r'<td class="n">1\.0000</td>')
    if not pattern.search(text):
        raise SystemExit("no WER cell found in %s to break" % rel)
    open(full, "w", encoding="utf-8").write(
        pattern.sub('<td class="n">0.9000</td>', text, count=1))


def _drop_the_no_skip_route(rel: str) -> None:
    """Remove the scheduled run that insists no guard may skip.

    check_unnamed_guards.py reads the workflows to find that route. Without it a guard
    whose input is missing skips forever, and every push stays green.
    """
    full = os.path.join(ROOT, rel)
    text = open(full, encoding="utf-8").read()
    if "--require-no-skips" not in text:
        raise SystemExit("no --require-no-skips in %s to remove" % rel)
    # Every occurrence, not the first: the workflow's own comment names the flag, and
    # replacing one left the run line intact, so the guard passed and the case read as
    # accepted. Found by running the harness from inside check_all rather than alone.
    open(full, "w", encoding="utf-8").write(text.replace("--require-no-skips", ""))


# artefact, how to break it, the guard that owns it
CASES = [
    ("runs/en-base.json", lambda: _bump_json_number("runs/en-base.json", ("runs", 0, "aggregate", "wer_mean")), "scripts/check_page.py"),
    ("docs/runs/en-base.json", lambda: _bump_json_number("docs/runs/en-base.json", ("runs", 0, "aggregate", "wer_mean")), "scripts/check_runs_copy.py"),
    ("docs/index.html", lambda: _bump_page_cell("docs/index.html"), "scripts/check_page.py"),
    # The same page, broken in a different place: the score panel beside the hero is
    # hand-written markup of another shape, and a separate guard owns it.
    ("docs/index.html", lambda: _bump_score_block("docs/index.html"), "scripts/check_score_block.py"),
    # The stat strip is a third hand-written shape on the same page, with its own guard.
    ("docs/index.html", lambda: _bump_stat_tile("docs/index.html"), "scripts/check_stats_strip.py"),
    ("docs/index.html", lambda: _bump_wave_title("docs/index.html"), "scripts/check_wave_chart.py"),
    # The run box shows a result before any model loads; that row is hand-written into
    # the page, so it has a guard of its own against the run file behind it.
    ("docs/index.html", lambda: _bump_sample_wer("docs/index.html"), "scripts/check_sample_block.py"),
    ("docs/index.html", lambda: _plant_attribution("docs/index.html"), "scripts/check_page_attribution.py"),
    ("scripts/engine.json", lambda: _bump_engine_digest("scripts/engine.json"), "scripts/check_engine.py"),
    # A pin that names a build which does not exist: the landing page shipped one
    # character short, and the run died on a 404 in the browser.
    ("docs/sample-run.js", lambda: _shorten_ort_pin("docs/sample-run.js"), "scripts/check_engine.py"),
    # A script tag whose token is not the digest of the file it loads: the page
    # then serves the previous script for ten minutes after every deploy.
    ("docs/index.html", lambda: _stale_script_token("docs/index.html"), "scripts/render_asset_versions.py", ["--check"]),
    # The citable facts file, derived from the runs: a percentage edited by hand is
    # exactly what a citing project would then be citing.
    ("docs/FACTS.md", lambda: _bump_facts_percent("docs/FACTS.md"), "scripts/render_facts.py", ["--check"]),
    # A check CI runs and the runner does not: the failure this guard exists for, and
    # the only way to prove it rejects one is to plant one in the workflow.
    (".github/workflows/ci.yml", lambda: _plant_ci_only_check(".github/workflows/ci.yml"), "scripts/check_ci_parity.py"),
    # A figure published against a value its source file does not hold: the failure
    # a citing project would inherit.
    ("results/figures.json", lambda: _bump_figure_value("results/figures.json"), "scripts/render_figures.py", ["--check"]),
    # A figure drawn into the README header, where no page guard reads it: the
    # header shipped CI bounds that nothing owned until this check existed.
    ("docs/img/shruti-header.svg", lambda: _bump_header_figure("docs/img/shruti-header.svg"), "scripts/check_header_svg.py"),
    ("docs/MEASUREMENTS.md", lambda: _bump_markdown_wer_cell("docs/MEASUREMENTS.md"), "scripts/check_measurements.py"),
    ("docs/results.csv", lambda: _bump_csv_wer("docs/results.csv"), "scripts/check_measurements.py"),
    ("docs/CONSOLE.md", lambda: _bump_console_bytes("docs/CONSOLE.md"), "scripts/check_console_claims.py"),
    # The console's own table cells, against the browser exports that measured them.
    ("docs/console.html", lambda: _bump_console_table_cell("docs/console.html"), "scripts/check_console_claims.py"),
    # The route that insists no guard may skip, removed from the workflow that carries
    # it: without that route a guard whose input is missing skips forever, and CI stays
    # green over it. check_unnamed_guards.py reads the workflows, so this is its fault.
    (".github/workflows/nightly-guards.yml",
     lambda: _drop_the_no_skip_route(".github/workflows/nightly-guards.yml"),
     "scripts/check_unnamed_guards.py", ["--require-no-skips"]),
    # The served page is the same file seen from outside: breaking it locally must
    # also be caught by the guard that compares it with what GitHub Pages serves.
    ("docs/index.html", lambda: _bump_page_cell("docs/index.html"), "scripts/check_live.py"),
]

# Artefacts this repository generates that no guard checks numerically yet.
NOT_COVERED: list = []


def main() -> int:
    """Break a copy of each artefact, never the tracked file.

    This used to write the real file and restore it in a finally. A SIGKILL - and this
    repository's gate gets one aimed at it every time a lane runs it under a time limit -
    skips the finally and leaves the tree in a state nobody asked for. Nothing to restore
    means nothing to lose, so the whole repository is copied to a temporary directory once
    and every case breaks the copy.
    """
    global ROOT
    real_root = ROOT
    sandbox = tempfile.mkdtemp(prefix="check-guards-")
    try:
        shutil.copytree(real_root, sandbox, dirs_exist_ok=True)
        ROOT = sandbox
        return _run_cases()
    finally:
        ROOT = real_root
        shutil.rmtree(sandbox, ignore_errors=True)


def _run_cases() -> int:
    holes = 0
    checked = 0
    unverified = 0
    print("%-28s %-26s %s" % ("broken artefact", "owning guard", "result"))
    for case in CASES:
        rel, break_it, guard = case[0], case[1], case[2]
        extra = case[3] if len(case) > 3 else []
        original = _read(rel)
        try:
            break_it()
            proc = subprocess.run([sys.executable, guard] + list(extra), cwd=ROOT,
                                  capture_output=True, text=True)
            out = (proc.stdout or "") + (proc.stderr or "")
            if proc.returncode == 2 and "usage:" in out:
                # argparse rejected the invocation. A guard run the wrong way proves
                # nothing about the artefact, and counting it as a rejection is how a
                # self-test reports green while testing the argument parser.
                checked += 1
                holes += 1
                print("%-28s %-26s RAN WITH THE WRONG ARGUMENTS (exit 2): %s"
                      % (rel, os.path.basename(guard),
                         next((l for l in out.splitlines() if "usage:" in l), "")[:60]))
            elif proc.returncode != 0:
                checked += 1
                print("%-28s %-26s rejected (exit %d)" % (rel, os.path.basename(guard), proc.returncode))
            elif "unverified" in out.lower():
                # A guard that could not look has not accepted anything. The served-page
                # check cannot compare against a deploy that is not this checkout, and in
                # a fresh clone that is the normal state; counting it as a hole would make
                # every clone red, and counting it as a pass would be a lie.
                unverified += 1
                reason = next((l for l in out.splitlines() if "unverified" in l.lower()), "").strip()
                print("%-28s %-26s unverified: %s" % (rel, os.path.basename(guard), reason[:70]))
            else:
                checked += 1
                holes += 1
                print("%-28s %-26s ACCEPTED A BROKEN FILE (exit 0)" % (rel, os.path.basename(guard)))
        finally:
            # put the copy back for the next case; the tracked file was never touched
            _write(rel, original)
    for rel, why in NOT_COVERED:
        print("%-28s %-26s NOT COVERED: %s" % (rel, "-", why))
    print()
    if holes:
        print("%d of %d owning guards accepted a broken artefact" % (holes, checked))
        return 1
    line = "every generator check rejects a broken artefact: %d of %d checked" % (checked, checked)
    if unverified:
        line += " (%d unverified: the served-page check cannot reject while Pages is behind this checkout)" % unverified
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
