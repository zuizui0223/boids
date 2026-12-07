# V50 — Prior capture indicator does not improve next-dive effort prediction in fish-eating killer whales

2026-12-07 JST. New source: Tennessen et al. 2024 DOI [10.1111/gcb.17490](https://doi.org/10.1111/gcb.17490); [Zenodo 13308835](https://zenodo.org/records/13308835). Frozen protocol be6d59954dc395066fdc8ee5d392259272795990; implementation 63a439e69ff9943e26f30a60a34db133be0d5f40; workflow d8be140f11839990495aa618bab8e0d29470dbf6. [Run 47756626709](https://github.com/zuizui0223/boids/actions/runs/47756626709), job 146421368353 SUCCESS. Original CSV 126,665 bytes, MD5 86bc2e7bda51193b6810deaa6ffdf878 verified against provider, SHA256 84435263cb27bfb2c5d4f239760b099e34a100b2306e462b6f330777a2a42333. No earlier model rerun; new endpoint only. Source is a separate published species/system, not a replication of V48's different endpoint or Tennessen's noise analysis.

## Source and support
1,727 observed dives, 25 original deployments. 971 records had no exact previous ordinal within their own deployment, 756 had a valid predecessor. 753 pairs from 20 deployments with >=5 pairs retained; three single-pair deployments excluded; two other source deployments had no pairs. 9/20 deployments have both prior capture states and only 16/753 pairs have a previous positive movement-derived capture indicator. This is weak support for capture-specific response despite passing prespecified minimum of 8 varying deployments. Deployment identity is not verified individual identity. Source rows are selected for acoustic measurements; no inference about missing dives, no fabricated zeros, no actual clock gap. Binary detection is a movement-derived proxy, not measured ingestion or energy.

## Frozen comparison
B = previous dive log1p(duration), log1p(depth), search (slow clicks), pursuit (buzz), noise, population and sex; BC adds prior capture indicator. Current response log1p(duration) primary, log1p(depth) secondary. Entire deployment held out, training-only standardization, equal deployment weights. No contemporaneous predictors or future dive records as predictors. Common support for outcomes. Positive gain = MSE(B)-MSE(BC). 
| Outcome | lambda | MSE B | MSE BC | gain | positive/20 | arithmetic omission range |
|---|---:|---:|---:|---:|---:|---|
| Duration | .001 | .781224 | .784348 | -.00312406 | 10 | -.00335090 to -.00143386 |
| Duration | .01 | .779980 | .783008 | -.00302806 | 10 | -.00324631 to -.00135287 |
| Duration | .1 | .772616 | .775206 | -.00258976 | 7 | -.00274028 to -.00095014 |
| Depth | .001 | .682367 | .687366 | -.00499948 | 1 | -.00526899 to -.00161648 |
| Depth | .01 | .682260 | .687074 | -.00481455 | 4 | -.00506836 to -.00176972 |
| Depth | .1 | .688380 | .691982 | -.00360236 | 5 | -.00389815 to -.00218051 |

Primary gate FAIL. At .01 relative error increases 0.388% for duration and 0.706% for depth. Across all penalties, mean gains and all arithmetic one-score omission means negative. No CI or p-values; correlated CV folds. Training coefficient range for prior capture at .01 is [-.027188,.022176] duration and [-.040689,.020845] depth (19/20 and 17/20 positive), not independent replication or causal evidence. Full estimates/coefficients in workflow artifact. Synthetic gap and missing-record tests PASS, max normal equation error 2.50e-16. Independent JS arithmetic checks reconstruct all six aggregate gains, relative percentages, positive counts and omission extrema from saved fold gains, no refit. See [receipt](orca_mvt_v50_summary.json).

## Ecological conclusion
In this selected consecutive-dive panel, prior capture detection did not provide transferable additional information on next dive duration/depth beyond previous movement and search/pursuit history. No inference that recent feeding is unimportant or that MVT is false. Very few preceding positives, missing temporal intervals and unobserved movement of prey, travel cost, physiological recovery, alternate opportunities and actual energetic returns limit identifiability. Next genuinely different test should use direct patch residence with independently measured prey and travel costs, rather than repeating alternative predictors on the same selected series. V48's early handling result remains separate. V33c selected-patch effort/return comparison remains unchanged. No integrated manuscript and no pooling of heterogeneous estimands.
