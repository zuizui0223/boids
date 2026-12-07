# V45 — Independent wild and laboratory shoal prediction: local spacing and group-wide extent
2026-12-07 JST. Source admission V44: Tiddy climate supplement HTTP403; Swanson five-tetra source HTTP401 after metadata, no model; Ward original four small files verified; MacGregor original summary and readme verified (CP1252 decoding for README). Ward file named README unexpectedly contained numerical data during source audit, hence exploratory not outcome-blind. Full V44 audit retained. Original Ward et al. (2017) DOI 10.1098/rsos.170043/data 10.5061/dryad.4kd16; MacGregor & Ioannou (2021) DOI 10.1098/rsos.210655/data 10.5061/dryad.547d7wm8p. Same species Gasterosteus aculeatus, separate original samples; no species-level or cross-environment causal contrast. No prior successful biological analysis rerun.
Predeclared comparisons committed in 16d4a789b04200cac581a007a37083a712b079e3. [Successful run 47738539357](https://github.com/zuizui0223/boids/actions/runs/47738539357), job 146364161184. 53/53 wild group rows and 416/416 lab interval rows (12 shoals) admitted; no exclusions. Lab eight fish per group. Entire groups held out and equal-group weights; same rows in all models. Train-only scaling, fixed ridge penalties .001/.01/.1, squared error of contemporaneous observed polarization. Numerical normal-equation residuals <=1.12e-16; synthetic check PASS. No p-values/CI. Compact receipt includes every contrast and all primary per-group gains, full fits/losses are in workflow artifact. Descriptive leave-one-score-out ranges are not refits.
## Primary result
Wild S (speed/body length) MSE 0.010971; S+L (local nearest-neighbor distance/body length) 0.009365, 14.64% lower. Positive in 29/53, below the frozen 2/3 gate; all penalties positive on average. Richer baseline Q also includes group size and speed CV: local distance adds 0.000660 MSE improvement, 30/53. This is not a refutation of Ward's published in-sample association, nor a test of causal schooling rules.
Lab S centroid speed MSE 0.007323, SL 0.003636, 50.35% lower, 9/12 positive; all three penalties have positive mean, primary descriptive gate PASS. Centroid speed is mechanically related to swimming directions; neither speed nor spacing is exogenous. Day adjustment retains positive average gains (9/12 at .01). Different measurements and designs prohibit formal comparisons between the two studies or claiming that lab versus wild conditions modify the association.
## Secondary, lab global hull extent
| Model | Equal-shoal held-out MSE at .01 |
|---|---:|
| Intercept | 0.016847 |
| Speed | 0.007323 |
| Local distance only | 0.005412 |
| Global hull extent only | 0.002940 |
| Speed + local | 0.003636 |
| Speed + hull | 0.001986 |
| Speed + local + hull | 0.001789 |
Global hull extent (sqrt convex hull area, logged) alone improves over local NND alone in 11/12 shoals at every penalty. Relative MSE decrease 45.69% at .01. Adding hull extent to SL improves in 12/12 at all penalties, 50.80% lower error at .01. Conversely adding local NND to SH has small positive improvement 0.00019741 (9/12) at .01 and negative mean at .1 (0/12 positive). These are prespecified secondary descriptive contrasts; not an independent confirmatory gate, and correlated geometric metrics are not separate causal effects. Lab source uses medians across frames per interval: mean NND, hull area, centroid speed, polarization. Field centroid distance is individually scaled, not absolute extent, so this global-versus-local comparison was not carried out in the field. 
**Ecological scope:** Global packing extent can provide additional statistical information about simultaneous collective directional order beyond local spacing in fixed-size lab shoals. Group-wide spatial coherence is distinct from nearest-neighbor proximity, but no proof of global control, local interaction failure, predator defence or environmental sensitivity. Across the two sources, local spacing's incremental utility is not uniformly strong. Prior V42 geometry stop and V43 guppy crossover remain unchanged. Do not combine source estimates into one meta-effect. Next genuinely macro validation requires multiple species with homologous local and global geometry and an independent disturbance or predator context. Tiddy et al. 2024 climate review DOI 10.1111/brv.13111, and pollution review DOI 10.1016/j.envpol.2024.125017 (the latter reports no consistent turbidity effect), are prior published context rather than new model results.
## All contrasts
Positive means second model improves error. Omission ranges are arithmetic means of all but one fixed group score.
| Source | Penalty | Model pair | Mean gain | Positive groups | Omission range |
|---|---:|---|---:|---:|---|
| ward | 0.001 | S-SL | 0.00160124 | 29/53 | 0.00105198 to 0.00218505 |
| ward | 0.001 | I-L | 0.00553468 | 32/53 | 0.00384892 to 0.00673524 |
| ward | 0.001 | I-S | 0.02260558 | 39/53 | 0.02026911 to 0.02352208 |
| ward | 0.001 | Q-QL | 0.00065187 | 31/53 | 0.00027243 to 0.00097377 |
| ward | 0.01 | S-SL | 0.00160592 | 29/53 | 0.00105445 to 0.00217957 |
| ward | 0.01 | I-L | 0.00554486 | 32/53 | 0.00387263 to 0.00673356 |
| ward | 0.01 | I-S | 0.02261000 | 39/53 | 0.02028997 to 0.02352149 |
| ward | 0.01 | Q-QL | 0.00065989 | 30/53 | 0.00028301 to 0.00098095 |
| ward | 0.1 | S-SL | 0.00166478 | 30/53 | 0.00109703 to 0.00214486 |
| ward | 0.1 | I-L | 0.00558838 | 32/53 | 0.00404047 to 0.00667009 |
| ward | 0.1 | I-S | 0.02248009 | 39/53 | 0.02031335 to 0.02334338 |
| ward | 0.1 | Q-QL | 0.00073263 | 29/53 | 0.00038758 to 0.00104384 |
| lab | 0.001 | S-SL | 0.00368918 | 9/12 | 0.00250977 to 0.00414058 |
| lab | 0.001 | I-L | 0.01143617 | 12/12 | 0.00996992 to 0.01226797 |
| lab | 0.001 | I-H | 0.01390390 | 12/12 | 0.01236935 to 0.01471251 |
| lab | 0.001 | L-H | 0.00246773 | 11/12 | 0.00218688 to 0.00287444 |
| lab | 0.001 | I-S | 0.00951814 | 11/12 | 0.00750618 to 0.01071697 |
| lab | 0.001 | S-SH | 0.00534198 | 11/12 | 0.00392552 to 0.00588316 |
| lab | 0.001 | SL-SLH | 0.00185274 | 12/12 | 0.00141183 to 0.00200423 |
| lab | 0.001 | SH-SLH | 0.00019995 | 9/12 | 0.00012160 to 0.00026165 |
| lab | 0.001 | D-DL | 0.00324013 | 9/12 | 0.00243252 to 0.00363873 |
| lab | 0.01 | S-SL | 0.00368684 | 9/12 | 0.00251482 to 0.00413479 |
| lab | 0.01 | I-L | 0.01143434 | 12/12 | 0.00997719 to 0.01226191 |
| lab | 0.01 | I-H | 0.01390719 | 12/12 | 0.01238331 to 0.01471468 |
| lab | 0.01 | L-H | 0.00247286 | 11/12 | 0.00219323 to 0.00286632 |
| lab | 0.01 | I-S | 0.00952374 | 11/12 | 0.00751149 to 0.01071441 |
| lab | 0.01 | S-SH | 0.00533656 | 11/12 | 0.00392271 to 0.00587400 |
| lab | 0.01 | SL-SLH | 0.00184713 | 12/12 | 0.00144555 to 0.00197258 |
| lab | 0.01 | SH-SLH | 0.00019741 | 9/12 | 0.00015102 to 0.00023337 |
| lab | 0.01 | D-DL | 0.00323445 | 9/12 | 0.00243155 to 0.00362884 |
| lab | 0.1 | S-SL | 0.00369387 | 10/12 | 0.00259100 to 0.00411284 |
| lab | 0.1 | I-L | 0.01133499 | 12/12 | 0.00996389 to 0.01212146 |
| lab | 0.1 | I-H | 0.01383208 | 12/12 | 0.01240769 to 0.01462433 |
| lab | 0.1 | L-H | 0.00249709 | 11/12 | 0.00222969 to 0.00277805 |
| lab | 0.1 | I-S | 0.00950004 | 11/12 | 0.00750018 to 0.01061435 |
| lab | 0.1 | S-SH | 0.00529477 | 11/12 | 0.00392787 to 0.00579959 |
| lab | 0.1 | SL-SLH | 0.00150251 | 12/12 | 0.00120266 to 0.00159964 |
| lab | 0.1 | SH-SLH | -0.00009839 | 0/12 | -0.00010709 to -0.00008703 |
| lab | 0.1 | D-DL | 0.00320435 | 10/12 | 0.00244196 to 0.00356532 |
