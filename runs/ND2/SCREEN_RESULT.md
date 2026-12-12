# ND2: screen of public datasets of the target genre --- result

**Decision: NO-GO for every candidate. No transfer probe was run.**

Screen date: 2026-12-09. Stage: the screening of the experiment plan (its item B2.2); the transfer probe that a GO would have triggered (item B2.3) was not started. No human annotation was made at any point.

## 1. Question and decision rule

The article's real-text exercises run on public benchmarks outside the genre the system is built for. The screen asks whether a public dataset **of the genre** (requirement prose) **with extraction gold** exists that could carry a transfer probe of the kind the article runs on SciERC and HacRED.

Decision rule, taken from the experiment plan before any candidate was examined:

* a candidate is admitted (**GO**) only if it passes every test of the screening protocol (Section S7.1 of the supplement) that applies to it;
* one failed or non-established applicable test gives **NO-GO**;
* the plan's candidate conditions apply as well: a licence that permits research use, at least 60 documents, at least eight certified units per document, closed value types, and --- for a *real-text* probe --- text that occurs naturally rather than being generated.

## 2. How the twelve tests were read for third-party span gold

| Test (S7.1) | Reading applied in this screen |
|---|---|
| T1 gold consistency | A double-annotation agreement is reported, with its scope. The value is reported beside the mark. |
| T2 deterministic presence semantics | Pass by construction where every token is labelled under a published scheme. Not established where absence is inferred from what annotators marked, or where no annotation scheme is published. |
| T3 printed values with a closed normalisation codebook | Applies when the gold carries value-bearing units; passes only with a published codebook. |
| T4 value-space coverage from the development split | Applies together with T3. |
| T5 integrity scan (no empty-gold documents) | Documents without a gold unit are counted; the scan removes them before a gate, so they do not by themselves fail a candidate. |
| T6 blind gold-versus-text audit | **Not exercised for any candidate**: it is the owner's audit, and no audit was performed in this screen. A candidate that passed every other test would still need it before a probe. |
| T7 verbatim-hit rate | Gold spans are found in the text layer. |
| T8 published external anchor | A peer-reviewed publication or data article. |
| T9 explicit licence | A licence named for the data. |
| T10 unit density (at least eight certified units per document) | The document is the dataset's own document unit. A candidate fails unless every document reaches eight units; the share that does is reported. |
| T11 closed value types | A closed set of entity or relation types. |
| T12 printed-in-input values | Applies together with T3. |

## 3. Search

Sources and queries are listed in `ND2_SOURCES.json` (`search`). In short: 31 query strings against the public dataset hub, read through a mirror; 8 queries against one literature index; two queries against a second index that returned nothing; four general web searches; and Crossref, Europe PMC, Unpaywall, Zenodo and GitHub records for individual items. Candidates were followed up from the references and citing records of what the searches returned.

## 4. Candidates with extraction gold that could be obtained

Four candidates were downloaded and tested. Table 1 gives the readings taken from the released files (all computed by `nd2_screen_counts.py`; input files with their SHA-256 are listed in `ND2_SCREEN_COUNTS.json`), Table 2 the test marks.

**Table 1. Readings from the released files.**

| Reading | Metro sentences | AutoFactory | CODE-ACCORD | aeroBERT-NER |
|---|---|---|---|---|
| Document unit of the release | sentence | sentence (blank-line separated) | sentence | sentence |
| Documents | 516 | 17,134 | 862 | 1,432 |
| Gold units | 2,150 entities | 40,026 entities | 4,297 entities and 3,329 relations (9 types) plus 1,000 sampled `none` pairs | 3,413 entities |
| Types | SUB 619, ACT 415, OBJ 380, FUN 317, ATT 164, PRI 108, VAL 80, CON 66, OV 1 (codes on the files) | training part: EFFECTOR 11,788, ACTUATOR 9,143, SENSOR 8,703, PREACTUATOR 2,232 | entities: object 1,737, quality 1,717, property 545, value 298; relations: selection, necessity, part-of, greater-equal, equal, less-equal, greater, not-part-of, less | SYS 1,915, VAL 659, RES 390, ORG 302, DATETIME 147 |
| Units per document: mean | 4.167 | 2.336 (at most 5 in any sentence) | 4.985 entities; 8.883 entities plus relations | 2.383 |
| Documents reaching eight units | 22 (4.3%) | 0 (0.0%) | 125 (14.5%) on entities; 431 (50.3%) of 857 on entities plus relations | 40 (2.8%) |
| Training part: mean; share reaching eight | 4.148; 17 (4.1%) | 2.328; 0 (0.0%) | entities 5.104; 107 (15.5%). Entities plus relations 8.540; 332 (50.2%) | no split published |
| Documents without gold | 0 (0.0%) | 9 (0.1%) | 0 (0.0%) | 237 (16.6%) |
| Gold spans found in the text (T7) | token-level files | token-level files | token stream equals the text in 862 of 862 sentences | token-level file |
| Ill-formed tags (I- after O or after another type) | 3 | 0 | 6, all in one sentence of the training file | 2 |
| Consistency between release components | 398 of the 516 annotated sentences also appear in the spreadsheet component | sentence boundaries only (single blank rows); no specification boundaries | one sentence is labelled differently in the training file and in the full file; 411 of the 507 relation-test sentences lie in the entity training part; 8,373 of 8,656 relation endpoints are entity spans of the same sentence | 4 repeated rows |

