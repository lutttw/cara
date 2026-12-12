# VERIFY.md — clean-room reproduction of the CARA release (integration r10 of the authors' source tree;
# extended for the detector-comparison revision of 2026-12-06 — see the addendum at the end;
# revised 2026-12-07 — see the second addendum at the end;
# revised again on 2026-12-07 — see the third addendum at the end;
# corrected later on 2026-12-07 — see the fourth addendum at the end)
# extended on 2026-12-08 — see the fifth addendum at the end;
# extended twice more on 2026-12-08 — see the sixth and seventh addenda at the end (runs/r16, runs/r18);
# revised on 2026-12-09 — see the eighth addendum at the end;
# extended later on 2026-12-09 — see the ninth addendum at the end (runs/r24);
# extended again later on 2026-12-09 — see the tenth addendum at the end (runs/ND2))
# extended on 2026-12-10 — see the eleventh addendum at the end (runs/ND1 + runs/ND3))

Date: 2026-12-06; addenda through 2026-12-10.
Executor: release-integration agent (CPU only; no model inference was run; `run_variants.py`
was NOT executed — the GPU was busy with another experiment).
Environment: Windows 10.0.26300 x64, `<python-env>/python.exe`
(Python 3.13.13, numpy 2.4.3, scipy 1.17.1, scikit-learn 1.8.0; cleanlab NOT installed;
torch 2.11.0+cu128 / transformers 4.57.6 present but not used here). See `requirements.txt`.
Clean room: fresh clone of the staging tree at
`<user-temp>/Local/Temp/cara_cleanroom_20261206`, with every derived artifact of
this integration removed and the released records restored, so all outputs below were
re-derived from `data/` + `outputs/` alone. Every script was statically checked before
execution (no absolute author paths, no path escaping the clone). At that integration
`figures/` and `generator/gen_v18_seed20261207.py` still contained author-absolute paths in the
release as shipped and were not executed; since the release build of 2026-12-07 every script in
the tree resolves its paths relative to the repository, and both were executed in a clean clone
(see the addendum of 2026-12-07). The record below describes the 2026-12-06 clean room.

## Commands run (in the clean room, in this order)

| # | command | result |
|---|---|---|
| 1 | `python -I generator/gen_documents_civilian.py` | OK — 280 documents + gold regenerated deterministically (seed 20261129); writes NEW `data/synth_civilian/` |
| 2 | `python -I generator/gen_documents_en.py` | OK — English corpus regenerated (seed 20261120); NEW `data/synth_en/` |
| 3 | corpus comparison (harness script, content-level) | PASS — all 5 released scoring files (`civ_induction`, `civ_heldout`, `civ_pool`, `civ_en_induction`, `civ_en_heldout`; 364 documents in total) match the regenerated generator output exactly on id, sentences, deduplicated gold entities and gold relations |
| 4 | `python -I scoring/apply_validation_rule.py` | OK — wrote `*_rules.jsonl` for heldout/pool/v18_A/v18_B; each file verified pair-by-pair against `r4_common.vcap`; SHA-256 recorded in `runs/CONCORD/APPLY_VALIDATION_RULE_RECORD.json` |
| 5 | `python -I scoring/fuse_mv.py` | OK — wrote `civ_heldout_rand_fused.jsonl`, `civ_pool_rand_fused.jsonl`, `runs/CONCORD/FUSED_ROW_OPERANDS.json` |
| 6 | `python -I scoring/final_eval_civ.py` | OK — regenerated `runs/CONCORD/FINAL_CIV.json` |
| 7 | `python -I scoring/compute_acceptance_matrix.py` | OK — regenerated `runs/CONCORD/CIV_ACCEPTANCE.json` + `CIV_RELATION.json` |
| 8 | `python -I verify_readings.py` | 74 readings checked: **73 OK, 1 mismatch** (below) |
| 9 | `python -I verify_frozen.py` | ALL FOUR VALUES REPRODUCED (body + whole-file hashes of both frozen-conditions texts) |
| 10 | `python -I conditions/conditions_satisfiability.py` | OK — both condition sets parse and check clean |

The 8 derived files produced in the clean room are **byte-identical** (SHA-256) to the copies
shipped in this staging tree.

## verify_readings.py summary (clean room)

74 readings recomputed from `data/` + `outputs/` + records with the released scoring code and
compared against the printed values at printed precision: **73 OK, 1 MISMATCH**:

```
MISMATCH v18.A.Fu.strict printed=0.796 recomputed=0.795 [tab:v18 (S48): unrevised, fused]
```

Explanation (no value was adjusted): the exact recomputed strict set-F1 of the fused
unrevised arm on V18 batch A is 0.79549. The released operand record
`runs/V18/V18_OPERANDS.json` prints it as 0.7955 (4 decimals, exact at that precision — the
recomputation matches), and the manuscript's Table S48 prints "0.796", i.e. the 4-decimal
record value rounded half-up once more. At 3 decimals the exact value rounds to 0.795, not
0.796. This is a rounding-display inconsistency between the manuscript print and its own
operand record, not a scoring difference. All other 73 readings — including batch A fused at
4 decimals (0.9909/0.9897), both final-configuration readings (0.9787/0.9701), the full
S/B/O decompositions (410/737/537, 32/56/72, 24/56/72, fused 5/11/2), the residual ratios
(152/1684 = 0.09, 18/311 = 0.06), the pool row (0.627/0.969/0.970/0.984) and the four
validity-anchor endorsement counts (113/100/51/44) — reproduce exactly.

## Reproduction quality of the two driver records

* `CIV_ACCEPTANCE.json` (regenerated vs released): **identical on every field** except that
  the regenerated record additionally contains the `proto_plus_vcap` disclosure blocks —
  the released script emits them, but the released record predates that script revision
  (the released script as shipped even crashes on its own report loop before dumping; see
  `scoring/RELEASE_NOTES_MODULES.md`). Every arm's strict/CI/dev/decomposition/predicates
  match the released record to 1e-12, including the deployable rows 0.9832 (dev 18) and
  0.9836 (dev 73).
* `FINAL_CIV.json` (regenerated vs released): the released record holds 33 arms; the 13
  strong-model/API arms (`ds_direct`, `ds_b6_*`, `ds_selfrefine`, `ds_adjudicate`,
  `ds_bootguid`, `ds_opro*`, `ds_rand_*`, `ds_sc3/4`) cannot be regenerated because their
  `api_*.jsonl` output files are not part of the release (they are listed in the
  regenerated record's `missing` list). Of the remaining 20 released arms, 18 match
  **bit-exactly** — including proto 0.6159 with 410/737/537, rand_raw 0.9639, rand_rules
  0.9654 with 24/56/72, mv 0.7752, ds 0.6929, glad 0.7653, conf_filter, judge_filter — and
  two have documented differences:
  1. `cl` (confident learning): released 0.7391 [0.722, 0.755], regenerated 0.7368
     [0.716, 0.756]. `cl_baseline.oof_probs` trains a TF-IDF + logistic-regression
     classifier per fold; its out-of-fold probabilities are optimizer-sensitive and shift
     across scikit-learn versions. The released record was produced with an earlier
     scikit-learn; the pinned version in `requirements.txt` (1.8.0) gives the 0.7368 value.
     The manuscript prints 0.739 (from the released record).
  2. `sc` (self-consistency): strict bit-identical (0.61567), but the boundary count differs
     by one item (released 223, regenerated 224). The sc S/B/O decomposition is not printed
     anywhere in the paper; the printed reading (0.616) reproduces.
* `runs/CONCORD/CIV_RELATION.json` is newly regenerated (it was not part of the released
  mirror); its strict relation readings match the manuscript's relation-layer text (e.g.
  unrevised 0.339 selection set, deployable 0.492).

