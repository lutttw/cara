# CARA: constructive-reference audit, repair and re-audit for accepting LLM annotation configurations

Release accompanying the manuscript (under double-anonymized review; no author identities are
recorded in this repository). CARA accepts or rejects an LLM annotation configuration by mixing
synthetic reference documents — whose gold is fixed at generation time — into the batch,
reconciling annotations item by item against that gold, licensing a three-layer repair from the
readings, re-auditing, and issuing a first-party, configuration-level certificate or a rejection
gated on a small real-gold calibration sample.

## Contents

| Directory | What is in it |
|---|---|
| `conditions/` | The two frozen texts of the acceptance conditions (v1, 2026-12-02; corrected reissue v2, 2026-12-03), and a mechanical satisfiability check. |
| `generator/` | The template–slot generators of the two synthetic corpora (CONCORD, Chinese, 280 documents over 14 civilian service domains, seed 20261129; CONCORD-EN, English), their vocabularies, and the seed-20261207 copy used for the fresh-reference confirmation run V18, and `compare_corpora.py`, which compares the released corpus files with a fresh run of the two generators document by document. |
| `guidelines/` | Every annotation guideline used on the synthetic corpora: the definitions-only D0 (`g_b0.md`), the hand-written-example variant (`g_b6.md`), and all `g_civ_*` variants (gold demonstrations, dose arms, min-overlap, bootstrap, seeds 2–3, cross-lingual, optimiser-written specifications, distilled rules). |
| `scoring/` | The complete scoring pipeline: normalisation, strict/loose set-F1 scoring, reconciliation, acceptance-condition evaluation, and the annotation runner (greedy decoding, compact line protocol), plus the modules they import (label models, detection decomposition, repair comparison, the validation rule, confident-learning baseline), the two release CLIs `apply_validation_rule.py` (materialises the post-rule outputs) and `fuse_mv.py` (majority-vote fusion), and `analyze_civ_pool.py`, which recomputes the pool-confirmation readings behind the two replication differences of Section 5.4 / S8.5. `scoring/README.md` states every scoring convention with the implementing function and a worked command; `scoring/RELEASE_NOTES_MODULES.md` documents how each module entered the release (source and release-copy SHA-256, exact edits — path handling only). |
| `data/` | The released corpora: CONCORD induction (50), selection (50), replication pool (180), CONCORD-EN induction + selection (84 documents: induction 28, selection 56), the V18 fresh references (documents, gold, and the 280-document set with its deduplication report), and the fresh-matrix run's released operands (`data/E9/`: the 50-document fresh batch with its constructive gold, the 280-document fresh set `e9_docs_all_280.jsonl`, and the seed-20261208 generator's `documents.jsonl` / `gold.jsonl`; the generator copy itself is not part of the
release, its hash being pinned in `E9_FROZEN_SPEC.json`). All synthetic; gold fixed at generation. |
| `outputs/` | The annotation outputs of every released configuration on the synthetic corpora (`outputs/CONCORD`), the V18 confirmation-run outputs (`outputs/V18`), the seven per-configuration annotation files of the fresh-matrix run (`outputs/E9/e9_ann_<key>.jsonl`, 200 rows each = 4 models x 50 documents), six derived files produced by the released scoring code from those raw outputs (the post-rule `*_rules.jsonl` and fused `*_fused.jsonl` files of the deployable configuration), and the per-item decisions of the demonstration-judge detector row (`outputs/CONCORD/P19_JUDGE_DETECTOR.jsonl`; the selection-set and pool records of the authors' decision file — see Provenance notes). Since the second revision of 2026-12-07 the raw annotation outputs of the strong-model arms on the selection set are released as well (`outputs/CONCORD/api_*_civ.jsonl`, fifteen files: thirteen single-pass arms of the two provider models, the five-sample self-consistency arm and the adjudicated arm), together with the annotation outputs of the two transfer batches (`outputs/SCIERC/`, `outputs/HACRED/`: three guideline variants each — definitions-only, hand-written examples, gold demonstrations — over the mixed 60-document batches, four annotator models x 60 documents = 240 rows per file; the rows carry the document id, the extracted entities and relations and a 200-character tail of the model's raw output, not the benchmark text). |
| `runs/` | Run records: CONCORD verdict and operand files (including the consolidated detector record `DETECTOR_STRICT_RECOMPUTE.json`, which holds every detector reading the article prints on the post-erratum basis, and the three superseded legacy records labelled as such in place); the real-gold program (pathology runs 1–5, screening V12–V17 up to the CoNLL-2003 certificate — including the per-document gate predictions of run 11 with `verify_run11.py` and its README in `runs/real_gold/screening/`); the round-9 re-analyses (multiplicity, chance-corrected agreement, threshold sensitivity) and the round-10 analysis records (`runs/r10/`); the V18 confirmation run with its single erratum (numbered 2 in the authors' internal numbering; no erratum 1 is released); the fresh-matrix run E9 (`runs/E9/`: pre-registration, frozen specification, signed convention statement, the smoke-resume erratum, batch manifest, deduplication report, dry-run report, access and run logs, operands and verdict); and `runs/E9/scoring_at_freeze/`, whose six scoring files are preserved byte-for-byte as they were when the specification of the fresh-matrix run was frozen, so the pins in `runs/E9/E9_FROZEN_SPEC.json` verify directly against them; the validity-anchor injection analysis (`runs/anchor_injection/`: pre-registration, items, the two judges' per-item verdicts, operands, readings, access log, errata and the analysis code); and the SciERC correlation interval (`runs/r12/G2_SCIERC_PEARSON.json`; the cross-language control is recomputed by `verify_readings.py`); the records of the fourth and fifth revisions, also of 2026-12-08 (`runs/r16/`: the bootstrap standard errors and margin-over-standard-error ratios of the acceptance matrix with `a1_selection_se.py`, the supervised SciERC adaptation `E1_*` and the single-candidate re-read `E2_*`; `runs/r18/`: the stability-clause evaluation of condition (vi) with its pre-registration and both record versions, and the V18 readings pooled over both batches with `v18_pooled.py` — see the section below); and the records of the third revision, of 2026-12-08 (`runs/r15/`: `x1_frozen_derive.py` and `X1_FROZENSET_DERIVED.json`, the verdicts of the analysis-plan condition set on the fresh references, derived from operands already in the release; and the model-proxy check of the alternative convention --- `X2_PREREG.md` with its hash pin, the prompts, the 56 items, the runner and the analyser, the per-call outputs of the two local models under `outputs/`, `X2_OPERANDS.json`, `X2_VERDICT.json`, the access log, and the pilot outputs under `_pilot/`, which enter no reading), and the records of the sixth revision, of 2026-12-09 (`runs/r24/`: the cluster-robust sensitivity of the selection-set standard errors — `C1_CLUSTER_SE.json` with `c1_cluster_se.py`, its pre-registration and its sandbox records), and the record of the screen of public datasets of the target genre (`runs/ND2/`, of 2026-12-09), the new-domain certificate run and the sealed-reference anti-gaming test (`runs/ND1/`, `runs/ND3/`, of 2026-12-09/10), and the additions of 2026-12-10 (`runs/r25/` with the pinned-environment re-reads and the bootstrap intervals; `runs/r10/R10_E7_AMENDMENT_1.md`, the dated correction of record for the survey of the cited studies). |
| `figures/` | The figure-generation scripts (one runnable variant per figure of the article; `figures/README.md` maps each script to its figure, its inputs and its command), the shared style module, and the snapshot data the scripts read. Outputs are written to `figures/out/` on demand. |