**Table 2. Test marks.** pass / fail / n.a. / not established (n.e.). T6 is not exercised for every candidate.

| Test | Metro sentences | AutoFactory | CODE-ACCORD | aeroBERT-NER |
|---|---|---|---|---|
| T1 gold consistency | fail: not reported | pass: kappa 0.856, 0.789, 0.924 by annotator pair on 300 reviewed specifications | pass as written: reported, mean 0.37 and maximum 0.66 for entities; relation agreement not computed | fail: not stated on the card; papers not read |
| T2 presence semantics | n.e.: no scheme published | pass (by construction) | pass (by construction) for entities; n.e. for relations | n.e.: no scheme published |
| T3 printed-value codebook | fail: 80 value spans, no codebook | n.a. | fail: 298 value spans and 315 comparison relations, no codebook | fail: 659 value spans, no codebook |
| T4 value-space coverage | n.a. with T3 | n.a. | n.a. with T3 | n.a. with T3 |
| T5 integrity scan | pass: 0 empty | pass: 9 empty, removed by the scan | pass: 0 empty | pass: 237 empty, removed by the scan |
| T6 blind audit | not exercised | not exercised | not exercised | not exercised |
| T7 verbatim hit | pass (by construction) | pass (by construction) | pass | pass (by construction) |
| T8 external anchor | fail: none located | pass: data article | pass: data article | pass: two papers |
| T9 explicit licence | n.e.: the card names Apache-2.0; the sentences are taken from a national standard | n.e.: article CC BY 4.0; the repository names no licence | pass: CC BY 4.0 | pass: Apache-2.0 |
| T10 unit density | fail | fail at the released unit | fail | fail |
| T11 closed value types | pass | pass | pass | pass |
| T12 printed-in-input values | pass | n.a. | pass | pass |
| Naturally occurring text | yes (a national standard) | **no**: generated (Section 5.2) | yes | yes |
| **Decision** | **NO-GO** | **NO-GO** | **NO-GO** | **NO-GO** |

## 5. Findings per candidate

### 5.1 Metro sentences from a design code (Metro system requirements in design (MetroCode))

Chinese requirement sentences from chapters 18 to 22 of the Code for Design of Metro (GB 50157-2013). Repository `huggingface.co/datasets/OrangeeSofty/Metro_Code_Chapters_18_to_22_Data, revision 95fd119a1697b92f87d6f0527b050e2abd6a137c (last modified 2025-03-12)`. Card licence apache-2.0. The card says that no annotation was performed beyond a five-class requirement-type label, and no publication is cited or was located.

* The token-level files carry **nine entity-type codes**, not the five-class label the card documents (SUB 619, ACT 415, OBJ 380, FUN 317, ATT 164, PRI 108, VAL 80, CON 66, OV 1), and the inventory differs from file to file: the functional-requirement files use SUB, ACT, FUN, OBJ, CON and ATT; the performance files SUB, ATT, VAL and CON. The card does not define the codes, and one token carries a code (OV) that appears nowhere else.
* 398 of the 516 annotated sentences also appear in the spreadsheet component; the other 118 appear only in the token-level files, so the two components are not one release of the text.
* Unit density: 4.167 entities per sentence; 22 (4.3%) of 516 sentences reach eight units.
* Agreement is not reported and no annotation scheme is published. The card's licence covers sentences taken from a national standard without a statement of the uploader's rights over them.

### 5.2 AutoFactory (AutoFactory)

Requirement specifications of manufacturing systems with four component types (EFFECTOR 11,788, ACTUATOR 9,143, SENSOR 8,703, PREACTUATOR 2,232). 2,358 annotated specifications, 17,134 sentences, 40,026 entities; the headline counts of the data article are reproduced by the downloaded files. Repository `huggingface.co/datasets/boudribila/AutoFactory, revision 579cc8c3fcf981a21ee8373affe98b07a5eb899a (last modified 2025-08-13)`.