## Readings that cannot be reproduced without a GPU / API (honest limitations)

* **Regenerating `outputs/`** (the annotations themselves) needs the four local 7B–8B models
  (`scoring/run_variants.py`, one 24 GB GPU, greedy, 900 new tokens). Everything in this
  verification scores the shipped outputs; no inference was re-run.
* **Strong-model transfer arms** (DeepSeek/GLM-4.6 readings 0.975/0.977 and the other
  `ds_*` arms of FINAL_CIV): their output files (`api_direct_civ.jsonl`, `api_b6_civ.jsonl`,
  `api_rand_civ.jsonl`, ...) are not part of the released `outputs/`, so those arms are
  listed in the regenerated record's `missing` list and cannot be recomputed from the
  release.
* **Judge-with-demonstrations validity anchor** (Table S27 column "GLM-4.6 + demos", 116
  gold / 3 of the 56): the endorsement file `outputs/CONCORD/civ_validity_anchor.jsonl`
  carries only the definitions-only judge passes (DeepSeek, GLM-4.6), which DO reproduce
  (113/100/51/44). The demonstrations-prompt judge pass was a separate API run whose raw
  judgments are not released.
* **cleanlab native comparison** (`cl_baseline.main()`): cleanlab is not installed in the
  reference environment; the module degrades to the scikit-learn-only route, which is the
  one the paper's `cl` arm uses. `requirements.txt` documents this.
* **`generator/gen_v18_seed20261207.py`**: at the 2026-12-06 integration it was kept
  byte-identical to the frozen-spec artifact
  (`68ddf68191289bbbe9b1099c4f2dc14fa56f8fc554f5` in `runs/V18/V18_FROZEN_SPEC.json`) and
  contained absolute author paths frozen at V18 freeze time, so it could not run from the
  release (resolved in the release build of 2026-12-07: its path lines are repository-relative
  and the released copy was executed — see the addendum of 2026-12-07; the hash in the frozen
  specification remains that of the authors' original).
  The V18 references themselves are fully released and verified: the pre-registered batches
  A/B/dev rebuilt from `data/V18/v18_docs_all_280.jsonl` are **byte-identical** (SHA-256) to
  `runs/V18/V18_BATCH_MANIFEST.json` and to `sha256_batch` in `V18_OPERANDS.json`, and the
  released `data/V18/documents.jsonl` / `gold.jsonl` match the frozen spec's hashes
  (`334a6fac…`, `94c101aa…`).

## Pre-existing release issues found (not changed here, for the packaging script)

Status: every item of this list was resolved in the release builds of 2026-12-06 and
2026-12-07 — the statements below are kept as the record of what the 2026-12-06 clean room
found (see the addendum of 2026-12-07 for the path items and the manifest).
* `figures/*.py` (11 files) and `generator/gen_v18_seed20261207.py` contain absolute author
  paths (`<workdir-root>/...`); `scoring/` contains none.
* The released `scoring/compute_acceptance_matrix.py` crashed before writing its record
  (report loop KeyError); fixed in the staging copy (edit 3 of its release notes).
* The two released generators pointed at a lexicon directory that does not exist in the
  release layout; fixed in the staging copies (one line each).
* `MANIFEST.sha256` is the released manifest (213 entries); it must be regenerated after
  integrating the added/changed files (see `<source-tree>/INTEGRATION_MANIFEST.json` — not part of the
  release — for the exact list and `scoring/RELEASE_NOTES_MODULES.md` for source-vs-release hashes).


---

## Addendum (2026-12-06, detector-comparison revision / r11 F1_detector)

The reviewers' detector-table finding (the evidence index pointed at three records that hold
the superseded pre-erratum basis) is resolved in this revision:

* `runs/CONCORD/DETECTOR_STRICT_RECOMPUTE.json` is a consolidated release record of every
  detector reading the article and its supplement print (Table S11, Table S12 with caption
  and notes, Table S37, the Fig. 2 detection panels, the Section-5.1 sentences), on the
  post-2026-12-05 strict-match wrongness basis. It is assembled from the stored recomputation
  artifacts of the erratum (R8-010: `detector_181.json`, `strata_recall.json`,
  `conf_detector_181.json`, `r8010_table_out.json`) and the released figure snapshots; the
  record embeds 170 printed-vs-record equality checks parsed from the frozen manuscript tex,
  all of which hold at the printed precision. Nothing was recomputed or re-estimated.
* The release copies of the three superseded legacy records (`runs/CONCORD/CIV_DET_MATRIX.json`,
  `CIV_DETECT_EXTRA.json`, and the selection/pool blocks of `P19_JUDGE_EVAL.json`) carry an
  in-place `superseded_by` / `basis` label; their values are unchanged.
* The per-item decisions of the strongest judge row (GLM-4.6 given the two gold demonstrations)
  are now released as `outputs/CONCORD/P19_JUDGE_DETECTOR.jsonl` (the selection-set and pool
  records of the authors' decision file, line-for-line identical; the HacRED records anchor in
  real benchmark documents and the records of the corpus withdrawn before submission are
  omitted). This is distinct from the validity-anchor judge pass of Table S27, whose raw
  judgments remain unreleased (the limitation above still stands).
* `verify_readings.py` is extended accordingly: it recomputes the printed detector readings
  from `data/` + `outputs/` with the released scoring code at the recorded operating points —
  MV/DS/GLAD posteriors, self-consistency, the guideline-only judge, verbalised confidence,
  the demonstration judge (from the released decisions file), the gold-supervised classifier
  (retrained), the strata and their recalls, and the judge rows of Table S37. The reading
  count and the outcome of the released copy are the script's own final lines. Known, declared
  non-reproductions, listed by the script as NOTED with their reason:
  - every confident-learning row (out-of-fold probabilities shift across scikit-learn
    versions — the same documented cause as the `cl` arm above; deterministic inside one
    environment, verified by two identical runs);
  - three printed cells are double roundings of stored 4-decimal values (S12
    judge-guideline-only shared recall 0.111 from 0.1105; S37 pool best-F1 recall 0.851 from
    0.8505; S37 pool precision-floor F1 0.848 from 0.8475) — the stored 4-decimal values are
    reproduced exactly;
  - the HacRED judge row is reproduced against the released record
    `runs/CONCORD/P19_JUDGE_EVAL.json` (its per-candidate decisions are not released).
  The three superseded legacy records are not re-verified (they are labelled, not
  authoritative).

