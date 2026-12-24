"""Command line interface.

    shruti doctor
    shruti suites
    shruti fetch --suite fleurs-te --n 20 --out data
    shruti run --suite fleurs-te --stt faster-whisper:base --tts mms:te --out runs/te-base.json
    shruti report --results runs/te-base.json --md docs/MEASUREMENTS.md --html site/index.html
"""

import argparse
import glob
import json
import os
import sys

from . import SCHEMA, __version__
from . import report as report_mod
from . import runner, suites


def _split_list(value):
    if not value:
        return []
    return [v.strip() for v in value.split(",") if v.strip()]


def cmd_doctor(args):
    env = runner.environment()
    from .backends import available

    print("shruti %s" % __version__)
    print("python      %s" % env["python"])
    print("platform    %s" % env["platform"])
    print("cpu         %s x%s" % (env["cpu_model"], env["cpu_count"]))
    print("ram         %s MB" % env["ram_mb"])
    print("gpu         %s" % (env["gpu"] or "none"))
    print("fingerprint %s" % env["fingerprint"])
    print("backends:")
    for name, ok in sorted(available().items()):
        print("  %-16s %s" % (name, "available" if ok else "not installed"))
    print("suites      %s" % ", ".join(suites.suite_names()))
    return 0


def cmd_suites(args):
    for name in suites.suite_names():
        s = suites.SUITES[name]
        print("%-12s %-9s %-11s %-12s %s" % (name, s["lang"], s["kind"], s["license"], s["note"]))
    return 0


def cmd_fetch(args):
    names = _split_list(args.suite) or suites.suite_names()
    for name in names:
        if name not in suites.SUITES:
            print("unknown suite %r" % name, file=sys.stderr)
            return 2
        path = suites.fetch_suite(name, args.out, limit=args.n, offset=args.offset, verbose=True)
        print("  %s" % path)
    return 0


def cmd_run(args):
    names = _split_list(args.suite)
    stt_specs = _split_list(args.stt) or ["faster-whisper:base"]
    tts_specs = _split_list(args.tts)
    runs = []
    config = {
        "reps": args.reps,
        "warmup": args.warmup,
        "limit": args.limit,
        "probe_clips": args.probe,
        "tts_clips": args.tts_clips,
        "budget_ms": args.budget,
        "beam_size": args.beam,
        "data": args.data,
    }
    for name in names:
        manifest = os.path.join(args.data, name, "manifest.jsonl")
        if not os.path.exists(manifest):
            print("no manifest for %s at %s (run `shruti fetch` first)" % (name, manifest), file=sys.stderr)
            return 2
        items = suites.load_manifest(manifest)
        if args.limit:
            items = items[: args.limit]
        spec = suites.SUITES[name]
        for stt_spec in stt_specs:
            for tts_spec in (tts_specs or [None]):
                print("== %s  stt=%s  tts=%s  n=%d" % (name, stt_spec, tts_spec or "none", len(items)))
                stt = _make_stt(stt_spec, args)
                tts = None
                if tts_spec:
                    tts = _make_tts(tts_spec, args, lang=spec["lang"])
                run = runner.run_pipeline_suite(
                    stt, tts, items, name, spec["lang"], spec["kind"],
                    reps=args.reps, warmup=args.warmup, probe_clips=args.probe,
                    tts_clips=args.tts_clips, budget_ms=args.budget, log=print,
                )
                print("   WER %.3f  VTS %.1f" % (run["aggregate"]["wer_mean"] or 0,
                                                 run["score"]["vts"] or 0))
                runs.append(run)
    path = runner.save_results(args.out, runs, config)
    print("wrote %s" % path)
    return 0


def _make_stt(spec, args):
    from .backends import make_stt

    kwargs = {}
    if spec.startswith("faster-whisper"):
        kwargs = {"compute_type": args.compute_type, "cpu_threads": args.threads,
                  "beam_size": args.beam}
    elif spec.startswith("hf:"):
        kwargs = {"threads": args.threads}
    return make_stt(spec, **kwargs)


def _make_tts(spec, args, lang=None):
    from .backends import make_tts

    kwargs = {}
    if spec.startswith("mms"):
        kwargs = {"threads": args.threads}
        if ":" not in spec and lang:
            spec = "mms:%s" % lang
    return make_tts(spec, **kwargs)


def cmd_report(args):
    paths = []
    for pattern in args.results:
        paths.extend(sorted(glob.glob(pattern)) or [pattern])
    if not paths:
        print("no result files", file=sys.stderr)
        return 2
    merged = runner.merge(paths)
    if merged.get("mixed_hardware"):
        print("warning: results come from %d different machines (%s); "
              "latency columns are not comparable across them" % (
                  len(merged["fingerprints"]), ", ".join(merged["fingerprints"])), file=sys.stderr)
    if args.md:
        content = report_mod.markdown(merged, title=args.title, include_synthetic=args.include_synthetic)
        os.makedirs(os.path.dirname(os.path.abspath(args.md)), exist_ok=True)
        with open(args.md, "w", encoding="utf-8") as f:
            f.write(content)
        print("wrote %s" % args.md)
    if args.html:
        content = report_mod.html_page(merged, title=args.html_title, subtitle=args.subtitle,
                                       include_synthetic=args.include_synthetic,
                                       repo_url=args.repo_url)
        os.makedirs(os.path.dirname(os.path.abspath(args.html)), exist_ok=True)
        with open(args.html, "w", encoding="utf-8") as f:
            f.write(content)
        print("wrote %s" % args.html)
    if args.csv:
        content = report_mod.csv_text(merged, include_synthetic=args.include_synthetic)
        os.makedirs(os.path.dirname(os.path.abspath(args.csv)), exist_ok=True)
        with open(args.csv, "w", encoding="utf-8") as f:
            f.write(content)
        print("wrote %s" % args.csv)
    if not (args.md or args.html or args.csv):
        print(report_mod.markdown(merged, title=args.title, include_synthetic=args.include_synthetic))
    return 0


