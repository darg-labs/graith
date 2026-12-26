"""``graith eval`` and ``graith run``: episodes, metrics, receipts, diffs."""

from __future__ import annotations

import json
import multiprocessing
import platform
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path
from typing import Any

from graith import __version__
from graith.bundle import Bundle, open_bundle
from graith.envs import check_spaces, import_providers, make_env
from graith.policies import load_policy
from graith.receipts import expected_seeds, load_receipt, payload_digests, summarise_episodes
from graith.stats import fmt

DEFAULT_MAX_STEPS = 100_000


class EvalError(RuntimeError):
    pass


def _get(d: Any, path: str):
    for part in path.split("."):
        d = d[part] if isinstance(d, dict) else getattr(d, part)
    return d


def _num(x) -> float:
    return float(bool(x)) if isinstance(x, bool) else float(x)


def metric_value(source: str, ret: float, steps: int, infos: list[dict]) -> float | None:
    if source == "return":
        return ret
    if source == "steps":
        return float(steps)
    if "/" in source:
        a, b = source.split("/", 1)
        num, den = metric_value(a, ret, steps, infos), metric_value(b, ret, steps, infos)
        return None if num is None or not den else num / den
    agg, path = source.split(".", 1)
    try:
        if agg == "info":
            return _num(_get(infos[-1], path))
        vals = [_num(_get(i, path)) for i in infos[1:]]  # infos[0] is from reset
        if agg == "info_any":
            return float(any(vals))
        if agg == "info_sum":
            return float(sum(vals))
        if agg == "info_max":
            return float(max(vals)) if vals else 0.0
    except (KeyError, AttributeError, TypeError, IndexError):
        return None
    raise EvalError(f"unknown metric source {source!r}")


def run_episode(env, policy, seed: int, max_steps: int = DEFAULT_MAX_STEPS) -> dict[str, Any]:
    """One episode. Returns return, executed steps, every info and whether
    the policy ended it (plan exhausted) rather than the environment."""
    obs, info = env.reset(seed=seed)
    base = env.unwrapped
    policy.reset(base, seed)
    infos, ret, steps, decisions, ended_by = [info], 0.0, 0, 0, "environment"
    while True:
        if decisions >= max_steps:
            ended_by = "max_steps"
            break
        if getattr(policy, "delegates", False):
            obs, r, term, trunc, info = policy.step(env)
        else:
            a = policy.act(base, obs, info)
            if a is None:
                ended_by = "policy"
                break
            obs, r, term, trunc, info = env.step(a)
        decisions += 1
        if not (isinstance(info.get("haud"), dict) and info["haud"].get("blocked")):
            steps += 1
        ret += float(r)
        infos.append(info)
        if term or trunc:
            break
    return {"return": ret, "steps": steps, "decisions": decisions, "infos": infos, "ended_by": ended_by}


def episode_row(ev: dict[str, Any], seed: int, ep: dict[str, Any]) -> dict[str, Any]:
    row: dict[str, Any] = {"seed": seed}
    for met in ev["metrics"]:
        v = metric_value(met["source"], ep["return"], ep["steps"], ep["infos"])
        row[met["name"]] = None if v is None else round(v * float(met.get("scale", 1.0)), 6)
    return row


def _prepare(bundle: Bundle, ev: dict[str, Any], shielded: bool):
    env = make_env(bundle, ev["env_id"])
    check_spaces(bundle, env)
    policy = load_policy(bundle)
    if shielded:
        if getattr(policy, "delegates", False):
            raise EvalError("this policy delegates to the simulator's own controller; the shield cannot judge it")
        from graith.shield import wrap

        env = wrap(bundle, env)
    return env, policy


def _recorder(bundle: Bundle, ev: dict[str, Any], env):
    """``env`` (already shielded) inside haud's RunRecorder, for the evaluation's shield report."""
    try:
        from haud.report import RunRecorder
    except ImportError as e:  # haud older than its run reports (haud/report-0.1)
        raise EvalError("re-recording the shield report needs haud with haud.report (darg-labs/haud ab6045f "
                        "or later)") from e
    pol = bundle.manifest.get("policy") or {}
    return RunRecorder(env, f"{bundle.name} {bundle.version}: {ev['id']}", env_id=ev["env_id"],
                       policy=pol.get("description") or pol.get("kind"), command=ev.get("command"))


def _run_seeds(root: str, eval_id: str, seeds: list[int], shielded: bool, record: bool = False):
    bundle = open_bundle(root)
    ev = bundle.evaluation(eval_id)
    env, policy = _prepare(bundle, ev, shielded)
    if record:
        env = _recorder(bundle, ev, env)
    rows = []
    for s in seeds:
        ep = run_episode(env, policy, s, int(ev.get("max_steps", DEFAULT_MAX_STEPS)))
        rows.append(episode_row(ev, s, ep))
    report = env.report() if record else None
    env.close()
    return (rows, report) if record else rows