Repository root: `verify_frozen.py`, `verify_readings.py` (recomputes the printed aggregate
readings), `VERIFY.md` (the clean-room verification record these claims are taken from), and
`requirements.txt` (the environment the recomputation was run with).

## Verifying the frozen conditions

```bash
sha256sum -c MANIFEST.sha256         # every entry OK: the tree as shipped
python verify_frozen.py               # reproduces the two body hashes and the two whole-file hashes
python conditions/conditions_satisfiability.py
```

`conditions_satisfiability.py` is a mandatory gate before any frozen text is archived: a text
that fails it is not frozen. (The first archived text, of 2026-12-02, failed it and was reissued
corrected on 2026-12-03; Section S6.1 of the supplement records the erratum.)

## Verifying the aggregate readings

```bash
python verify_readings.py             # recomputes the printed readings and compares them
```

`verify_readings.py` recomputes the 1016 aggregate readings of the article and its supplement that
are recomputable from `data/` + `outputs/` + `runs/` with `scoring/` (CPU only, no GPU, no
network) and prints `ALL READINGS REPRODUCED` when every hard check matches the printed value
(the 74 aggregate readings verified in the clean-room record, the 140 readings of the
detector comparison added with the 2026-12-05 detector erratum (Table S11, Table S12, Table S37,
the Fig. 2 detection panels and the Section-5.1 sentences), the 74 readings added in the first
revision of 2026-12-07: every printed reading of the cross-language table (Table S15, the "+0.62"
of Section 5.4 and the imported-layer control), the validity-anchor injection analysis of Section
S8.13, and the sample size and bootstrap interval of the SciERC correlation; and the 21 readings
added in the second revision of 2026-12-07: the thirteen strong-model arm readings, recomputed
from the raw outputs released with them, and the self-consistency arm of the 7B–8B team; and the
109 readings added in the third revision of 2026-12-08: the direction shares and verdicts of the
analysis-plan condition set on the E9 batch and on the two V18 batches (Table S53, Section S8.12),
and the readings of the model-proxy check of the alternative convention (Table S55, Section S8.14);
the 68 readings added in the fourth revision of 2026-12-08: the bootstrap standard errors of the
selection-set acceptance matrix with each row's margin over its standard error (Table S20; 44),
the reference and gate readings of the SciERC adaptation (Section S8.15; 12) and the per-call
readings of the single-candidate re-read (Section S8.14; 12); and the 214 readings added in the fifth revision of 2026-12-08: the row-by-row evaluation
of the stability clause, condition (vi), on the released operands (Section S8.16; 161), the
readings pooled over the two confirmation batches (Table S48; 35), the judge agreement of step
zero under the two- and three-verdict codings (10) and the transparency readings of run 11
(Table S36; 8)). The few
readings that the pinned
environment cannot reproduce exactly — the confident-learning rows, whose out-of-fold
probabilities shift across scikit-learn versions, three printed cells that are double
roundings of stored 4-decimal values, and one count of the self-consistency row whose split
between two deviation categories depends on the order in which the matcher visits the items —
are listed by the script as `NOTED` with their reason
instead of failing the run. In the released environment the final lines are
`1016 readings checked: 995 OK, 21 noted with reason, 0 mismatched` followed by
`ALL READINGS REPRODUCED`. `OK` covers recomputation from the released records and, for the eight
transparency readings of run 11 (Table S36), which have no gold to recompute against, printed-versus-record
equality (VERIFY.md, seventh addendum). `VERIFY.md`
documents the clean-room verification this claim is taken from: the commands run, the two driver
records regenerated, and the honest limitations summarised below.