def cmd_mos(args):
    from .backends import make_tts

    manifest = os.path.join(args.data, args.suite, "manifest.jsonl")
    if not os.path.exists(manifest):
        print("no manifest for %s at %s (run `shruti fetch` first)" % (args.suite, manifest), file=sys.stderr)
        return 2
    items = suites.load_manifest(manifest)[: args.n]
    spec = suites.SUITES[args.suite]
    tts = _make_tts(args.tts, args, lang=spec["lang"])
    os.makedirs(args.out, exist_ok=True)
    entries = []
    for i, it in enumerate(items):
        wav = os.path.join(args.out, "%02d-%s.wav" % (i, it["id"]))
        res = tts.synthesize(it["ref"], wav)
        entries.append({"id": it["id"], "text": it["ref"], "wav": os.path.basename(wav),
                        "model": tts.spec, "duration_s": res.duration_s})
        print("  %s  %.2fs" % (wav, res.duration_s))
    html = report_mod.listening_sheet(entries)
    with open(os.path.join(args.out, "index.html"), "w", encoding="utf-8") as f:
        f.write(html)
    with open(os.path.join(args.out, "scores.csv"), "w", encoding="utf-8") as f:
        f.write("clip,model,listener,score_1_to_5,comment\n")
        for e in entries:
            f.write("%s,%s,,,\n" % (e["id"], e["model"]))
    print("wrote %s/index.html and scores.csv (%d clips)" % (args.out, len(entries)))
    return 0


def build_parser():
    p = argparse.ArgumentParser(prog="shruti", description="Voice pipeline benchmark")
    p.add_argument("--version", action="version", version="shruti %s" % __version__)
    sub = p.add_subparsers(dest="command")

    d = sub.add_parser("doctor", help="show this machine and which backends are installed")
    d.set_defaults(func=cmd_doctor)

    s = sub.add_parser("suites", help="list the corpora")
    s.set_defaults(func=cmd_suites)

    f = sub.add_parser("fetch", help="download a corpus and write its manifest")
    f.add_argument("--suite", default="", help="comma separated; default all")
    f.add_argument("--n", type=int, default=20)
    f.add_argument("--offset", type=int, default=0)
    f.add_argument("--out", default="data")
    f.set_defaults(func=cmd_fetch)

    r = sub.add_parser("run", help="measure a pipeline")
    r.add_argument("--suite", required=True, help="comma separated corpus names")
    r.add_argument("--stt", default="faster-whisper:base", help="comma separated, e.g. faster-whisper:tiny,faster-whisper:base,hf:/path/to/finetune")
    r.add_argument("--tts", default="", help="comma separated, e.g. mms:te,piper:/path/voice.onnx")
    r.add_argument("--data", default="data")
    r.add_argument("--out", default="runs/results.json")
    r.add_argument("--limit", type=int, default=0, help="clips per suite (0 = all in the manifest)")
    r.add_argument("--reps", type=int, default=1)
    r.add_argument("--warmup", type=int, default=1)
    r.add_argument("--probe", type=int, default=0, help="clips to probe for time-to-first-text")
    r.add_argument("--tts-clips", type=int, default=0, dest="tts_clips", help="references to synthesise and transcribe back")
    r.add_argument("--budget", type=float, default=800.0, help="latency budget in ms for VTS")
    r.add_argument("--threads", type=int, default=1)
    r.add_argument("--beam", type=int, default=1)
    r.add_argument("--compute-type", default="int8", dest="compute_type")
    r.set_defaults(func=cmd_run)

    m = sub.add_parser("mos", help="synthesise a listening sheet for human scoring")
    m.add_argument("--suite", required=True)
    m.add_argument("--tts", required=True)
    m.add_argument("--data", default="data")
    m.add_argument("--out", default="listening")
    m.add_argument("--n", type=int, default=10)
    m.add_argument("--threads", type=int, default=1)
    m.set_defaults(func=cmd_mos)

    rep = sub.add_parser("report", help="turn result files into markdown, html or csv")
    rep.add_argument("--results", nargs="+", required=True, help="one or more result JSON files or globs")
    rep.add_argument("--md", default="")
    rep.add_argument("--html", default="")
    rep.add_argument("--csv", default="")
    rep.add_argument("--title", default="Measured")
    rep.add_argument("--html-title", default="shruti", dest="html_title")
    rep.add_argument("--subtitle", default="")
    rep.add_argument("--repo-url", default="", dest="repo_url")
    rep.add_argument("--include-synthetic", action="store_true", dest="include_synthetic")
    rep.set_defaults(func=cmd_report)
    return p


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help()
        return 0
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
