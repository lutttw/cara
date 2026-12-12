# E7 — What acceptance statistics recent LLM-annotation papers actually report

Date of survey: 2026-12-06. Scope: bounded survey of works cited in Sections 1–2 and Table 1 of the
CARA manuscript (frozen `manuscript_fulltext.md`, `refs_eswa.bib`, citation keys resolved from
`manuscript_eswa.tex`) that report an LLM-based annotation pipeline and state how annotation quality
was assessed. Every row was retrieved on 2026-12-06; quotes are verbatim from the retrieved text.
Verification statuses: VERIFIED-FULLTEXT (paper text beyond the abstract retrieved), VERIFIED-ABSTRACT
(abstract/landing-page record retrieved, full text not), UNREACHABLE (page or PDF could not be retrieved).

## Main table (15 core works)

| # | Bib key | Identifier | What acceptance / quality statistic it reports | Verbatim quote (≤25 words) | Quote location | Status |
|---|---------|------------|------------------------------------------------|----------------------------|----------------|--------|
| 1 | `ding2023` | DOI 10.18653/v1/2023.acl-long.626 (ACL 2023, pp. 11173–11195) | Comparison of GPT-3 annotations against traditional (human) annotation methods; metric detail is in the full text, not the retrieved abstract | "evaluate the performance of GPT-3 as a data annotator by comparing it with traditional data annotation methods" | Abstract (ACL Anthology landing page) | VERIFIED-ABSTRACT |
| 2 | `ziems2024` | DOI 10.1162/coli_a_00502 (Computational Linguistics 50(1):237–291, 2024) | Accuracy/agreement of 13 LLMs on 25 CSS benchmarks against human annotations | "LLMs fail to outperform the best fine-tuned models but still achieve fair levels of agreement with humans" | Abstract (ACL Anthology 2024.cl-1.8) | VERIFIED-ABSTRACT |
| 3 | `gilardi2023` | DOI 10.1073/pnas.2305016120; arXiv:2303.15056 (PNAS 120(30), 2023) | Raw intercoder agreement of ChatGPT annotations plus accuracy versus crowd workers and trained annotators | "ChatGPT's intercoder agreement exceeds that of both crowd-workers and trained annotators for all tasks" | Abstract (arXiv:2303.15056) | VERIFIED-ABSTRACT |
| 4 | `li2023coannot` | DOI 10.18653/v1/2023.emnlp-main.92 (EMNLP 2023, pp. 1487–1505) | Uncertainty-guided human–LLM allocation; quality read as task performance versus a random-allocation baseline (detail in full text) | "with up to 21% performance improvement over random baseline" | Abstract (ACL Anthology landing page) | VERIFIED-ABSTRACT |
| 5 | `xiao2023freeal` | DOI 10.18653/v1/2023.emnlp-main.896 (EMNLP 2023, pp. 14520–14535) | Human-free pipeline (LLM annotator + SLM filter); quality read as zero-shot accuracy on benchmark datasets | "Extensive experiments on eight benchmark datasets demonstrate that FreeAL largely enhances the zero-shot performances for both SLM and LLM without any human supervision" | Abstract (ACL Anthology landing page) | VERIFIED-ABSTRACT |
| 6 | `wang2023sc` | arXiv:2203.11171 (ICLR 2023) | Majority-vote over sampled reasoning paths (self-consistency) as the quality mechanism; accuracy gains on benchmark gold (GSM8K +17.9% etc.) | "selects the most consistent answer by marginalizing out the sampled reasoning paths" | Abstract (arXiv:2203.11171) | VERIFIED-ABSTRACT |
| 7 | `tornberg2024coders` | DOI 10.1177/08944393241286471 (Social Science Computer Review 43(6):1181–1195) | Accuracy versus expert coders and supervised classifiers, plus a raw inter-coder reliability figure (statistic not named in abstract) | "In the US context, it achieves an accuracy of 0.934 and an inter-coder reliability of 0.982" | Abstract (Crossref-deposited record for the DOI) | VERIFIED-ABSTRACT |
| 8 | `reiss2023reliability` | arXiv:2304.11085 (2023) | Consistency of ChatGPT zero-shot annotation across repetitions/prompt variants read against reliability thresholds; human-annotated validation advised | "consistency in ChatGPT's classification output can fall short of scientific thresholds for reliability" | Abstract (arXiv:2304.11085) | VERIFIED-ABSTRACT |
| 9 | `khan2025emotions` | DOI 10.1016/j.eswa.2024.125524 (Expert Systems with Applications 261:125524, 2025) | Disagreements between human and ChatGPT annotations resolved by ChatGPT negotiation; reconciled labels used as the truth set (no independent gold) | "ChatGPT is utilized as a negotiator to develop a single truth set by removing conflict between the human annotators and ChatGPT" | Introduction, contribution list (publisher full-text page, ScienceDirect) | VERIFIED-FULLTEXT |
| 10 | `wang2027cxr` | DOI 10.1016/j.eswa.2026.134237 (ESWA 333:134237, 2027); preprint arXiv:2601.16753 | Comparison against gold: five LLMs evaluated on 500 manually annotated reports; F1 gains over existing annotation solutions | "We evaluate and compare five mainstream LLMs on these two tasks using 500 manually annotated reports" | Abstract (arXiv:2601.16753) | VERIFIED-ABSTRACT |
| 11 | `scarinci2026` | DOI 10.18653/2026.emnlp-industry.30 (EMNLP 2026 Industry Track, pp. 497–518) | Majority-vote LLM arena labeling validated against expert labels with a chance-corrected coefficient; disagreement adjudicated by experts | "The majority vote ensemble agrees with expert labels at Cohen's κ = 0.92 (95.0% agreement)" | Abstract (ACL Anthology landing page) | VERIFIED-ABSTRACT |
| 12 | `zhu2025medagent` | arXiv:2510.10185 (v3, 2026) | Expert-validated audit taxonomy of multi-agent consensus failures; consensus processes scored against expert confirmation, not agreement alone | "final answers often substitute authority or majority count for evidence checking" | Abstract (arXiv:2510.10185) | VERIFIED-ABSTRACT |
| 13 | `lian2026admitor` | arXiv:2608.15565 (v7, 26 Nov 2026) | Agreement-based certification of LLM-generated optimization models across three model families; certificate error rate checked against benchmark labels | "the error rate of such a certificate equals the share of data errors up to the odds of a shared modeling error" | Abstract (arXiv:2608.15565) | VERIFIED-ABSTRACT |
| 14 | `ban2026spurious` | arXiv:2602.06526 (accepted ICLR 2026) | Agreement-based multi-agent debate for relevance labels; quality read as labeling accuracy and human escalation rate | "achieving 95.2% labeling accuracy with only 3.5% human involvement" | Abstract (arXiv:2602.06526) | VERIFIED-ABSTRACT |
| 15 | `wang2026memory` | arXiv:2611.02273 (Nov 2026) | Audits of LLM annotation using constructed counterfactual/control items under evidence insufficiency | "Trustworthy LLM annotation requires audits that test evidence absence, account for incentives in annotation instructions, and evaluate the attribute-specific trade-offs of mitigation" | Conclusion (arXiv landing page) | VERIFIED-ABSTRACT |

