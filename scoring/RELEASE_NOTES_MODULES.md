# Release notes: scoring modules added in this release revision

Ten modules were added under `scoring/` so that the released scoring pipeline
(`final_eval_civ.py`, `compute_acceptance_matrix.py`) runs from a clean checkout. They are
release copies of modules that previously existed only in the authors' private tree
(`src/` of the pilot workspace); **the computational logic of every module is unchanged** —
the only edits are path handling (repository-relative locations `data/`, `outputs/CONCORD/`,
`runs/CONCORD/` instead of the private tree's `results/`), so that the copies read and write
only inside the repository.

Anyone can verify the edit lists below: `diff` the source file against the release copy;
apart from the lines quoted here there are no differences (byte-identical files are listed
with "no edits").

| module | source (private tree) | source SHA-256 | release copy SHA-256 | edits |
|---|---|---|---|---|
| `scoring/r4_common.py` | `src/r4_common.py` | `eb80adfea6cb49115177bea111accedbab5e2c150f318d00456089242a7df5d4` | `434a763d5160f74cbd24b315bf56a8063d3626589b4ed39bb07cb8faea566ff8` | 5 path edits (below) |
| `scoring/detect_bench.py` | `src/detect_bench.py` | `b53d6cc111ef5417a8a04dfd44ae0df5677f0b49a57e7c731a43d1b63a5c0a72` | `9cd8df032a6526db31b05c4d6f418de5d3c0f0ad534fa77495e5f36e5f280f7c` | 2 path edits (below) |
| `scoring/label_models.py` | `src/label_models.py` | `59949e091bcc2ee3390cebe9dc7d642d13829207c0a6a18a569a86bc1bc07892` | `d8d0a8aa6a2219ca0e8af4da3184fdc9965cc8937d39b14e6096de234b1e180a` | 1 path edit (below) |
| `scoring/s2_rule_matrix.py` | `src/s2_rule_matrix.py` | `a835a413295bda3e3b40d75d19c4171632bbeaeee48795d683517675c1f029a3` | `881d912cfd9e1261f7f1aaf15282ad3f4f915a78c56aa1da5a585af26668a6da` | 2 path edits (below) |
| `scoring/cl_baseline.py` | `src/cl_baseline.py` | `cab9a9e9ae65318ed52fbcda5c7f1bc13d07e345a69da9a9a52e1cb6ce568a86` | `cd14e1118ad1b0a9208dde89a0d9ffdb2d74cef8d477a1f6ec6c7cb9d66435cd` | 1 path edit (below) |
| `scoring/detect_compare.py` | `src/detect_compare.py` | `15b7532d846727a5971985e0d9ba0cee99ce55e5d7b6e7160d82eb6b5b3b343b` | `15b7532d846727a5971985e0d9ba0cee99ce55e5d7b6e7160d82eb6b5b3b343b` | none (byte-identical) |
| `scoring/repair_compare.py` | `src/repair_compare.py` | `abbd59fca4102df61df5bd5a477eaaf925a38c4afb027f15a87a0ef914257357` | `abbd59fca4102df61df5bd5a477eaaf925a38c4afb027f15a87a0ef914257357` | none (byte-identical) |
| `scoring/rule_v2_eval.py` | `src/rule_v2_eval.py` | `f5301e32211ff6ba5d1a2246614e543ec3b5a009da2aaf6daff43c1bc2355393` | `f5301e32211ff6ba5d1a2246614e543ec3b5a009da2aaf6daff43c1bc2355393` | none (byte-identical) |
| `scoring/normalize_boundary.py` | `src/normalize_boundary.py` | `a415666dbf9e7abf74c2cccd478eaf1cca5f93fd7b25feb7a9fee80f2adf4559` | `a415666dbf9e7abf74c2cccd478eaf1cca5f93fd7b25feb7a9fee80f2adf4559` | none (byte-identical) |
| `scoring/analyze_civ_pool.py` | `src/analyze_civ_pool.py` | `dcbcc45694e1e69c8ce2b02ed135e981f11ba4306a75b724d0f84550b6fd6de5` | `f68775dc32eae5a6013e07e9f0a66406535bc6e5e2dc4608152f70965b420b30` | 4 path edits (below) |

Two already-released scoring scripts were also made portable (path handling only; no
computational change):

| module | released file SHA-256 (before) | staging copy SHA-256 (after) | edits |
|---|---|---|---|
| `scoring/final_eval_civ.py` | `a5f34a2d7e1d8ba87db6d197843605febcf48e7f1a2eeff55dd063a9bc6db892` | `e17c3528979056712f30aa264b011cc9932523b69fa21e35f21021dc2ec70387` | 9 path edits (below) |
| `scoring/compute_acceptance_matrix.py` | `021ffa728417e811d7662dfd7b5df4e233ba10b6953cd2485f7f8723620d5960` | `dc70ef36476b7c2a8850938bc65b839b5f80968122d6deb2134f16bfc9a3b796` | 3 edits (below) |

New scripts written for the release (not copies of private code):

| module | what it is |
|---|---|
| `scoring/apply_validation_rule.py` | CLI that applies the validation rule (vcap logic of `s2_rule_matrix` / `r4_common.vcap`) to raw outputs and writes NEW `*_rules.jsonl` files; verifies each written file pair-by-pair against `r4_common.vcap`; records input/output SHA-256 in `runs/CONCORD/APPLY_VALIDATION_RULE_RECORD.json`. |
| `scoring/fuse_mv.py` | CLI that fuses the annotation team by majority vote (`r4_common.mv_fused`, tau=0.3) into `outputs/CONCORD/civ_{heldout,pool}_rand_fused.jsonl` and writes the deployable-row operand record `runs/CONCORD/FUSED_ROW_OPERANDS.json` (including the fused row's S/B/O under three documented pairing conventions). |

## Why each module is needed (import closure of the released pipeline)

* `final_eval_civ.py` imports `label_models` (M4, doc_f1, boot_ci, paired_boot, num,
  posteriors, aggregate), `s2_rule_matrix` (prefix_verb, WL_CIV), `detect_bench`
  (match_pairs) and — inside its `try` block for the `cl` arm — `cl_baseline` (oof_probs).
* `compute_acceptance_matrix.py` does `from r4_common import *` (arm table, vcap,
  ent_stats, rel_stats, mv_fused, paired bootstrap, dump).
* `r4_common` imports `label_models`, `detect_bench` (match_pairs, ds_posteriors),
  `s2_rule_matrix`, and the already-released `eval_v2` / `analyze_c1`.
* `label_models` imports `detect_bench` (ds_posteriors, match_pairs, prf) and
  `repair_compare` (summarize, used by `arm_stats`, which `cl_baseline.pick` calls).
* `detect_bench` imports `detect_compare` (spearman, used in its report function `show`).
* `repair_compare` imports `rule_v2_eval` (is_capability_by_rule) and `normalize_boundary`
  (normalize) — both released so the import closure is complete.
* `analyze_civ_pool.py` imports `eval_v2` (load_batch, dedup), `analyze_c1` (norm),
  `label_models` (M4, boot_ci, paired_boot, num) and `s2_rule_matrix`
  (prefix_verb, WL_CIV) — all released; it recomputes the pool-confirmation record
  `runs/CONCORD/CIV_POOL_CONFIRM.json` (the readings behind the two replication differences
  discussed in Section 5.4 / S8.5 of the paper).
* All inter-module imports are plain module names resolved from the `scoring/` script
  directory (`sys.path.insert(0, HERE)` in each module), unchanged.

## Exact edits (diff against the private source)

### r4_common.py (5 edits)

1. line 7: `RES = os.path.join(HERE, '..', 'results')` →
   `RES = os.path.join(HERE, '..', 'outputs', 'CONCORD')   # release: annotation .jsonl inputs live in outputs/CONCORD`
2. after line 8 (`DATA = ...`) added:
   `RUNS = os.path.join(HERE, '..', 'runs', 'CONCORD')     # release: JSON run records live in runs/CONCORD`
3. line 15: `DOCS = {'heldout': 'civ_heldout.jsonl', 'pool': 'civ_pool.jsonl'}` →
   `DOCS = {'heldout': os.path.join('CONCORD', 'civ_heldout.jsonl'), 'pool': os.path.join('CONCORD', 'civ_pool.jsonl')}`
   (the corpora live in `data/CONCORD/` in the release; `eval_v2.load_batch` joins them with `HERE/../data`)
4. `load_arm`: `load_batch(ann, DOCS[split], M4)` → `load_batch(ann, DOCS[split], M4, results_dir=RES)`
5. `dump`: writes to `os.path.join(RUNS, name)` instead of `os.path.join(RES, name)`;
   its print now says `runs/CONCORD/{name}`.

### detect_bench.py (2 edits)

`run_condition`'s optional `judge=`/`sref=` inputs are read from
`os.path.join(HERE, '..', 'outputs', 'CONCORD', <file>)` instead of `..', 'results', <file>`.
Not exercised by the release pipeline (only its CLI uses them).

### label_models.py (1 edit)

`RES = os.path.join(HERE, '..', 'results')` → `RES = os.path.join(HERE, '..', 'runs', 'CONCORD')`.
`RES` is used only by the module's own `__main__` demo (which writes
`mainstream_label_models.json`); the demo's input files (`pilot_docs.jsonl`, `rep_b0.jsonl`,
`heldout_docs.jsonl`, `rep_ho_b0.jsonl`) are not part of the release corpus set, so that CLI
is not part of the release reproduction (it still runs inside the authors' tree).

### s2_rule_matrix.py (2 edits)

1. `main()`: `load_batch('civ_heldout_rand.jsonl', 'civ_heldout.jsonl', M4)` →
   `load_batch('civ_heldout_rand.jsonl', os.path.join('CONCORD', 'civ_heldout.jsonl'), M4, results_dir=os.path.join(HERE, '..', 'outputs', 'CONCORD'))`
2. `main()`: output path `os.path.join(HERE, '..', 'results', 'S2_RULE_MATRIX.json')` →
   `os.path.join(HERE, '..', 'runs', 'CONCORD', 'S2_RULE_MATRIX.json')`

### cl_baseline.py (1 edit)

`RES = os.path.join(HERE, '..', 'results')` → `RES = os.path.join(HERE, '..', 'runs', 'CONCORD')`
(only used by the module's `__main__` demo; same caveat as `label_models.py` — the demo's
input files are not in the release).

### analyze_civ_pool.py (4 path edits)

1. docstring: the output location line now names `runs/CONCORD/CIV_POOL_CONFIRM.json` (was
   `results/CIV_POOL_CONFIRM.json`), plus two added release-copy note lines (path handling
   only; no logic).
2. `main()` defines `OUTD = os.path.join(HERE, '..', 'outputs', 'CONCORD')` (the annotation
   outputs of the release tree) and all three `load_batch(...)` calls now pass
   `results_dir=OUTD` and the `CONCORD/`-prefixed corpus names
   (`civ_heldout.jsonl` → `CONCORD/civ_heldout.jsonl`, `civ_pool.jsonl` →
   `CONCORD/civ_pool.jsonl`), matching the released locations `outputs/CONCORD/` and
   `data/CONCORD/`.
3. the record dump writes `os.path.join(HERE, '..', 'runs', 'CONCORD', 'CIV_POOL_CONFIRM.json')`
   (was `..', 'results', ...`), and the final print names `runs/CONCORD/CIV_POOL_CONFIRM.json`.
Everything else — the two arms, the vcap application, the two-sample bootstrap of the
pool-vs-heldout replication differences, all constants (seed 20261130, 1000 resamples) — is
byte-for-byte the authors' computation.

### final_eval_civ.py (released file; 9 path edits)

1. `RES = os.path.join(HERE, '..', 'results')` → `RES = os.path.join(HERE, '..', 'outputs', 'CONCORD')`
2. added `RUNS = os.path.join(HERE, '..', 'runs', 'CONCORD')`
3. `DOCS = 'civ_heldout.jsonl'` → `DOCS = os.path.join('CONCORD', 'civ_heldout.jsonl')`
4.–8. the five `load_batch(...)` calls in `main()` now pass `results_dir=RES`
   (lines 100/105/109/126/171 of the staging copy);
9. the record dump writes `os.path.join(RUNS, 'FINAL_CIV.json')` (was `RES`), and the final
   print names `runs/CONCORD/FINAL_CIV.json`.
No computational logic changed: every arm, threshold sweep, bootstrap and decomposition is
byte-for-byte the released computation.

### compute_acceptance_matrix.py (released file; 3 edits)

1. import bootstrap added (the released file relied on the script directory being on
   `sys.path`, which fails when it is not — e.g. `python -I`):
   after `sys.stdout.reconfigure(...)` the two lines
   `HERE = os.path.dirname(os.path.abspath(__file__))` and `sys.path.insert(0, HERE)` are
   inserted before `from r4_common import *`.
2. The two direct fusion-input loads now pass the annotation directory:
   `load_batch(ARMS[split][0][1], DOCS[split], M4, RES)` and
   `load_batch(ARMS[split][1][1], DOCS[split], M4, RES)` (was no `results_dir`).
3. console-report guard: the final print loop read `r['ok']` on every entry, which raised
   `KeyError` on the `proto_plus_vcap` entry (it carries no judged predicates) and aborted
   the run before the record dump — as shipped, the released script could not produce
   `CIV_ACCEPTANCE.json`. The staging copy skips entries without `'ok'` in the print loop
   (`if 'ok' not in r: continue`); the dumped JSON payloads are unchanged
   (`proto_plus_vcap` is still written to the record).
Everything else — including the tau sweep and both acceptance-condition variants — is
unchanged; the module resolves `RES`/`DOCS` through `from r4_common import *`.

## Generator path fixes (release copies of already-released files)

The two released generators read their vocabularies from `<repo>/config/`, but the release
ships the lexicons under `generator/config/`. One-line path fixes in the staging copies;
`generator/gen_v18_seed20261207.py` is NOT edited — it is byte-identical
(`68ddf68191289bbbe9b1099c4f2dc14fa56f8fc554f5`) to the `copy_used` artifact recorded in the
frozen `runs/V18/V18_FROZEN_SPEC.json`, and is kept as a provenance artifact even though its
frozen output paths are absolute author paths and it cannot run from the release tree.

| module | released SHA-256 | staging copy SHA-256 | edit |
|---|---|---|---|
| `generator/gen_documents_civilian.py` | see MANIFEST regeneration | computed at packaging | `ROOT / "config" / ...` → `ROOT / "generator" / "config" / ...` for `doc_lexicon_civilian.json` (1 line) |
| `generator/gen_documents_en.py` | see MANIFEST regeneration | computed at packaging | same one-line fix for `doc_lexicon_en.json` |

The generators write to `<repo>/data/synth_civilian/` and `<repo>/data/synth_en/` (NEW
directories, no released file is overwritten) and a report to `<repo>/out/reports/`.
The released `data/CONCORD/*.jsonl` files are the joined/split scoring format of these
generator outputs (the split step itself is not part of the release); the clean-room check
therefore regenerates the corpora and compares every released document's `id`/`sentences`
and deduplicated gold against the generated `documents.jsonl`/`gold.jsonl` content.

## Not ported (documented limitations of the release copies)

* The `__main__` demos of `label_models.py`, `cl_baseline.py`, `detect_compare.py`,
  `repair_compare.py`, `rule_v2_eval.py`, `normalize_boundary.py` and `detect_bench.py`'s CLI
  reference pilot-workspace files (`pilot_docs.jsonl`, `rep_b0.jsonl`, `heldout_docs.jsonl`,
  `annotations*.jsonl`) that are not part of the release; the pipeline used by the paper
  (`final_eval_civ.py`, `compute_acceptance_matrix.py`, `apply_validation_rule.py`,
  `fuse_mv.py`, `verify_readings.py`) never calls them. Their fallback lookup path
  `<repo>/results` (three byte-identical modules keep it) resolves inside the repository and
  does not exist in the release tree — harmless, never written to by the release pipeline.
* `analyze_c1.py`, `eval_v2.py`, `run_repair.py`, `run_variants.py` are unchanged released
  files. `run_variants.py`/`run_repair.py` need a GPU and are not exercised by the CPU
  reproduction.
