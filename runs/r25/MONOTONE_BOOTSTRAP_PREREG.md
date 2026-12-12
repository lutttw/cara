# Pre-registration: bootstrap intervals for the monotone-condition count operands

Status: **final** (pinned by SHA-256 before the formal run; the hash is in
`MONOTONE_BOOTSTRAP_PREREG.sha256`, and the analysis script re-checks it before reading any
annotation file).

## What this is

A post-hoc addition made in revision, declared as such: the monotone condition (iii′) compares
counts and, as the supplement states, has no standard error in any released record. This analysis
adds document-level bootstrap intervals for its count operands. It is **not** part of the
pre-registered multiplicity families of the paper; it changes no verdict, and every interval is
reported whether or not it is flattering.

## Sites and arm pairs (complete list; nothing else is computed)

| Site | final arm | unrevised arm | meta / gold |
|---|---|---|---|
| V18 batch A, per-annotator | `outputs/V18/v18_A_R.jsonl` + validation rule | `outputs/V18/v18_A_U.jsonl` | `data/V18/v18_docs_all_280.jsonl`, batch A ids |
| V18 batch A, fused | majority vote (tau 0.3) of the final arm | majority vote (tau 0.3) of the unrevised arm | same |
| V18 batch B, per-annotator | `outputs/V18/v18_B_R.jsonl` + validation rule | `outputs/V18/v18_B_U.jsonl` | batch B ids |
| V18 batch B, fused | as above | as above | same |
| E9 (fresh 50), per-annotator | `outputs/E9/e9_ann_gold_demo.jsonl` + validation rule | `outputs/E9/e9_ann_d0.jsonl` | `data/E9/e9_batch.jsonl` |
| ND1 certificate batch | `runs/ND1/annotations/cert_A1.jsonl` (+ rule = A2) | `runs/ND1/annotations/cert_A0.jsonl` | `runs/ND1/batches/cert/batch.jsonl` |

## Statistic and resampling

Per document, three error counts of the strict scorer — spurious, boundary-shift, omission —
computed with the released matching semantics (`scoring/detect_bench.match_pairs` after
`dedup`, exactly as in `scoring/final_eval_civ.py`'s `counts`), accumulated over the four
annotators (one annotation for a fused arm). The bootstrap statistic for error type t is
D_t = sum over resampled documents of (final count − unrevised count). Resampling: document-level
multinomial, B = 2000, seed 20261219, `numpy.random.default_rng`; percentile intervals, two-sided
95 %. The implementation (this script's bootstrap function) is shipped with the record.

## Self-check gate (the run aborts if any fails)

1. Per-document counts summed over each site must reproduce the released operand totals exactly:
   V18_OPERANDS (batches A/B: U, R, F_u, F_r), E9_OPERANDS prospective rows (d0, gold_demo_rule),
   ND1_OPERANDS (A0, A1, A2).
2. The preregistration hash re-checked at run time equals `MONOTONE_BOOTSTRAP_PREREG.sha256`.

## Reading

An interval entirely below zero says the "no increase" verdict carries a bootstrap margin; an
interval that touches or crosses zero is reported as such. No acceptance verdict is re-derived
here; condition (iii′) itself keeps its released form.