## Also checked (cited in Sections 1–2, on-topic; kept out of the core table to respect the 15-work target)

| # | Bib key | Identifier | What statistic | Quote | Location | Status |
|---|---------|------------|----------------|-------|----------|--------|
| 16 | `cheng2024annotation` | arXiv:2412.14461 (v4, May 2026) | Measurement-error decomposition (guideline/baseline/prompt/model-induced); validation across nine tasks by statistical tests, no agreement coefficient in abstract | "Empirical validation across nine management research tasks confirms that these interventions reduce measurement error" | Abstract (arXiv:2412.14461) | VERIFIED-ABSTRACT |
| 17 | `hossain` | DOI 10.18653/2026.emnlp-main.2037 (EMNLP 2026, pp. 46409–46466) | Accuracy of inter-prompt unanimity (consistency signal) on clean tasks; correctness implied by reference labels | "Inter-prompt unanimity achieves 72–94% accuracy at 71–90% coverage on clean tasks" | Abstract (ACL Anthology landing page) | VERIFIED-ABSTRACT |
| 18 | `zhang2026noisellm` | DOI 10.1016/j.eswa.2026.132572 (ESWA 324:132572, 2026) | Not retrievable — publisher page returned a captcha; Crossref/Semantic Scholar confirm metadata (title, authors, venue, year, DOI) but carry no abstract, so no statistic could be quoted | — (no quote; nothing reportable) | — | UNREACHABLE (metadata verified via Crossref) |