def run_evaluation(bundle: Bundle, ev: dict[str, Any], seeds: list[int] | None = None,
                   jobs: int = 1) -> list[dict[str, Any]]:
    return run_evaluation_with_report(bundle, ev, seeds, jobs, record=False)[0]


def run_evaluation_with_report(bundle: Bundle, ev: dict[str, Any], seeds: list[int] | None = None,
                               jobs: int = 1, record: bool | None = None):
    """Episode rows and, when the evaluation names a ``shield_report`` (or ``record``
    is true), a fresh haud run report of the same episodes (else None)."""
    seeds = seeds if seeds is not None else expected_seeds(ev)
    shielded = bool(ev.get("shielded", False))
    record = bool(ev.get("shield_report")) and shielded if record is None else record
    root = str(bundle.archive or bundle.root)
    if jobs <= 1 or len(seeds) < 2:
        out = _run_seeds(str(bundle.root), ev["id"], seeds, shielded, record)
        return out if record else (out, None)
    chunks = [seeds[i::jobs] for i in range(jobs) if seeds[i::jobs]]
    with ProcessPoolExecutor(max_workers=len(chunks), mp_context=multiprocessing.get_context("spawn")) as pool:
        parts = list(pool.map(_run_seeds, [root] * len(chunks), [ev["id"]] * len(chunks), chunks,
                              [shielded] * len(chunks), [record] * len(chunks)))
    if record:
        from graith.shield_report import merge

        report = merge([p[1] for p in parts])
        parts = [p[0] for p in parts]
    else:
        report = None
    rows = [r for part in parts for r in part]
    return sorted(rows, key=lambda r: r["seed"]), report


def _cpu_model() -> str:
    system = platform.system()
    try:
        if system == "Linux":
            with Path("/proc/cpuinfo").open(encoding="utf-8", errors="replace") as cpuinfo:
                for line in cpuinfo:
                    key, _, value = line.partition(":")
                    if key.strip() == "model name" and value.strip():
                        return value.strip()
        elif system == "Darwin":
            model = subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"], text=True, stderr=subprocess.DEVNULL, timeout=2
            ).strip()
            if model:
                return model
        elif system == "Windows" and (model := platform.processor()):
            return model
    except (OSError, subprocess.SubprocessError, UnicodeError):
        pass
    return platform.machine()


def _blas_versions() -> dict[str, str]:
    """Only record library identities, never local build paths or compiler flags."""
    try:
        import numpy as np

        config = np.show_config(mode="dicts")
    except (ImportError, AttributeError, TypeError, OSError):
        # NumPy 1.x only supports printing the configuration.
        return {}
    deps = config.get("Build Dependencies") if isinstance(config, dict) else None
    result = {}
    for key in ("blas", "lapack"):
        lib = deps.get(key) if isinstance(deps, dict) else None
        if isinstance(lib, dict) and lib.get("name") and lib.get("found") is not False:
            result[key] = " ".join(str(lib[k]) for k in ("name", "version") if lib.get(k))
    return result


def environment_record(bundle: Bundle) -> dict[str, Any]:
    pk = {}
    for name in ("numpy", "gymnasium", "haud"):
        try:
            pk[name] = metadata.version(name)
        except metadata.PackageNotFoundError:
            pass
    pk.update(import_providers(bundle))
    record = {"graith": __version__, "python": platform.python_version(),
            "platform": f"{platform.system()} {platform.machine()}", "cpu": _cpu_model(),
            "packages": dict(sorted(pk.items()))}
    if blas := _blas_versions():
        record["blas"] = blas
    return record


def make_receipt(bundle: Bundle, ev: dict[str, Any], rows: list[dict[str, Any]], command: str) -> dict[str, Any]:
    names = [m["name"] for m in ev["metrics"]]
    return {
        "graith_receipt": "0.1",
        "skill": bundle.name,
        "skill_version": bundle.version,
        "evaluation": ev["id"],
        "env_id": ev["env_id"],
        "seeds": dict(ev["seeds"]),
        "shielded": bool(ev.get("shielded", False)),
        "origin": "graith-eval",
        "metrics": summarise_episodes(rows, names),
        "episodes": rows,
        "environment": environment_record(bundle),
        "command": command,
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "payload_sha256": payload_digests(bundle),
    }


def tolerance_for(ev: dict[str, Any], metric: str) -> float:
    tol = ev.get("tolerance", 0.0 if ev.get("deterministic") else None)
    if isinstance(tol, dict):
        return float(tol.get(metric, tol.get("*", 0.0)))
    return float(tol or 0.0)


