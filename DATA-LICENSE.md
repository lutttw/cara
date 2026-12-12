# Data licence

The synthetic corpora and gold under `data/` and our annotation outputs under `outputs/` are
released under Creative Commons Attribution 4.0 International (CC BY 4.0),
https://creativecommons.org/licenses/by/4.0/.

Public benchmarks are not redistributed here. Our annotation outputs on them (`outputs/SCIERC/`,
`outputs/HACRED/` — document ids, short extracted spans, relations and model-output tails, not the
benchmark text) and readings derived from the benchmarks are released under CC BY 4.0 with
attribution to the benchmark; the benchmark data themselves remain under their own licences. The
same basis covers the other released extracts of public-benchmark material: the per-document gate
predictions of run 11 (`runs/real_gold/screening/v17_gate_predictions.jsonl` — predicted entity
spans and document ids for the 100 gate articles, no benchmark text), and the per-call outputs of
the model-proxy check (`runs/r15/outputs/` — model outputs on the synthetic contested items and on
the annotations of the author team, no third-party text) of the SciERC adaptation (`runs/r16/outputs/`
— the single-candidate re-read outputs on the synthetic X2 items, and per-call outputs on 20 synthetic references and on 20 real gate articles of that benchmark: short
extracted spans with document ids, on the same basis as `outputs/SCIERC/`, no benchmark text). Run records under `runs/` (pre-registrations, verdicts, access logs, operands,
errata and the other non-code records) are released under CC BY 4.0. No benchmark document is
redistributed: the SciERC training split read by `runs/r16/e1_train.py` is not in the release
(`e1_prep.py` rebuilds it from the official distribution of the benchmark), and the run-12 re-audit
ledger (`runs/real_gold/screening/V12_LEDGER_REAUDIT.json` and `.md`) carries only short evidence
quotations from Kleister-NDA contracts next to the gold values they were checked against --- quotations with
attribution to the benchmark, not a redistribution of its documents. Annotation guidelines (`guidelines/`): CC BY 4.0.