Main-text table numbering after the final revision: Tables 1-7 unchanged; Table 8 = the
real-text exercises at a glance; Table 9 = the five conditions on real text (the run-11
certificate; `verify_run11.py` prints `TABLE 9 REPRODUCED`); Table 10 = practical guidelines.
The reconciliation-readings-on-one-document table, printed as Table 10 in a previous version,
is Table S50 of the supplement. This file cites only supplement S-numbers (S27, S48), which
are unchanged.

---

## Addendum (2026-12-07, revision after the twelfth simulated review)

Corrections to two statements above that were no longer true of the tree:

* Since the release build of 2026-12-07 every script under `figures/` and
  `generator/gen_v18_seed20261207.py` resolves its paths relative to the repository (the release
  copies differ from the authors' originals in path handling only; `figures/README.md` and the
  README provenance notes say which lines). Both were then executed in a clean clone of the
  release — results below.
* `generator/gen_v18_seed20261207.py` is no longer byte-identical to the frozen-spec artifact:
  its three path lines are repository-relative and its docstring is a neutral release
  description; the code below the docstring is unchanged. The hash recorded in
  `runs/V18/V18_FROZEN_SPEC.json` remains that of the authors' original.

Clean clone of this revision (CPU only; no model inference, no network; every command run from
the repository root):

| Command | Result |
|---|---|
| `MANIFEST.sha256` check | 313 entries, 0 mismatches |
| `python -I verify_frozen.py` | ALL FOUR VALUES REPRODUCED |
| `python -I conditions/conditions_satisfiability.py` | v1 (2026-12-02): contradictory operators reported — the documented defect; v2 corrected reissue (2026-12-03): clean |
| `python -I runs/real_gold/screening/verify_run11.py --selftest` | SELFTEST PASS |
| `python -I verify_readings.py` | `288 readings checked: 268 OK, 20 noted with reason, 0 mismatched` — `ALL READINGS REPRODUCED` |
| `python -I generator/gen_v18_seed20261207.py` | OK — regenerated the 280 V18 references (seed 20261207) under `generator/out/`; `documents.jsonl` and `gold.jsonl` are byte-identical (SHA-256 `334a6fac…`, `94c101aa…`) to `data/V18/documents.jsonl` and `data/V18/gold.jsonl` and match the hashes recorded in `runs/V18/V18_FROZEN_SPEC.json` |
| `python -I generator/gen_documents_civilian.py`, `python -I generator/gen_documents_en.py` | OK — both corpora regenerated deterministically (seeds 20261129 and 20261120) |
| `python figures/ef_*.py` (11 scripts) | all 11 run to completion and write PDF / PNG / SVG / EPS to `figures/out/`; the text layer of each produced PDF is identical to that of the corresponding figure file of the submission (`Figure_1`, `2`, `3`, `11`, `10`, `12`, `6`, `9`, `5`, `7`, `4`) |
| `python runs/anchor_injection/g1_build_items.py`, `python runs/anchor_injection/g1_analyze_fix3.py` | OK in the release layout: the 296 items are rebuilt byte-identically, and the operands and readings equal the released records (timestamps aside) |

Comparing the regenerated V18 references with `data/V18/gold.jsonl` is one read of the V18
reference gold, made for this verification only.

What changed in this revision:

* `verify_readings.py` gained three blocks: the cross-language table (every printed reading of
  Table S15, the "+0.62" of Section 5.4 and the imported-Chinese-layer control), the
  validity-anchor injection analysis of Section S8.13 (recomputed from
  `runs/anchor_injection/g1_items.jsonl` + `g1_judge.jsonl`, including the document-cluster
  bootstrap intervals, which reproduce because the resampling uses the recorded seed and row
  order), and the sample size and pairs-bootstrap interval of the SciERC correlation. The
  reading count is therefore 288 (268 OK; 20 NOTED for the reasons the script lists; 0
  mismatched).
* One printed value is corrected in the manuscript and embedded accordingly: the
  imported-Chinese-layer control reads 0.805 (exact 0.80452); the earlier print of 0.804 was a
  double rounding of the stored 0.8045.
* `runs/real_gold/screening/BUILD_LOG.txt`, listed in `RUN11_PREDICTIONS_README.md` since
  2026-12-06 but missing from the tree, is included.
* `runs/anchor_injection/` and `runs/r12/` are new (see the README section on the injection
  analysis). The judges of the injection analysis were requested under the model names of the
  original anchor run; the providers reported serving `deepseek-flash` and `glm-5.3-flash`
  (`runs/anchor_injection/G1_RUN_SUMMARY.json`). No API key is part of the repository; the run
  script reads its keys from environment variables.
* `README.md` now states that the mechanical satisfiability check is a mandatory gate before any
  frozen text is archived.

Main-text table numbering after this revision: Tables 1–9 unchanged (Table 9 is still the
run-11 certificate, and `verify_run11.py` still prints `TABLE 9 REPRODUCED`); Table 10 = the
verdicts of every configuration under the frozen and the revised conditions (new, formerly
supplement-only as Table S20 / Figure S4); Table 11 = the practical guidelines (formerly Table
10).

---

## Addendum (2026-12-07, second revision of the same day)

Corrections to two statements above that are no longer true of the tree:

* The raw annotation outputs of the strong-model arms are part of the release since this
  revision (`outputs/CONCORD/api_*_civ.jsonl`, fifteen files, byte-identical to the files the
  annotation runs wrote). The limitation "Strong-model transfer arms" above now applies to the
  API calls only: the arms themselves are scored from the released files (results below). The
  annotation outputs on the SciERC and HacRED benchmark documents are still not released,
  because the redistribution terms of those two benchmarks are not stated; the readings derived
  from them remain non-recomputable.
* The `FINAL_CIV.json` statement above is superseded. Regenerating the record in a clean clone
  now reproduces every arm's strict set-F1, interval and paired differences bit-exactly except
  `cl`, for the reason given above. The thirteen strong-model arms of the DeepSeek side
  (`ds_direct`, `ds_b6_*`, `ds_selfrefine`, `ds_adjudicate`, `ds_bootguid`, `ds_opro*`,
  `ds_rand_*`, `ds_sc3/4`) are among them. `aggregate:mace` is in the `missing` list of the
  released and of the regenerated record alike; neither record has a MACE arm.
* Two statements about the `sc` arm (self-consistency voting of the 7B–8B team) above are
  corrected. (i) Its S/B/O decomposition *is* printed: Table S17 gives it as 693/223/21. (ii) Its
  boundary-shift count is not stable across interpreter processes: in twelve regenerations in
  this clean room it read 222, 223, 224 or 225 (released record 223). The cause is in
  `scoring/final_eval_civ.py`, which collects the majority-vote items by iterating a set, so the
  greedy one-to-one matcher visits them in an order that follows the process's string hash seed;
  a few equally valid matches are then labelled boundary shift in one process and spurious in the
  next. The spurious and omission totals (693 and 21), both F1 values, the interval and the
  paired differences of the arm are bit-identical in every run. The same construction in
  `verify_readings.py` lists this one count as `NOTED` with that reason.

What else changed in this revision:

* `verify_readings.py` gained two blocks. `strong_model_arms` recomputes the twelve strong-model
  cells of the three-lineage matrix (Table S4: six guideline layers by two provider models) and
  the self-refinement row of Table S17 from the released raw outputs.
  `self_consistency_arm` recomputes the self-consistency row of Table S17 and Table S18 and the
  paired mean gain of the final per-annotator configuration over it (effects table, E06). The
  reading count is therefore 309 (288 OK; 21 NOTED for the reasons the script lists; 0
  mismatched). The five-sample self-consistency row and the adjudicated row of Table S17 are not
  among its checks; they are scored by `scoring/final_eval_civ.py`, which has no GLM-4.6 arms.
* `runs/anchor_injection/` and `runs/r12/` were reduced to one record per reading: the report
  of the injection analysis, its two intermediate one-line fixes, the cross-language
  recomputation records and the SciERC analysis script with its access log are no longer
  shipped (`G1_ERRATA.md` names them). The records that remain are unchanged.
* Supplement table numbering is unchanged (S4, S15, S17 and S48 keep their numbers).

Clean clone of this revision (CPU only; no model inference, no network; every command run from
the repository root):

| Command | Result |
|---|---|
| `MANIFEST.sha256` check | 320 entries, 0 mismatches |
| `python -I verify_frozen.py` | ALL FOUR VALUES REPRODUCED |
| `python -I conditions/conditions_satisfiability.py` | v1 (2026-12-02): contradictory operators reported — the documented defect; v2 corrected reissue (2026-12-03): clean |
| `python -I runs/real_gold/screening/verify_run11.py --selftest` | SELFTEST PASS |
| `python -I verify_readings.py` | `309 readings checked: 288 OK, 21 noted with reason, 0 mismatched` — `ALL READINGS REPRODUCED` |
| `python -I generator/gen_v18_seed20261207.py` | OK — regenerated the 280 V18 references (seed 20261207) under `generator/out/`; `documents.jsonl` and `gold.jsonl` are byte-identical (SHA-256 `334a6fac…`, `94c101aa…`) to `data/V18/documents.jsonl` and `data/V18/gold.jsonl` |
| `python -I generator/gen_documents_civilian.py`, `python -I generator/gen_documents_en.py` | OK — both corpora regenerated deterministically (seeds 20261129 and 20261120) |
| `python figures/ef_*.py` (11 scripts) | all 11 run to completion and write PDF / PNG / SVG / EPS to `figures/out/`; the text layer of each produced PDF is identical to that of the corresponding figure file of the submission (`Figure_1`, `2`, `3`, `11`, `10`, `12`, `6`, `9`, `5`, `7`, `4`) |
| `python runs/anchor_injection/g1_build_items.py`, `python runs/anchor_injection/g1_analyze_fix3.py` | OK in the release layout: the 296 items are rebuilt byte-identically, and the operands and readings equal the released records (timestamps aside) |
| `python -I scoring/final_eval_civ.py` (run in this clean room only) | OK — regenerated `runs/CONCORD/FINAL_CIV.json` from `outputs/CONCORD/` alone: 33 arms; every arm bit-exact with the released record except `cl` (documented above) and the boundary-shift count of `sc` (order-dependent, documented above) |

Comparing the regenerated V18 references with `data/V18/gold.jsonl` is one read of the V18
reference gold, made for this verification only. The clean room was run on a build that differs
from this tree in the wording of this file only; the checks above were then repeated on the
final tree with the same outcome.

---

## Addendum (2026-12-07, later the same day — correction)

The third addendum states that the annotation outputs on the SciERC and HacRED benchmark documents
are not released. That statement is superseded by the author's decision of that evening: they are
part of the release (`outputs/SCIERC/`, `outputs/HACRED/` — three guideline variants per corpus,
four annotator models x 60 mixed documents = 240 rows per file, byte-identical to the files the
runs wrote; the rows carry the document id, the extracted entities and relations and a
200-character tail of the model's raw output, not the benchmark text). The transfer readings of
Section 5.4 remain non-recomputable from the release: scoring the released outputs requires the
benchmarks' gold, which is not redistributed.

---

## Addendum (2026-12-08, revision after the fifteenth simulated review)

Two record sets were added under `runs/r15/` and `verify_readings.py` was extended by one block
(`r15_readings`). No released reading changed; the block adds checks, it does not alter earlier ones.

**X1 — the analysis-plan condition set on the fresh references.** The condition set of the
2026-11-29 analysis plan, with condition (iii) as first written (direction share rho <= 0.30 and not
above the unrevised configuration), is evaluated on operands that were already released:
`runs/CONCORD/CIV_ACCEPTANCE.json`, `runs/E9/E9_OPERANDS.json`, `runs/V18/V18_OPERANDS.json`.
`runs/r15/x1_frozen_derive.py` writes `X1_FROZENSET_DERIVED.json`; no annotation is involved. Applied
to the selection-set operands the predicate reproduces the fourteen frozen verdicts of Table S20; on
the E9 batch it certifies three configurations where the selection set certifies one, and for the
final configuration the verdict is itself sample-dependent (direction share 1.000 on the selection
set, 0.333 and 0.750 on the two V18 batches, 0.000 on the E9 batch). An undefined direction share
(zero denominator) leaves condition (iii) unsatisfied, as in the released acceptance record.

**X2 — a model-proxy check of the alternative convention.** Two local instruction-tuned models
from families that play no role in the article (Yi-1.5-9B-Chat, MiniCPM4-8B; greedy decoding, bf16)
were given the entity type definitions of the unrevised guideline and nothing else. The prompts, the
56 items, the decoding and the decision rule were fixed and hashed before the first call
(`X2_PREREG.md`; the five frozen files are listed with their hashes in its Section 9). Three of the
frozen files (`items.json`, `build_items.py`, `x2_run.py`) are released byte-identically. The
pre-registration and the two other scripts are released with one word of the task label
substituted, because the word used at freeze time is on the release's list of withheld terms (there
it named the blind adjudication of two candidate spans by the two local models, task X2b);
reversing the substitution on a released copy reproduces the frozen file, and
`X2_RELEASE_RECORD.json` gives the frozen and the released SHA-256 of each of the three files
(`X2_PREREG.sha256.frozen.txt` holds the frozen hash of the pre-registration). Every call is released
under `outputs/` (224 blind
adjudgements and 76 unguided extractions). The pre-registered outcome is *undetermined* for both
models: the blind judgements follow candidate position (Yi chose the second candidate in 87 of its 96
valid span judgements, MiniCPM the first in 77), so each model has one order of listing on the far
side of 0.50. The extraction readings are descriptive: given the definitions alone, the models
reproduce the team's span on 37 and 38 of the 48 span items and the gold's span on 3 and 2. The
models are proxies, not an independent second party. The pilot outputs under `_pilot/` were made on
documents outside the item set before the freeze and enter no reading.

**Recomputation.** `verify_readings.py` repeats the X1 derivation and recomputes every X2 reading
from the per-call records (the adjudication choice is re-derived from the raw output text, the
extraction matches from the parsed entities):