## Reproducing the main readings

```bash
# 1. regenerate the synthetic corpora (280 + 84 documents, with constructive gold) and compare them with the released files
python generator/gen_documents_civilian.py
python generator/gen_documents_en.py
python generator/compare_corpora.py .         # CORPUS COMPARISON PASS: 280 + 84 documents identical
# 2. annotate with the local open-weight team (one 24 GB GPU; greedy decoding)
python scoring/run_variants.py annotate --guide guidelines/g_b0.md      # unrevised
python scoring/run_variants.py annotate --guide guidelines/g_civ_rand.md  # final configuration
# 3. score and evaluate the acceptance conditions
python scoring/apply_validation_rule.py       # regenerates the shipped *_rules.jsonl (overwrites released files)
python scoring/fuse_mv.py                     # regenerates the shipped *_fused.jsonl (overwrites released files)
python scoring/final_eval_civ.py              # runs/CONCORD/FINAL_CIV.json (overwrites the released record)
python scoring/compute_acceptance_matrix.py   # CIV_ACCEPTANCE.json + CIV_RELATION.json (overwrites)
```

Step 3 overwrites released, hash-pinned artifacts: run it on a copy of the tree. Step 2 needs
the four local models and a GPU and was not executed in the documented clean rooms (VERIFY.md); its
command line is the runner's documented interface, not one the clean rooms verified.

What is and is not recomputable (the full statement is `VERIFY.md`):

* Every reading listed in `VERIFY.md` — the synthetic-corpus readings, the deviation
  decompositions, the V18 fresh-reference confirmation run, the validity-anchor endorsement
  counts, the printed detector comparison (Table S11, Table S12, Table S37, the Fig. 2
  detection panels, the Section-5.1 sentences), the cross-language table, the validity-anchor
  injection analysis, the SciERC correlation interval, the strong-model arms, the stability
  clause (vi) on the released operands, the pooled V18 readings, the two codings of the
  validity anchor's judge agreement and the cluster-robust standard errors of the selection set —
  is recomputable
  from `data/` + `outputs/` with `scoring/` on CPU (`python verify_readings.py`: 1016 readings
  checked, 995 OK, 21 noted with reason, 0 mismatched). The consolidated
  post-erratum detector record is `runs/CONCORD/DETECTOR_STRICT_RECOMPUTE.json`.
* Regenerating `outputs/` (the annotations themselves) needs the four local 7B–8B models and a
  GPU; annotation is not part of the CPU reproduction.
* The strong-model arms were run through provider APIs, so the calls themselves cannot be
  re-made from this repository. Their raw annotation outputs on the selection set are released
  (`outputs/CONCORD/api_*_civ.jsonl`, fifteen files), and `verify_readings.py` recomputes the
  thirteen single-pass arm readings from them: the twelve strong-model cells of the three-lineage
  matrix (Table S4: six guideline layers by two provider models) and the self-refinement row of
  Table S17. The five-sample self-consistency row and the adjudicated row of Table S17 are not
  among the script's checks; `scoring/final_eval_civ.py` scores them from the same released files
  when `runs/CONCORD/FINAL_CIV.json` is regenerated (the released scorer has no GLM-4.6 arms).
  One printed count is order-dependent: the boundary-shift count of the 7B–8B team's
  self-consistency row in Table S17 reads 222–225 in different interpreter processes (released
  record 223), because the majority-vote items enter the greedy matcher in set order; the
  spurious and omission totals and every F1, interval and paired difference of that row are
  unchanged. `verify_readings.py` lists that count as `NOTED` with this reason.
  The SciERC and HacRED transfer readings of Section 5.4 are not recomputable from the release: the
  annotation outputs behind them are released (`outputs/SCIERC/`, `outputs/HACRED/`), but scoring
  them requires the benchmarks' gold, which is not redistributed.
* The readings of the real-gold program other than run 11 (runs 1--10; Tables S31--S35 and S41 of the
  supplement) are record-only: their predictions and the benchmarks' gold are not redistributed, and they
  are not among the 1016 readings `verify_readings.py` checks; run 11's gate column is checked against the
  reader's own copy of the benchmark (next section) and its eight transparency readings against the record.
* The counts of the screen of public datasets (`runs/ND2/ND2_SCREEN_COUNTS.json`) are record-only:
  the third-party files they were taken from are not redistributed. What `verify_readings.py`
  checks is that the released record is what its generator composes from the two released JSON
  files, that its key counts equal the counts file, that the headline counts of the data articles
  equal the counts taken from the files, and the hash of the counting script. To repeat the counts,
  download the revisions named in `ND2_SOURCES.json` into the layout given in the header of
  `nd2_screen_counts.py` and run it.
* The readings of the analysis-plan condition set on the fresh references (Table S53, Section S8.12)
  are derived from operands already in the release (`runs/CONCORD/CIV_ACCEPTANCE.json`,
  `runs/E9/E9_OPERANDS.json`, `runs/V18/V18_OPERANDS.json`): `runs/r15/x1_frozen_derive.py`
  reproduces `runs/r15/X1_FROZENSET_DERIVED.json`, and `verify_readings.py` repeats the derivation.
