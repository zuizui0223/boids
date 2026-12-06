# V31b — Prey area and along-track extent: six-region held-out survey comparison
Completed 2026-12-06 JST. Original Brough et al. (2019), [DOI 10.1371/journal.pone.0217013](https://doi.org/10.1371/journal.pone.0217013). [Original S1 File](https://doi.org/10.1371/journal.pone.0217013.s002). Source hashes verified, 136/136 complete surveys, six regions on Banks Peninsula; Penguin observed in 51 surveys, Dolphin in 75. Retrospective spatial transfer of observed survey occurrence; not a prospective prediction, actual school-level encounter, capture, biomass or independent replication of the original published association. Original paper modeled counts; our response is count >0 and our held-out scoring is distinct.
## Frozen comparison
See [NZ_V31_FREEZE.md](NZ_V31_FREEZE.md), [solver-only amendment](NZ_V31B_SOLVER_AMENDMENT.md). B: log survey distance, season, year; BA: B plus square-root cumulative school cross-section area/km; BH: B plus square-root sum of corrected school lengths/survey distance; BAH: both. Acoustic indices are not calibrated biomass or exact unique occupancy; they have Pearson r=0.804976 (raw) and r=0.859361 (sqrt). One zero-area positive-track record retained; 21 both-zero and 114 both-positive. Whole region left out; equal-region scoring and training weights; fixed ridge λ=.001,.01,.1. All 144 models met gradient tolerance after solver repair.
## Primary log loss and Brier (lower is better; six regions equally weighted)
| Species | Model | Log loss | Brier |
|---|---|---:|---:|
| Penguin | B | 0.697249 | 0.245201 |
| Penguin | BA | 0.695603 | 0.231716 |
| Penguin | BH | 0.662841 | 0.224347 |
| Penguin | BAH | 0.687108 | 0.227877 |
| Dolphin | B | 0.707247 | 0.252873 |
| Dolphin | BA | 0.640536 | 0.225691 |
| Dolphin | BH | 0.630686 | 0.220196 |
| Dolphin | BAH | 0.630467 | 0.220441 |
## Frozen contrasts
Positive = improved held-out log loss. Consistency gate requires positive mean at all three penalties and ≥5/6 regions positive at primary λ=.01. Not a significance test.
| Species | Contrast | Mean | Positive regions | Gate |
|---|---|---:|---:|---|
| Penguin | BA-BAH | 0.008494 | 4/6 | FAIL |
| Penguin | BH-BAH | -0.024267 | 4/6 | FAIL |
| Penguin | B-BA | 0.001647 | 4/6 | FAIL |
| Penguin | B-BH | 0.034408 | 4/6 | FAIL |
| Penguin | B-BAH | 0.010141 | 4/6 | FAIL |
| Penguin | BA-BH | 0.032762 | 4/6 | FAIL |
| Dolphin | BA-BAH | 0.010069 | 4/6 | FAIL |
| Dolphin | BH-BAH | 0.000218 | 2/6 | FAIL |
| Dolphin | B-BA | 0.066710 | 6/6 | PASS |
| Dolphin | B-BH | 0.076561 | 5/6 | PASS |
| Dolphin | B-BAH | 0.076779 | 4/6 | FAIL |
| Dolphin | BA-BH | 0.009850 | 4/6 | FAIL |
Penguin primary BA−BAH +0.008494, 4/6; all penalties positive but no consistency pass. Dolphin comparator +0.010069, 4/6; likewise not supported under the frozen gate. Dolphin B−BA +0.066710 (6/6), B−BH +0.076561 (5/6) pass the descriptive consistency gate. Both individual indices improve transfer beyond B for dolphins, but neither species shows a stable added-information benefit of H beyond A or vice versa. The direct area-vs-track comparison also fails for both. Do not interpret unequal gains between species as a formally tested interaction, nor nonpassing penguin results as absence of biological response. Strongly related indices and just six areas constrain identification.
## Additional descriptive seasonal summary
All six regions have higher mean area and along-track indices in summer. The equally weighted mean within-region summer-minus-winter observed survey occurrence differences are 0.131964 for penguin (4/6 positive), 0.308235 for dolphin (5/6 positive). These are post hoc descriptive calculations from the saved region-season aggregates; no p-values, no effort adjustment in these proportions, not a new inferential test. Seasonal distribution shifts, varying prey composition and survey detectability remain alternatives. No extrapolation beyond the sampled peninsula.
## Integration
v28 measured conditional association with individual detected schools versus associated-school density. v29 distinguished spatial tracking from concentration at much larger scales. V31 shows that survey-level prey information transfers more consistently for dolphins than for penguins in this compilation, and that separating two correlated prey indices does not yet provide a stable incremental gain. These endpoints cannot be pooled. A future causal test needs synchronized actual prey identity, school geometry, predator detection effort and feeding/capture outcomes across independent ecosystems.
## Provenance and access
Source audit V30c: [run 47659390610](https://github.com/zuizui0223/boids/actions/runs/47659390610), [receipt](v30_pws_nz_source_receipt.json). PWS original bird observation table 52,253 rows, years 2012/13/15/16/19, possible overlap 2015/16/19 with the advertised acoustic range; acoustic archives were too large for the bounded admission and remain unacquired. Date ambiguities and UTC alignment not resolved. Australian Phillips et al. 2022 archive metadata only. Source-only v30 and v30b did not produce biological results. 
First NZ execution [47659671407](https://github.com/zuizui0223/boids/actions/runs/47659671407) stopped at optimizer failure without output scores; solver-only repair, successful [47659800442](https://github.com/zuizui0223/boids/actions/runs/47659800442). The full result artifact has all fits, all 3,264 predictions and summary. Separate scalar arithmetic in the same run recomputed 144 fold log-loss/Brier pairs, max error 3.33e-16, synthetic checks PASS; not an independent implementation of model fitting. [Saved receipt](nz_v31b_summary.json) contains all 36 contrast sets, all primary folds, regional/seasonal summaries. No successful biological model rerun. All earlier frozen results retained. No global effect estimate or new causal/Boids mechanism established.
