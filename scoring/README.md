# scoring/ — conventions, definitions and reproduction commands

This file documents every scoring convention the paper's readings use, with the function that
implements it and a worked command. `scoring/RELEASE_NOTES_MODULES.md` documents how the
modules entered the release (sources, SHA-256, exact edits). `verify_readings.py` (repository
root) recomputes the printed readings from `data/` + `outputs/` + `runs/` and compares them
with the printed values.

Modules added so the pipeline runs from a clean checkout: `r4_common.py`, `detect_bench.py`,
`label_models.py`, `s2_rule_matrix.py`, `cl_baseline.py`, `detect_compare.py`,
`repair_compare.py`, `rule_v2_eval.py`, `normalize_boundary.py` (release copies; logic
unchanged), plus the new entry points `apply_validation_rule.py` and `fuse_mv.py`.
`analyze_civ_pool.py` recomputes the pool-confirmation readings behind the two replication
differences of Section 5.4 / S8.5 (`python scoring/analyze_civ_pool.py` rewrites
`runs/CONCORD/CIV_POOL_CONFIRM.json` from `outputs/CONCORD/` + `data/CONCORD/`; path edits
only, see `scoring/RELEASE_NOTES_MODULES.md`).

## 1. Data and annotation schemas

* Corpus meta (`data/CONCORD/*.jsonl`, `data/V18/*.jsonl`): one JSON object per document with
  `id`, `domain`, `sentences`, `gold_entities` (list of `{text, type}`), `gold_relations`
  (`{h, t, type}`). The V18 generator output `data/V18/gold.jsonl` is keyed by `doc_id` and
  carries per-sentence entity mentions; 193 of its 280 documents contain duplicate
  `(text, type)` entries (5860 mentions deduplicate to 5179 items), and the scoring-format
  file `data/V18/v18_docs_all_280.jsonl` already carries the deduplicated gold.
* Annotations (`outputs/CONCORD/*.jsonl`, `outputs/V18/*.jsonl`): one JSON object per
  (document, annotator): `{qid, model, entities: [{text, type}], relations: [{h, t, type}], ...}`.
  The four annotators are `M4 = ['qwen2.5-7b', 'qwen3-8b', 'llama3.1-8b', 'falcon3-7b']`
  (`label_models.M4`).

## 2. Normalization and items

* `analyze_c1.norm(text)`: remove **all** whitespace; then strip one trailing suffix word from
  `['能力', '功能', '处理', '水平', '机制']` if the remainder is longer than the suffix + 1.
* `analyze_c1.strip_affix(text)`: the suffix-only variant used inside matching (adds `水平`,
  `机制`, `处理` to the D0 suffix set).
* An **item** is `(norm(text), type)`.
* **Gold is deduplicated per document by `(text, type)` before scoring**:
  `eval_v2.dedup` = `list(dict.fromkeys(items))` (first-occurrence order kept). Applied in
  `label_models.doc_f1` (line `g = dedup(...)`), `r4_common.ent_stats`, `final_eval_civ.counts`,
  `detect_bench.run_condition`, `detect_bench.ds_aggregate`. Deduplication also applies to the
  predictions before matching.

## 3. Strict set-F1 (Eq. 2 of the paper)

* Matching a pair: `eval_v2._pair_ok(p_text, p_type, g_text, g_type, level)` — same type, and
  `strip_affix`-normalized texts exactly equal.
* Match count: `eval_v2.match_count(pred, gold, 'strict')` — one-to-one **greedy** matching:
  iterate gold in order, take the first unused prediction that pairs. `tp` = number of pairs.
* Per-document set-F1: `eval_v2.f1_of(tp, len(pred), len(gold))` =
  `2·(tp/|P|)·(tp/|G|) / ((tp/|P|)+(tp/|G|))`, 0 when both are empty denominators make it so.
* **The paper's "strict set-F1" is the document-level mean**: `label_models.doc_f1(meta, A)`
  averages, per document, the F1 of the annotators that annotated it, then averages over
  documents. Arm-level means/CI: `sum(d.values())/len(d)` with
  `label_models.boot_ci(sorted(d.values()))` (1000 resamples, seed 2026; percentile indices
  `[int(0.025·n)]`, `[int(0.975·n) − 1]`). Paired document-level differences:
  `label_models.paired_boot(a, b)` (same seed).