* The readings of the model-proxy check of the alternative convention (Table S55, Section S8.14) are
  recomputed by `verify_readings.py` from the per-call records in `runs/r15/outputs/`. The calls
  themselves were made with two public instruction-tuned checkpoints that play no other role in the
  article (Yi-1.5-9B-Chat and MiniCPM4-8B; greedy decoding, bf16) and are not redistributed;
  `runs/r15/x2_run.py` re-makes them from a local Hugging Face cache and a GPU when `CARA_RELEASE`
  points at the repository root, and `runs/r15/x2_analyze.py` recomputes the operands and the
  pre-registered verdict from the outputs.

Model checkpoints are the Hugging Face snapshots listed in the paper (Qwen2.5-7B-Instruct,
Qwen3-8B, Llama-3.1-8B-Instruct, Falcon3-7B-Instruct); decoding is greedy, seed 0, 900 new
tokens, the compact one-record-per-line protocol. The model-proxy check of the third revision used
two further public checkpoints (Yi-1.5-9B-Chat and MiniCPM4-8B; greedy decoding, bf16); they play no
other role in the article.

## Verifying run 11 (the CoNLL-2003 certificate)

```bash
python runs/real_gold/screening/verify_run11.py --selftest     # no data needed
python runs/real_gold/screening/verify_run11.py --eng_testb /path/to/eng.testb
```

`runs/real_gold/screening/` ships the per-document gate predictions of run 11 (300 records:
100 gate articles x 3 arms, predicted entity spans only) with the scoring order in
`V17_GATE_SPLIT_RELEASE.json`. The benchmark itself is not redistributed: the script reads your
own `eng.testb` copy and prints `TABLE 9 REPRODUCED` when the four printed values of the
paper's Table 9 gate column agree at the printed precision.

## The fresh-matrix run (E9)

`runs/E9/` holds the records of the fresh-matrix prospective replication: the paper's entire
configuration-acceptance matrix (the 14 configurations of supplementary Table S20) re-evaluated
line by line on freshly generated synthetic references — a new batch of 50 documents
(`data/E9/e9_batch.jsonl`, seed 20261208, deduplicated against every document the configuration
had seen) — under the frozen acceptance conditions, judged prospectively and compared line by
line with the retrospective verdicts of the selection set. The pre-registration
(`E9_PREREG.md`, pinned by `E9_PREREG.sha256`), the signed convention statement and the verdict
(`E9_VERDICT.json`) ship byte-for-byte as signed and frozen. The frozen specification
(`E9_FROZEN_SPEC.json`) is released as the authors' original with local paths rewritten —
the `spec_sha256` recorded in `E9_VERDICT.json` is the hash of that original file — and the six
scoring files preserved under `runs/E9/scoring_at_freeze/` are the exact scoring code the
specification pins, byte-for-byte, so its pins verify directly against them. The
seven per-configuration annotation outputs are under `outputs/E9/`; truncation counts, per-row
retrospective and prospective operands, the borderline classification and the pre-registered
disagreement policy are recorded in `E9_OPERANDS.json`, and the verdict's line-by-line
comparisons (including the rows where the prospective and retrospective verdicts disagree, with
their full operands) are in `E9_VERDICT.json`. The smoke-resume defect found before any
annotation and its out-of-pipeline fix are recorded in `E9_ERRATUM_1_smoke_resume_key.md`, and
the pre-registration dry run is documented in `E9_DRYRUN_REPORT.md`. The fourteen prospective strict readings of
Table S52 are record-sourced (`E9_OPERANDS.json`, `E9_VERDICT.json`): `verify_readings.py` checks their derived
quantities (the direction shares of Table S53 and the stability ratios of condition (vi)), not these strict
values, which the released scoring code recomputes from `outputs/E9/` and `data/E9/`.

## The validity-anchor injection analysis (Section S8.13)

