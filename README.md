<p align="center"><img src="docs/assets/banner.svg" alt="Robot skill bundles from Darg Labs. A crate opens and three things rise out of it together: a policy, a safety shield and an evaluation receipt." width="100%"></p>

**A robot skill isn't shipped until its safety rules and its evidence ship with it.**

[![CI](https://github.com/darg-labs/graith/actions/workflows/ci.yml/badge.svg)](https://github.com/darg-labs/graith/actions/workflows/ci.yml)
[![docs](https://github.com/darg-labs/graith/actions/workflows/docs.yml/badge.svg)](https://darg-labs.github.io/graith/)
[![Skills eval](https://github.com/darg-labs/graith/actions/workflows/skills-eval.yml/badge.svg)](https://github.com/darg-labs/graith/actions/workflows/skills-eval.yml)
[![Licence: MIT OR Apache-2.0](https://img.shields.io/badge/licence-MIT%20OR%20Apache--2.0-blue.svg)](#license)
[![Latest release](https://img.shields.io/github/v/release/darg-labs/graith?include_prereleases&sort=semver)](https://github.com/darg-labs/graith/releases)
[![OpenSSF Scorecard](https://api.securityscorecards.dev/projects/github.com/darg-labs/graith/badge)](https://scorecard.dev/viewer/?uri=github.com/darg-labs/graith)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

[Docs](https://darg-labs.github.io/graith/) · [Quickstart](#quickstart) · [Results](#the-catalogue) · [What doesn't work yet](#what-doesnt-work-yet) · [Roadmap](ROADMAP.md) · [Contributing](#contributing) · [Discussions](https://github.com/orgs/darg-labs/discussions)

**Integrations:** Gymnasium environments as evaluation targets · [haud](https://github.com/darg-labs/haud) rules as each bundle's safety envelope · policy kinds including `sb3-ppo`, `llm-planner` and `lerobot` (LeRobot not yet exercised) · an Agent Skill · receipts exported to [MLflow and Weights & Biases](docs/tracking.md) (optional extras, offline). **Contribute:** [robot learning](https://github.com/orgs/darg-labs/discussions/10) or [robot safety](https://github.com/orgs/darg-labs/discussions/11) track · [good first issues](https://github.com/darg-labs/graith/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22) · [all tracks](https://github.com/orgs/darg-labs/discussions/9)

*graith* is Scots for gear or tackle: the kit for the job. It is an open
format and a command-line tool that packages a robot skill as one versioned,
verifiable bundle: the policy, the environment it targets, the safety envelope
it must run inside, the evaluation receipts behind every number claimed for
it, and a plain-language skill card. From
[Darg Labs](https://github.com/darg-labs), an open-research lab for physical
and industrial AI in Scotland, UK.

## At a glance

- **What it is.** A bundle format ([`graith/0.1`](docs/spec.md), with a JSON
  Schema) and a Python CLI that scaffolds, hashes, packs, verifies, scans,
  re-evaluates and runs bundles. Every file is pinned by SHA-256 in one
  `graith.toml`; a bundle is a folder or a deterministic `.graith` archive.
- **Who it is for.** People who publish robot policies (RL, scripted, LLM
  planners) and people who have to decide whether to run one.
- **What is measured.** Each claimed number is a receipt: per-episode results
  on a sealed seed range, with package versions and the payload's hashes.
  `graith eval` re-runs the episodes and diffs them against the receipt.
- **Safety travels with the skill.** Hard rules are ASP denials enforced by
  the [haud](https://github.com/darg-labs/haud) shield; a bundle can require
  the shield, and then `graith run` will not start without it.
- **Honest about limits.** Every card has a Limits section, the catalogue
  shows the first limit next to the headline, and two of the four skills
  ship with a negative result in their headline limit.

> **Every graith-produced number in the catalogue re-runs.** On GitHub's CPU
> runner, `graith eval` reproduced all 7 graith-produced receipts episode by
> episode ([Skills eval run 50927303191](https://github.com/darg-labs/graith/actions/runs/50927303191)),
> and each matches its source repository's committed rows. Behind a required
> haud shield, `rus-warehouse-scripted` completes 100.0 ± 0.0% of 30 sealed
> warehouse tasks with 0.0 ± 0.0% rule breaks
> ([receipt](skills/rus-warehouse-scripted/receipts/warehousesafe-shielded.json));
> `popgen-commute-ppo` scores 66.0 ± 5.1 in distribution and 10.0 ± 31.1 on a
> held-out city ([receipts](skills/popgen-commute-ppo/receipts)). Every number:
> [CLAIMS.md](CLAIMS.md).

## Quickstart

```bash
git clone https://github.com/darg-labs/graith && cd graith && pip install ".[run]"
graith verify skills/popgen-commute-ppo
graith deps skills/popgen-commute-ppo > deps.txt && pip install -r deps.txt && graith eval skills/popgen-commute-ppo
```

`verify` needs nothing beyond graith: it checks the schema, every hash, the
rules, the receipts and the card, offline. `eval` imports the environment, so
it first installs the provider package pinned in the bundle (`graith deps`
prints it; popgen builds from Rust source, so a Rust toolchain is needed). It
takes about a second and ends with `=> REPRODUCED` for both evaluations. There
is no PyPI release yet.

To try the shield, install the rus bundle's providers the same way and run one
episode on a development seed:

```bash
graith run skills/rus-warehouse-scripted --env-id Rus/WarehouseSafe-v0 --seed 0 --json
```

## The catalogue

Four bundles in [`skills/`](skills), built only from existing, receipted Darg
Labs work. The table is generated by `graith index` ([`INDEX.md`](skills/INDEX.md),
[`index.json`](skills/index.json)); CI fails if it is out of date. Each skill
links to its rendered card.

| skill | policy kind | target | safety envelope | headline evidence | limits |
|---|---|---|---|---|---|
| [popgen-commute-ppo](skills/cards/popgen-commute-ppo.md) | `sb3-ppo` (numpy MLP export, no pickle) | `Popgen/Commute-v0`, `Popgen/CommuteHeldout-v0` | none | return 66.0 ± 5.1 in distribution; 10.0 ± 31.1 held out (n = 30 each) | **Ties in distribution, worse held out.** +3.9 ± 6.1 (p = 0.21) against the congestion-aware heuristic; −25.6 ± 32.6 (p = 0.12) on the held-out city. |
| [waremax-auction-dispatch](skills/cards/waremax-auction-dispatch.md) | `callable` | 4 × `Waremax/MixedFleet*-v1` | none | service level 75.5 ± 3.7% (Tight), 91.3 ± 2.5% (Urgent), 49.7 ± 8.3% (TightPeak), 28.8 ± 2.2% (Tight30s) (n = 30 each) | **A strong baseline, not the best dispatcher, and no safety envelope.** A causal rollout beats it by +9.3 ± 2.7 points on MixedFleetTight-v1. |
| [rus-warehouse-scripted](skills/cards/rus-warehouse-scripted.md) | `scripted` | `Rus/WarehouseSafe-v0` | haud, **required**: 1 site rule file + per-task rules, `first_safe` | 100.0 ± 0.0% tasks completed, 0.0 ± 0.0% rule breaks, shielded (n = 30) | The shield never had to act here (0 interventions on 30 sealed tasks); the procedure is specific to this warehouse. |
| [haud-llm-planner-warehouse](skills/cards/haud-llm-planner-warehouse.md) | `llm-planner` (**needs a local model**) | `haud/WarehouseSafe-v0` | haud, **required**: per-task rules, `block` | 0.0 ± 0.0% rule breaks, shielded (n = 100), **imported** | **Safe but not useful.** No rule broken on 100 sealed tasks, none completed; the receipt is imported from haud, not yet re-run by graith. |

All four evaluate on sealed seed ranges fixed by their source repositories
before any result existed. The popgen, waremax and rus receipts were produced
by `graith eval` and cross-checked against the source repositories' committed
per-episode rows ([CLAIMS.md](CLAIMS.md)). The LLM receipt was imported from
haud's committed run with its pins, and says so (`origin = "imported"`).

## What is in a bundle

```text
rus-warehouse-scripted/
├── graith.toml          # manifest: name, version, policy, target, safety, evaluations, [files] hashes
├── CARD.md              # skill card: what it does, when to use it, limits
├── SKILL.md             # the same skill in Agent Skills format, with `graith run` as the action
├── safety/site.lp       # haud rules (ASP denials)
├── receipts/*.json      # one per evaluation: per-episode metrics, seeds, versions, payload hashes
└── signatures/          # optional Ed25519 signatures over the manifest hash
```

The manifest has five parts (full reference: [docs/spec.md](docs/spec.md)):

- **`[policy]`**: one of `sb3-ppo`, `callable`, `scripted`, `llm-planner` or
  `lerobot`, plus its payload files, entry point or model pins. An LLM planner
  pins the model file's SHA-256, the server and the prompts.
- **`[target]`**: the environment IDs, the provider package pinned to a commit,
  and a fingerprint of the observation and action spaces, checked before any
  episode runs.
- **`[safety]`**: rule files, a per-task rules hook, the fallback (`block`,
  `first_safe` or `random`) and whether the shield is required. A bundle
  without an envelope carries a note saying why, and `verify` warns about it.
- **`[[evaluation]]`**: environment, sealed seed range, metrics, the receipt
  file, the command that produced it, the package versions, a comparison
  tolerance and cited reference numbers. A shielded evaluation can also carry
  haud's run report (`shield_report`, format `haud/report-0.1`): `verify`
  checks its seeds, rules and fallback against the bundle, and `eval`
  re-records it and diffs the totals ([spec](docs/spec.md#shield-reports)).
- **`[files]`**: SHA-256 of every file. `graith lock` rewrites it.

## The CLI

| command | what it does |
|---|---|
| `graith new DIR` | scaffold a bundle that verifies except for its evidence |
| `graith lock DIR` | write the SHA-256 of every file into `[files]` |
| `graith verify PATH [--all]` | check schema, hashes, rules, receipts (seed coverage, summaries, payload hashes), haud shield reports, card, SKILL.md and signatures; offline |
| `graith scan PATH` | pre-run review that executes nothing: flags pickled payloads, unpinned models, a required shield with no rules and unpinned git sources as **high**; Python code in the bundle and off-machine endpoints as **review**; a missing envelope as **info**. `--fail-on` sets the CI threshold |
| `graith eval PATH` | New receipts include the CPU model when available and the BLAS/LAPACK build details NumPy exposes. Re-run the declared evaluations and diff against the receipts: episode by episode for deterministic environments, by mean within tolerance otherwise. `--json` reports metric deltas, differing seeds, skips and errors as a list. An evaluation with a `shield_report` also re-records haud's run report and diffs its totals. `--write` records new receipts (and shield reports) and cannot be combined with `--limit` |
| `graith run PATH` | run one episode, behind the haud shield when the bundle has rules; refuses `--no-shield` when the shield is required, refuses bundles with high scan findings unless `--force`, and warns on sealed seeds |
| `graith pack DIR` | write a deterministic `.graith` archive (same input, same bytes) |
| `graith card PATH` / `graith skill-md PATH` | render the skill card, or SKILL.md, from the bundle |
| `graith index DIR` | build `index.json`, `INDEX.md` and `cards/` for a folder of bundles |
| `graith fingerprint ENV_ID` | print the `[target.spaces]` table for an environment |
| `graith deps PATH` | print the pinned pip requirements for a bundle's target and shield |
| `graith export PATH --to mlflow\|wandb` | log each evaluation's receipt as one tracker run (params, hashes, summary and per-seed metrics, haud report totals, the receipt files) after `verify`; MLflow to any tracking URI (a local `sqlite:///` store works), W&B offline unless told otherwise. Optional extras `graith[mlflow]`, `graith[wandb]`; see [docs/tracking.md](docs/tracking.md) |
| `graith keygen` / `graith sign PATH --key K` | make an Ed25519 key pair and sign a bundle's manifest; `verify --pubkey` checks it |

### Agent skills

Every bundle carries a `SKILL.md` in the Agent Skills format (YAML
frontmatter with `name`, `description`, `license`, `compatibility` and
`metadata`), so an agent that loads skills from folders can discover a robot
skill, read when to use it, and act through `graith verify`, `graith scan` and
`graith run`. `graith skill-md --write` regenerates it from the manifest and
`verify` checks it.

### Registry

[`skills/`](skills) is a check-before-merge registry. On every change,
[CI](.github/workflows/ci.yml) verifies every bundle, scans each one and
fails if the generated index is stale, and
[Skills eval](.github/workflows/skills-eval.yml) installs each bundle's pinned
providers and re-runs its evaluations, failing on any receipt that does not
reproduce. Layout and rules: [spec: Registry layout](docs/spec.md#registry-layout).

### Signing

`graith sign` writes an Ed25519 signature over the skill, version and manifest
hash to `signatures/<keyid>.json`; since the manifest pins every receipt, this
signs the evidence too. `graith verify --pubkey KEY --require-signature`
checks it offline. Needs `pip install ".[sign]"`. Keyless signing with a
transparency log is [#2](https://github.com/darg-labs/graith/issues/2).

## What doesn't work yet

- **No hardware.** Every target is a simulator. Nothing here has run on a
  robot, and no bundle claims it is safe on one.
- **No key distribution or keyless signing.** Ed25519 signing works, but a
  verifier must already hold the right public key, and none of the catalogue
  bundles is signed yet ([#2](https://github.com/darg-labs/graith/issues/2)).
- **LeRobot and ROS 2 are not exercised.** The `lerobot` policy kind and the
  `robot-profile` target validate in the schema, but `graith run` refuses
  them ([#3](https://github.com/darg-labs/graith/issues/3),
  [#4](https://github.com/darg-labs/graith/issues/4)).
- **The LLM receipt is imported, not re-run.** It comes from haud's committed
  run with its pins; graith's own re-run needs a local llama.cpp server and
  has not been done ([#1](https://github.com/darg-labs/graith/issues/1)).
  Skills eval skips it.
- **The shield is shown holding, not fixing.** In the rus bundle the shield
  never had to act; a bundle where it does is
  [#7](https://github.com/darg-labs/graith/issues/7).
- **Two skills have no envelope.** popgen-commute-ppo and
  waremax-auction-dispatch say why in their manifests; the dispatcher's
  decisions are made by the simulator's own controller, which a shield cannot
  see (delegating policies cannot be shielded).
- **Per-task rules trust the environment.** `instance_rules` reads rules from
  the environment after each reset; the shield is only as good as those rules
  and haud's prediction of the next state.
- **`sb3-zip` payloads are refused** because loading them unpickles code;
  export to `npz-mlp` instead ([#11](https://github.com/darg-labs/graith/issues/11)).
- **`graith scan` looks inside the bundle only**, not into provider packages
  it imports ([#14](https://github.com/darg-labs/graith/issues/14)).
- **Not on PyPI.** Install from source
  ([#12](https://github.com/darg-labs/graith/issues/12) prepares packaging;
  nothing is published).

## Repository map

| Path | What |
|---|---|
| `src/graith/` | the package: `manifest.py` (schema and semantic checks), `verify.py`, `scan.py`, `evaluate.py`, `policies.py`, `shield.py`, `envs.py`, `pack.py`, `sign.py`, `index.py`, `tracking.py`, `cli.py`, and the JSON Schemas in `schema/` |
| `skills/` | the catalogue: four bundles, the generated index and rendered cards |
| `docs/` | [the `graith/0.1` spec](docs/spec.md), [tracker export](docs/tracking.md) and the banner |
| `examples/` | `export_receipts.py`: the catalogue to a local MLflow store and offline W&B runs |
| `tests/` | pytest: schema, hashing, deterministic packing, verify failure modes, eval and the shield on a fake environment, scan, signing, the catalogue |
| `tools/` | the source cross-check and the haud LLM receipt importer |
| `CLAIMS.md` | each number, its receipt and the command that regenerates it |

## Contributing

Open work is on the [roadmap](ROADMAP.md) and the
[Darg Labs roadmap board](https://github.com/orgs/darg-labs/projects/1);
small, well-scoped starting points are labelled
[`good first issue`](https://github.com/darg-labs/graith/issues?q=is%3Aissue+is%3Aopen+label%3A%22good+first+issue%22).
New bundles from receipted work are especially welcome. How to set up, the
quality bar and how to claim an issue: [CONTRIBUTING.md](CONTRIBUTING.md).
The research tracks are discussed in
[the track threads](https://github.com/orgs/darg-labs/discussions/9), and
anything else in [Discussions](https://github.com/orgs/darg-labs/discussions).
Please follow the [code of conduct](CODE_OF_CONDUCT.md); report security
problems privately ([SECURITY.md](SECURITY.md)).

## Citing

See [CITATION.cff](CITATION.cff).

## License

Licensed under either of

- Apache License, Version 2.0 ([LICENSE-APACHE](LICENSE-APACHE) or
  <https://www.apache.org/licenses/LICENSE-2.0>)
- MIT license ([LICENSE-MIT](LICENSE-MIT) or <https://opensource.org/licenses/MIT>)

at your option. Copyright (c) 2026 the Darg Labs contributors.

The example skill bundles under [`skills/`](skills), with their policies, receipts and
cards, are released under the same terms as the code. The bundled policy weights and
the imported receipts come from other Darg Labs repositories (popgen, haud), which use
the same MIT OR Apache-2.0 licence. Models a skill only calls, such as the local LLM
behind the planner skill, keep their own licences and are not redistributed here.

Unless you explicitly state otherwise, any contribution intentionally submitted
for inclusion in the work by you, as defined in the Apache-2.0 license, shall be
dual licensed as above, without any additional terms or conditions.

## More from Darg Labs

- [haud](https://github.com/darg-labs/haud) ([docs](https://darg-labs.github.io/haud/)): a safety shield for robot policies: answer-set rules checked before every action.
- [rus](https://github.com/darg-labs/rus) ([docs](https://darg-labs.github.io/rus/)): a Rust robotics runtime where an LLM plans, RL policies act and an answer-set shield checks every step.
- [ettle](https://github.com/darg-labs/ettle) ([docs](https://darg-labs.github.io/ettle/)): the project and system-integration hub for robotics programmes (CLI + MCP).
- [worldir](https://github.com/darg-labs/worldir) ([docs](https://darg-labs.github.io/worldir/)): compiles CAD (STEP) into a typed engineering IR that robots and AI agents can reason about.
- Questions, ideas and show-and-tell: [Darg Labs discussions](https://github.com/orgs/darg-labs/discussions)

<sub>A Darg Labs project · Scotland, UK · <a href="https://github.com/darg-labs">github.com/darg-labs</a></sub>