* **The text is generated.** The data article describes three baseline specifications written by the dataset's authors and reformulated by three commercial language models; its ethics statement calls the dataset "a dataset derived from synthetic requirement specifications generated by large language models for manufacturing systems". In the repository of the first system, 899 reformulated paragraphs of 401 to 551 characters stand beside the one original. In the training part 7,407 of 13,686 sentences are distinct. The candidate therefore cannot serve as a *real-text* probe of the genre.
* **Unit density fails at the released unit.** The annotation marks sentence boundaries only (single blank rows). No sentence carries more than 5 entities and none reaches eight; the mean is 2.336. Specification boundaries are not part of the released annotation; by the article's headline counts (2,358 specifications) the mean would be 17.0 entities per specification, which is not a reading of the released annotation.
* Agreement is reported for a review subset of 300 specifications: token-level kappa 0.856, 0.789 and 0.924 by annotator pair (article, Table 13), with no per-type breakdown.
* Licence: the article is CC BY 4.0; the repository's licence field names no licence.

### 5.3 CODE-ACCORD (CODE-ACCORD)

Self-contained rule sentences from the building regulations of England and Finland, with four entity types (object 1,737, quality 1,717, property 545, value 298) and nine relation types: 862 sentences, 4,297 entities, 3,329 relations and 1,000 sampled `none` pairs. The article's headline counts are reproduced by the downloaded files. Zenodo record `doi 10.5281/zenodo.10210022 (v1.0.0, published 2023-11-27, CC BY 4.0)`.

* This is the only candidate that is naturally occurring requirement text of the genre with both entity and relation gold, and it passes T8 and T9.
* **T10 fails:** 125 (14.5%) of 862 sentences reach eight units on entities; with relations counted, 431 (50.3%) of 857 sentences do (mean 8.883).
* **T3 fails:** 298 value spans and the five comparison relations (315 instances) act on printed quantities without a normalisation codebook.
* **T2 is not established for relations:** the article states that unannotated entity pairs were automatically identified as unrelated (8,104 pairs, of which 1,000 were kept); relation agreement was not computed.
* The entity agreement the article reports is mean 0.37 and maximum 0.66 (two or three annotators per sentence, exact span-and-label matching, followed by curation). It is reported, so T1 passes as the test is written; the value is recorded here for the reader.
* The entity split (689 training, 173 test sentences) and the relation split are made independently: 411 of the 507 relation-test sentences lie in the entity training part, so the release has no development split common to both tasks. One sentence carries different labels in the training file and in the full file (the training file has a run of 6 ill-formed tags there); the entity counts agree between the two. 283 of 8,656 relation endpoints are not entity spans of the same sentence's entity annotation.

### 5.4 aeroBERT-NER corpus (aeroBERT-NER corpus)

Publications of the National Academy of Space Studies Board and certification requirements from Title 14 CFR. 1,432 sentences, 3,413 entities of five types (SYS 1,915, VAL 659, RES 390, ORG 302, DATETIME 147); the card's sentence count is reproduced by the downloaded file. `huggingface.co/datasets/archanatikayatray/aeroBERT-NER, revision 925662cc6c2e4577b23143658b507b6b8622512c (last modified 2023-05-20)`.

* Unit density: 2.383 entities per sentence; 40 (2.8%) of 1,432 sentences reach eight units.
* 237 sentences (16.6%) carry no entity; the integrity scan would remove them.
* Agreement is not stated on the card; the two papers are not open access and were not read.
* 659 value spans have no normalisation codebook.

## 6. Candidates not obtained, or excluded before download

**Not obtained**: extraction gold of the genre, no public release reachable.