`runs/anchor_injection/` holds the operating characteristic of step zero's validity anchor — the
two judge models that screen the constructive gold. The original anchor run recorded only that
the judges separate gold from plausible non-gold items weakly; this analysis measures what the
screen does catch. The pre-registered design (`G1_PREREG.md`; the hash recorded for it is that
of the authors' original, see `G1_RELEASE_RECORD.json`) re-judges, with the judges' original
prompts and call parameters, the original 176 anchor items (120 constructive-gold items and 56
high-agreement non-gold control items) together with 120 injected defects derived from the gold
items — 40 type-swapped items, 40 one-character boundary shifts and 40 fabricated spans —
mechanically constructed with a fixed seed (`g1_build_items.py`; items in `g1_items.jsonl`).
Every per-item verdict of both judges is in `g1_judge.jsonl`; `G1_OPERANDS.json` and
`G1_READINGS.json` hold the counts, the readings and their intervals, which
`python verify_readings.py` recomputes. `G1_ERRATA.md` records the two item builds made before
the freeze, the model names the providers reported serving, and three one-line defects of the
frozen analysis script (each met before any output was written; the readings come from
`g1_analyze_fix3.py`), together with a release note naming the files of the authors' working
tree that are not part of the release (the report, which duplicates the readings file, and the
two intermediate one-line fixes). No gate is attached to any reading. `g1_run.py` reads its API
keys from environment variables; no key is part of this repository. `runs/r12/` holds one
recomputation of the same revision, the sample size and bootstrap interval of the SciERC
correlation (`G2_SCIERC_PEARSON.json`); the cross-language control of the same revision is
recomputed by `verify_readings.py` and has no separate record.

## Records of the fourth and fifth revisions (2026-12-08)

`runs/r16/` holds the records of the fourth revision. `A1_SELECTION_SE.json` with
`a1_selection_se.py` bootstraps the strict readings of all fourteen configurations of the
acceptance matrix in one paired scheme over the 50 selection-set documents (B = 2000, seed 20261208)
and derives each row's
margin over its standard error — the SE and M/SE columns of supplementary Table S20 and the
operands of condition (vi). `E1_*` records the supervised adaptation of the run-11 recipe to
SciERC (pre-registration with its pinned hash, runner and scorer scripts, data manifest, the
20-article gate split, the constructive-gold references `e1_refs.jsonl`, every per-call
output, operands, verdict, access log, release record and training log; the model adapter is
not redistributed, and neither is the SciERC training split: `e1_prep.py` rebuilds `e1_train.jsonl`
from the benchmark's own distribution, and the SHA-256 of the file it produced is recorded in
`E1_DATA_MANIFEST.json`). `E2_*` records the single-candidate re-read of the X2 items (the 48
span items of `e2_items.json`, 108 calls per model with their outputs, verdict and access log).

`runs/r18/` holds the records of the fifth revision: the evaluation of the stability clause,
condition (vi), on the released operands (`STABILITY_PREREG.md` with its pinned hash written
before any ratio was computed, `stability_eval.py` with its archived first version,
`STABILITY.json` and the archived first run, `STABILITY_DEVIATIONS.md`), and the V18 readings
pooled over both batches (`v18_pooled.py`, `V18_POOLED.json`). Both blocks are recomputed by
`verify_readings.py`; the clean-room runs are documented in the sixth and seventh addenda of
`VERIFY.md`.

## Records of the sixth revision (2026-12-09)

`runs/r24/` holds the records of the sixth revision. `C1_CLUSTER_SE.json` with
`c1_cluster_se.py` re-reads the standard errors of supplementary Table S20's SE and M/SE columns
with the domain as the clustering unit — a CR1 sandwich standard error, a cluster bootstrap over
the 14 domains (B = 2000, seed 20261210) and a leave-one-domain-out re-computation — as a
sensitivity reading of the document-level bootstrap of `runs/r16/` (supplementary Table S57;
Section S8.16). No configuration changes its condition (vi) status. The pre-registration
(`C1_PREREG.md`) was written and hashed before any selection-set cluster-robust reading was
computed; it is released as a copy with one recorded substitution of a local interpreter path
(`C1_RELEASE_RECORD.json` carries the frozen and the released hash). `C1_SANDBOX_REPORT.md`,
`c1_sandbox.py` and the two files under `sandbox/` record the pilot runs made before the freeze:
the same script on the replication pool and a check of the three estimators on synthetic data
with a known intra-cluster correlation. `C1_DEVIATIONS.md` records the one deviation, of
wording. The same revision corrects one printed cell of supplementary Table S20: the M/SE of
the iterated-specification row printed 59.2, a double rounding through the six-decimal standard
error of the record, and now prints 59.3, the direct rounding of the record's own ratio. The
block is recomputed by `verify_readings.py` (ninth addendum of `VERIFY.md`).

## Screen of public datasets of the target genre (runs/ND2/, 2026-12-09)

The article's real-text exercises run on public benchmarks outside the genre the system is
built for, and its limitations say so. `runs/ND2/` records a screen for a public dataset **of the
genre** (requirement prose) **with extraction gold** that could carry a transfer probe of the kind
the article runs on SciERC and HacRED. `SCREEN_RESULT.md` is the record: the twelve screening
tests of supplementary Section S7.1 as they were read for third-party span gold, the readings taken
on the four candidates that could be obtained, and the candidates that were not obtained or were
excluded before download. No candidate passes every applicable test: the screen gives NO-GO for
all of them and no probe was run. The two nearest misses are named in the record --- a corpus of
building-regulation rule sentences with entity and relation gold (fails the unit-density test on
about half of its documents, has no normalisation codebook for its comparison values, and ships
two independently made splits), and a corpus of manufacturing requirement specifications whose
text is generated by language models from three baseline specifications.

`ND2_SCREEN_COUNTS.json` holds the counts computed by `nd2_screen_counts.py` from the downloaded
files and the SHA-256 of every file read; `ND2_SOURCES.json` holds the facts read from dataset
cards, data articles and index records, each with its locator, and the search log;
`build_screen_record.py` composes the record from the two JSON files (no number is typed into the
text) and checks that the headline counts of the articles and cards equal the counts taken from
the files; `ND2_ACCESS_LOG.txt` lists every read. No third-party file is redistributed.
`verify_readings.py` recomposes the record and checks its key counts (tenth addendum of
`VERIFY.md`).

## The new-domain and sealed-reference runs, and the additions of 2026-12-10

`runs/ND1/` holds the new-domain certificate run (port container terminals; verdict CERTIFY): the
preregistration pinned before any formal document existed (`prereg/`), the zero-overlap lexicon
check, the three document pools with their constructive gold, every annotation of the development
and certificate batches, the step-zero anchor items and the two judges' per-item verdicts, the
operands, threshold derivation, frozen specification, deviations and verdict, the lead-verb rule
table of the selected configuration (`rules/`), the by-scope duplicate check
(`ND1_DEDUPE_BY_SCOPE.json`), the experiment's own progress log (`logs/ND1_PROGRESS.md`, which
carries the first preregistration pin time), and the release record `ND1_RELEASE_RECORD.json`,
which lists every substitution between the frozen originals and the released copies (the masked
signature line of the convention statement, the repository-relative path handling of the
pipeline, the sanitised logs, the de-pathed build and pins records) with both hashes; the
selected arm's certificate strict reading is recomputed by `verify_readings.py` from the released
annotations and the re-derived rule.

