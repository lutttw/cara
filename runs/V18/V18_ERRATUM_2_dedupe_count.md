# V18 Erratum 2 — deduplication operand count ("279" vs 280)

**Date**: 2026-12-06 18:26:00. **Nature**: a wrong document count in frozen prose. The released deduplication report and the corpus are consistent with each other; no certificate statistic, threshold, prediction file, verdict or hashed data file is affected.

## What the records say
- Supplement S8.8 (frozen): the 100 fresh documents were "deduplicated against all 279 documents the configuration had ever seen" — the text carries the count 279.
- `V18_PREREG.md` (hash-pinned), line 9: generated 280 documents (14 domains x 20), "zero exact duplicates" against the 279 documents already used.
- `V18_CERTIFICATE_RECORD.md` (hash-pinned), line 12: same wording (zero exact duplicates against the 279 already-used documents).

## What the report shows
`v18_dedupe_report.json` records `n_old = 280`, `n_new = 280`, `exact_duplicates_vs_old = 0`, largest sentence-level Jaccard 0.182 (median 0.083; no new document at or above 0.5).

## What was actually used
The documents the configuration had ever seen number 280, not 279: 50 (`civ_induction.jsonl`) + 50 (`civ_heldout.jsonl`) + 180 (`civ_pool.jsonl`) = 280. The report's operand (`n_old = 280`) is this full corpus, so the deduplication covered every old document; the "279" in the three texts is an off-by-one in the prose, not in the operand.

## Effect on readings
None. The check ran against all 280 old documents — a superset of any 279-document subset — and found no exact duplicate and a largest sentence-level Jaccard of 0.182; restricting the operand to 279 documents could not introduce a duplicate the broader check missed. The V18 batch split, verdicts, certificate and every statistic recomputable from the released data are unchanged. The pre-registration and the certificate record are hash-pinned and are not altered; this erratum is the record of the count.

## Hashes (state at this erratum's date)
- `data/V18/v18_dedupe_report.json`: `a1f26a5b9b43b0ad5868d06176d6e9681f0dc4e116a4a7ed8a5bd6847439584c`
- `runs/V18/V18_PREREG.md` (unchanged): `497c9347f0f1743ea11491a542429a2b93a17f72fddce9aaac42b21699e08c26`
- `runs/V18/V18_CERTIFICATE_RECORD.md` (unchanged): `65a4eed786e0ab350f311989ec802b99a5ee976ca71e5f3b52a26c7ab7716965`