| Candidate | Locator | Finding |
|---|---|---|
| Software requirement entity-annotation corpora (DOORS, SRE, RQA) | CAIAC (2021), doi 10.21428/594757db.507e7951; CAIAC (2022), doi 10.21428/594757db.9e433d7c | typed entity annotation of software requirements specification documents; no public release located (the publisher's pages answered HTTP 403 or timed out; the index records name no repository); not obtained |
| Chinese building fire-protection design-code NER dataset | Buildings 16 (2026) 2770, doi 10.3390/buildings16142770 | expert-annotated; the data-availability statement reads 'available on request from the corresponding author'; not public |
| Healthcare software requirement statements (noun-phrase entities) | PLOS ONE (2026), doi 10.1371/journal.pone.0361105; data record doi 10.5281/zenodo.20840646 | two annotators and an adjudicator; entities are untyped noun phrases; the data record is restricted-access (its address answered HTTP 404) and is to be opened on acceptance |
| Embedded-system functional-requirement IO entities | Journal of Information Processing 31 (2023) 143, doi 10.2197/ipsjjip.31.143 | input and output entities of embedded-system functional-requirement sentences (the abstract reports fine-tuning on 829 sentences); no public release named in the abstract; not obtained |

**Other genre with typed gold**: not requirement documents.

| Candidate | Locator | Why excluded |
|---|---|---|
| Dutch Law as a semantic role labeling dataset | doi 10.1145/3594536.3595124 (2023) | statute text, not requirement documents; role spans only |
| English legal semantic roles (Flint framework) | doi 10.1007/s10506-025-09437-x (2025) | law texts, not requirement documents |
| ContractNER | huggingface.co/datasets/agilelab-org/ContractNER_Dataset, revision d892bd10ddc9b06de6382e940cb3fec9ad35de17, Apache-2.0 | contracts from SEC filings; a genre the article already exercises through CUAD |
| GDPR and EU AI Act normative triples | huggingface.co/datasets/gitmodelmujtaba/gdpr-normative-triples, revision da77f7a0900ba605b27b6c8396e9d7a80060ec49, Apache-2.0; .../eu-ai-act-normative-triples, CDLA-Permissive-2.0 | knowledge-engineered triples over legislation; no double annotation described |
| MECorpus (Chinese mechanical equipment texts) | doi 10.1080/09544828.2024.2340392 (2024) | equipment descriptions, not requirement statements; no public release named in the abstract |

**No extraction gold**:

| Candidate | Locator | Why excluded |
|---|---|---|
| Dronology | github.com/JaneClelandHuang/Dronology (MIT); github.com/SAREC-Lab/Dronology-Community-Documentation | natural-language requirement documents of an unmanned aerial system without extraction gold |
| AeroSys Requirements Corpus | huggingface.co/datasets/meftun/aerosys-requirements, revision e831bbcf0bdb6bc5bb8d3ec49822cd27b314048b, CC BY 4.0 | a fictional product line written for a retrieval study; no extraction gold |
| Requirement-type classification sets (functional and non-functional labels, ambiguity labels) | for example huggingface.co/datasets/MariaIsabel/NFR_Spanish_requirements_classification; .../redphoenix1996/SRS-and-User-Story-Ambiguity-Dataset; .../nguyenminh871/software_requirements | one sentence-level class per item and no entity or relation spans; the class also covers the spreadsheet component of the first obtained candidate |

In all, 16 candidates or candidate families were examined: four obtained and tested, 4 not obtained, 5 of another genre and 3 without extraction gold.

## 7. Decision

No candidate passes every applicable test. **The screen gives NO-GO for all of them, and no transfer probe on the genre was run.** What the screen adds to the article's open question is a record of why none of the public datasets located could close it.

The two nearest misses are recorded for a later attempt:

* CODE-ACCORD is real requirement text with entity and relation gold, an anchor and a licence. A probe on it would need a split common to both tasks, a normalisation codebook for the comparison values and a resolution of the relation-absence question --- construction work on a third-party gold, not a transfer probe as the article defines it.
* AutoFactory reports a high agreement, but its text is generated from three baseline specifications, so it cannot speak to real requirement prose.

## 8. Limits of the screen

* The search is bounded: 31 hub queries, 8 queries against one literature index and four web searches, in English, on one day. The record shows what was found; it is not a proof that nothing else exists. Repositories indexed only in other languages were not searched.
* Four candidates were tested on their released files; the rest were classified from cards, abstracts and data-availability statements.
* T6 (the owner's blind audit) was not exercised.
* The tests were read for third-party span gold as Section 2 states. The readings were written down while the candidates were being examined; the decision rule was fixed before.
* Deviation from the plan: the plan asked for the tests on the development split only. The counts were taken over the whole released annotation, test parts included. Only counts were seen --- no annotator output was compared with any of this gold --- and since no candidate was admitted, no probe will use these test parts.
* No third-party file is redistributed. `ND2_SCREEN_COUNTS.json` holds the SHA-256 of every file read; the counts are reproduced by running `nd2_screen_counts.py` on fresh downloads of the same revisions.

## 9. Files

| File | Content |
|---|---|
| `SCREEN_RESULT.md` | this record, composed by `build_screen_record.py` |
| `ND2_SCREEN_COUNTS.json` | counts computed by `nd2_screen_counts.py` from the downloaded files, and the SHA-256 of each |
| `nd2_screen_counts.py` | the mechanical tests; usage in its header (standard library only) |
| `ND2_SOURCES.json` | facts taken from cards, articles and index records, each with its locator; the search log |
| `build_screen_record.py` | composes this record from the two JSON files and checks the headline counts |
| `ND2_ACCESS_LOG.txt` | every read of a third-party candidate file |