- `X1`: 72 readings (26 direction shares and verdicts on the selection set, 26 on the E9 batch,
  the self-check of the 14 printed frozen verdicts, the counts of certified configurations, the
  final configuration's and the fused deliverable's readings on the V18 batches).
- `X2`: 37 readings (18 per model and the outcome).
- Total: `418 readings checked: 397 OK, 21 noted with reason, 0 mismatched` — `ALL READINGS
  REPRODUCED` (the 21 noted readings are those of the earlier addenda; the new block adds none).

**Not recomputable without the two checkpoints and a GPU:** the X2 calls themselves. The released
per-call outputs are the record; `runs/r15/x2_run.py` re-makes them from a local Hugging Face cache
(`CARA_RELEASE` pointing at the repository root) and is not part of the CPU reproduction.


## Sixth addendum (2026-12-08) - the R16 additions (runs/r16/)

The sixteenth revision added three blocks, released under `runs/r16/`:

**A1 - bootstrap standard errors of Table 10.** The strict readings of all fourteen
configurations of the acceptance matrix (selection set, 240 documents [sic: the bootstrap resamples the 50
selection-set documents, `n_docs` = 50; label corrected in the eighth addendum]) were bootstrapped in a
single paired scheme (one resample of document ids per draw, applied to every arm; B = 2000,
seed 20261208) by `a1_selection_se.py`, which reuses this package's scoring functions and prints
a self-check: every arm's mean reproduces the acceptance record's four-decimal operand. The run
also surfaced a one-in-the-last-digit defect of the previous manuscript version: the
"Specification + demonstrations" cell printed 0.022 where the direct rounding of the unrounded
mean (0.022535) is 0.023 - the old value came from rounding the record's four-decimal operand a
second time. That cell (and its margin, -0.827) is corrected in the current text; Table S20
carries the SE column and the same correction.

Two provenance notes, added in the eighteenth revision. (i) `A1_SELECTION_SE.json` records the SHA-256 of
`verify_readings.py` as it was when the record was written (`a08d540c...`), before the `r16` block was
added to the script; the shipped script therefore carries a different hash. The record is left as
written - it is a record of its own time - and every A1 reading reproduces under the shipped script.
(ii) The console line of `runs/anchor_injection/g1_analyze_fix3.py` prints 0.915 for the exact agreement
of the two judges: the script stores the share to four decimals (0.9155) and then formats it to three, a
double rounding. The unrounded share rounds to 0.916, which is what the supplement prints and what the
`anchor_inj.judge_agreement_exact` check recomputes; the stored results are unaffected.

**E1 - a second real genre (SciERC).** The run-11 recipe (supervised LoRA adaptation of the same
annotator; gate read once on 20 hash-drawn test articles) moved to SciERC. Pre-registered before
training (`E1_PREREG.md`, pinned hash); deviations recorded (gradient checkpointing and batch
1 x 16 - memory only; script paths neutralized for release, hashes in
`E1_RELEASE_RECORD.json`). Verdict: **rejection** - all five conditions fail. The adaptation
more than doubles the unrevised arm's gate accuracy (0.082 -> 0.402, LB95 0.305) but stays far
below the floor, and the reference reading (0.267) tracks the real reading in neither direction.
The model adapter is not redistributed: the E1 readings are record-only except the reference
readings, which `verify_readings.py` recomputes from the released per-call outputs and the
constructive gold of the 20 synthetic references.

**E2 - single-candidate re-read of the X2 items.** Same 48 span items, definitions and models as
X2b; one candidate per call, plus 12 type-mismatched controls per model (108 calls per model).
Both models answer "yes" to every type-correct candidate (declared and team spans alike) and
"no" to all controls: the definitions alone do not distinguish the two spans. Pre-registered
outcome: **undetermined** (delta = 0 for both models), as reported. Fully recomputable from the
released per-call outputs (`e2_run.py --model ... --prereg-sha ...` re-makes the calls from a
local cache and is not part of the CPU reproduction).

**Recomputation.** `verify_readings.py` adds an `r16` block: the A1 bootstrap recomputed arm by
arm (means, standard errors, margin ratios and the printed-digit check), the E1 reference
readings and per-call counts recomputed from `runs/r16/outputs/` plus the constructive gold, the
E1 verdict and failing-conditions list checked against the record with the pre-registration pins
verified, and the E2 shares, deltas, outcome and pins recomputed call by call.

**Total: `486 readings checked: 465 OK, 21 noted with reason, 0 mismatched` - `ALL READINGS
REPRODUCED` (the 21 noted readings are those of the earlier addenda; the R16 block adds none).**


## Seventh addendum (2026-12-08) - the R18 additions (runs/r18/)

The eighteenth revision made four changes that touch the released record.

**Stability clause (condition (vi)).** The acceptance set gained a sixth condition, dated
2026-12-08 and marked in the article as added after every reading: a verdict is issued only where
the margin of every acceptance operand to its threshold exceeds twice that operand's bootstrap
standard error; within that band the verdict is recorded as sample-dependent and no certificate is
issued. The evaluation on the released operands was registered first (`STABILITY_PREREG.md`, pinned
hash, written before any ratio was computed and after the standard errors of Table S20 were on
record), run by `stability_eval.py` on the selection set (`runs/r16/A1_SELECTION_SE.json`), the E9
batch (`runs/E9/E9_OPERANDS.json`), the V18 batches (`runs/V18/V18_OPERANDS.json`) and the run-11
gate (`V17_VERDICT.json`), and recorded in `STABILITY.json`. Result: 12 of the 14 selection-set
rows are stable (the two hand-written rows are sample-dependent at 1.5 and 0.7; both are
rejections, so no verdict changes); 11 of the 14 E9 rows are stable - the two hand-written rows'
certifications are withheld, and the iterated-specification row is sample-dependent on its guard
operand but rejected either way; all eight V18 rows are stable; the run-11 gate reads 7.2 standard
errors above the floor. No issued certificate is affected. `STABILITY_DEVIATIONS.md` records three
deviations from the pre-registration: the V18 standard error is taken from the recorded interval
rather than re-bootstrapped (a per-document standard error is reported as a sensitivity reading);
the first run of the script, archived as `STABILITY_first_run.json` with its script, left the
original-verdict and withheld fields empty (readings identical, 311 fields compared); two
placeholder operands that carry no standard error are not evaluated.

**Pooled V18 readings.** The article's headline now reports the reading pooled over both V18
batches (100 documents): unrevised 0.633, final configuration 0.974 (lower bound 0.970), deployable
fused 0.990 (0.986); paired gains +0.342 [+0.329, +0.356] and +0.193 [+0.176, +0.211]. They are
recomputed by `v18_pooled.py` from the released per-document outputs with the released scoring
functions, with a self-check that first reproduces the batch readings of Table S48 (record
`V18_POOLED.json`). The batch readings are unchanged; the previous headline (0.633 -> 0.979, fused
0.991) was the certificate batch alone.

**Judge agreement of the validity anchor.** The article prints Cohen's kappa of the two step-zero
judges over the three verdicts the judges were asked for (0.48 on the gold items, 0.50 over all
176 items), with the two-verdict figures (0.47 and 0.50) beside them. The correction of 2026-12-07
had replaced the three-verdict figure by the two-verdict one for the gold items only; both codings
are now printed, and both are recomputed from `outputs/CONCORD/civ_validity_anchor.jsonl`.

