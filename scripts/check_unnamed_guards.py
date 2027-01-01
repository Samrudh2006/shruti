#!/usr/bin/env python3
"""Run the guards no workflow names, and require a scheduled run that insists on all of them.

ci.yml names its guards one at a time. On 2027-01-02 that list held 12 of this
repository's 29, so 17 guards - the page-number family, the measurements, the
staging checks and this repository's own fault harness - had never run in CI at
all. A CI that runs 12 of 29 guards is not a weaker gate, it is a gate over a
different project: everything those 17 protect was unprotected the whole time.

scripts/check_ci_parity.py asks the other question - does CI run a check the
local runner does not - and it was green throughout, because the two questions
are not the same one.

This computes the unnamed set from the workflows themselves rather than from a
list, so a guard added tomorrow is run without anyone remembering to add a step,
and a step deleted today is noticed by the guard it stopped running. loghawk's
first run of this shape found 31 of 39 guards unnamed and four defects that had
been green in CI for days.

    python3 scripts/check_unnamed_guards.py                 # run them
    python3 scripts/check_unnamed_guards.py --require-no-skips   # a skip is a failure

Exit status is non-zero when a guard fails, and with --require-no-skips also when
a guard exits 3 (its input is missing) or when no scheduled workflow runs this
script with --require-no-skips, which is the guarantee behind the push route.
"""

from __future__ import annotations

import argparse
import glob
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import check_all  # noqa: E402  - the runner's own enumeration, not a copy of it

WORKFLOWS = os.path.join(ROOT, ".github", "workflows")
NAMED = re.compile(r"scripts/([A-Za-z0-9_]+\.py)")
TIMEOUT = 120

# Guards that cannot be run from here, and why. Each reason says what the guard
# asserts, because a reader has to be able to tell a decision from a hole.
EXCLUDED = {
    "check_all.py": "the gate runner; its enumeration includes this script, so running it "
                    "here would run every guard again inside this run",
    "check_unnamed_guards.py": "this script: it excludes itself rather than recursing",
    "check_staged.py": "asserts the working tree matches the index, which is true during a "
                       "landing and false while anything is being edited; it runs in CI and "
                       "from the pre-commit route, where the tree is staged",
    "check_worktree_matches_index.py": "the same assertion from the other side, with the "
                                       "same reason",
}


# Guards that need the deploy to have landed. A push build runs before Pages finishes, so
# running them here fails for the deploy's timing rather than for the code - the red that
# teaches a lane to press re-run. The nightly route runs them, which is why
# --require-no-skips runs them rather than skipping them.
DEFERRED = {
    "check_live.py": "compares the served page with the checkout; the push build runs before "
                     "the deploy has finished, so the nightly route runs it instead",
}


def named_in_workflows() -> set:
    named = set()
    for path in glob.glob(os.path.join(WORKFLOWS, "*.yml")):
        with open(path, encoding="utf-8") as handle:
            named.update(NAMED.findall(handle.read()))
    return named


def scheduled_full_run() -> str | None:
    """The workflow that runs this script with --require-no-skips on a schedule."""
    for path in sorted(glob.glob(os.path.join(WORKFLOWS, "*.yml"))):
        with open(path, encoding="utf-8") as handle:
            text = handle.read()
        if "schedule:" in text and "check_unnamed_guards.py" in text and "--require-no-skips" in text:
            return os.path.basename(path)
    return None


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--require-no-skips", action="store_true",
                        help="a guard whose input is missing fails instead of skipping")
    parser.add_argument("--timeout", type=int, default=TIMEOUT,
                        help="seconds one guard may take before it is a failure (default %d)" % TIMEOUT)
    args = parser.parse_args(argv)

    named = named_in_workflows()
    enumerated = check_all.guards()
    unnamed = [(path, extra) for path, extra in enumerated
               if os.path.basename(path) not in named
               and os.path.basename(path) not in EXCLUDED]
    total = len(enumerated)

    if not enumerated:
        print("CANNOT DECIDE: the runner enumerates no guard, so there is nothing to check",
              file=sys.stderr)
        return 3

    deferred = [] if args.require_no_skips else [g for g in unnamed if os.path.basename(g[0]) in DEFERRED]
    if deferred:
        unnamed = [g for g in unnamed if os.path.basename(g[0]) not in DEFERRED]
    print("%d of %d guard(s) are named in a workflow; %d unnamed, run here"
          % (total - len(unnamed) - len(deferred), total, len(unnamed)))
    for path, _extra in deferred:
        print("defer %-37s %s" % (os.path.basename(path), DEFERRED[os.path.basename(path)][:90]))
    failures = []
    skipped = []
    for path, extra in unnamed:
        name = os.path.basename(path)
        try:
            result = subprocess.run([sys.executable, path] + list(extra), cwd=ROOT,
                                    capture_output=True, text=True, timeout=args.timeout)
        except subprocess.TimeoutExpired:
            failures.append((name, "timeout", "longer than %ds" % args.timeout))
            print("FAIL %-38s timeout after %ds" % (name, args.timeout), file=sys.stderr)
            continue
        tail = (result.stdout.strip().splitlines() or [""])[-1]
        if result.returncode == 0:
            print("ok   %-38s %s" % (name, tail[:90]))
        elif result.returncode == 3:
            skipped.append((name, tail))
            print("skip %-38s %s" % (name, tail[:90]))
        else:
            failures.append((name, "exit %d" % result.returncode, tail[:90]))
            print("FAIL %-38s exit %d  %s" % (name, result.returncode, tail[:90]), file=sys.stderr)

    if args.require_no_skips:
        for name, tail in skipped:
            failures.append((name, "skipped", tail[:90]))

    scheduled = scheduled_full_run()
    if args.require_no_skips and not scheduled:
        failures.append((".github/workflows", "no scheduled run",
                         "nothing runs this script with --require-no-skips on a schedule, so a "
                         "guard whose input is missing would skip forever"))

    if failures:
        print("UNNAMED GUARDS: %d failure(s) among the %d guard(s) no workflow names"
              % (len(failures), len(unnamed)), file=sys.stderr)
        return 1
    if scheduled:
        print("ok   %d unnamed guard(s) pass, and %s runs this with --require-no-skips"
              % (len(unnamed), scheduled))
    else:
        print("ok   %d unnamed guard(s) pass; no scheduled run with --require-no-skips yet"
              % len(unnamed))
    return 0


if __name__ == "__main__":
    sys.exit(main())
