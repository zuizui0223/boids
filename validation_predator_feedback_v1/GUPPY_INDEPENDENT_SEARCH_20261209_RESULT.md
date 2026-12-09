# Guppy group discovery relative to independent solitary search — 2026-12-09 JST

Snijders et al. (2021), DOI [10.1038/s42003-020-01597-7](https://doi.org/10.1038/s42003-020-01597-7), OSF csajg, 2018 field experiment. Original article already demonstrated group-size associations with food discovery and feeding. New arithmetic reference comparison, not independent replication, causal social-information test, or optimality test. Separate from 2019 field experiment in GUPPY_ACCESS_CONVERSION_20261208_RESULT.md; individual identity across years unverified. No previous successful biological analysis rerun.

Protocol 96da3bf69bdab35f3ee79f48582667e7774fe50c; implementation 666b2126fbbdcb0fb40f63aa3f2c0f40b1a4250e; workflow f128f48024d04af13926020e3ac8a911eccaeeb7. [Completed run 48305081898](https://github.com/zuizui0223/boids/actions/runs/48305081898), job 148307228145. Source trial table SHA256 ed08243ada444a6474aa70adee055df9e8c0b0104064575341c6934b7fbfaadf, 1765 original records, 1645 Data=1 trials, 84 batches, 7 pools. Exact original code corrections to OIDs 2260,2316,2340 applied (late arrivals, response zero); 195 mixed-sex C trials and five trials numbered >20 excluded as predeclared. Retain 610 singleton presentations in 31 batches and 835 target presentations in 43 batches. All 86 target batch-phases supported by >=1 matched singleton batch; 28 reference strata (pool × sex × phase 1–10 or 11–20). Sensitivity >=2 singleton batches removes four target phases (two batches), retains 41 target batches. No event-table retrieval, no imputation or previous model refit.

## Benchmark
p is equal-batch discovery fraction among matched solitary fish. For group of actual size n, predicted probability of at least one discovery under independent identical Bernoulli search is 1-(1-p)^n. Observed minus expected within target phase, then equal phases within batch, equal batches within pool, equal pools. Reference is not a fitted causal or formal randomization null: shared environmental variability, spatial overlap, altered individual search, motivation, finite-sample uncertainty and different batch composition/dates can change prediction. Nonlinear substitution of pooled p may overestimate the mean expected discovery across heterogeneous contexts (concavity). Realized group size is not strictly randomly assigned due to escapes. No p-values or CIs; arithmetic omission sensitivity is not sampling uncertainty. Directional positive-excess gate predeclared; do not reverse it after observing negative mean.

| Panel | Batches | Pools | Observed % | Expected % | Difference pp | Positive batches | Positive pools | Positive gate |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| All n>=2 | 43 | 7 | 60.723 | 66.838 | -6.115 | 15 | 1 | FAIL |
| n=2–4 | 20 | 7 | 48.631 | 54.374 | -5.743 | 7 | 2 | FAIL |
| n=5–8 | 23 | 7 | 71.012 | 77.788 | -6.776 | 8 | 1 | FAIL |
| >=2 solitary references | 41 | 7 | 60.723 | 67.081 | -6.358 | 14 | 1 | FAIL |
| Sensitivity n=2–4 | 18 | 6 | 45.486 | 51.723 | -6.237 | 7 | 2 | FAIL |
| Sensitivity n=5–8 | 22 | 7 | 70.595 | 77.713 | -7.118 | 7 | 1 | FAIL |

Primary -6.114842 pp, negative in six of seven pools, 15/43 positive batches; positive-excess gate FAIL. All one-pool omission means negative (-8.227624 to -3.201971 pp). Sensitivity -6.358219 pp, negative six of seven pools, all omission means negative (-8.511563 to -3.485910 pp). This is stable arithmetic direction, not a predeclared negative-effect confirmation. Separate size bands not a formal size interaction test.

| Pool | Batches | Observed % | Expected % | Difference pp |
|---|---:|---:|---:|---:|
| P1 | 7 | 51.429 | 75.021 | -23.592 |
| P2 | 4 | 48.750 | 56.022 | -7.272 |
| P3 | 7 | 55.000 | 48.438 | 6.562 |
| P4 | 6 | 56.667 | 61.739 | -5.072 |
| P5 | 7 | 70.714 | 71.011 | -0.297 |
| P6 | 6 | 80.000 | 81.529 | -1.529 |
| P7 | 6 | 62.500 | 74.104 | -11.604 |

## Ecological interpretation
Higher group discovery than solitary fish can coexist with a below-independent-search arithmetic reference. This suggests testing search overlap or common environmental limitations rather than interpreting group-size benefits as synergistic collective search by default. Not evidence of competition, social copying or reduced individual payoffs; these alternatives require observation of search trajectories and cues or experimental manipulation. The 2019 first-arrival association (+9.57 pp) and first-arriver multiple-arrival association (+12.40 pp) address different conditional outcomes and must not be multiplied or pooled with this benchmark. No group-size threshold for energetic benefits, no defense or optimal policy measured. 2018 BORIS stop remains; no bite count or timing model. All per-phase results, reference denominators and omissions in guppy_independent_search_20261209_summary.json, 2023 arithmetic checks PASS on saved outputs, no refit. No integrated manuscript.