def comparison(ev: dict[str, Any], receipt: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Compare re-run episodes with the receipt. Deterministic evaluations are
    compared episode by episode (to the receipt's 6 decimals plus the stated
    tolerance); others by each metric's mean, within its tolerance."""
    by_seed = {int(e["seed"]): e for e in receipt["episodes"]}
    seeds = [r["seed"] for r in rows]
    rec_rows = [by_seed[s] for s in seeds if s in by_seed]
    names = [m["name"] for m in ev["metrics"]]
    new = summarise_episodes(rows, names)
    old = summarise_episodes(rec_rows, names)
    ok = len(rec_rows) == len(rows)
    metrics = {}
    for n in names:
        if n not in new or n not in old:
            metrics[n] = {"receipt": old.get(n), "rerun": new.get(n), "ok": False,
                          "tolerance": tolerance_for(ev, n), "delta_mean": None,
                          "max_abs_delta_episode": None}
            ok = False
            continue
        tol = tolerance_for(ev, n)
        diffs = [abs((r[n] or 0.0) - (o[n] or 0.0)) for r, o in zip(rows, rec_rows)]
        dmax = max(diffs) if diffs else 0.0
        dmean = new[n]["mean"] - old[n]["mean"]
        if ev["deterministic"]:
            good = dmax <= tol + 1e-6
        else:
            good = abs(dmean) <= tol + 1e-9
        ok &= good
        metrics[n] = {"receipt": old[n], "rerun": new[n], "delta_mean": dmean,
                      "max_abs_delta_episode": dmax, "tolerance": tol, "ok": good}
    bad = []
    if ev["deterministic"]:
        bad = [r["seed"] for r, o in zip(rows, rec_rows)
               if any(abs((r[n] or 0.0) - (o[n] or 0.0)) > tolerance_for(ev, n) + 1e-6 for n in names)]
    return {"id": ev["id"], "env_id": ev["env_id"], "episodes": len(rows),
            "mode": "episode" if ev["deterministic"] else "mean", "metrics": metrics,
            "differing_seeds": bad, "reproduced": ok}


def render_comparison(result, ev, receipt, rows) -> str:
    """Retain the text report, including examples from the first three differing seeds."""
    digits = {m["name"]: int(m.get("digits", 1)) for m in ev["metrics"]}
    names = result["metrics"]
    ok = result["reproduced"]
    lines = [f"evaluation {result['id']} on {result['env_id']}: {result['episodes']} episode(s), "
             + ("compared episode by episode" if result["mode"] == "episode" else "compared by mean within tolerance"),
             "",
             f"  {'metric':24} {'receipt':>20} {'re-run':>20} {'Δ mean':>10} {'max |Δ| ep':>11}  status",
             ]
    for n, metric in names.items():
        if metric["delta_mean"] is None:
            lines.append(f"  {n:24} {'—':>20} {'—':>20} {'':>10} {'':>11}  missing")
            continue
        d = digits[n]
        good = metric["ok"]
        dmean, dmax = metric["delta_mean"], metric["max_abs_delta_episode"]
        lines.append(f"  {n:24} {fmt(metric['receipt'], d):>20} {fmt(metric['rerun'], d):>20}"
                     f" {dmean:>+10.{max(d, 3)}f} "
                     f"{dmax:>11.{max(d, 3)}g}  {'ok' if good else 'DIFFERS'}")
    bad = result["differing_seeds"]
    if bad:
        by_seed = {int(e["seed"]): e for e in receipt["episodes"]}
        lines.append(f"\n  episodes that differ: seeds {bad[:20]}{' …' if len(bad) > 20 else ''}")
        for s in bad[:3]:
            o, r = by_seed[s], next(x for x in rows if x["seed"] == s)
            diff = {n: (o.get(n), r.get(n)) for n in names if o.get(n) != r.get(n)}
            lines.append(f"    seed {s}: " + ", ".join(f"{k} {a} -> {b}" for k, (a, b) in diff.items()))
    lines.append("")
    lines.append(f"  => {'REPRODUCED' if ok else 'DOES NOT MATCH THE RECEIPT'}")
    return "\n".join(lines)


def compare(ev: dict[str, Any], receipt: dict[str, Any], rows: list[dict[str, Any]]) -> tuple[bool, str]:
    """Compatibility wrapper for callers expecting the verdict and text."""
    result = comparison(ev, receipt, rows)
    return result["reproduced"], render_comparison(result, ev, receipt, rows)


def write_receipt(bundle: Bundle, ev: dict[str, Any], receipt: dict[str, Any]) -> Path:
    out = bundle.path(ev["results"])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(receipt, indent=1, sort_keys=False) + "\n", encoding="utf-8")
    return out


def check_seed_use(bundle: Bundle, seed: int) -> str | None:
    """A warning if ``seed`` is in a sealed range of this bundle's evaluations."""
    for ev in bundle.evaluations():
        s = ev["seeds"]
        if s["split"] == "sealed" and s["first"] <= seed <= s["last"]:
            return (f"seed {seed} is a sealed evaluation seed of {ev['id']}; use it only through graith eval. "
                    "Pick a development seed for demos and debugging.")
    return None


def command_line() -> str:
    args = [Path(sys.argv[0]).name] + sys.argv[1:]
    return " ".join(args)


__all__ = ["compare", "load_receipt", "make_receipt", "run_episode", "run_evaluation", "run_evaluation_with_report",
           "write_receipt"]