* The **tol** level (containment with length ratio ≥ 0.8) exists in `eval_v2` for diagnostics
  only; no paper reading uses it.

Worked command (strict set-F1 of the unrevised and final arms on the selection set):

```bash
python scoring/final_eval_civ.py          # writes runs/CONCORD/FINAL_CIV.json
# proto (D0) strict 0.6159, rand_raw 0.9639, rand_rules (final per-annotator) 0.9654
```

## 4. Deviation decomposition (S/B/O) — the one-to-one containment pairing

* `detect_bench.match_pairs(pred, gold)`: predictions are paired one-to-one against the
  **deduplicated** gold — first a **strict** pass, then a **loose** pass
  (loose = substring containment in either direction after `strip_affix`).
* Labels: `'正确'` (correct, strict-paired), `'边界'` (boundary = loose-paired but not
  strict-paired prediction), `'错放'` (spurious = unaligned prediction).
* **Omissions = unaligned gold items**: `len(G) − len(used)` under this loose alignment.
* Totals per arm: `r4_common.ent_stats` (also Capability-only counts, ρ =
  cap_spur/(cap_spur+cap_miss), guard = Σ predicted Capability / Σ gold Capability, truncation
  counts) and `final_eval_civ.counts` (same pairing).

**Reconciliation of the two omission conventions.** The released `eval_v2.eval_core` computes
the decomposition differently: with `ts`/`tl` the strict/loose greedy match counts,
`spur = |P| − tl`, `boundary = tl − ts`, `miss_all = |gold| − ts` (omission = gold − **strict**
matches, and gold **not** deduplicated there). On the selection-set D0 arm this yields
410/723/**1260**, whereas the printed D0 decomposition 410/737/**537**
(manuscript Table `tab:abl`) follows the `match_pairs` alignment convention above. Neither is
"wrong": 1260 counts every gold item that is not strictly matched (boundary-covered gold items
count as omissions), 537 counts only gold items left unaligned by the loose pairing. All
paper S/B/O rows (410/737/537, 32/56/72, 24/56/72, and the fused 5/11/2) use `match_pairs`.

**Fused row pairing sensitivity** (`runs/CONCORD/FUSED_ROW_OPERANDS.json` holds all three):

| convention | selection-set fused row S/B/O |
|---|---|
| `match_pairs` (released; behind the printed 5/11/2) | 5/11/2 = 18 |
| gold-side greedy (each gold aligned to a prediction, strict first) | 5/10/2 = 17 |
| `eval_core` set convention (miss = gold − strict matches) | 5/10/12 = 27 |

The printed value follows the released pred-side strict-first pairing; the reviewers' 5/10/2
and 5/10/12 are the other two conventions, not arithmetic errors.

## 5. The validation rule ("direction rule", applied at scoring time)

* `s2_rule_matrix.prefix_verb(doc, text, WL_CIV)` with
  `WL_CIV = ['提供', '支持', '具备', '实现']`: a Capability entity survives if its normalized
  span is itself verb-led (`SPAN_LEAD`) **or** at some occurrence in the document the text
  since the last clause separator (`，。；、：`) ends with a whitelist verb.
* Applied at scoring time (not at inference): `r4_common.vcap(meta, A)` /
  `final_eval_civ.apply_vcap`; `compute_acceptance_matrix.load_arm(..., rules=True)`.
* Release CLI to materialize the post-rule outputs (NEW files; inputs never overwritten):

```bash
python scoring/apply_validation_rule.py
# writes outputs/CONCORD/civ_heldout_rand_rules.jsonl, civ_pool_rand_rules.jsonl,
# outputs/V18/v18_A_R_rules.jsonl, v18_B_R_rules.jsonl (+ hash record
# runs/CONCORD/APPLY_VALIDATION_RULE_RECORD.json); verifies each file against r4_common.vcap.
```

## 6. Fusion (the deployable configuration)

* `r4_common.mv_fused(meta, A, tau)` (`mv_fused` = majority vote): an item is kept in the
  fused annotation if its vote share among the annotators that annotated the document is
  ≥ `tau` (entities and relations voted separately). The deployable row fuses the **raw**
  rand arm (rule not applied first); tau = 0.3 (≥ 2 of 4) — selected by the sweep in
  `compute_acceptance_matrix.py` and frozen for the V18 confirmation run.
* Release CLI (NEW files + operand record with the fused row's S/B/O under the three pairing
  conventions):

```bash
python scoring/fuse_mv.py
# writes outputs/CONCORD/civ_heldout_rand_fused.jsonl, civ_pool_rand_fused.jsonl,
# runs/CONCORD/FUSED_ROW_OPERANDS.json
```

The fused files use the standard annotation row schema with the single pseudo-annotator
`model='mv'` (50 / 180 rows); load them with `eval_v2.load_batch(..., models=None)` — the
default `M4` filter selects the four original annotators only.

## 7. Label-model aggregation baselines

* `label_models.build_votes` (item universe = union of the four annotators' extractions; vote
  0/1 per annotator), `posteriors` = MV mean vote, Dawid–Skene (`detect_bench.ds_posteriors`,
  per-annotator sensitivity/specificity EM, 30 iters), MACE (`mace_post`), GLAD (`glad_post`);
  `label_models.aggregate(post, tau)` keeps items with posterior ≥ tau.

## 8. Acceptance conditions (re-audit)

`compute_acceptance_matrix.judge(s, s0)` with constants
`ETA_MAX=0.5, STRICT_MIN=0.85, RHO_MAX=0.30, GUARD_MIN=0.7`:

* (i) residual ratio η = `s.dev / s0.dev` ≤ 0.5, where `dev = spur + bd + miss` (e.g. final
  configuration on the selection set 152/1684 = 0.09; deployable fused row 18/311 = 0.06);
* (ii) strict set-F1 ≥ 0.85;
* (iii) frozen direction share ρ = cap_spur/(cap_spur + cap_miss) ≤ 0.30 and ≤ before;
* (iii′) monotone: Capability cap_spur and cap_miss do not increase vs the unrevised arm;
* (iv) degeneracy guard: predicted Capability count ≥ 0.7 × gold Capability count;
* relation level reported separately (`r4_common.rel_stats`; certified only if ≥ 0.85 — no
  configuration attains it).

Worked command:

```bash
python scoring/compute_acceptance_matrix.py   # writes runs/CONCORD/CIV_ACCEPTANCE.json + CIV_RELATION.json
```

## 9. V18 fresh-reference confirmation run

Batch A/B/dev are the pre-registered splits of `data/V18/v18_docs_all_280.jsonl` by domain
order (`generator/config/doc_lexicon_civilian.json["domains"]`) and id suffix k:
A = all 14 domains k∈{1,2,3} + domains 1–8 k=4; B = domains 9–14 k=4 + all k∈{5,6,7} +
domains 1–2 k=8; dev = domains 1–5 k=20; 175 unused. The rebuild is byte-identical to
`runs/V18/V18_BATCH_MANIFEST.json` and to `sha256_batch` in `runs/V18/V18_OPERANDS.json`
(`verify_readings.py` checks this). The R arm is scored by applying the validation rule at
scoring time (`vcap`); fused arms are `mv_fused(·, 0.3)` on the raw U/R outputs.

## 10. End-to-end CPU reproduction

```bash
python scoring/apply_validation_rule.py       # post-rule outputs (NEW files)
python scoring/fuse_mv.py                     # fused outputs (NEW files) + FUSED_ROW_OPERANDS.json
python scoring/final_eval_civ.py              # runs/CONCORD/FINAL_CIV.json (recomputed)
python scoring/compute_acceptance_matrix.py   # runs/CONCORD/CIV_ACCEPTANCE.json + CIV_RELATION.json
python verify_readings.py                     # compares recomputed readings with the printed ones
```

GPU annotation (`scoring/run_variants.py`, greedy, 900 new tokens, compact protocol) is needed
only to regenerate `outputs/`; scoring itself is CPU-only. See `requirements.txt` for versions.
