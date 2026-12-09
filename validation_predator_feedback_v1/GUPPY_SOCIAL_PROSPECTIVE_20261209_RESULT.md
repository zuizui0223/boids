# Prospective individual sociality and next-session foraging — 2026-12-09 JST

Snijders et al. 2026, DOI [10.1002/oik.12639](https://doi.org/10.1002/oik.12639), OSF 75vtn, 2019 Experiment 1. Original paper already addresses group social change, motivation and patch arrival. This is a different temporally ordered prediction endpoint using the same original experiment, not independent replication. No prior successful fit rerun.

## Source and chronology
Source audit [48305817279](https://github.com/zuizui0223/boids/actions/runs/48305817279): all 140 IDs match across trial and social tables, zero pool/batch/sex/size conflicts, 840 unique individual-treatment-network observations, all social-time fractions valid. Author-code chronology [48306094578](https://github.com/zuizui0223/boids/actions/runs/48306094578) verifies lines 211–220, 265 and 269; Network is sequential 1–6, three ordered sessions per day, stationary proportion estimated from transitions. Original Table 1 identifies S0–F1–S1–F2–S2 food day. Treatment and food-day mapping verified for every individual. S2 and control observations never used as predictors. Social and trial hashes pinned to verified source. Same admission as prior access conversion: 2,136 food presentations, 16,625 member-presentations, 3,852 arrivals, 2,538 observed feeding indicators, 2,160 controls and 6 unreliable food trials excluded, exact known OID.3830 conflict excluded. No rerun of previous order/crowding endpoints. All 140 fish, 18 batches, 4 pools, at least 43 valid presentations per fish per session. Pool sizes P1 47, P2 24, P3 47, P4 22.

## New prediction test
Protocol 197da4445cf4ece99fa4ff13d7e323a31f2bcf19; implementation af8b5b38107ac1e16cbdcccea9d77cc887d3b9fb; workflow 0cdf9e59a031b60685060644f8af9bf0c4218328. [Completed run 48306494206](https://github.com/zuizui0223/boids/actions/runs/48306494206), job 148312134583. B includes sex, log body size, group size, food day, F1 arrival and observed feeding fractions, S0 and batch means of F1 arrival/feeding and S0. BS adds individual S1−S0. BG instead adds batch mean social change; BGI adds individual deviation from batch mean to BG. Train-only scaling, fixed ridge penalties, equal heldout units, individual-equal within unit. Primary whole-pool holdout F2 feeding fraction among all presentations; secondary arrival and batch holdout. Response is probability of at least one observed bite, not bite count, mass or energy. No future response predictors.

| Panel | Lambda | B MSE | BS MSE | Relative reduction (%) | Positive units | Omission gain range |
|---|---:|---:|---:|---:|---:|---|
| pool_feeding | 0.001 | 0.012645176 | 0.012663492 | -0.145 | 2/4 | -0.000155713 to 0.000076270 |
| pool_feeding | 0.01 | 0.010069335 | 0.010113929 | -0.443 | 2/4 | -0.000152894 to 0.000039962 |
| pool_feeding | 0.1 | 0.008311605 | 0.008405881 | -1.134 | 1/4 | -0.000130176 to -0.000041169 |
| pool_arrival | 0.001 | 0.010894984 | 0.010944748 | -0.457 | 2/4 | -0.000169345 to 0.000097692 |
| pool_arrival | 0.01 | 0.009970507 | 0.010001662 | -0.312 | 2/4 | -0.000139334 to 0.000080842 |
| pool_arrival | 0.1 | 0.008879411 | 0.008848343 | 0.350 | 2/4 | -0.000012223 to 0.000073583 |
| batch_feeding | 0.001 | 0.010325937 | 0.010482491 | -1.516 | 9/18 | -0.000184310 to -0.000066685 |
| batch_feeding | 0.01 | 0.010140230 | 0.010289473 | -1.472 | 9/18 | -0.000176508 to -0.000061509 |
| batch_feeding | 0.1 | 0.009464958 | 0.009584606 | -1.264 | 8/18 | -0.000147073 to -0.000038328 |
| batch_arrival | 0.001 | 0.009785258 | 0.009906407 | -1.238 | 11/18 | -0.000170856 to -0.000039365 |
| batch_arrival | 0.01 | 0.009639100 | 0.009753841 | -1.190 | 11/18 | -0.000161322 to -0.000032586 |
| batch_arrival | 0.1 | 0.009177660 | 0.009257802 | -0.873 | 12/18 | -0.000118196 to 0.000001602 |

Primary FAIL; adding individual social change worsens mean feeding MSE at all three penalties. At .01 pool feeding −0.4429%, 2/4 positive, pool arrival −0.3125%, 2/4; batch feeding −1.4718%, 9/18; batch arrival −1.1904%, 11/18. All four prespecified transfer consistency gates fail (only pool arrival at .1 has positive average but does not meet other criteria). Diagnostic B−BG relative reduction at .01 for pool feeding −6.1704%, pool arrival −0.5429%; BG−BGI −0.2432%, −1.0647%, respectively; both individual-deviation contrasts worsen error in all four heldout pools. No causal interpretation of this association or a claim that sociality has no benefit. No equality or equivalence test. Four pools, correlated folds, prior foraging may drive both social change and future success, latent motivation and resource context unmeasured. First-session performance is a strong context baseline by design, not necessarily causal covariate. Primary estimand differs from original conditional-on-detection group sociality and foraging-motivation interaction, so this is not a refutation of the original paper. No net intake, fitness or optimal policy measured. 

## Implication
Resource exposure induces sociality in the original experiment, but this additional individual social change does not establish portable prediction of later feeding after controlling earlier performance. Separate behavioral response from transferable individual benefit. Compare direct measured search overlap, discovery cues and resource shares using an independent experimental manipulation instead of repeatedly tuning the same social predictor. All four panels and 48 contrasts retained in guppy_social_prospective_20261209_summary.json; 342 independent arithmetic checks PASS, no refit. No integrated manuscript.