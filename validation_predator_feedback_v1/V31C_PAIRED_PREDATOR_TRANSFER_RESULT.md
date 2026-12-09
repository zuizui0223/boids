# V31c — Paired-region predator contrast in fish-school information (exploratory)
2026-12-07 JST. Post-outcome descriptive arithmetic on V31b's saved summary only; no new fit, independent population, significance test, or outcome selection. Source: [V31b](V31B_NZ_PREY_EXTENT_RESULT.md), `nz_v31b_summary.json` at commit `5000e721f46edb56534d0a7ce2bbb2243a26ba83` (Git blob 486ff886593f798e482a00399a5acf9a03fa5306). The original six-region, 136-survey comparison is unchanged. B includes survey distance, season and year; BA adds school cross-sectional area/km; BH adds along-track length/survey distance; BAH adds both. Define the paired descriptive contrast for each region as dolphin held-out log-loss improvement minus penguin held-out log-loss improvement, for the same model pair and penalty. These are different binary occurrence targets with different prevalence and potentially different detection processes; equal-scale log loss does not make the contrast a biological effect or a formally tested predator interaction.
## All paired contrasts
Mean nats per survey under equal-region scoring; positive regions out of six. Range is the six arithmetic leave-one-region-out means of saved scores, not a confidence interval, refit or independent fold.
| lambda | contrast | mean difference | positive regions | omission range |
|---:|---|---:|---:|---:|
| 0.001 | B-BA | 0.071533 | 4 | 0.018091 to 0.112267 |
| 0.001 | B-BH | 0.042860 | 5 | 0.014498 to 0.091246 |
| 0.001 | B-BAH | 0.071556 | 5 | 0.024569 to 0.126940 |
| 0.001 | BA-BAH | 0.000023 | 4 | -0.007699 to 0.014672 |
| 0.001 | BH-BAH | 0.028696 | 3 | -0.002296 to 0.035694 |
| 0.001 | BA-BH | -0.028673 | 4 | -0.041742 to 0.008774 |
| 0.01 | B-BA | 0.065064 | 4 | 0.017463 to 0.100480 |
| 0.01 | B-BH | 0.042153 | 5 | 0.016709 to 0.084196 |
| 0.01 | B-BAH | 0.066638 | 5 | 0.027508 to 0.112995 |
| 0.01 | BA-BAH | 0.001575 | 4 | -0.005724 to 0.012515 |
| 0.01 | BH-BAH | 0.024486 | 3 | -0.000552 to 0.030577 |
| 0.01 | BA-BH | -0.022911 | 4 | -0.035758 to 0.010597 |
| 0.1 | B-BA | 0.033859 | 3 | 0.009627 to 0.049946 |
| 0.1 | B-BH | 0.031822 | 5 | 0.017968 to 0.050996 |
| 0.1 | B-BAH | 0.045459 | 5 | 0.025017 to 0.070423 |
| 0.1 | BA-BAH | 0.011600 | 4 | 0.005530 to 0.020477 |
| 0.1 | BH-BAH | 0.013637 | 3 | -0.001057 to 0.019427 |
| 0.1 | BA-BH | -0.002037 | 4 | -0.011995 to 0.016447 |
The extent and joint-index contrasts are positive in 5/6 regions at all penalties and all omission means remain positive. This is a descriptive robustness pattern, not a new registered gate. The incremental information contrasts conditional on an existing prey index remain heterogeneous; no independent geometry effect. At lambda=.01 the B-BH paired differences are AK -.168065, BF .058522, LB .073822, LL .112616, LY .006652, ME .169368. Retain the negative AK region.
## Seasonal context (same surveys, not independent evidence)
For each region, calculate summer-minus-winter fraction of observed surveys with each predator present; subtract penguin difference from dolphin difference. Equal-region difference +.176270 (17.63 percentage points), positive in 5/6, omission range +.017314 to +.286909. Individual region contrasts: AK +.971053, BF +.150000, LB +.111111, LL +.023810, LY +.178571, ME -.376923. AK strongly contributes to this contrast, yet has negative predictive information differences. The seasonal fractions are not effort-standardized abundance estimates, and no causal or cross-scale relation has been tested.
## Biological interpretation
The useful working hypothesis is predator-dependent resource accessibility rather than universally stronger prey tracking or a direct effect of fish-school shape. A colony-bound penguin and a mobile dolphin may sample the same regional fish distribution under different movement constraints. Neither central-place status nor accessibility was manipulated, and dive depth, prey composition, survey detectability, and species-specific response prevalence are alternatives. Do not claim the dolphins' diet is more dependent on fish. Alaska V28 showed a separate seasonal denominator reversal (school-associated fraction increased, associated schools/km fell); that is a separate measurement, not a pooled effect. Fish choruses are acoustic activity windows, not measured school occupancy. A meaningful future cross-system test must measure independent prey depth/geometry, effort, predator movement constraints and realized capture in comparable units, with independent ecosystem holdout. Preserve V31b adverse gates and all prior results.
## Reproduce without refitting
Run from this directory with standard Python:
```python
import json
from statistics import mean
d = json.load(open("nz_v31b_summary.json"))
assert d["status"] == "COMPLETE" and d["complete_rows"] == 136
assert len(d["regions"]) == 6
def summarize(x):
    loo = [mean(x[:i] + x[i+1:]) for i in range(len(x))]
    return mean(x), sum(v > 0 for v in x), min(loo), max(loo)
for lam in (.001, .01, .1):
    for contrast in ("B-BA","B-BH","B-BAH","BA-BAH","BH-BAH","BA-BH"):
        p,q = [next(v for v in d["contrasts"] if v["species"] == s and
                    v["lam"] == lam and v["contrast"] == contrast)
               for s in ("Penguin","Dolphin")]
        x = [q["by_region"][g]-p["by_region"][g] for g in d["regions"]]
        print(lam, contrast, summarize(x), dict(zip(d["regions"],x)))
x = []
for g in d["regions"]:
    s,w = [next(v for v in d["region_season"] if v["region"] == g and v["season"] == k)
           for k in ("summer","winter")]
    assert s["n"] > 0 and w["n"] > 0
    assert s["mean_area"] > w["mean_area"] and s["mean_track"] > w["mean_track"]
    def change(k):
        return s[k]/s["n"]-w[k]/w["n"]
    x.append(change("dolphin_present")-change("penguin_present"))
print("season", summarize(x), dict(zip(d["regions"],x)))
```
