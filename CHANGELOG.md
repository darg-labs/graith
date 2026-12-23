# Changelog

All notable changes to graith are recorded here. The format follows
[Keep a Changelog 1.1.0](https://keepachangelog.com/en/1.1.0/), and the
project uses [Semantic Versioning](https://semver.org/spec/v2.0.0.html). The
bundle format has its own version (`graith/0.1`, see [`docs/spec.md`](docs/spec.md)).
Every number quoted here is listed in [`CLAIMS.md`](CLAIMS.md) with its receipt.

## [Unreleased]

### Fixed

- Reject `graith eval --write --limit` before running any evaluation episode.

## [0.1.0] - 2026-12-22

The initial public release: the `graith/0.1` bundle format, the `graith` CLI
and a catalogue of four robot skill bundles built from existing, receipted
Darg Labs work.

### Added

- **Bundle format `graith/0.1`** with a JSON Schema
  ([`docs/spec.md`](docs/spec.md)). One `graith.toml` manifest declares the
  policy (`sb3-ppo`, `callable`, `scripted`, `llm-planner` or `lerobot`), the
  target environments with a pinned provider package and a fingerprint of the
  observation and action spaces, the safety envelope (haud rules, a per-task
  rules hook, the fallback and whether the shield is required), the
  evaluations on sealed seed ranges, and the SHA-256 of every file. A bundle
  is a folder or a deterministic `.graith` archive.
- **CLI**: `new`, `lock`, `verify` (schema, hashes, rules, receipts, card,
  SKILL.md and signatures, offline), `scan` (pre-run review that executes
  nothing), `eval` (re-run evaluations and diff against the receipts, episode
  by episode for deterministic environments), `run` (one episode, behind the
  haud shield when the bundle has rules; refuses to run unshielded when the
  shield is required), `pack`, `card`, `skill-md`, `index`, `fingerprint`,
  `deps`, `keygen` and `sign`.
- **Ed25519 signing** of the skill, version and manifest hash
  (`pip install ".[sign]"`), checked offline by `graith verify --pubkey`.
- **Agent Skills**: every bundle carries a `SKILL.md` generated from its
  manifest, so agents that load skills from folders can discover a robot
  skill and act through `graith verify`, `scan` and `run`.
- **Catalogue of four bundles** in [`skills/`](skills/INDEX.md), each with a
  skill card whose Limits section is shown next to the headline:
  - `popgen-commute-ppo`: return 66.0 ± 5.1 in distribution and 10.0 ± 31.1
    on a held-out city (n = 30 each)
    ([receipts](skills/popgen-commute-ppo/receipts)).
  - `waremax-auction-dispatch`: service level 75.5 ± 3.7% on
    `Waremax/MixedFleetTight-v1` and three more scenarios
    ([receipts](skills/waremax-auction-dispatch/receipts)).
  - `rus-warehouse-scripted`: behind a required haud shield, 100.0 ± 0.0% of
    30 sealed warehouse tasks completed with 0.0 ± 0.0% rule breaks
    ([receipt](skills/rus-warehouse-scripted/receipts/warehousesafe-shielded.json)).
  - `haud-llm-planner-warehouse`: 0 of 100 sealed tasks broke a hard rule and
    0 of 100 were completed; the receipt is imported from haud, not re-run
    ([receipt](skills/haud-llm-planner-warehouse/receipts/warehousesafe-llm-shielded.json)).
- **Registry checks in CI**: ruff and pytest on Python 3.10 to 3.12;
  `graith verify` and `graith scan` on every bundle and a stale-index check;
  and the Skills eval workflow, which installs each bundle's pinned providers
  and re-runs its evaluations. All 7 graith-produced receipts reproduced
  episode by episode on GitHub's CPU runner
  ([run 50927303191](https://github.com/darg-labs/graith/actions/runs/50927303191))
  and match the provider repositories' committed rows
  (`tools/crosscheck_sources.py`).
- README, banner, social preview card, `CLAIMS.md`, `ROADMAP.md`,
  `CITATION.cff`, contributing, security and code-of-conduct files, and
  roadmap issues #1 to #36, with a Where to start section in
  `CONTRIBUTING.md` for new contributors.

### Changed

- Repinned the rus and popgen providers to their rewritten commits (identical
  trees); Skills eval reproduced every receipt again
  ([run 50935398907](https://github.com/darg-labs/graith/actions/runs/50935398907)).

### Security

- OpenSSF Scorecard workflow, publishing results to scorecard.dev and
  uploading SARIF to code scanning.
- Every third-party GitHub Action is pinned to a full commit SHA.
- Dependabot opens update PRs for GitHub Actions and pip dependencies.

### Known limitations

- No hardware: every target is a simulator, and no bundle claims it is safe
  on a robot.
- No key distribution or keyless signing, and no catalogue bundle is signed
  yet ([#2](https://github.com/darg-labs/graith/issues/2)).
- The `lerobot` policy kind and `robot-profile` target validate but
  `graith run` refuses them ([#3](https://github.com/darg-labs/graith/issues/3),
  [#4](https://github.com/darg-labs/graith/issues/4)).
- The LLM-planner receipt is imported, not re-run by graith
  ([#1](https://github.com/darg-labs/graith/issues/1)).
- `sb3-zip` payloads are refused because loading them unpickles code
  ([#11](https://github.com/darg-labs/graith/issues/11)).
- `graith scan` looks inside the bundle only
  ([#14](https://github.com/darg-labs/graith/issues/14)).
- Not on PyPI; install from source
  ([#12](https://github.com/darg-labs/graith/issues/12)).

[Unreleased]: https://github.com/darg-labs/graith/compare/v0.1.0...HEAD
[0.1.0]: https://github.com/darg-labs/graith/releases/tag/v0.1.0
