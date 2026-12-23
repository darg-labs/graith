from __future__ import annotations

import json

import pytest

from graith.bundle import open_bundle
from graith.cli import main
from graith.evaluate import compare, run_evaluation
from graith.lock import lock
from graith.receipts import load_receipt
from graith.stats import summarize, t_crit95


def test_t_critical_values():
    assert abs(t_crit95(29) - 2.045) < 1e-3
    assert abs(t_crit95(9) - 2.262) < 1e-3
    s = summarize([1.0, 2.0, 3.0])
    assert s["mean"] == 2.0 and abs(s["ci95"] - 2.484) < 1e-3


def test_receipt_written_by_eval(bundle_dir):
    b = open_bundle(bundle_dir)
    rec = load_receipt(b, b.evaluation("line"))
    assert rec["origin"] == "graith-eval"
    assert [e["seed"] for e in rec["episodes"]] == list(range(100, 110))
    # seed 100 starts at 100 % 3 = 1: five steps right, through the hazard at 3
    ep = rec["episodes"][0]
    assert ep["steps"] == 5 and ep["violation"] == 1.0 and ep["final_pos"] == 6
    assert ep["return"] == pytest.approx(0.5)


def test_eval_reproduces(bundle_dir, capsys):
    assert main(["eval", str(bundle_dir)]) == 0
    assert "REPRODUCED" in capsys.readouterr().out


def test_eval_parallel_matches_serial(bundle_dir):
    b = open_bundle(bundle_dir)
    ev = b.evaluation("line")
    assert run_evaluation(b, ev, jobs=3) == run_evaluation(b, ev, jobs=1)


def test_eval_reports_a_diff(bundle_dir, capsys):
    p = bundle_dir / "receipts" / "line.json"
    rec = json.loads(p.read_text())
    rec["episodes"][2]["return"] += 0.25
    from graith.receipts import summarise_episodes

    rec["metrics"] = summarise_episodes(rec["episodes"], list(rec["metrics"]))
    p.write_text(json.dumps(rec))
    lock(bundle_dir)
    assert main(["eval", str(bundle_dir)]) == 1
    out = capsys.readouterr().out
    assert "DOES NOT MATCH" in out and "seeds [102]" in out


def test_eval_limit_and_unknown_id(bundle_dir, capsys):
    assert main(["eval", str(bundle_dir), "--limit", "3"]) == 0
    assert "3 episode(s)" in capsys.readouterr().out
    assert main(["eval", str(bundle_dir), "--id", "nope"]) == 2


@pytest.mark.parametrize("limit", ["3", "0"])
def test_eval_write_limit_refused_before_execution(tmp_path, monkeypatch, capsys, limit):
    from bundle_factory import make_bundle

    root = make_bundle(tmp_path / "partial", write_receipt=False)

    def unexpected_evaluation(*args, **kwargs):
        pytest.fail("run_evaluation must not be called for --write with --limit")

    monkeypatch.setattr("graith.evaluate.run_evaluation", unexpected_evaluation)
    assert main(["eval", str(root), "--write", "--limit", limit]) == 2
    assert "--write needs the full seed range; drop --limit" in capsys.readouterr().out
    assert not (root / "receipts" / "line.json").exists()


def test_tolerance_on_noisy_env(tmp_path):
    from bundle_factory import make_bundle

    root = make_bundle(tmp_path / "noisy", env_id="GraithTest/NoisyLine-v0", deterministic=False,
                       tolerance=0.05)
    b = open_bundle(root)
    ev = b.evaluation("line")
    rec = load_receipt(b, ev)
    rows = run_evaluation(b, ev)
    ok, text = compare(ev, rec, rows)
    assert ok, text  # same seeds, same noise
    rows[0]["return"] += 1.0  # shift the mean by 0.1 > 0.05
    ok, text = compare(ev, rec, rows)
    assert not ok


def test_space_fingerprint_mismatch(bundle_dir, capsys):
    text = (bundle_dir / "graith.toml").read_text()
    import re

    text = re.sub(r'sha256 = "[0-9a-f]{64}"', 'sha256 = "' + "1" * 64 + '"', text, count=1)
    (bundle_dir / "graith.toml").write_text(text)
    assert main(["eval", str(bundle_dir)]) == 1
    assert "space fingerprint mismatch" in capsys.readouterr().out
