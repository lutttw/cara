# Figures: scripts, inputs, commands

One runnable script per figure of the article (matplotlib only, CPU, no network). Run any script
from the repository root, e.g.

```bash
python figures/ef_pipeline.py
```

Outputs (PDF, PNG 600 dpi, SVG, EPS) are written to `figures/out/`, created on demand. Every
script is drawn at final printed size, text kept editable (`pdf.fonttype 42`,
`svg.fonttype none`); the smallest lettering is 8 pt in the supplementary figures, 6.5 pt in the
data figures of the article and 5.7 pt in the schematic Fig. 1.

## Script → figure map (frozen manuscript, `Figure_N.pdf` file names)

| Script | Article figure | Frozen file | Reads (all inside this repository) |
|---|---|---|---|
| `ef_pipeline.py` | Main Fig. 1 (system overview) | `Figure_1.pdf` | nothing (self-contained drawing) |
| `ef_shape.py` | Main Fig. 2, top (agreement / accuracy vs dose) | `Figure_2.pdf` | `runs/CONCORD/CIV_PHENOMENON.json` |
| `ef_heat.py` | Main Fig. 2, bottom (detection recall by stratum) | `Figure_3.pdf` | `runs/CONCORD/CIV_DET_MATRIX.json`, `runs/CONCORD/CIV_DETECT_EXTRA.json`, plus shipped snapshots `figures/ef_heat_matrix_strict.json`, `figures/ef_heat_strata_strict.json`, `figures/ef_heat_matrix_strict_extra.json` |
| `ef_compare.py` | Main Fig. 3 (label-free baselines) | `Figure_11.pdf` | `figures/ef_compare_data.json` |
| `ef_transfer2.py` | Main Fig. 4 (transfer to real texts) | `Figure_10.pdf` | `runs/CONCORD/SCIERC_TRANSFER.json`, `runs/CONCORD/HACRED_TRANSFER.json` |
| `ef_runs.py` | Main Fig. 5 (real-gold program) | `Figure_12.pdf` | `figures/ef_runs_data.json` |
| `ef_ablation.py` | Supp. S1 (ablation) | `Figure_6.pdf` | `runs/CONCORD/FINAL_CIV.json` |
| `ef_oc.py` | Supp. S2 (operating characteristic) | `Figure_9.pdf` | `runs/CONCORD/CIV_OC.json`, `runs/CONCORD/POOL_BASELINES.json`, `runs/CONCORD/CIV_SEEDS.json`, `runs/CONCORD/FINAL_CIV.json`, `runs/CONCORD/CIV_COMPOSITION.json` |
| `ef_forest.py` | Supp. S3 (paired differences) | `Figure_5.pdf` | `runs/CONCORD/FINAL_CIV.json`, `runs/CONCORD/CIV_DS_PAIRED.json` |
| `ef_comp.py` | Supp. S4 (baselines composed with guideline layers) | `Figure_4.pdf` | `runs/CONCORD/CIV_COMPOSITION.json` |

## Style modules

* `cara_figstyle.py` — palette, fonts, panel letters. In this release the authors' build-time
  panel-alignment validator (a read-only QA tool of their local figure skill) is replaced by a
  vendored no-op with the same name and signature; it does not alter any drawing and writes
  nothing. Outputs therefore ship without the authors' internal alignment JSONs.
* `efig_common.py` — shared axes style, figure widths, zero-crop export; writes to `figures/out/`.

## Aggregate records under `runs/CONCORD/`

Every record the scripts read ships under `runs/CONCORD/` (aggregate JSONs of the CONCORD
program, no benchmark text), including `CIV_PHENOMENON.json`, `CIV_DET_MATRIX.json`,
`CIV_DETECT_EXTRA.json`, `CIV_SEEDS.json` and `POOL_BASELINES.json` (released under this name;
it is the pool-baseline record of the authors' review workspace, see the README provenance
notes).

## Provenance

These are portable release variants of the authors' original figure scripts: the only changes are
repository-relative input paths (`runs/CONCORD/`), on-demand output to `figures/out/`, and the
vendored no-op for the alignment validator. Drawing code and Chinese comments are unchanged; the
frozen figure PDFs in the article were produced from these scripts' originals with identical
drawing code.
