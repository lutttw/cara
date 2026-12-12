# Run 11 (certificate run V17) — released per-document gate predictions

This folder contains the per-document predictions behind Table 9 of the paper
*"CARA: constructive-reference audit, repair and re-audit for accepting LLM
annotation configurations"* (ESWA submission) — the gate column of the real-text
certificate (run 11, internal name **V17**: CoNLL-2003 English NER, 100 gate
articles, certified 0.926 with lower 95% bound 0.909; unrepaired 0.534;
demonstration-only repair 0.449).

## What is released

| File | Content |
|---|---|
| `v17_gate_predictions.jsonl` | 300 records: one per gate document (100) per arm (3). Each record: `doc_id` (sha256 of the article text), `gate_rank` (0–99, scoring order), `arm`, `finish` (`stop`/`length`), `n_parse_bad`, `entities` (list of `{"type": ..., "text": ...}` — the predicted items exactly as parsed for scoring). |
| `V17_GATE_SPLIT_RELEASE.json` | The 100 gate document ids in the order used for scoring, the selection rule ("eng.testb articles sorted by sha256(text), first 100 = gate"), and provenance (source file name `V17_gate_split.json`, its SHA-256, and the SHA-256 of the raw `eng.testb` the run used). |
| `verify_run11.py` | Standalone scorer (Python 3 standard library only; no numpy needed). Recomputes per-arm mean strict set-F1, SD and the one-sided 95% lower bound, and prints `TABLE 9 REPRODUCED` iff the four printed values agree at the printed precision (3 decimals). Includes a `--selftest` on a synthetic 3-document stand-in that needs no data. |
| `BUILD_LOG.txt` | Build record: source files consumed with their SHA-256 values, per-arm parse counts. |

Arms (names used in the release and in Table 9):

| `arm` | Configuration | Table 9 reading (gate) |
|---|---|---|
| `certified` | The certified configuration: Qwen2.5-7B-Instruct LoRA-adapted on the 946-article training split, `E\|TYPE\|text` output protocol, greedy decoding. | mean 0.926, lower 95% bound 0.909 |
| `unrepaired_d0_star` | The unrepaired initial configuration: the same base model without adapter, JSON-array output protocol (strongest of three protocols without repair). | mean 0.534 |
| `demo_repair_r1` | Demonstration-only repair: base model plus two worked gold-annotated examples in the prompt, `E\|TYPE\|text` protocol. | mean 0.449 |

## What you must supply

The benchmark is **not** redistributed. You need your own copy of the CoNLL-2003
English test set B file **`eng.testb`** (obtained under the benchmark's own
licence; the run used the `synalp/NER` GitHub mirror, `corpus/CoNLL-2003/eng.testb`,
raw file SHA-256 `0632f32c090ef31c223135b7fee3187a7cf8e65c4015c7866bb7783428cdd9a6` —
the script warns if your copy is not byte-identical and aborts unless all 100 gate
articles match by per-article text hash).

## Command

```bash
python verify_run11.py --eng_testb /path/to/eng.testb
```

Optional: `--predictions` / `--split` to point at the released files if they are
not next to the script. Document identity: `doc_id` = SHA-256 of the article text
(sentences joined by newline, tokens by a single space, UTF-8).

## Statement on the released content

The released records are **the authors' model outputs** — short entity spans
(predicted entity text and type) with per-document bookkeeping fields. They are
not, and do not contain, the benchmark documents: no article text, no sentence
text and no gold annotation is included. The gold labels needed for scoring are
read from your own `eng.testb` copy at verification time; nothing is written back.
The longest released entity text is 48 characters (at most 7 words), consistent
with short named-entity spans.

## Provenance

Run V17 is the paper's run 11 (real-text certificate): pre-registered
(`V17_PREREG.md`, SHA-256 `6d74cb91…`), frozen spec (`V17_FROZEN_SPEC.json`,
SHA-256 `2ea9f4ed…`, 21 files), gate scored once on 2026-12-05 (access log line
`16:00:41 … purpose=FINAL SCORING (single access)`), verdict `CERTIFY`
(`V17_VERDICT.json`: gate mean 0.9264, SD 0.1056, LB95 0.9089 with
t(0.95, 99) = 1.6604; unrepaired 0.5343; demonstration-only 0.4489). The scoring
functions in `verify_run11.py` are copies (verbatim logic) of the run's
`v16_common.py` / gate scorer; nothing is imported from the run directory.
Released files were built 2026-12-06; see `BUILD_LOG.txt` for hashes.
