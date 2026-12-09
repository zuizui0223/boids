# V54 — Context-dependent contact response is more repeatable than approach in paired penguin playbacks
2026-12-07 JST. Original Thiebault et al. (2026), DOI 10.12688/openreseurope.24618.1, published manuscript under peer review (10 Sep 2026), Zenodo 21376649. Original study already reported stronger response during searching, vocal contact and recruitment; this descriptive reanalysis asks about date-balanced paired contrast robustness, not a discovery of those effects or independent replication. Source V53 exact SHA256 1480671419ace67d8e94d819c758f2954550a7a40cba92ad43fd9ffa392a61a5. Frozen 0dc20ec4ebda998d0e681a2427e20e83248e3a9e. [Successful run 47759357828](https://github.com/zuizui0223/boids/actions/runs/47759357828), job 146429952948. 278/278 rows, 139 Date×expID pairs of call and wave control (random order per original paper), 12 dates. Two pairs have different recorded group size; retained as originally paired experiments, not proof same exact individuals. No marking or independent population claim.
## Primary date-level difference in paired response
Call minus control for each encountered group; mean contrast in searching groups minus pooled commuting/after-feeding groups within each date, at least two pairs in each context. 10 dates meet criterion. Equal date weights. Percentage-point difference, not relative percent. Frozen primary VocalYesNo, criteria >=5 dates, >=2/3 positive and all one-date omission means positive. Other outcomes are secondary.
| Outcome | Search-minus-nonsearch paired difference (pp) | Positive dates | One-date omission means (pp) | Descriptive criterion |
|---|---:|---:|---|---|
| ResponseYesNo | 37.394 | 9/10 | 33.612 to 42.660 | PASS |
| HeadsUpYesNo | 18.984 | 7/10 | 11.834 to 24.426 | PASS |
| ApproachYesNo | 9.577 | 5/10 | 5.085 to 13.974 | FAIL |
| VocalYesNo | 35.070 | 9/10 | 31.030 to 41.189 | PASS |
Vocal response primary passes; 9/10 positive days. Approach secondary fails despite positive average, 5 positive/4 negative/1 zero. Any-response and heads-up secondary criteria pass. The primary result is not a causal effect of foraging context: contexts nonrandomized and call-type composition, group size/distance, time of day may differ. Separate search vs commute and vs after-feeding sensitivity means for vocal response +32.759 pp (6/9 dates) and +41.875 pp (7/8 dates); approach means −0.084 pp (4/9) and +12.292 pp (5/8). No p-values or population CI; omission means are descriptive.
## Full paired counts
| Context | Outcome | Pairs | Call yes | Control yes | Call only | Control only | Both | Neither |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| searching | ResponseYesNo | 38 | 36 | 5 | 31 | 0 | 5 | 2 |
| searching | HeadsUpYesNo | 38 | 20 | 3 | 17 | 0 | 3 | 18 |
| searching | ApproachYesNo | 38 | 10 | 0 | 10 | 0 | 0 | 28 |
| searching | VocalYesNo | 38 | 32 | 2 | 30 | 0 | 2 | 6 |
| commuting | ResponseYesNo | 65 | 35 | 6 | 30 | 1 | 5 | 29 |
| commuting | HeadsUpYesNo | 65 | 24 | 5 | 21 | 2 | 3 | 39 |
| commuting | ApproachYesNo | 65 | 8 | 0 | 8 | 0 | 0 | 57 |
| commuting | VocalYesNo | 65 | 27 | 1 | 27 | 1 | 0 | 37 |
| after_feeding | ResponseYesNo | 36 | 19 | 7 | 13 | 1 | 6 | 16 |
| after_feeding | HeadsUpYesNo | 36 | 11 | 5 | 7 | 1 | 4 | 24 |
| after_feeding | ApproachYesNo | 36 | 5 | 0 | 5 | 0 | 0 | 31 |
| after_feeding | VocalYesNo | 36 | 17 | 2 | 16 | 1 | 1 | 18 |
Across all 139 pairs, 76 vocal responses to calls vs 5 control; 23 approaches vs zero control. Call vocal/approach overlap: 57 vocal only, 4 approach only, 19 both, 59 neither. This is simultaneous-window response co-occurrence, not event sequence or mediation; do not claim vocal responses trigger approach. Searching has 32/38 vocal and 10/38 approach responses. Prior research already reports these marginals; date-stratified paired decomposition is the added descriptive result. No prey location, food intake, energetics, recruitment to prey or optimality measured.
## Koyama source repair
V53 Figshare source metadata field was `download_url` (not downloadUrl); no denied route retried. V54 verified both advertised original bytes: dataset 25024958 v2 file 44121050, 101954 bytes SHA256 99c8ab4351b803a2c85a2d58244f9e0b09aaa5843a35adb72b5bb06338c6abfc, 2016 complete trip records vs published 2017 (discrepancy unresolved; raw table not modified). License metadata null: no raw redistribution. Supplement 26442562 v1 file 48090556 (CC BY 4.0) SHA256 eb706be41f57e4303620a21463561e2b7ab3acbd6b2f0ff89ddbd690d4b65beb includes printed fishery table. Data have ring/year/sex/attachment/trip/distance/duration, no directly measured fish field or actual captures. Next separate source audit checks exact subheader/units/missingness; do not treat trip counts as independent annual exposures. All prior completed analyses unchanged.
