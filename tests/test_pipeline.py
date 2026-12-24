import json
import os

from shruti import report, runner, suites
from shruti.backends import make_stt, make_tts


def _items(tmp_path, n=3):
    items = []
    for i in range(n):
        items.append({
            "id": "unit-%03d" % i,
            "audio": os.path.join(str(tmp_path), "missing-%d.wav" % i),
            "ref": "hello world this is a test",
            "lang": "en",
            "kind": "monolingual",
            "duration_s": 2.0,
        })
    return items


def test_fake_pipeline_produces_a_full_run(tmp_path):
    stt = make_stt("fake:stt")
    tts = make_tts("fake:tts")
    run = runner.run_pipeline_suite(stt, tts, _items(tmp_path), "unit", "en", "monolingual",
                                    reps=1, warmup=0, probe_clips=0, tts_clips=2)
    assert run["synthetic"] is True
    assert run["aggregate"]["n"] == 3
    assert run["aggregate"]["wer_mean"] == 1.0  # fake transcript does not match
    assert run["aggregate"]["tts"]["n"] == 2
    assert "vts" in run["score"]


def test_synthetic_runs_are_kept_out_of_the_published_table(tmp_path):
    stt = make_stt("fake:stt")
    tts = make_tts("fake:tts")
    run = runner.run_pipeline_suite(stt, tts, _items(tmp_path, 1), "unit", "en", "monolingual",
                                    reps=1, warmup=0, tts_clips=1)
    merged = {"runs": [run], "environment": runner.environment()}
    assert report.table_rows(merged) == []
    assert len(report.table_rows(merged, include_synthetic=True)) == 1


def test_results_roundtrip(tmp_path):
    stt = make_stt("fake:stt")
    run = runner.run_pipeline_suite(stt, None, _items(tmp_path, 1), "unit", "en", "monolingual",
                                    reps=1, warmup=0)
    path = str(tmp_path / "results.json")
    runner.save_results(path, [run], {"reps": 1})
    loaded = runner.load_results(path)
    assert loaded["runs"][0]["id"] == run["id"]
    assert loaded["schema"] == "shruti/1"
    assert loaded["environment"]["fingerprint"].startswith("sha256:")


def test_markdown_and_html_render(tmp_path):
    stt = make_stt("fake:stt")
    run = runner.run_pipeline_suite(stt, None, _items(tmp_path, 1), "unit", "en", "monolingual",
                                    reps=1, warmup=0)
    run["synthetic"] = False  # render path only; not a measurement
    merged = {"runs": [run], "environment": runner.environment()}
    md = report.markdown(merged)
    assert "| model | corpus |" in md
    page = report.html_page(merged, title="shruti")
    assert "<table>" in page and "VTS" in page
    assert report.csv_text(merged).splitlines()[0].startswith("model,suite")


def test_suites_registry_is_complete():
    for name in suites.suite_names():
        spec = suites.SUITES[name]
        for key in ("dataset", "config", "split", "lang", "kind", "license", "homepage"):
            assert key in spec, (name, key)


def test_manifest_roundtrip(tmp_path):
    items = _items(tmp_path, 2)
    path = str(tmp_path / "manifest.jsonl")
    suites.write_manifest(path, items)
    back = suites.load_manifest(path)
    assert back == items
    assert json.dumps(back[0], ensure_ascii=False)


def test_environment_has_fingerprint():
    env = runner.environment()
    assert env["fingerprint"].startswith("sha256:")
    assert env["cpu_count"] >= 1
