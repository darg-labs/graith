# The graith bundle format, `graith/0.1`

A **graith bundle** packages one robot skill so that whoever receives it gets
everything needed to judge it and run it safely: the policy, what it runs on,
the rules it must never break, the evidence of how well it works, and a
plain-language card. Every file is pinned by SHA-256 in one manifest, so a
bundle can be checked offline and any change to a payload, rule or result is
visible.

This document is normative for format version `graith/0.1`. The JSON Schemas
are [`graith-0.1.schema.json`](../src/graith/schema/graith-0.1.schema.json)
(manifest) and [`receipt-0.1.schema.json`](../src/graith/schema/receipt-0.1.schema.json)
(receipts). Where this text and a schema disagree, that is a bug; please
open an issue.

Contents: [Layout](#layout) · [Manifest](#manifest-graithtoml) ·
[Policy kinds](#policy) · [Target](#target) · [Safety](#safety) ·
[Evaluation](#evaluation) · [Receipts](#receipts) · [Files](#files) ·
[Skill card and SKILL.md](#skill-card-and-skillmd) ·
[Archives](#archives-graith) · [Signatures](#signatures) ·
[Policy interface](#policy-interface) · [Space fingerprint](#space-fingerprint) ·
[Verification](#verification) · [Registry layout](#registry-layout) ·
[Versioning](#versioning)

## Layout

A bundle is a folder:

```text
my-skill/
  graith.toml          the manifest (required)
  CARD.md              skill card prose (required; name set by `card`)
  SKILL.md             agent-readable skill file (required; name set by `skill_md`)
  policy/...           payload files (any layout)
  safety/*.lp|*.txt    haud rules
  receipts/*.json      one receipt per [[evaluation]]
  receipts/*.haud.json optional haud run report per shielded [[evaluation]]
  signatures/*.json    optional signatures (not hashed)
```

or a `.graith` archive of that folder ([Archives](#archives-graith)). Paths
inside a bundle are relative POSIX paths with no `..` and no absolute paths.
Bundles hold regular files only: no symbolic links.

## Manifest (`graith.toml`)

TOML. Top-level keys:

| key | type | meaning |
|---|---|---|
| `graith` | `"0.1"` | format version |
| `name` | string | lowercase letters, digits and `-`, 1–64 characters, starting and ending with a letter or digit |
| `version` | string | [SemVer 2.0](https://semver.org) |
| `summary` | string | one sentence: what the skill does, on what (10–300 characters) |
| `when_to_use` | string | when to invoke it and when not; should contain "Use when" (10–600 characters) |
| `licence` | string | SPDX expression for the bundle's own files |
| `authors` | array of strings | at least one |
| `card` | path | skill card prose ([below](#skill-card-and-skillmd)) |
| `skill_md` | path | the SKILL.md |
| `source` | table, optional | `repo`, `commit` (7–40 hex), `claims` (URL of the source's claim ledger) |
| `[policy]` | table | [Policy](#policy) |
| `[target]` | table | [Target](#target) |
| `[safety]` | table | [Safety](#safety) |
| `[[evaluation]]` | array of tables, optional | [Evaluation](#evaluation) |
| `[files]` | table | [Files](#files); must be the last table |

Unknown keys are errors: the schema sets `additionalProperties: false`
throughout, so a typo cannot silently drop a field.

### Policy

`[policy]` always has `kind` and `files` (the payload files, also listed in
`[files]`; may be empty when the payload is a pinned package), and may have
a free-text `description`. The other keys depend on the kind:

| kind | required | optional | payload |
|---|---|---|---|
| `sb3-ppo` | `format` (`npz-mlp` or `sb3-zip`), `weights` | `activation` (`tanh`, `relu`), `mask` (`none` or `info.<key>`), `training` | `npz-mlp`: an actor MLP as NumPy arrays `n_layers`, `w0`, `b0`, … (`w` is out × in), loaded with `allow_pickle=False`. `sb3-zip` is reserved; graith 0.1 refuses to load it because it unpickles |
| `callable` | `entry` (`module:attr`) | `python_path` (bundle folders put on `sys.path`), `options` (keyword arguments) | Python code, in the bundle or in a pinned provider package |
| `scripted` | as `callable` | as `callable` | the same mechanism, for hand-written procedures with no learned parameters |
| `llm-planner` | `endpoint`, `model`, `model_sha256`, `prompt`, `task_text`, `action_index` | `model_source`, `server`, `temperature`, `seed`, `max_tokens` | a prompt file (TOML with `system` and `user`; `{task}` in `user` is replaced by the task text); the model is pinned by the SHA-256 of its weights file |
| `lerobot` | `repo_id`, `revision` | `policy_type`, `action_bridge` | reserved: specified, not yet run by graith |

`task_text` and `action_index` are attribute paths on the environment, such
as `unwrapped.world.describe`. The planner asks for the whole plan at reset
and executes it one skill per step.

### Target

`kind = "gymnasium"`:

| key | meaning |
|---|---|
| `env_ids` | Gymnasium IDs the skill is for (at least one; every evaluation's `env_id` must be one of them) |
| `[[target.provider]]` | the package that registers the IDs: `package`, `version`, `import` (module whose import registers them), `source` (a pip requirement that installs exactly this version: a PyPI pin, or `git+URL@commit#subdirectory=...`) |
| `[target.spaces]` | `observation`, `action` (readable) and `sha256`, the [space fingerprint](#space-fingerprint) every target ID must match |

`kind = "robot-profile"` (reserved): `profile` (a file in the bundle) and
`middleware` (`ros2`, `lerobot`, `none`). graith 0.1 validates it but cannot
run it.

### Safety

| key | meaning |
|---|---|
| `rules` | haud rule files: `.lp` (answer-set programming denials, `:- body.`, `%` comments) or `.txt` (English, one rule per line, `#` comments, translated by haud's templates) |
| `instance_rules` | attribute path on the environment returning the current task instance's rules (English or ASP), read after every reset and compiled with the static rules |
| `fallback` | what the shield does with an unsafe action: `block` (do not execute it; the policy proposes again), `first_safe` (execute the lowest-index safe action), `random` (a safe action, seeded by the episode) |
| `require_shield` | if `true`, `graith run` and `graith eval` refuse to run the skill without the shield |
| `shield` | the haud build (`package`, `version`, `source`) the envelope was checked with |
| `note` | why there is no envelope, or what it does not cover |

A bundle with `require_shield = true` must have `rules` or
`instance_rules`. A bundle with neither must say why in `note`. The shield is
[haud](https://github.com/darg-labs/haud): it predicts the facts after each
proposed action with the environment's own model and refuses actions whose
successor breaks a rule.

### Evaluation

Each `[[evaluation]]` declares one measurement and names its receipt:

| key | meaning |
|---|---|
| `id` | unique within the bundle (same pattern as `name`) |
| `env_id` | one of `target.env_ids` |
| `seeds` | `first`, `last` (inclusive), `split` (`sealed`, `selection`, `dev`), optional `owner` (whose split this is) |
| `metrics` | array of `{ name, source, scale?, digits?, description? }` ([metric sources](#metric-sources)) |
| `headline` | the metric quoted in summaries; must be one of `metrics` |
| `higher_is_better` | optional |
| `results` | path of the receipt |
| `shield_report` | optional: path of haud's run report for this evaluation's episodes ([Shield reports](#shield-reports)); needs `shielded = true` |
| `command` | the command that re-runs it |
| `deterministic` | `true`: re-runs must match the receipt episode by episode |
| `tolerance` | required when not deterministic: a number (absolute, on every metric's mean) or a table per metric, with `"*"` as the default |
| `shielded` | run behind the safety envelope |
| `max_steps` | safety cap on decisions per episode (default 100,000) |
| `packages` | the package versions the receipt was produced with |
| `needs` | an external resource the re-run needs (for example a local model server); `graith eval` skips such evaluations unless `--with-external` |
| `reference` | array of `{ label, value, source }`: numbers from the source's claim ledger that this evaluation reproduces or compares with, quoted as text |

**Sealed seeds.** `split = "sealed"` means the seeds were fixed before any
result and must never be used to develop, train or select the policy. graith
runs them only through `graith eval`; `graith run` warns when given one.
`graith eval --write` requires the full seed range and refuses `--limit`
before running an episode.

**Reading a comparison.** `graith eval PATH --json` prints a list in evaluation
order. For a comparison, each item gives the evaluation and environment IDs,
episode count, mode (`episode` or `mean`), verdict (`reproduced`) and
`differing_seeds` for episode comparisons. Each metric includes the receipt
and rerun summaries, the rerun mean minus the receipt mean, the largest absolute
episode difference, the tolerance and the pass flag. Skips carry `needs` and
errors carry `error`. This output does not change the receipt format.

#### Metric sources

| source | value per episode |
|---|---|
| `return` | sum of rewards |
| `steps` | environment steps executed (blocked actions are not executed) |
| `info.<path>` | the value at the last step (`<path>` is dotted: `info.haud.interventions`) |
| `info_any.<path>` | 1 if any step's value is true, else 0 |
| `info_sum.<path>` | sum over steps |
| `info_max.<path>` | maximum over steps |
| `A/B` | ratio of two `info.` sources, e.g. `info.goals_satisfied/info.goals_total` |

Booleans count as 0 or 1. `scale` multiplies the value (100 for
percentages). Values are rounded to 6 decimals.

## Receipts

A receipt is JSON (schema: `receipt-0.1.schema.json`):

| key | meaning |
|---|---|
| `graith_receipt` | `"0.1"` |
| `skill`, `skill_version`, `evaluation`, `env_id`, `seeds`, `shielded` | must match the manifest |
| `origin` | `graith-eval` (written by `graith eval --write`) or `imported` (converted from a source repository's committed results) |
| `imported_from` | for imported receipts: `repo`, `commit`, `file`, `rows`, `note` |
| `metrics` | per metric: `mean`, `ci95` (Student-t 95% half-width over episodes), `n`, `min`, `max` |
| `episodes` | one object per seed: `seed` and every metric |
| `environment` | `graith`, `python`, `platform`, `cpu` (model or machine architecture), `packages`, optional `blas` (an object with `blas` and/or `lapack` library names and versions when reported by NumPy) |
| `command`, `date` | how and when |
| `payload_sha256` | the hashes of the policy files, prompt and rule files the run used |

The summary is a function of the episodes: `verify` recomputes it and fails
if it differs, so editing a headline number without its episodes is caught.
`payload_sha256` binds a receipt to the exact payload: replace the weights
and every receipt made with the old weights fails `verify`.

## Shield reports

A shielded evaluation may carry haud's own record of what the shield did:
`shield_report = "receipts/<id>.haud.json"`, a
[`haud/report-0.1`](https://github.com/darg-labs/haud/blob/main/docs/evidence.md)
run report (the rules checked with the text each came from, the seeds, and
per-episode and total counts of interventions, blocked actions, traps and
violations, with the shield's own `violations` kept apart from the
environment's `env_violations`). It is hashed in `[files]` like every other
file.

`graith verify` checks, without needing haud, that the file is a valid
`haud/report-0.1` report (haud's structural checks: unique rule IDs, totals
equal to the sum over episodes, one seed per episode), and that it belongs to
the evaluation:

- its seeds are exactly the evaluation's seed range;
- its `env_id`, when given, is the evaluation's;
- every rule in the bundle's rule files appears in it (matched on the ASP or
  the source text), and, unless the bundle has `instance_rules`, it has no
  other rules (per-task rules change after every reset and are only noted);
- the shield's `on_unsafe` and `fallback` are what `safety.fallback` gives
  (`block` → `block`/`first_safe`; `first_safe` or `random` → `replace` with
  that fallback).

`graith eval` re-records the report with haud's `RunRecorder` while it re-runs
the episodes, and diffs the totals against the committed report: every total
for a deterministic evaluation; the episode count and both violation counts
otherwise (the other totals are shown). With `--limit` the committed report
is cut to the same seeds first. `graith eval --write` writes the fresh report
together with the receipt. Re-recording needs haud with `haud.report`
(darg-labs/haud `ab6045f` or later).

The key was added in graith 0.3 without changing the format version: bundles
that do not use it are unchanged, and older graith releases reject a bundle
that does (the evaluation table allows no unknown keys).

## Files

`[files]` maps every bundle file except `graith.toml` and `signatures/` to
its lowercase hex SHA-256. Caches (`__pycache__`, `*.pyc`) are ignored and
must not be listed. `verify` fails on a missing file, a mismatched hash, an
unlisted file, or a referenced path (payload, rules, card, SKILL.md, receipt)
without a hash. `graith lock` rewrites the table.

## Skill card and SKILL.md

**Card.** The file named by `card` is markdown prose with at least two
non-empty level-2 sections, `## What it does` and `## Limits`; any other
level-2 sections (for example `## Provenance`) are carried into the rendered
card. `graith card` renders the full card from the prose, the manifest and
the receipts, so every number on a card comes from a receipt.

**SKILL.md.** The file named by `skill_md` follows the Agent Skills format:
YAML frontmatter between `---` lines with `name` (equal to the bundle name)
and `description` (at most 1,024 characters, saying what the skill does and,
with "Use when", when to invoke it), optionally `license`, `compatibility`
and a `metadata` map, then markdown instructions. An LLM agent that loads
the folder as a skill learns when to use it and invokes it with
`graith run`. `graith skill-md --write` generates it from the bundle.

## Archives (`.graith`)

A `.graith` file is a gzip-compressed POSIX ustar archive with exactly one
top-level folder, `<name>-<version>/`, holding the bundle folder: the
manifest, every file in `[files]`, and `signatures/*.json` if present.
`graith pack` writes it deterministically: entries sorted by path, folders
included, mtime, uid and gid 0, empty owner names, mode 0644 for files and
0755 for folders, and a gzip header with no file name and mtime 0. The same
bundle packs to the same tar stream everywhere, and to the same archive bytes
with the same zlib. Readers reject absolute paths, `..`, links and device
entries, and more than one top-level folder.

## Signatures

A signature file `signatures/<key-id>.json` holds:

```json
{"statement": {"graith_signature": "0.1", "skill": "...", "version": "...",
               "manifest_sha256": "..."},
 "key_id": "<first 16 hex of sha256(public key)>",
 "public_key": "<base64 Ed25519 public key>",
 "signature": "<base64 Ed25519 signature over the canonical JSON of statement>"}
```

Canonical JSON: keys sorted, no whitespace, UTF-8. Because the manifest pins
every file, one signature covers the payload, rules and receipts. `verify`
checks every signature and, with `--pubkey`, says which come from trusted
keys; `--require-signature` fails unless one does. Key distribution, keyless
signing and transparency logs are out of scope for 0.1.

## Policy interface

`graith run` and `graith eval` drive every kind through one protocol:

```python
policy.reset(env, seed)              # once per episode, after env.reset(seed=seed)
action = policy.act(env, obs, info)  # an action, or None to end the episode
```

`env` is the unwrapped environment, so a policy can read the simulator's
state. A `callable` or `scripted` entry point is called with `options` as
keyword arguments and must return an object with `act` (and optionally
`reset`). An object that drives the simulator's own controller instead sets
`delegates = True` and implements `step(env)`, returning what `env.step`
returns. A shield cannot judge a delegated step, so delegating policies
cannot be run where the bundle requires a shield.

## Space fingerprint

The SHA-256 of the canonical JSON (sorted keys, no whitespace) of
`{"observation": D(obs_space), "action": D(action_space)}`, where `D` is:

| space | description |
|---|---|
| `Box` | `{"type": "Box", "shape", "dtype", "low", "high"}`; `low` and `high` are the first 16 hex of the SHA-256 of the bounds as contiguous float64 |
| `Discrete` | `{"type": "Discrete", "n", "start"}` |
| `MultiBinary` | `{"type": "MultiBinary", "n": [..]}` |
| `MultiDiscrete` | `{"type": "MultiDiscrete", "nvec": [..], "shape": [..]}` |
| `Dict` | `{"type": "Dict", "spaces": {key: D(space)}}`, keys sorted |
| `Tuple` | `{"type": "Tuple", "spaces": [D(space), ..]}` |

`graith fingerprint ENV_ID --import MODULE` prints it. `eval` and `run`
refuse to run when the installed environment's fingerprint differs.

## Verification

`graith verify` checks, in order:

1. the manifest is valid TOML and matches the schema;
2. semantic rules: format version, unique evaluation IDs, headline among the
   metrics, evaluation targets declared, tolerance stated when not
   deterministic, every referenced path hashed, a required shield has rules,
   an envelope-less skill says why;
3. every listed file exists and matches its hash, and nothing is unlisted;
4. every `.lp` rule is a well-formed, safe denial (graith's own parser), and,
   when haud is installed, every rule file compiles with haud;
5. every evaluation has a receipt that matches the manifest, covers the
   declared seeds exactly once, has a summary equal to its episodes, and was
   produced with the bundle's payload; and a shield report, when it names one,
   that is a valid `haud/report-0.1` report for its seeds, rules and fallback;
6. the card has its two sections and SKILL.md's frontmatter names the skill
   and says when to use it;
7. signatures, if any.

`graith scan` is a separate, pre-run review that executes nothing; see the
[README](../README.md#the-cli).

## Registry layout

A registry is a folder of bundles (`<name>/graith.toml`, or `*.graith`
archives) plus three generated outputs written by `graith index`:
`index.json` (every skill with its target, envelope, headline evidence,
first limit, scan findings and manifest hash), `INDEX.md` (the catalogue
table) and `cards/<name>.md` (rendered skill cards). A registry's CI should
run `graith verify --all`, `graith scan` on every bundle, check the index is
current, and re-run `graith eval` on every bundle it changes, as this
repository's [`skills/`](../skills) does.

## Versioning

The format version changes when a valid `graith/0.1` bundle would stop
verifying or change meaning. Additions that old bundles do not use (a new
policy kind, a new optional key) bump the minor version. The skill's own
`version` is SemVer: bump the major version when the target, action
semantics or safety envelope change, the minor version for a retrained or
improved payload with new receipts, the patch version for card or metadata
fixes.