**A printed value corrected.** The reading of run 11 with the 56 judge-rejected gold items removed
printed 0.912 in the article; the record carries 0.9129, which rounds to 0.913. The article prints
0.913, and the correction is entered in the dated list of Section S6.1.

**Recomputation.** `verify_readings.py` adds an `r18` block: every ratio of the stability record
recomputed from the released operands and compared with the record, with the printed M/SE column of
Table S20, the Stable (vi) column of Table S52 and the figures of Section S8.16 and the Table 9
note, together with the original verdicts, the withheld certifications and the pre-registration and
archive pins; the pooled V18 readings (means, lower bounds, residual ratios, guards and the paired
gains with their bootstrap intervals) recomputed from `outputs/V18/`; the two kappa codings and the
raw agreement of the validity anchor; and the run-11 transparency readings as printed against the
record.
 Main-text numbering in the current article: Table 3 = the acceptance conditions, Table 9 = the
conditions on real text, Table 10 = the verdicts of every configuration, Table 11 = the practical
guidelines.

**Total: `700 readings checked: 679 OK, 21 noted with reason, 0 mismatched` - `ALL READINGS
REPRODUCED` (the noted readings are those of the earlier addenda; the R18 block adds none).**

**Note on figure numbering (added in the release packaging of 2026-12-08, after the manuscript's
twentieth revision):** the supplementary figure numbered S4 at the time of the addenda above (the
acceptance-condition display, which duplicated Table 10 and supplementary Table S20) was removed
from the manuscript together with its script, and the supplement's figure numbering has since
shifted - the Figure S4 of the current manuscript is the baseline-composition figure, formerly S5.
Table numbers are unchanged. The readings this document verifies are unaffected.

## Eighth addendum (2026-12-09) - the release of 2026-12-09, verified as shipped

This release changes documents, removes one data file, corrects one record label and adds one
comparison script. No reading, no record value and no line of verification code changed.

**What changed.**

1. `runs/r16/e1_train.jsonl` - the SciERC training split (350 abstracts with their gold), read by
   `e1_train.py` - was removed from the release, because benchmark documents are not redistributed.
   `e1_prep.py` rebuilds it from the benchmark's own distribution; the SHA-256 of the file the
   formal run used stays recorded in `E1_DATA_MANIFEST.json`.