## Retrieval notes and caveats

- PNAS and Sage publisher pages blocked retrieval (HTTP 403 / timeout); `gilardi2023` was verified from
  its arXiv version and `tornberg2024coders` from the publisher-deposited Crossref abstract.
- `wang2027cxr`: the arXiv preprint's current title reads "Standardizing Longitudinal Radiology Report
  Evaluation via Large Language Model Annotation", while the journal record (Crossref) and the bib use
  "Standardizing longitudinal chest X-ray report evaluation via large language model annotation" —
  same DOI/authors/venue; the title wording differs between preprint and journal record. Flagged, not resolved.
- `khan2025emotions`: the retrieved publisher text confirms the ChatGPT-as-negotiator practice, but the
  Cohen's κ = 0.40 figure the manuscript attributes to this paper sits in paywalled sections and was NOT
  verifiable in this survey.
- ACL Anthology rows were verified from landing pages (abstract); the corresponding full-text PDFs were
  not fetched, so metric-level details for rows 1 and 4 rest on the full text not retrieved here.
- The κ glyph in row 11 normalizes the mathematical-italic character as rendered on the retrieved page.

## Landis & Koch (1977) verification (reviewer's threshold question)

- Bibliographic details VERIFIED via the PubMed record (PMID 843571): Landis JR, Koch GG,
  "The measurement of observer agreement for categorical data", Biometrics, 1977 Mar; 33(1):159–74.
- The original 1977 full text was NOT retrievable in this survey (JSTOR paywall; ScienceOpen 403; no
  open .edu/.ac.uk copy found). The bands were verified from the retrieved full text of Viera AJ,
  Garrett JM, "Understanding Interobserver Agreement: The Kappa Statistic", Family Medicine
  2005;37(5):360–3, whose Table 2 reproduces "a commonly cited scale" and cites Landis & Koch as its
  reference 3: < 0 less than chance; 0.01–0.20 slight; 0.21–0.40 fair; 0.41–0.60 moderate;
  0.61–0.80 substantial; 0.81–0.99 almost perfect.
- Comparison in one sentence: on the Landis & Koch scale, a configuration with κ = 0.24–0.27 sits in the
  "fair agreement" band (0.21–0.40), two bands below "substantial agreement" (0.61–0.80), so any
  requirement of Landis-and-Koch-"substantial" agreement rejects such configurations.
- Two honesty caveats: Landis & Koch present the bands as descriptive interpretation categories, not as
  an acceptance rule; and the reviewer's second convention (κ ≥ 0.67 "sometimes required in annotation
  guidelines") was not retrieved from any source here, so it is not asserted.

## Honest summary (what the sample does and does not support)

Across the 18 checked works (17 with retrieved evidence, 1 unreachable), the dominant quality evidence
is comparison against a human or benchmark gold reference (10 of the 16 core+extra works with a
retrievable statistic: ding2023, ziems2024, gilardi2023, li2023coannot, xiao2023freeal, wang2023sc,
tornberg2024coders, wang2027cxr, zhu2025medagent, scarinci2026), while uncorrected agreement or
consistency among model outputs is the headline quality signal in at least six (gilardi2023, wang2023sc,
reiss2023reliability, khan2025emotions — negotiated consensus used as the truth set, ban2026spurious,
lian2026admitor, with hossain's unanimity accuracy a further instance). Only one work in the sample
reports a chance-corrected coefficient as quality evidence against a gold reference (scarinci2026,
Cohen's κ = 0.92 with expert labels), two more report an unnamed "intercoder agreement"/"inter-coder
reliability" number (gilardi2023, tornberg2024coders), and none of the retrieved texts uses a
chance-corrected coefficient as an acceptance threshold. The sample is exactly the set of works the
manuscript cites, so it can support a softened premise ("cited LLM-annotation studies commonly report
agreement/consistency and gold-set comparisons, rarely chance-corrected coefficients, and none applies
a coefficient threshold at acceptance") but it is not a systematic review and cannot quantify field-wide
practice. Notably, the one verified κ-based pipeline (scarinci2026) passes its own experts against a
κ = 0.92 standard, which is consistent with, though not proof of, the manuscript's claim that ordinary
practice would treat κ ≈ 0.24–0.27 as unacceptable under conventional bands.
