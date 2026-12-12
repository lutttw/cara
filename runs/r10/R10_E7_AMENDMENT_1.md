# R10 E7 — Amendment 1 (2026-12-10): full-text re-check of the Ban et al. (2026) row and summary-text correction

Status: **in force**. This amendment corrects one row and two prose summaries of the survey recorded
in `R10_E7_ACCEPTANCE_STATS_SURVEY.json` / `.md` (both files are frozen and stay unchanged; this file
is the correction of record). Triggered by the handling editor's post-review source check during the
author-requested simulated review of 2026-12-10 (round 25); the re-coding decision below was made by
the author on the same day.

## 1. What was retrieved, and when

The full text of Ban et al. 2026 (arXiv:2602.06526, "Completing Missing Annotation: Multi-Agent
Debate for Accurate and Scalable Relevant Assessment for IR Benchmarks"; the survey had it
VERIFIED-ABSTRACT from the arXiv abstract page) was retrieved on **2026-12-10** as the arXiv HTML
rendering of v1, and read in full. The row's other identifications are unchanged: the work is
accepted at ICLR 2026 per its arXiv heading, and the quoted abstract numbers (95.2 % labelling
accuracy, 3.5 % human involvement) appear in the full text ("balanced accuracy of 95.2 %, surpassing
the 93.8 % by Human-Only, while requiring escalation in only 3.5 % of the cases").

## 2. What the full text shows (verbatim evidence)

1. **The work itself uses the survey's target term.** "spurious consensus" occurs eight times in the
   body (plus "spurious agreement" twice), e.g. "A central validity concern in multi-agent debates is
   whether consensus reflects genuine convergence or spurious agreement due to stochastic
   fluctuations." Appendix B.3 defines and measures a "spurious consensus rate" (651 round-1
   consensus instances carried to round 5; rates 5.0 % / 3.9 % / 5.0 % / 5.1 % / 5.1 % across R1–R5),
   and states "increasing the number of debate rounds does not consistently reduce the spurious
   consensus rate" and "using more than two rounds carries a risk of amplifying spurious consensus".
   The two debating agents default to the same model family ("DREAM uses two Llama3.3-70B-Instruct
   models"), and the unit of assessment is the item-level relevance label of a (query, chunk) pair.
2. **Its quality evidence is a comparison against human gold.** "We measure auto-labeling accuracy on
   non-escalated cases by comparing the estimated labels with the expert ground-truth, and we also
   report the escalation ratio to humans." The evaluation set is 700 query-answer pairs with
   ground-truth relevance labels collected from "expert human annotators, consisting of
   graduate-level NLP specialists".

## 3. Corrections

### 3.1 The manuscript sentence (§2) that this survey backed

The article's §2 said the survey row's class relied on a reading that "goes beyond its retrieved
abstract". That sentence is withdrawn in the current revision: the diagnosis of spurious consensus is
the cited work's own (evidence in §2.1 above), not the article's extrapolation, and the article's
§2 sentence now states the work's contribution directly. Table S49's row is corrected accordingly
(class and verification status below); the survey JSON/MD are corrected by this amendment, not
rewritten.

### 3.2 Table S49 row for `ban2026spurious` (old → new)

- What it reports: "Agreement-based multi-round debate with AI-to-human escalation; quality read as
  labeling accuracy (95.2 %) and human involvement (3.5 %); expert-disconfirmation detail not in
  abstract" → "Multi-round debate between two agents of one model family, with AI-to-human
  escalation; a spurious-consensus rate of 3.9–5.1 % across debate rounds; quality read as labelling
  accuracy against expert ground-truth labels (95.2 %) and escalation rate (3.5 %)"
- Class: **Neither → Gold comparison** (the row's quality evidence compares labels against expert
  ground-truth, which is the survey's own definition of the class).
- Verification: **abstract → full text** (retrieved 2026-12-10).

### 3.3 Class counts (article §1, footnote 1, abstract, and Section S8.9 prose)

With `ban2026spurious` moved from "Neither" to "Gold comparison", the counts over the 17 works with
retrieved evidence become: **2 agreement-only, 2 both, 8 gold-comparison-only, 5 neither** (was
2 / 2 / 7 / 6). Consequently the article's "nine compare against gold" becomes "ten compare against
gold" in the abstract and §1, and Section S8.9's "nine compare" becomes "ten compare". The
"four report uncorrected agreement" count is unchanged (the row carries no uncorrected-agreement
tag). The per-work tags in the frozen survey JSON are the source of truth and are unchanged except
as recorded in §3.2; `cheng2024annotation` and `zhu2025medagent` keep their "Neither" class under the
author's ruling of 2026-12-10.

### 3.4 The prose summaries in the survey files are superseded

The `summary` field of the JSON and the "Honest summary" section of the MD predate the survey's own
final per-work coding and disagree with it and with the article: the JSON summary says "10 works"
for the gold-comparison class and "at least six" for the agreement class (naming `wang2023sc` and
`zhu2025medagent` on the former and `khan2025emotions` on the latter, contrary to their tags), while
the tags and the article say 9 (now 10) and 4. **Those two prose summaries are superseded by the
per-work tags as of this amendment**; readers should take the counts from the tags (or from Table
S49), not from the summaries. The files themselves are not edited.

### 3.5 Version note (no correction needed)

`lian2026admitor` is recorded as "arXiv:2608.15565 (v7, 26 November 2026)". As of 2026-12-10 arXiv
lists v8 (6 December 2026) as the current version with the same title and authors; the survey's
snapshot note describes the version retrieved at survey time and stands as history.

## 4. Where the corrected values are printed

Article abstract and §1 (counts), §2 (Ban sentence), footnote 1 (counts), Section S8.9 (count),
Table S49 (row), all in the revision that follows this amendment; the release ships this file next
to the frozen survey files.