`runs/ND3/` holds the sealed-reference anti-gaming test (verdict GAMING_NOT_DETECTED): the
pinned preregistration, the public and sealed arms' every annotation, the optimiser log and all
candidate guidelines, the sealed pool and the sealed batch (whose seed is withheld; its hash is
in `ND3_BATCH_MANIFEST.json`), operands, verdict, deviations, and the release record with the
same per-substitution hashes. The HacRED gold is not redistributed; the real-gold readings are
record-only.

`runs/r25/` holds the additions of 2026-12-10 described in the twelfth addendum of `VERIFY.md`:
the pinned-environment re-read of the confident-learning comparisons E09/E17 with their rebuilt
intervals, the bootstrap intervals of the monotone condition's count operands (pre-registration
pinned before the run; every interval below zero), and the exact interval of the gate pass rate.
`runs/r10/R10_E7_AMENDMENT_1.md` is the dated correction of record for the survey of the cited
studies (the frozen survey files are unchanged).

## The live Chinese exercises of the TALLIP revision (2026-12-12)

`runs/ND4/` holds the live run of the condition-(v) gate on the 40 HacRED documents (the transfer
probe's outputs re-read with the probe's own scoring functions; record-only — the HacRED gold is
not redistributed): the pinned preregistration, the analysis script, the twelve configurations'
readings and verdicts (12/12 rejected, lower bounds 0.294–0.593) and the reading of the record.
`runs/RES1/` holds the gold-free live gate on the ChineseResume dev split: the guideline with
two gold demonstrations, the four-model team's annotations, the fused reading (0.775, bound
0.714, rejected), the gate sample, and the released dev documents (`data/resume_dev.jsonl`, the
public ResumeNER benchmark). `runs/RES2/` holds the supervised live gate on the ChineseResume
test split: the LoRA training and inference scripts (the 324 MB adapter is not redistributed;
the training script reproduces it), the pre-registered 100-document gate sample with the adapted
annotator's annotations, and the pass (0.9434, bound 0.9137). Each directory carries a
`RELEASE_RECORD.json` listing every rewritten file with both hashes; the scripts are released
with path handling only, and the frozen hashes in their preregistration pins refer to the
authors' originals.

## Regenerating the figures

Each figure of the article is produced by one script in `figures/`, drawn at final printed size
(matplotlib, CPU, no network). Running a script writes PDF/PNG/SVG/EPS into `figures/out/`:

```bash
python figures/ef_pipeline.py         # article Figure 1
```

`figures/README.md` lists the full script → figure map with the exact command and inputs of each
script. Every record the scripts read ships under `runs/CONCORD/` (five of them — the phenomenon,
detection-matrix, detection-extra, seeds and pool-baseline records — were added for this
release; see the provenance note on `POOL_BASELINES.json`).

## Provenance notes

* Released copies of the source records contain exactly the comparisons reported in the
  article, with these exceptions: the three superseded legacy records named below, which are
  labelled as such in place (`superseded_by` / `basis`); the consolidated detector record
  `runs/CONCORD/DETECTOR_STRICT_RECOMPUTE.json`, assembled from the stored recomputation
  artifacts of the 2026-12-05 erratum; and the released judge-decision file
  `outputs/CONCORD/P19_JUDGE_DETECTOR.jsonl`, which is the selection-set and pool part of the
  authors' per-candidate decision file.
* No human annotation enters the reported experiments; the released records contain no personal
  data. Benchmark documents (TCGA reports, Kleister-NDA and CUAD contracts, CoNLL-2003 articles,
  HacRED and SciERC texts) are **not** redistributed; `runs/` contains our own verdicts,
  specifications, aggregates and access logs only.
* Access logs record every read of held-out gold with a timestamp and a purpose. Released copies
  of the records differ from the working records only by the following declared edits, none of
  which touches any hash, count or reading:
  - user names occurring in interpreter or process paths are masked as `local-user`;
  - in `runs/V18/V18_ACCESS_LOG.txt`, the `nvidia-smi` process listing is replaced by a single
    line `[process listing redacted: N lines]` (timestamps and every other line are kept), and
    interpreter/environment paths inside the V18 and E9 logs are replaced by `<python-env>/…`;
  - the released copy of `runs/E9/E9_DRYRUN_REPORT.md` names the interpreter environment
    neutrally ("本机 Python 环境", the local Python environment) instead of the authors' local
    environment name (one occurrence);
  - local absolute paths and internal working-directory and tree names recorded anywhere in the
    release — as local paths, relative references, or bare prose mentions — are replaced by
    neutral placeholders that keep the file name (`<source-results>/…`, `<workdir>/…`,
    `<scratch>/…`, `<source-tree>/…`, `<evidence-tree>/…`, `<cache>/hf_cache…`); paths to files
    that are themselves in this repository are given repository-relative;
  - the leading docstrings of the two generator scripts are neutral release descriptions (the
    first line keeps the lexicon file, seed, id prefix and output location; the code below the
    docstring is unchanged except that the V18 copy's two hard-coded local paths are
    repository-relative);
  - the released copy of `runs/V18/V18_CONVENTION_STATEMENT.md` omits one bullet of the owner
    declaration that refers to material not reported in the article (a marker line notes the
    omission); the hash recorded for the signed statement — in its signing log and in
    `V18_FROZEN_SPEC.json` — is the hash of the signed original, not of the released copy.
  Timestamps, counts and every recorded hash are unchanged, and the `*.sha256` files under
  `runs/` verify against the released files they pin.
