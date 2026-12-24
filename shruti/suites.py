"""Corpora.

Every suite is real speech with a published transcript, fetched from the owning
dataset through the Hugging Face datasets server so no client library is needed.
A manifest records where each clip came from, its licence and its reference
transcript, and it is committed with the results so a number can always be
traced back to the audio that produced it.

What is here:
  fleurs-te / fleurs-hi / fleurs-en / fleurs-bn
      Google FLEURS validation splits, CC-BY-4.0, read speech, native script.
  cm-bn-en
      Bangla-English code-mixed conversational speech with transcripts. Used as
      the code-mixed probe because it is openly available, conversational, and
      carries English nouns inside Indic sentences - the same shape as Tenglish.

What is not here:
  A Telugu-English code-mixed speech corpus. None was found under a licence that
  allows this use at build time; docs/CODE-MIXED.md records the search. The
  harness accepts any manifest, so his own recordings drop straight in.
"""

import json
import os
import urllib.parse
import urllib.request

__all__ = ["SUITES", "fetch_suite", "load_manifest", "write_manifest", "suite_names"]

DATASETS_SERVER = "https://datasets-server.huggingface.co/rows"

SUITES = {
    "fleurs-te": {
        "dataset": "google/fleurs",
        "config": "te_in",
        "split": "validation",
        "lang": "te",
        "kind": "monolingual",
        "license": "CC-BY-4.0",
        "homepage": "https://huggingface.co/datasets/google/fleurs",
        "note": "FLEURS Telugu validation split, read speech.",
    },
    "fleurs-hi": {
        "dataset": "google/fleurs",
        "config": "hi_in",
        "split": "validation",
        "lang": "hi",
        "kind": "monolingual",
        "license": "CC-BY-4.0",
        "homepage": "https://huggingface.co/datasets/google/fleurs",
        "note": "FLEURS Hindi validation split, read speech.",
    },
    "fleurs-en": {
        "dataset": "google/fleurs",
        "config": "en_us",
        "split": "validation",
        "lang": "en",
        "kind": "monolingual",
        "license": "CC-BY-4.0",
        "homepage": "https://huggingface.co/datasets/google/fleurs",
        "note": "FLEURS US English validation split, read speech.",
    },
    "cm-bn-en": {
        "dataset": "fayez94/code-mixed-bangla-english-asr",
        "config": "default",
        "split": "train",
        "lang": "bn",
        "kind": "code-mixed",
        "license": "see dataset card",
        "homepage": "https://huggingface.co/datasets/fayez94/code-mixed-bangla-english-asr",
        "note": "Bangla-English code-mixed conversational speech with transcripts.",
    },
}


def suite_names():
    return sorted(SUITES)


def _rows(dataset, config, split, offset, length):
    url = "%s?dataset=%s&config=%s&split=%s&offset=%d&length=%d" % (
        DATASETS_SERVER,
        urllib.parse.quote(dataset, safe=""),
        urllib.parse.quote(config, safe=""),
        urllib.parse.quote(split, safe=""),
        offset,
        length,
    )
    with urllib.request.urlopen(url, timeout=120) as r:
        return json.load(r)


def _audio_src(audio):
    if isinstance(audio, list):
        return audio[0]["src"]
    return audio["src"]


def fetch_suite(name, out_dir, limit=20, offset=0, verbose=False):
    """Download a suite's clips and write its manifest. Returns the manifest path."""
    spec = SUITES[name]
    suite_dir = os.path.join(out_dir, name)
    os.makedirs(suite_dir, exist_ok=True)
    items = []
    fetched = 0
    page = 0
    while fetched < limit:
        want = min(100, limit - fetched)
        data = _rows(spec["dataset"], spec["config"], spec["split"], offset + fetched, want)
        rows = data.get("rows") or []
        if not rows:
            break
        for row in rows:
            row_idx = row["row_idx"]
            rec = row["row"]
            src = _audio_src(rec["audio"])
            ext = ".flac" if "flac" in src or rec["audio"][0].get("type", "").endswith("flac") else ".wav"
            clip_id = "%s-%04d" % (name, row_idx)
            path = os.path.join(suite_dir, clip_id + ext)
            if not os.path.exists(path):
                urllib.request.urlretrieve(src, path)
            ref = rec.get("transcription") or rec.get("raw_transcription") or ""
            item = {
                "id": clip_id,
                "suite": name,
                "audio": path,
                "ref": ref,
                "lang": spec["lang"],
                "kind": spec["kind"],
                "dataset": spec["dataset"],
                "config": spec["config"],
                "split": spec["split"],
                "row": row_idx,
                "license": spec["license"],
                "source": "%s#%s/%s/%d" % (spec["homepage"], spec["config"], spec["split"], row_idx),
            }
            if "num_samples" in rec:
                item["duration_s"] = rec["num_samples"] / 16000.0
            items.append(item)
            fetched += 1
            if fetched >= limit:
                break
        page += 1
        if page > 20:
            break
    manifest = os.path.join(suite_dir, "manifest.jsonl")
    write_manifest(manifest, items)
    if verbose:
        print("wrote %s (%d clips)" % (manifest, len(items)))
    return manifest


def write_manifest(path, items):
    with open(path, "w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps(it, ensure_ascii=False) + "\n")


def load_manifest(path):
    items = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                items.append(json.loads(line))
    return items