2. The `corpus` label of `runs/r16/A1_SELECTION_SE.json` and two labels in `a1_selection_se.py` said
   the bootstrap was run over "240 documents". It resamples the 50 selection-set documents (the
   record's `n_docs` is 50). The label is corrected in the release copies and the record carries an
   `errata` field; the sixth addendum above is marked accordingly. Every number in the record is
   unchanged, and `verify_readings.py` recomputes the standard errors from the data, not from the label.
3. `README.md` and `DATA-LICENSE.md`: the decomposition of the 68 readings of the fourth revision
   is corrected (the twelve per-call readings belong to the single-candidate re-read of Section
   S8.14, not to the SciERC adaptation); the meaning of `OK` is stated (eight transparency readings
   of run 11 are compared with their record, since no gold is released to recompute them); the
   quick-start says which steps overwrite released files and that step 2 was not executed in any
   documented clean room; the manifest command is given; the non-code run records are placed under
   CC BY 4.0; the provenance notes cover the two style modules, the duplicated items file, the
   `_pilot/` scripts and the evidence excerpts of the run-12 ledger.
4. This file: the header points to the sixth to eighth addenda, and the name of the authors'
   integration tree is replaced by `<source-tree>`.
5. `generator/compare_corpora.py` is added. It compares the released corpus files (`data/CONCORD/`)
   with a fresh run of the two generators document by document: sentences, the set of gold entities
   with their first sentence, and the set of gold relations. README's quick-start now runs it; the
   `data/` row gives the CONCORD-EN document counts (84: induction 28, selection 56); the annotation
   guidelines are placed under CC BY 4.0; the provenance notes identify `civ_d0.jsonl` as a
   byte-identical second copy of the induction-set unrevised output, and the evidence quotations of
   the run-12 ledger are described as quotations with attribution, not as material released under
   CC BY 4.0 (the benchmark's own licence is not stated in this package).
6. This addendum was corrected on the day it was written: the satisfiability row reports what the
   script prints for the two condition texts, the as-shipped paragraph says that the manifest was
   regenerated before the checks were repeated, and the sentence on the regenerated corpora reports
   the comparison that was actually made.

**As shipped.** The five checks below were run in a clean copy of the tree of this release on
2026-12-09, after this addendum had been added and the manifest regenerated with it - the manifest
check hashes this file like every other file. The same five checks had given the same readings on
the tree without this addendum. Interpreter and packages: the environment of `requirements.txt`;
CPU only; about ten seconds in total.

| Command | Result |
|---|---|
| `sha256sum -c MANIFEST.sha256` | 403 entries, 0 mismatches |
| `python verify_frozen.py` | ALL FOUR VALUES REPRODUCED (body and whole-file hashes of both frozen texts) |
| `python conditions/conditions_satisfiability.py` | exit status 0 - v1 (2026-12-02): contradictory operators reported, the documented defect; v2 corrected reissue (2026-12-03): clean |
| `python runs/real_gold/screening/verify_run11.py --selftest` | SELFTEST PASS |
| `python verify_readings.py` | `700 readings checked: 679 OK, 21 noted with reason, 0 mismatched` - `ALL READINGS REPRODUCED` |

The same clean copy also re-ran the three generators: the V18 references were byte-identical with
the released files, and `generator/compare_corpora.py` found the released CONCORD and CONCORD-EN
documents identical to the regenerated ones (280 and 84 documents: sentences, gold entity sets with
their first sentence, and gold relation sets). It rebuilt the derived artifacts of the integration
(31 of 33 arms bit-exact; the confident-learning arm differs as documented since the first addendum, and the
self-consistency arm's boundary-shift count is order-dependent as documented in the second addendum),
re-derived the records of `runs/r15/` and `runs/r18/`, and reproduced the text of all ten figure
scripts' outputs exactly.

## Ninth addendum (2026-12-09) - the R24 additions (runs/r24/)

**What was added.** The records of a cluster-robust sensitivity reading of the selection-set
standard errors (C1), run on 2026-12-09 after the twenty-fourth simulated review asked for a
reading that does not treat the 50 selection-set documents as independent although they come from
14 domains that share one template inventory:

- `runs/r24/C1_PREREG.md` (a released copy; the frozen file's hash is the pin in
  `C1_PREREG.sha256.frozen.txt`, the convention of `runs/r16/E1_PREREG.sha256.frozen.txt`, and
  `C1_RELEASE_RECORD.json` carries the frozen and the released hash and
  names the one substitution - a local interpreter path replaced by `python`),
  `c1_cluster_se.py`, `C1_CLUSTER_SE.json`, `C1_DEVIATIONS.md`;
- the pilot made before the freeze: `C1_SANDBOX_REPORT.md`, `c1_sandbox.py`,
  `sandbox/C1_SANDBOX_POOL.json` (the same script on the replication pool, which is not the
  pre-registered sample) and `sandbox/C1_SANDBOX_SYNTHETIC.json` (the three estimators on
  synthetic data with a known intra-cluster correlation).

**How the reading was produced.** `c1_cluster_se.py` re-reads the fourteen configurations of
supplementary Table S20 with the domain as the clustering unit: a CR1 sandwich standard error, a
cluster bootstrap over the 14 domains (B = 2000, seed 20261210) and a leave-one-domain-out
re-computation, each reported beside the document-level bootstrap of `runs/r16/` (same seed and
B, reproduced as a self-check gate together with the point estimates). The script was written,
piloted, and then frozen (its SHA-256 is carried by the record); the pre-registration was hashed
before any selection-set cluster-robust reading was computed, and the formal run was made once.
Result: the design effect ranges from 0.42 to 3.44 across the fourteen configurations, and no
configuration changes its condition (vi) status (supplementary Table S57 and Section S8.16).
`C1_DEVIATIONS.md` records the one deviation, which is one of wording in the pre-registration
(the status labels of rows whose margin is negative).

**Correction of one printed cell.** The R18 block compared the M/SE column of supplementary
Table S20 with a ratio formed from the record's six-decimal standard error. For the
iterated-specification row that double rounding gives 59.2, where the ratio formed from the
unrounded standard error - the value stored in the A1 record, 59.2521 - rounds to 59.3. The cell
now prints 59.3, and the R18 block compares every cell of that column with the record's ratio.
The row is a rejection far below the floor; no verdict is affected. `runs/r18/STABILITY.json` is
unchanged: its `ratio_ii` for that row (59.2491) is formed from the six-decimal standard error,
as its script defines, and differs in the second decimal of a ratio that enters no verdict.

**What `verify_readings.py` now checks (R24 block).** The pre-registration pin against the
release record, the hash of the released copy, the script hash carried by the record and the
pre-registered constants; for each of the fourteen configurations the record's point estimate,
document-level SE, CR1 SE, cluster-bootstrap SE and interval, leave-one-domain-out change and
design effect against a recomputation from the released per-document outputs (9 checks per
configuration); and the printed values of supplementary Table S57 (8 per configuration) and the
sentences of Section S8.16 (7). Total: **`953 readings checked: 932 OK, 21 noted with reason,
0 mismatched`** - `ALL READINGS REPRODUCED` (the 21 noted readings are those of the earlier
addenda; the new block adds none). The R24 block needs no GPU and no network.

**Not re-run by the verifier.** The two sandbox readings are released as records only; they can
be repeated inside a copy of the tree with `python -I runs/r24/c1_cluster_se.py --sample pool
--out <file inside the copy>` and `python runs/r24/c1_sandbox.py runs/r24 <output file>`.

**As shipped.** The five checks below were run in a clean copy of the tree of this release on
2026-12-09, with this addendum present and the manifest regenerated over it - the manifest check
hashes this file like every other file. Interpreter and packages: the environment of
`requirements.txt`; CPU only.

| Command | Result |
|---|---|
| `sha256sum -c MANIFEST.sha256` | 413 entries, 0 mismatches |
| `python verify_frozen.py` | ALL FOUR VALUES REPRODUCED (body and whole-file hashes of both frozen texts) |
| `python conditions/conditions_satisfiability.py` | exit status 0 - v1 (2026-12-02): contradictory operators reported, the documented defect; v2 corrected reissue (2026-12-03): clean |
| `python runs/real_gold/screening/verify_run11.py --selftest` | SELFTEST PASS |
| `python -I verify_readings.py` | `953 readings checked: 932 OK, 21 noted with reason, 0 mismatched` - `ALL READINGS REPRODUCED` (11 seconds; 253 of the OK lines belong to the R24 block) |

In the same clean copy `python -I runs/r24/c1_cluster_se.py --sample heldout` (no environment
variable, output written inside the copy) reproduced the released record arm for arm, and the ten
files of `runs/r24/` were byte-identical to their sources. The other steps gave the same results
as in the eighth addendum: the release surface is as listed there; `runs/r15/` and `runs/r18/`
were re-derived with the same readings; the V18 references were byte-identical with the released
files; `generator/compare_corpora.py` found the released CONCORD and CONCORD-EN documents
identical to the regenerated ones (280 and 84 documents); the derived artifacts of the integration
were rebuilt (31 of 33 arms bit-exact, the confident-learning arm and the self-consistency arm
differing as documented); and all ten figure scripts reproduced their outputs exactly.

## Tenth addendum (2026-12-09) - the ND2 additions (runs/ND2/)

**What was added.** The record of a screen for a public dataset of the target genre (requirement
prose) with extraction gold, made on 2026-12-09 after the twenty-fourth simulated review asked what
the article's readings say about real requirement prose: `SCREEN_RESULT.md`, `ND2_SCREEN_COUNTS.json`,
`nd2_screen_counts.py`, `ND2_SOURCES.json`, `build_screen_record.py` and `ND2_ACCESS_LOG.txt`.

**How the record was produced.** The decision rule was taken from the experiment plan before any
candidate was examined: a candidate is admitted only if it passes every applicable test of the
screening protocol (supplementary Section S7.1); one failed or non-established test gives NO-GO.
Sixteen candidates or candidate families were examined. Four could be obtained and were tested on
their released files by `nd2_screen_counts.py`, which writes counts only (no sentence of a third-party
dataset enters the output) together with the SHA-256 of every file it read. None of the four passes;
the twelve others were not obtainable, of another genre or without extraction gold. The screen gives
NO-GO for all of them; no transfer probe was run, and no human annotation was made. The article's
Section 5.5 states the result in one sentence and points to the record.

**What `verify_readings.py` now checks (ND2 block).** Twenty-eight checks: that the released record
is what `build_screen_record.py` composes from the two released JSON files (compared by hash); the
key counts of the record against the counts file; the headline counts of the cards and data articles
against the counts taken from the files; the hash of the counting script; the number of files read
and the number of candidates. Total: **`981 readings checked: 960 OK, 21 noted with reason,
0 mismatched`** - `ALL READINGS REPRODUCED` (the 21 noted readings are those of the earlier addenda;
the new block adds none). The ND2 block needs no GPU and no network.

**Not re-run by the verifier.** The counts themselves: the third-party files are not redistributed.
To repeat them, download the revisions named in `ND2_SOURCES.json` into the layout given in the
header of `nd2_screen_counts.py` and run `python -I nd2_screen_counts.py <download_root> <out_json>`
(the script uses the standard library only). The counts of a fresh download at the same revisions should equal
`ND2_SCREEN_COUNTS.json` input for input; the files are third-party data and should be read in the
interpreter's isolated mode, from a script kept outside their directory.

**As shipped.** The five checks below were run in a clean copy of the tree of this release on
2026-12-09, with this addendum present and the manifest regenerated over it - the manifest check
hashes this file like every other file. Interpreter and packages: the environment of
`requirements.txt`; CPU only.

| Command | Result |
|---|---|
| `sha256sum -c MANIFEST.sha256` | 419 entries, 0 mismatches |
| `python verify_frozen.py` | ALL FOUR VALUES REPRODUCED (body and whole-file hashes of both frozen texts) |
| `python conditions/conditions_satisfiability.py` | exit status 0 - v1 (2026-12-02): contradictory operators reported, the documented defect; v2 corrected reissue (2026-12-03): clean |
| `python runs/real_gold/screening/verify_run11.py --selftest` | SELFTEST PASS |
| `python -I verify_readings.py` | `981 readings checked: 960 OK, 21 noted with reason, 0 mismatched` - `ALL READINGS REPRODUCED` (12 seconds; 28 of the OK lines belong to the ND2 block) |

In the same clean copy the six files of `runs/ND2/` were byte-identical to their sources, the
released counting script hashed to the value its counts file carries, and
`python -I runs/ND2/build_screen_record.py runs/ND2/ND2_SCREEN_COUNTS.json runs/ND2/ND2_SOURCES.json <file inside the copy>`
recomposed `SCREEN_RESULT.md` character for character. The third-party files were not downloaded
into the clean copy, so the counts were not repeated there. The other steps gave the same results as
in the ninth addendum.


## Eleventh addendum (2026-12-10) - the ND1 and ND3 additions (runs/ND1 + runs/ND3)

**What was added.** Two new record directories from the experiments requested by the twenty-fourth
simulated review: runs/ND1/ (a new-domain instrument-first certificate run on port container
terminals; verdict CERTIFY; preregistration pinned before any formal document existed) and
runs/ND3/ (a sealed-reference anti-gaming test; verdict GAMING_NOT_DETECTED; preregistration
pinned before the sealed batch was generated). Both preregistrations carry their pins and PINS
files with the pipeline, generator-copy, lexicon and guideline hashes.

**What verify_readings.py now checks (ND1 + ND3 blocks).** ND1: the preregistration pin, the
pipeline presence, the frozen-spec constants (derived floor 0.75, selected arm A2), the
lexicon-check file presence, and the certificate-batch strict set-F1 of both arms (A0 and A1;
recomputed from the released annotations against the constructive gold embedded in the released
batch.jsonl). ND3: the preregistration pin, the pipeline presence, and the four site readings
(public/sealed x tuned/baseline) recomputed from the released annotations. The HacRED real-gold
readings are record-only (the gold is not redistributed; the same policy as the HacRED judge
readings of the earlier probes). Total: **1016 readings checked: 995 OK, 21 noted with reason,
0 mismatched** - ALL READINGS REPRODUCED. Both blocks need no GPU and no network.


## Twelfth addendum (2026-12-10) - the r25 additions and the corrections shipped with this release

The release of 2026-12-10 (afternoon) adds `runs/r25/` and four corrections to the previous
release's records; `verify_readings.py` gains a fifteen-check block for them (total 1016
readings = 995 OK / 21 noted / 0 mismatched).

* `runs/r25/MONOTONE_BOOTSTRAP_PREREG.md` (pinned before the run; the script re-checks the pin)
  and `MONOTONE_BOOTSTRAP.json`: document-level bootstrap intervals (B = 2000, seed 20261219,
  95 % percentile) for the monotone condition (iii') count operands on seven site/arm pairs (V18
  batches A and B, per-annotator and fused; the E9 fresh batch; the ND1 certificate batch). The
  script's self-check gate reproduces the released operand totals exactly. Every interval of
  every site lies entirely below zero. `verify_readings.py` checks the pin, the constants and
  that every interval is below zero.
* `runs/r25/PASS_RATE_INTERVAL.json` with `gate_pass_rate_interval.py`: the exact
  Clopper-Pearson interval of the gate program's pass proportion, 1/8 = [0.0032, 0.5265];
  recomputed by `verify_readings.py`.
* `runs/r25/CL_PINNED_REREAD.json` with `cl_pinned_reread.py` (run inside a copy of the tree):
  rebuilds, under the pinned scikit-learn 1.8.0, the two confident-learning arms of comparisons
  E09/E17 (0.7368 / 0.9679, matching the pinned values recorded in
  `runs/r9/R9_E1_MULTIPLICITY.json`) and rebuilds their intervals; the confident-learning rows of
  Table S12 under the same library are carried from a `verify_readings.py` run in the same tree.
  `verify_readings.py` checks the record's environment and the two means.
* `runs/ND1/rules/ND1_RULE_TABLE.json`: the lead-verb rule table of the ND1 selected
  configuration, with its counts, retention (205/205 = 1.0) and derivation date.
  `verify_readings.py` re-derives the table from the released development gold and recomputes the
  selected arm's certificate strict (0.962) from the released annotations.
* `runs/ND1/ND1_DEDUPE_BY_SCOPE.json` with `nd1_dedupe_by_scope.py`: the duplicate check of the
  three ND1 pools reported per comparison scope (against the released corpora: 0.1429 / 0.1538 /
  0.1667; against the other ND1 pools: 0.3077 / 0.3333 / 0.3333; no exact duplicates anywhere),
  with the batch manifest's sequential-scope values recorded alongside. Checked by
  `verify_readings.py`.
* Corrections to the previous release's records: `runs/ND1/ND1_DEVIATIONS.md` carries a dated
  supplement (item 6) recording that the two post-freeze pipeline corrections were made in one
  session before any certificate-batch annotation, giving the resulting pipeline hash, and
  recording one start-ordering slip that produced no annotations; `runs/ND1/logs/ND1_PROGRESS.md`
  is released (the experiment's own progress log), which carries the first preregistration pin
  time; the masked copy of `ND1_CONVENTION_STATEMENT.md` now states the signature provenance in
  the same words as the frozen original (the instruction of the data owner, filled in by the
  assistant on that instruction; deviation 4) instead of a stronger paraphrase; and
  `ND1_RELEASE_RECORD.json` / `ND3_RELEASE_RECORD.json` are now shipped, recording every
  substitution between the frozen originals and the released copies (masked statement, hygiened
  pipelines, sanitised logs, de-pathed build/pins records) - `build_release` and
  `verify_readings.py` both check every released copy's hash against its record.
* `runs/r10/R10_E7_AMENDMENT_1.md`: the dated correction of record for the survey of the cited
  studies - the full text of Ban et al. (2026) was read on 2026-12-10, the row is re-coded from
  "Neither" to "Gold comparison" and marked full-text, the survey's stale prose summaries are
  superseded by the per-work tags, and the article's counts change accordingly (printed in the
  article, not in the frozen survey files).

As-shipped note for the two releases of this date. The fifteenth release of 2026-12-10 (commit
0d23893a..., the ND1/ND3 additions of the eleventh addendum) shipped with: the manifest verified
entry by entry, verify_readings.py run clean in a private copy of the tree (1001 readings = 980
OK / 21 noted / 0 mismatched), and the anonymous repository refreshed and checked through its
API; the clean-room script was not re-run at that commit, and the shipped-state checks of the
eleventh addendum below were completed with this release instead. The sixteenth release (this
one) carries the twelfth addendum and is verified as shipped in its own release record.
