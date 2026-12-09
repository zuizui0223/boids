# V56 — Dolphin-fish index improves annual trip-duration transfer over anchovy-index baseline, not range
2026-12-07 JST. Koyama et al. 2024 DOI 10.1098/rsbl.2024.0223. The authors already reported positive trip-duration association with dolphinfish and no clear range association. This is a different leave-year-out predictive reanalysis of the same published study, not independent replication or rediscovery. Source 25024958 v2 CSV SHA256 99c8ab4351b803a2c85a2d58244f9e0b09aaa5843a35adb72b5bb06338c6abfc and supplement 26442562 v1 DOCX SHA256 eb706be41f57e4303620a21463561e2b7ab3acbd6b2f0ff89ddbd690d4b65beb; Table S3 tonnes. Both exact original files verified in V54/V55. V56 frozen at 49e28ab18794972ec792b34ae4bfc6cd3748243e. [Successful run 47759816512](https://github.com/zuizui0223/boids/actions/runs/47759816512), job 146431438206. No earlier successful analysis rerun.
## Source and estimand
2016 trip rows (paper reports 2017; year counts match published listed numbers, sum 2016). Three ring-year-trip keys each have two discordant records. Retain all rows via mean log duration and range within each key, then equal trips per ring-year, equal rings per year. 2013 keys, 11 annual exposure units. Original fixed-net catch mass not true biomass, school geometry or encounter/capture. Kyoto anchovy only (only complete series); equal standardized log1p dolphinfish catches for Toyama, Fukui, Kyoto (Akita incomplete). No imputation, train-year standardization only. Baseline B linear calendar year; A adds anchovy; AD adds dolphinfish. Leave whole years out, ridge fixed .001/.01/.1; mean squared error of yearly equal-ring log hours or log max distance. Temporal dependence and same-year catch availability limit inference; chronological sensitivity still retrospective, not real-time.
## Primary and baseline comparison at .01
| Outcome | B | A | AD | A−AD gain | Relative A−AD error reduction | Positive years |
|---|---:|---:|---:|---:|---:|---:|
| Duration | 0.018788 | 0.026158 | 0.017128 | 0.009031 | 34.52% | 8/11 |
| Range | 0.039687 | 0.058532 | 0.068657 | -0.010124 | -17.30% | 5/11 |
**Primary duration A−AD gate PASS**: all three penalties positive means, 8/11 positive at every penalty and all omission means positive. Independent arithmetic check from saved 11 year gains reproduced mean, signs and omission minima. All joint duration training coefficients for D positive (range .068522–.101495 standardized units at .01), shared folds not independent. Crucially A itself is worse than B at every penalty; AD improves over B by only 8.84% at .01 (7/11, omission means cross zero). Do not imply 34.52% improvement over trend-only baseline or robust superiority to all simple baselines. Range primary-type gain adverse at all penalties; B−AD also adverse, all omission means negative. Neither endpoint measures capture efficiency. 
## Prespecified sensitivities
Past-year training only (2017–21 test) A−AD duration +.013059 (4/5), range −.008731 (2/5). B−AD duration +.009251 but only 2/5, omission means cross zero. All rows equally weighted within rings: duration A−AD +.009080, 8/11; pooled trip-weighted years +.009842, 9/11. Pooled range A−AD +.000486 (6/11; omission means cross zero) while B−AD remains adverse. Single-port duration A−AD: Toyama +.010049 (7/11), Fukui −.006453 (5/11), Kyoto −.000143 (7/11), no universal individual-port gain. Single-port range signs mixed. Keep all adverse sensitivity results in receipt. No confidence intervals or p-values; omission means are not refits. No cross-predator causal effect, competition mechanism or measured school dispersal, energetic payoff or MVT validation. Japan Sea 11-year panel is a separate context from direct fish-group geometry V49, matched acoustic playback V54, and negative broad mammal co-detection V21–23. 
## All fixed main contrasts
| Outcome | Lambda | Contrast | Gain | Positive years | Omission means |
|---|---:|---|---:|---:|---|
| duration | 0.001 | B-A | -0.00763122 | 6/11 | -0.00902246 to -0.00369058 |
| duration | 0.001 | A-AD | 0.00911657 | 8/11 | 0.00576525 to 0.01218099 |
| duration | 0.001 | B-AD | 0.00148535 | 7/11 | -0.00236573 to 0.00552138 |
| duration | 0.01 | B-A | -0.00737030 | 6/11 | -0.00872104 to -0.00358360 |
| duration | 0.01 | A-AD | 0.00903079 | 8/11 | 0.00571761 to 0.01207100 |
| duration | 0.01 | B-AD | 0.00166050 | 7/11 | -0.00212339 to 0.00559420 |
| duration | 0.1 | B-A | -0.00546047 | 6/11 | -0.00649962 to -0.00279396 |
| duration | 0.1 | A-AD | 0.00823768 | 8/11 | 0.00527504 to 0.01106397 |
| duration | 0.1 | B-AD | 0.00277721 | 7/11 | -0.00044337 to 0.00593578 |
| range | 0.001 | B-A | -0.01967676 | 4/11 | -0.02177829 to -0.00585235 |
| range | 0.001 | A-AD | -0.01053952 | 5/11 | -0.01420493 to -0.00040809 |
| range | 0.001 | B-AD | -0.03021629 | 3/11 | -0.03422483 to -0.02005728 |
| range | 0.01 | B-A | -0.01884490 | 4/11 | -0.02087271 to -0.00586112 |
| range | 0.01 | A-AD | -0.01012426 | 5/11 | -0.01369533 to -0.00019293 |
| range | 0.01 | B-AD | -0.02896916 | 3/11 | -0.03285742 to -0.01955645 |
| range | 0.1 | B-A | -0.01315259 | 4/11 | -0.01472647 to -0.00582038 |
| range | 0.1 | A-AD | -0.00708449 | 6/11 | -0.00994095 to 0.00131363 |
| range | 0.1 | B-AD | -0.02023709 | 3/11 | -0.02343509 to -0.01254000 |
Compact receipt preserves annual score differences and all sensitivities; complete annual aggregates, model predictions and per-year gains in workflow artifact. No raw trip data redistributed (source license field null).
