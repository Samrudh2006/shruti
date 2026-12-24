"""Rewrite the headline block in README.md from the result files.

The README's numbers come from here, never from a human typing them.
"""
import glob, json, os, re

BEGIN = "<!-- headline:begin -->"
END = "<!-- headline:end -->"


def main():
    rows = {}
    for f in sorted(glob.glob("runs/*.json")):
        d = json.load(open(f, encoding="utf-8"))
        for r in d.get("runs", []):
            if r.get("synthetic"):
                continue
            rows[(r["suite"], r["stt"]["spec"])] = r
    if not rows:
        print("no runs"); return
    models = sorted({m for (_, m) in rows})
    suites = [s for s in ("fleurs-en", "fleurs-hi", "fleurs-te", "cm-bn-en") if any(k[0] == s for k in rows)]
    lines = [BEGIN, "", "| model | " + " | ".join(suites) + " |", "|---" * (len(suites) + 1) + "|"]
    for m in models:
        cells = []
        for s in suites:
            r = rows.get((s, m))
            if not r:
                cells.append("not measured")
                continue
            a = r["aggregate"]
            cells.append("WER %.2f, script %.2f" % (a["wer_mean"], a["script_purity"] or 0))
        lines.append("| `%s` | %s |" % (m.split(":")[-1], " | ".join(cells)))
    lines.append("")
    env = json.load(open(sorted(glob.glob("runs/*.json"))[0], encoding="utf-8")).get("environment", {})
    lines.append("Measured on %s, %s core, %s MB RAM, no GPU (fingerprint `%s`). "
                 "Script purity is the share of output characters in the expected script: 0.00 means "
                 "the model wrote nothing in Telugu/Hindi at all, which is what whisper tiny and base "
                 "do - they romanise. Full table, latencies and method: "
                 "[`docs/MEASUREMENTS.md`](docs/MEASUREMENTS.md)." % (
                     env.get("cpu_model", "unknown"), env.get("cpu_count", "?"),
                     env.get("ram_mb", "?"), env.get("fingerprint", "?")))
    lines.append(END)
    block = "\n".join(lines)
    text = open("README.md", encoding="utf-8").read()
    if BEGIN in text and END in text:
        text = re.sub(re.escape(BEGIN) + r".*?" + re.escape(END), block, text, flags=re.S)
    else:
        text = text.replace("## The score, in full", block + "\n\n## The score, in full")
    open("README.md", "w", encoding="utf-8").write(text)
    print("README headline updated")


if __name__ == "__main__":
    main()
