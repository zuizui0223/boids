# V28 — Seasonal concentration is not encounter availability: Prince William Sound
2026-12-06 JST. Exploratory arithmetic reanalysis of published summary statistics, not a new field-data fit, preregistered test, or independent replication of the original paper. Previous frozen v17c/v19/v25–27 results are unchanged.

## Source and measurement
Schaefer, Bishop & Thorne (2020), [Marine bird response to forage fish during winter in subarctic bays](https://doi.org/10.1111/fog.12472), Fisheries Oceanography 29:297–308. Public author report: Schaefer & Bishop (2023), [EVOS 21120114-E final report](https://evostc.state.ak.us/media/7970/21120114-e_fall-winter-birds-fy17-21-final-report.pdf), chapter 2, printed pp. 23–28, 31 (zero-index PDF pages 32, 35–37, 40), Tables 4 and 5. Text extraction checked against the report's totals and methods. PDF screenshot calls failed, so layout was not visually independently verified. No raw records or PDF bytes available in current execution environment; no source checksum or independent raw-data audit claimed. The study's publisher states underlying data are available on request.

Ten concurrent daylight surveys over five winters (Nov 2007–Mar 2012), four bays. A school is bird-associated when at least one eligible piscivorous bird is observed within 150 m. Birds were on the water or actively feeding, so association is not a confirmed feeding/capture event. Acoustic near-surface 0–5 m excluded, and schools detected with fixed size/linking thresholds. A patch is a set of schools within 30 m. No unique-fish, unique-school or independent-patch interpretation of repeated observations.

## Seasonal decomposition
For month m, let N=all detected schools, A=bird-associated schools, L=survey km. Compute school encounter index N/L; conditional association A/N; associated-school encounter index A/L = (N/L)(A/N). All are pooled descriptive statistics, not annual/bay-level effects, true encounter probabilities or causal effects. This contrast was developed after reading source tables. No new p-values or CIs.

| Quantity | November | March | March/November |
|---|---:|---:|---:|
| Survey km (sum of five printed monthly totals) | 288.0 | 272.8 | |
| Schools | 1430 | 517 | |
| Bird-associated schools | 250 | 137 | |
| Schools/km | 4.965278 | 1.895161 | 0.381683 |
| Associated fraction | 0.174825 | 0.264990 | 1.515745 |
| Associated schools/km | 0.868056 | 0.502199 | 0.578534 |

March association rises by 9.0165 percentage points (descriptive odds ratio 1.701684), while detected school density declines 61.83% and associated school density declines 42.15%. The two latter quantities are distance-standardized observation indices, not fish biomass or predator attack rates. The effort columns sum to 560.8 km, versus published grand total 560.9 km (rounding discrepancy retained; no arbitrary correction). Total N=1947, A=387 agrees with source. The source already reports stronger March association and fewer schools; the additional arithmetic clarifies the denominator reversal.

## All Table 5 contrasts
Each difference is associated-minus-absent in its season. The descriptive SD-scaled difference uses sqrt((SD_absent^2+SD_associated^2)/2); no assumed variable-specific effective n, no sampling-variance estimate, no Hedges g interpretation. Source group means and SDs are rounded. NASC is an acoustic proxy, not a direct estimate of available prey energy. Bottom depth uses a 500 m raster and can differ from in situ school depth; source footnote retained. Patch metrics can repeat across constituent schools. No selective dropping of negative or zero contrasts.

| Variable | Nov difference | Mar difference | Nov SD-scaled | Mar SD-scaled |
|---|---:|---:|---:|---:|
| Distance to land (m) | -24.9 | +57.4 | -0.092 | +0.257 |
| Distance to eelgrass (m) | -62.5 | +72.48 | -0.169 | +0.245 |
| Bottom depth (m) | -11.2 | -6.7 | -0.484 | -0.243 |
| Minimum school depth (m) | -6.0 | -10.8 | -0.321 | -0.463 |
| NASC | -2371.4 | +22588.4 | -0.043 | +0.104 |
| School height (m) | 0 | 0 | 0 | 0 |
| Patch length (m) | -58.2 | -41.7 | -0.242 | -0.669 |
| Schools per patch | -3.7 | -2.8 | -0.247 | -0.596 |

The associated schools are shallower and in smaller patches in both months; the NASC mean contrast reverses. These marginal contrasts do not isolate independent effects of depth or patch geometry from abundance. The original spatial hurdle model likewise associated bird presence with shallower schools and smaller patches, but in the count component only month was significant in the selected model including temporal covariates. No reinterpretation of marginal differences as controlled regression coefficients.

## Cross-system interpretation
- Peru: [Boyd et al. 2015](https://doi.org/10.1111/1365-2656.12409), Table 1, depth-only DIC 273.1 and 217.0 (Peruvian booby and Guanay cormorant), null 291.2 and 227.1, best abundance-only 290.8 and 223.6, full depth+power abundance 274.5 and 218.0. Within species, depth-only improves on null by 18.1 and 10.1 DIC units, and on best abundance-only by 17.7 and 6.6. Adding power abundance increases DIC by 1.4 and 1.0 (rounding of published delta DIC retained). These are original explanatory-model comparisons, not held-out gains. [Dryad data](https://doi.org/10.5061/dryad.m498n) lists the ADMB files, but original data/readme links could not be retrieved here. No fit.
- Canadian Arctic: [Matley et al. 2012](https://doi.org/10.3402/polar.v31i0.15894), 36 acoustic transects; reported no significant school depth/size/density effect on seabird distribution; school presence association differs by bird species. Retain as counterevidence, noting top 1.75 m unavailable acoustically. 
- Existing South Africa v19: independently measured fish depth added to geographic/abundance predictors did not improve mean survey-held-out log loss (-0.01029). Original explanatory findings and our transfer test are different estimands. Existing sailfish/tern v17c describes attack-aligned geometry and short-term retention, not density per unit effort. Cury v27 describes fish availability and reproduction, not encounter or capture rates.

Hypothesis for next independent study: changing total prey encounter rate and changing conditional prey accessibility can act in opposing directions. Test using actual fish school depth/geometry and contemporaneous bird survey effort with bay/year blocking and independent geographic holdout. Separate P(associated | detected school) from A/km and actual capture rate. No common meta-effect or global generality estimated here.

## New public candidate (metadata only)
[USGS Gulf Watch Alaska, DOI 10.5066/F74J0C9Z](https://doi.org/10.5066/F74J0C9Z) parent release has 10 child datasets. [Hydroacoustics ASC102](https://data.usgs.gov/datacatalog/data/USGS%3AASC102): 2014–2024; [bird/mammal ASC103](https://data.usgs.gov/datacatalog/data/USGS%3AASC103): 2012–2019; overlapping metadata years 2014–2019 (not proven synchronous observations). Bird table advertises date/time/coordinates/transect IDs/behavior/effort-related fields. Acoustic files are EchoView integration exports by station/frequency. Need actual file inventories, timestamps, matching support and species calibration before admission. Not the 2007–2012 Schaefer study itself; possible overlap with NPPSD must be checked. Container external DNS failed; no raw acquisition completed this turn.

## Reproduce arithmetic (standard Python)
```python
from math import sqrt, isclose
L = [sum([56.5,54.9,55.1,63.2,58.3]),
     sum([56.1,50.4,57.0,58.8,50.5])]
N, A = [1430,517], [250,137]
for n,a,l in zip(N,A,L):
    assert 0 < a < n
    assert isclose(a/l, (n/l)*(a/n))
    print(n/l,a/n,a/l)
print("March/November:", *(x[1]/x[0] for x in
    ([n/l for n,l in zip(N,L)], [a/n for a,n in zip(A,N)],
     [a/l for a,l in zip(A,L)])))
# Each row: Nov absent mean/SD, Mar absent mean/SD,
# Nov associated mean/SD, Mar associated mean/SD.
rows = {
    "land": [474.8,288.4,379.4,221.9,449.9,254.5,436.8,225.5],
    "eelgrass": [570.6,418.7,457.02,303.80,508.1,314.6,529.5,288.5],
    "bottom": [53.3,27.8,57.1,29.0,42.1,17.3,50.4,26.1],
    "school_depth": [50.5,19.3,50.5,23.6,44.5,18.1,39.7,23.0],
    "NASC": [5756.2,75939.3,6179.8,43298.1,3384.8,14476.4,28768.2,303563.6],
    "school_height": [1.3,1.5,1.9,2.0,1.3,1.3,1.9,2.1],
    "patch_length": [243.6,245.9,120.0,77.9,185.4,234.0,78.3,41.2],
    "schools_per_patch": [11.4,15.4,4.8,6.4,7.7,14.6,2.0,1.8],
}
for key,(a,s,b,t,c,u,d,v) in rows.items():
    print(key,c-a,d-b,(c-a)/sqrt((s*s+u*u)/2),(d-b)/sqrt((t*t+v*v)/2))
```

This document records a bounded published-table reanalysis, not a newly fitted model. No original dataset redistribution.