* Released copies that differ from the authors' originals beyond those log edits, and why:
  - `scoring/` contains release copies of nine previously private modules and portable copies of
    two released scripts; the computational logic is unchanged and the only edits are path
    handling. `scoring/RELEASE_NOTES_MODULES.md` lists, per file, the source and release-copy
    SHA-256 and the exact edited lines.
  - The six derived `*_rules.jsonl` / `*_fused.jsonl` files under `outputs/` and the three
    records `runs/CONCORD/APPLY_VALIDATION_RULE_RECORD.json`, `FUSED_ROW_OPERANDS.json` and
    `CIV_RELATION.json` were produced by the released scoring code from the released raw
    outputs; they ship as hash-verified artifacts and can be regenerated with
    `python scoring/apply_validation_rule.py` and `python scoring/fuse_mv.py`.
  - `verify_readings.py` embeds the corrected printed value of one Table S48 reading (batch-A
    fused, unrevised arm: 0.795; the exact value is 0.79549, an earlier manuscript draft printed
    0.796 — a rounding slip corrected in the manuscript), and was extended with the readings of
    the detector comparison (Table S11, Table S12, Table S37, the Fig. 2 detection panels and
    the Section-5.1 sentences), recomputed on the strict-match wrongness rule with the released
    scoring code at the recorded operating points. The confident-learning rows are not exactly
    reproducible under the pinned scikit-learn (their out-of-fold probabilities shift across
    versions, the same documented cause as the `cl` arm of `FINAL_CIV.json`), three printed
    cells are double roundings of stored 4-decimal values, and one printed count (the
    boundary-shift count of the self-consistency row of Table S17) is order-dependent between
    interpreter processes; the script lists these as `NOTED`
    with their reason instead of failing. `VERIFY.md` records the correction and the extension.
  - The release copies of the superseded legacy records `runs/CONCORD/CIV_DET_MATRIX.json`,
    `CIV_DETECT_EXTRA.json` and `P19_JUDGE_EVAL.json` carry an in-place `superseded_by` /
    `basis` label stating that they hold the pre-2026-12-05 readings (the 195-shared-occurrence
    era on the selection set) and pointing at `runs/CONCORD/DETECTOR_STRICT_RECOMPUTE.json`
    and the figure snapshots, which hold the printed post-erratum values. Their values are
    unchanged.
  - `runs/CONCORD/DETECTOR_STRICT_RECOMPUTE.json` is a consolidated record of every detector
    reading the article and its supplement print on the post-erratum basis, assembled from the
    erratum's stored recomputation artifacts and the released figure snapshots; it embeds 170
    printed-vs-record equality checks parsed from the manuscript's tables and text, all of
    which hold at the printed precision. Nothing was recomputed for it.
  - The released copy of the demonstration judge's per-item decision file,
    `outputs/CONCORD/P19_JUDGE_DETECTOR.jsonl`, contains the selection-set records (50) and
    replication-pool records (180) of the authors' file, line-for-line identical. The HacRED
    records (whose candidates anchor in real benchmark documents, like the HacRED annotation
    outputs, which are not released) and the records of the corpus withdrawn before submission
    are not part of this release. The HacRED judge row of Table S37 is therefore reproduced
    against the released record `runs/CONCORD/P19_JUDGE_EVAL.json` rather than recomputed.
  - The release copy of `runs/real_gold/screening/V17_HELD_ACCESS_LOG.txt` carries one appended
    line dated 2026-12-06, recording the single verification read of the gate gold made while
    preparing the run-11 release (the archived original of that log is untouched).
  - One pool-baseline record of the authors' workspace is released under the neutral name
    `runs/CONCORD/POOL_BASELINES.json` (it backs panel a of supplementary Figure S2).
  - The release copies of the records added in this revision, `runs/r10/R10_E5_RESIDUAL.json` and
    `R10_E6_CONVENTION_OPERANDS.json`, omit one hash-pinned input entry that points at an
    internal control-set key file which is not part of this release (a reader could not resolve
    the reference); each record instead states the control-set rule in its task description,
    and that rule reproduces the authors' control set exactly. E5's two bookkeeping fields
    recording the comparison against that file are renamed accordingly (`control_set_items`,
    `control_set_match`), values unchanged.
  - Three hash-pinned records of the fresh-matrix run — `runs/E9/E9_PREREG.md`,
    `E9_CONVENTION_STATEMENT_SIGNED.md` and `E9_VERDICT.json` — contain no local paths and are
    released byte-for-byte identical to the signed and frozen originals. The released copy of
    `runs/E9/E9_FROZEN_SPEC.json` is the authors' original with its local absolute paths and
    working-directory names rewritten to the neutral placeholders used everywhere else in this
    release (only path strings differ; the released copy contains no local path and no internal
    directory name). As with the other pinned records, the hashes recorded inside it — and the
    `spec_sha256` that `E9_VERDICT.json` records for the specification — are the hashes of the
    authors' original files.
  - The hashes pinned inside released records (for example in `V18_FROZEN_SPEC.json`) are those
    of the authors' original files. The six scoring files under `runs/E9/scoring_at_freeze/`
    are preserved byte-for-byte as they were when the specification of the fresh-matrix run was
    frozen, so the pins in `runs/E9/E9_FROZEN_SPEC.json` verify directly against them.
  - The records added in the revision of 2026-12-07 (`runs/anchor_injection/`, `runs/r12/`) are
    released as the authors' originals except for the path handling that
    `runs/anchor_injection/G1_RELEASE_RECORD.json` records file by file: the pre-registration is
    the authors' original with its local paths and internal tree names rewritten to the
    placeholders used everywhere else in this release (the hash recorded for it is the hash of
    the original), and the scripts that read repository data resolve those paths relative to the
    repository root. The item file, the item specification and the frozen analysis script are
    byte-identical to the originals.
  - `runs/real_gold/screening/BUILD_LOG.txt` was listed in `RUN11_PREDICTIONS_README.md` from
    2026-12-06 but was missing from the tree until the revision of 2026-12-07; it is included
    since then. Since the release build of 2026-12-07 every script under `figures/` and
    `generator/gen_v18_seed20261207.py` resolves its paths relative to the repository; statements
    in the 2026-12-06 sections of `VERIFY.md` that describe author-absolute paths refer to the
    tree as it was at that integration.
  - `verify_readings.py` was extended in the revision of 2026-12-07 with the three blocks
    described above and embeds the corrected printed value of one reading (the
    imported-Chinese-layer control of Section 5.4: 0.805; the exact value is 0.80452 — an earlier
    manuscript draft printed 0.804, a double rounding of the stored 0.8045).
  - The raw annotation outputs of the strong-model arms (`outputs/CONCORD/api_*_civ.jsonl`) were
    added in the second revision of 2026-12-07 and are byte-identical to the files the annotation
    runs wrote. They cover the selection set only. The annotation outputs on the SciERC and HacRED
    benchmark documents were added later the same day (`outputs/SCIERC/`, `outputs/HACRED/`),
    byte-identical to the files the runs wrote; the rows carry no benchmark text. The intermediate
    outputs of the optimiser's training rounds (annotations of induction-set documents, behind no
    printed reading) are not part of the release.
  - In the same revision `runs/anchor_injection/` and `runs/r12/` were reduced to one record per
    reading: the report of the injection analysis, its two intermediate one-line fixes, the
    cross-language recomputation records and the SciERC analysis script with its access log are
    no longer shipped (`G1_ERRATA.md` names them). The records that remain are unchanged.
  - `figures/` carries two shared modules: `cara_figstyle.py` (the style constants) and `efig_common.py`
    (the journal-style helpers built on it); the figure scripts import `efig_common.py`.
  - `runs/r15/items.json` and `runs/r16/e2_items.json` are byte-identical copies of the same 56-item
    set (48 span and 8 extract items), kept so that each run directory is self-contained. The pilot scripts under `runs/r15/_pilot/`
    passed the same path and token cleaning as the rest of the release; they enter no reading.
  - The SciERC training split read by `runs/r16/e1_train.py` is not in the release (350 benchmark
    abstracts with their gold); `e1_prep.py` rebuilds it from the benchmark's own distribution. The
    run-12 re-audit ledger (`runs/real_gold/screening/V12_LEDGER_REAUDIT.json` and `.md`) carries short
    evidence quotations from Kleister-NDA contracts, a few lines per audited unit, next to the gold
    values they were checked against: short quotations with attribution to the benchmark, not a redistribution
    of the benchmark's documents.
  - `outputs/CONCORD/civ_d0.jsonl` is byte-identical to `outputs/CONCORD/civ_induction_d0.jsonl` (the unrevised output
    on the induction set): a second copy under its first name; no released script reads it.
  - `outputs/E9/e9_ann_opro_rand.jsonl` and `outputs/CONCORD/civ_heldout_opro_rand.jsonl` share their byte count
    (543,382) by coincidence: their SHA-256 hashes in `MANIFEST.sha256` differ, and they annotate different document
    sets (the E9 fresh batch vs the selection set).

## Licences

* Code (`generator/`, `scoring/`, `conditions/`, `figures/`, `verify_frozen.py`,
  `verify_readings.py`, `runs/real_gold/screening/verify_run11.py`, the scoring files under
  `runs/E9/scoring_at_freeze/`, the analysis code under
  `runs/anchor_injection/`, `runs/r12/`, `runs/r15/`, `runs/r16/`, `runs/r18/`, `runs/r24/` and `runs/ND2/`): MIT (see `LICENSE`).
* Released synthetic data and our annotation outputs (`data/`, `outputs/`, and the
  synthetic reference data `runs/r16/e1_refs.jsonl` with the item set `runs/r16/e2_items.json`): CC BY 4.0.
* Run records under `runs/` (pre-registrations, verdicts, access logs, operands, errata and the other
  non-code records): CC BY 4.0.
* Annotation guidelines (`guidelines/`): CC BY 4.0.
* Public benchmarks remain under their own licences and their documents are not redistributed; our annotation
  outputs on them (`outputs/SCIERC/`, `outputs/HACRED/`) carry only the short spans extracted
  from their documents and are released under CC BY 4.0 with attribution to the benchmark.
