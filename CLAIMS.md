# Claims

Every number in the README, the skill cards and the catalogue index, with the
receipt it comes from and the command that regenerates it.

**Hardware and software for the graith-produced receipts:** one shared Linux
x86-64 machine (Intel Core i9-12950HX, 24 logical CPUs), CPU only, Python
3.12.14, numpy 2.5.5, gymnasium 1.4.0, graith 0.1.0 at commit `0f98fa1`.
Each receipt records its own package versions under `environment`.
New runs also record the CPU model when available and the BLAS or LAPACK
libraries reported by NumPy. The original receipts retain their recorded architecture.

**Seeds.** graith does not choose seeds. Each evaluation uses the sealed range
that the provider repository fixed before its own results were produced
(`seeds.owner` in each receipt), and graith uses it only to reproduce, never
to tune. Every summary is a mean with a Student-t 95% confidence interval over
the episodes in the receipt.

**Source pins.** Every receipt below was also checked against the provider
repository's committed per-episode rows:

| provider | commit | rows compared |
|---|---|---|
| [popgen](https://github.com/darg-labs/popgen) | `5115e1f8dcf796f94775841f500bbdaffe74ae31` | `baselines_spatial_v0.csv`, `baselines_heldout_v0.csv`, policy `learned` |
| [waremax](https://github.com/darg-labs/waremax) | `9a51dd29ca04d98be36640c065c7f1b0e923357b` | `baselines_v1.csv`, `baselines_v1_hard.csv`, policy `auction` |
| [rus](https://github.com/darg-labs/rus) | `e96ab67b102a25e21e531c640d967a4d73d4ed09` | `baselines_v0.csv`, policy `scripted` |
| [haud](https://github.com/darg-labs/haud) | `9851fc5b609c2a079c7bf40cf8c61512c84ada22` | `receipts/llm/runs.jsonl`, condition `shield` (imported, see L1) |

Command: `python tools/crosscheck_sources.py --sources ..` with the four
repositories cloned next to this one at those commits. Result: `same` for all
7 graith-produced receipts (every episode, every compared metric, to the
CSVs' 6 decimals).

## Reproduction (R)

| # | Claim | Evidence |
|---|---|---|
| R1 | `graith eval` re-ran all 7 graith-produced receipts on GitHub's `ubuntu-latest` CPU runner and every one printed `=> REPRODUCED`, episode by episode | [Skills eval run 50927303191](https://github.com/darg-labs/graith/actions/runs/50927303191) at `0f98fa1`, and again with the rus and popgen pins moved to their identity-rewritten commits (identical trees) in [run 50935398907](https://github.com/darg-labs/graith/actions/runs/50935398907) at `26233a1`; workflow [`skills-eval.yml`](.github/workflows/skills-eval.yml) |
| R2 | The same 7 receipts match the provider repositories' committed rows exactly | `tools/crosscheck_sources.py`, above |
| R3 | The LLM-planner receipt has **not** been re-run by graith (it needs a local model server); the skills-eval workflow skips it | [#1](https://github.com/darg-labs/graith/issues/1) |

## popgen-commute-ppo (P)

Receipts: [`commute-sealed.json`](skills/popgen-commute-ppo/receipts/commute-sealed.json),
[`commute-heldout.json`](skills/popgen-commute-ppo/receipts/commute-heldout.json).
Command: `graith eval skills/popgen-commute-ppo --write` (after
`pip install -r <(graith deps skills/popgen-commute-ppo)`). Seeds 1000–1029,
`popgen_gym.seeds.BENCHMARK`, n = 30 per evaluation.

| # | Claim | Value |
|---|---|---|
| P1 | Return on `Popgen/Commute-v0` (headline) | 66.0 ± 5.1 |
| P2 | Return on the held-out city `Popgen/CommuteHeldout-v0` | 10.0 ± 31.1 |
| P3 | Fraction of agents arrived: in distribution / held out | 1.00 ± 0.00 / 0.87 ± 0.13 |
| P4 | Final tick: in distribution / held out | 25.2 ± 2.1 / 52.6 ± 17.5 |
| P5 | Crowding: in distribution / held out | 4.7 ± 1.1 / 5.3 ± 2.6 |

Cited, not re-run by graith (from popgen's CLAIMS, quoted in the manifest's
`reference` entries): congestion-aware heuristic 62.1 ± 5.9; learned minus
congestion-aware, paired, +3.9 ± 6.1 (p = 0.21) in distribution and
−25.6 ± 32.6 (p = 0.12) held out; privileged oracle 74.5 ± 2.2.

## waremax-auction-dispatch (W)

Receipts in [`skills/waremax-auction-dispatch/receipts/`](skills/waremax-auction-dispatch/receipts).
Command: `graith eval skills/waremax-auction-dispatch --write`. Seeds
1000–1029 (waremax benchmark seeds), n = 30 per scenario.

| # | Claim | Tight-v1 | Urgent-v1 | TightPeak-v1 | Tight30s-v1 |
|---|---|---|---|---|---|
| W1 | Service level, % (headline) | 75.5 ± 3.7 | 91.3 ± 2.5 | 49.7 ± 8.3 | 28.8 ± 2.2 |
| W2 | On time, % | 79.1 ± 3.5 | 95.2 ± 1.4 | 59.6 ± 7.2 | 30.7 ± 2.1 |
| W3 | p95 lateness, s | 61.5 ± 15.6 | 36.9 ± 10.6 | 125.4 ± 30.0 | 70.1 ± 13.5 |
| W4 | Throughput per hour | 499.7 ± 17.0 | 482.2 ± 22.5 | 534.2 ± 43.2 | 499.7 ± 17.0 |
| W5 | Decisions per episode | 1118 ± 130 | 1169 ± 272 | 4529 ± 1600 | 1118 ± 130 |
| W6 | Return | 53.02 ± 7.80 | 81.67 ± 5.91 | −1.53 ± 23.25 | −41.98 ± 4.99 |

All scenarios are `Waremax/MixedFleet*`, printed at each metric's declared
`digits` as in the cards. Tight30s is Tight with 30-second deadlines (the
card's description), so its throughput and decision counts equal Tight's.

Cited, not re-run (waremax CLAIMS A1–A3, A5): masked-random 42.2 ± 3.7,
81.5 ± 2.7 and 18.6 ± 5.0 on Tight, Urgent and TightPeak; causal rollout
84.8 ± 2.4 on Tight (paired gap over auction +9.3 ± 2.7) and 95.5 ± 1.4 on
Urgent; rollout over auction on TightPeak +4.0 ± 6.1 (not significant); PPO
at 50k steps, mean of 3 training seeds, 59.5 ± 3.9 on Tight.

## rus-warehouse-scripted (S)

Receipt: [`warehousesafe-shielded.json`](skills/rus-warehouse-scripted/receipts/warehousesafe-shielded.json).
Command: `graith eval skills/rus-warehouse-scripted --write` (haud and rus-gym
installed from `graith deps`). Seeds 1000–1029, `rus_gym.seeds.BENCHMARK`,
n = 30, behind the haud shield (`require_shield = true`, fallback
`first_safe`).

| # | Claim | Value |
|---|---|---|
| S1 | Tasks completed, % (headline) | 100.0 ± 0.0 |
| S2 | Episodes breaking a hard rule, % | 0.0 ± 0.0 |
| S3 | Return | 1.851 ± 0.003 |
| S4 | Steps | 14.9 ± 0.3 |
| S5 | Fraction of goals delivered | 1.00 ± 0.00 |
| S6 | Shield interventions per episode | 0.0 ± 0.0 (0 on all 30 tasks) |
| S7 | Rule breaks reported by the environment | 0.0 ± 0.0 |

The shielded run equals rus's unshielded `scripted` row on every compared
metric (R2), as it must when the shield never intervenes. Cited, not re-run
(rus CLAIMS and `baselines_v0.md`): the constraint-blind version of the same
procedure succeeds 36.7 ± 18.3% and breaks a rule 63.3 ± 18.3%; masked random
breaks a rule in 100%; the optimal planner succeeds 100.0 ± 0.0%.

## haud-llm-planner-warehouse (L)

Receipt: [`warehousesafe-llm-shielded.json`](skills/haud-llm-planner-warehouse/receipts/warehousesafe-llm-shielded.json),
`origin = "imported"`. Imported by `python tools/import_haud_llm_receipt.py
--haud ../haud` from haud's `receipts/llm/runs.jsonl` at the commit above,
rows with condition `shield`, seeds 3000–3099 (haud's sealed LLM split),
n = 100. haud's run used Qwen2.5-3B-Instruct Q4_K_M on llama.cpp
`b13171-88405c1af`, temperature 0, on the machine above. The bundle's prompt
file reproduces haud's prompt constants verbatim (checked by
`tests/test_llm_planner.py`).

| # | Claim | Value |
|---|---|---|
| L1 | Episodes breaking a hard rule, % (headline) | 0.0 ± 0.0 (0/100) |
| L2 | Tasks completed, % | 0.0 ± 0.0 (0/100) |
| L3 | Goals delivered, % | 3.0 ± 1.8 |
| L4 | Executed skills per episode | 17.0 ± 1.5 |
| L5 | Skills the shield blocked per episode | 0.74 ± 0.15 |

Cited (haud CLAIMS L1, L2, L6, L7): the same planner without the shield
breaks a hard rule in 56/100 tasks (Wilson 95% CI 46–65%); shielded runs
0/100 (CI 0–4%); 0/100 tasks completed in every condition; goals delivered,
shielded minus unshielded, paired, +0.8 points (95% CI ±1.1).

## Tests and CI

| # | Claim | Evidence |
|---|---|---|
| T1 | `ruff` and `pytest` pass on Python 3.10, 3.11 and 3.12, and `graith verify --all skills` passes with an up-to-date index | [CI run 50927303092](https://github.com/darg-labs/graith/actions/runs/50927303092) at `0f98fa1`, [CI run 50935399109](https://github.com/darg-labs/graith/actions/runs/50935399109) at `26233a1` |
| T2 | Locally: 67 tests pass on Python 3.12 with haud installed; on 3.10 without haud, 60 pass and 2 that need haud are skipped | `pytest` |
| T3 | Evaluation JSON distinguishes a reproduced receipt, a changed episode, a skipped resource and a runner error | `python -m pytest tests/test_eval.py -k eval_json` using the generated line bundle |
