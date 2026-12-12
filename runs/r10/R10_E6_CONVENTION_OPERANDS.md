# R10 E6 — certificate operands under the declared and the alternative convention

Selection set (50 documents). Alternative convention = the 56 endorsed high-consensus non-gold items replace the 52 same-type gold spans they overlap (released construction of `CIV_CONVENTION.json`). Declared column recomputed here from the same outputs as a check — it equals the manuscript's printed operands.

## Table S28 reproduction (strict set-F1, boundary count in parentheses)

| outputs | declared | union | alternative |
|---|---|---|---|
| unrevised (D0) | 0.616 (737) | 0.653 (585) | 0.672 (592) |
| gold demos | 0.964 (56) | 0.935 (39) | 0.907 (207) |
| final (demos + rule) | 0.965 (56) | 0.937 (39) | 0.908 (207) |

All recomputed values equal the released record (`CIV_CONVENTION.json`) and the printed precision of Table S28: **True**

## Side-by-side operands (team level; alternative gold = 821 entities after 52 swaps)

### Unrevised (D0)

| operand | declared (recomputed) | alternative |
|---|---|---|
| strict set-F1 (team mean) | 0.6159 | 0.6724 |
| 95% CI (1,000 resamples, seed 1000) | [0.5963, 0.6357] | [0.6521, 0.6928] |
| spurious / boundary / omitted | 410 / 737 / 537 | 385 / 592 / 528 |
| residual ratio eta | 1.0000 (reference) | 1.0000 (reference) |
| Capability spurious / omitted (iii') | 180 / 15 | 180 / 15 |
| guard (Capability out / gold) | 1.2115 | 1.2115 |

### Final per-annotator (gold demos + validation rule)

| operand | declared (recomputed) | alternative |
|---|---|---|
| strict set-F1 (team mean) | 0.9654 | 0.9084 |
| 95% CI (1,000 resamples, seed 1000) | [0.9566, 0.9740] | [0.8927, 0.9243] |
| spurious / boundary / omitted | 24 / 56 / 72 | 40 / 207 / 104 |
| residual ratio eta vs unrevised | 0.0903 | 0.2332 |
| Capability spurious / omitted (iii') | 4 / 0 | 4 / 0 |
| guard (Capability out / gold) | 1.0051 | 1.0051 |

### Deployable (majority-vote fused)

| operand | declared (recomputed) | alternative |
|---|---|---|
| strict set-F1 (team mean) | 0.9832 | 0.9211 |
| 95% CI (1,000 resamples, seed 1000) | [0.9752, 0.9909] | [0.9050, 0.9375] |
| spurious / boundary / omitted | 5 / 11 / 2 | 9 / 53 / 10 |
| residual ratio eta vs unrevised | 0.0107 | 0.0478 |
| eta vs MV-on-unrevised (released reference) | 0.0579 | 0.2835 |
| Capability spurious / omitted (iii') | 0 / 0 | 0 / 0 |
| guard (Capability out / gold) | 1.0000 | 1.0000 |

### Paired gain of the final configuration over the unrevised one (document bootstrap, 10,000 resamples, seed 20261206)

| convention | mean | 95% interval |
|---|---|---|
| declared | +0.3495 | [+0.3295, +0.3704] |
| alternative | +0.2360 | [+0.2048, +0.2664] |

## Verdicts under the alternative convention (frozen thresholds: eta <= 0.5; strict >= 0.85; Capability spurious and omitted not above the unrevised arm's; guard >= 0.7; released judge())

| configuration | (i) eta | (ii) strict | (iii') Ns/Nm | (iv) guard | revised verdict |
|---|---|---|---|---|---|
| Final | 0.2332 (Y) | 0.9084 (Y) | 4/0 (Y) | 1.0051 (Y) | **PASS** |
| Deployable | 0.0478 (Y) | 0.9211 (Y) | 0/0 (Y) | 1.0000 (Y) | **PASS** |
| Deployable (released ref: vs MV-on-unrevised) | 0.2835 (Y) | 0.9211 (Y) | 0/0 (Y) | 1.0000 (Y) | **PASS** |

Condition evaluation: `judge()` of the released `compute_acceptance_matrix.py`, copied verbatim (module not imported — it would re-run the release pipeline); s0 = the unrevised arm under the same convention, per the re-analysis instruction.

## Declared-convention check

Recomputed declared operands equal the released records (`CIV_ACCEPTANCE.json`, `FINAL_CIV.json`) and the printed Table 7 / Table S20 values: **True**

