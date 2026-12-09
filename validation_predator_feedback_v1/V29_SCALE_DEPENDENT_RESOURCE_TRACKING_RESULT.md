# V29 — abundance, spatial concentration and spatial concordance are distinct
2026-12-06 JST. Exploratory published-summary reanalysis; no new raw-data fit.
## Main question
Can the Alaska v28 seasonal contrast be generalized to all scales? No: an independent Barents Sea study reported stronger spatial matching of birds and capelin in years with more capelin at large scales. The v28 endpoint is a fraction of detected fish schools with birds within 150 m, not a spatial cross-correlation. Do not treat opposing directions as an identical-effect contradiction. Preserve earlier frozen results.
## Source
Fauchald & Erikstad (2002), [MEPS 231:279–291](https://doi.org/10.3354/meps231279), [publisher PDF](https://www.int-res.com/articles/meps2002/231/m231p279.pdf), Table 1 p.282 and Fig.5/8 captions, pp.285/288. Nine winter survey years 1986–1994. Source table reports 9.26-km aggregated acoustic relative area density sA for capelin and murre density. Bird and fish sample numbers differ because birds were surveyed in daylight and during suitable vessel/observer conditions. Treat annual marginal summaries as distinct samples, not paired cells. 1993 overlaps Fauchald et al. (2000); do not double count. Source text was accessible; screenshot attempt on PDF page index 3 returned access error, so visual verification of tabular layout is not claimed. No original survey file or source PDF bytes were retrieved here.
## New arithmetic comparison
Use all 9 printed annual means and CVs, equal year weights. Spearman rho with average ranks; leave one year out descriptively. For nonnegative cell observations x, normalized inverse-Simpson effective observation share S=(sum x)^2/(n sum x^2)=1/(1+CV_population^2). Source does not specify SD convention; if sample SD, use S=1/[1+(n-1)/n*CV_sample^2]. These are reconstructed evenness proxies, not occupied area, detection probability, geographic coherence, true school compactness or spatial autocorrelation. CVs are rounded. The tie-breaking envelope enumerates all within-tie rank orders at printed precision; it is not a confidence interval. No significance or causal claim.
- Fish mean varies 386.33-fold; bird mean 14.33-fold. The annual log-log slope is 0.0842 (R²=0.0481; original paper reports R²=0.05, p=0.55). Fish and bird annual mean rank correlation is 0.1261.
- Fish mean vs fish effective observation share: rho=0.4603, all nine leave-one-year-out correlations positive (0.3353 to 0.6228); sample-SD convention 0.4167. This is a positive association of mean density with less uneven observation weights in the printed summaries; not evidence of greater geographical extent or changed schooling mechanism. The 1990 extreme unevenness remains included.
- Fish mean vs bird share: 0.1597; fish share vs bird share: -0.0295. The omission ranges cross zero; no stable rank association shown.
- The same source already reports a positive association of prey density with large-scale cross-correlation (n=9, reported p=0.02), and with capelin spatial autocorrelation. Nested smaller-scale cross-correlation was not significantly related to density (reported R²=0.18, n=10, p=0.23), but positively related to prey spatial autocorrelation (reported p=0.04). These are ORIGINAL results, not newly fitted or independent replication. A spatial pattern can be autocorrelated across neighboring cells while intensity is relatively less unequal among cells; the two metrics need not have the same direction.
## Source-selected examples, not a new trend test
| Year | Fish mean sA | Large-scale cross-correlation | Nested smaller-scale cross-correlation |
|---|---:|---:|---:|
| 1987 | 0.6 | 0.09 | 0.26 |
| 1989 | 12.0 | 0.69 | 0.55 |
| 1991 | 218.1 | 0.68 | 0.04 |
The original figures use a 37-km aggregation grain for large structures of approximately 200–300 km and 9.26-km grain for nested structures of approximately 70 km. The 1991 example has strong broad-scale matching but weak nested matching. It is not a separate effect estimate or 150-m school-scale observation.
## Ecological synthesis
Separate (1) prey abundance, (2) predator abundance, (3) prey spatial evenness and autocorrelation, (4) predator–prey co-location, (5) conditional school-level association, (6) actual capture. Barents observations show that these do not move in lockstep. The known Alaska v28 ratio identity A/L=(N/L)*(A/N) demonstrates that conditional association can rise while associated-school encounter density falls. It does not establish that fish depletion strengthens cross-correlation. The North Sea study [Fauchald et al. 2011](https://doi.org/10.1890/10-0818.1) likewise already reported strong year-scale prey response but weak local patch overlap. Neither that scale dependence nor the Barents result is newly discovered here.
A discriminating future hypothesis: when accessible prey remains spatially organized and predators retain use of that prey, shrinking school density may raise conditional use of surviving schools; when prey spatial information or dietary use collapses, broad-scale tracking may weaken. This is untested; prey switching, predator movement, detection and survey coverage are competing explanations. Tidal/diel effects need synchronized event data.
## Independent raw-source admission
USGS [ASC102](https://data.usgs.gov/datacatalog/data/USGS%3AASC102) acoustic data 2014–2024 and [ASC103](https://data.usgs.gov/datacatalog/data/USGS%3AASC103) bird/mammal observations 2012–2019, public data. Six potential overlapping years (2014–2019) by metadata alone. ScienceBase parent and XML metadata could not be opened by web tool; ordinary container request failed DNS resolution. No raw records, transect joins or effort estimates verified this turn. [Carroll et al. 2018 Dryad](https://doi.org/10.5061/dryad.pf150) lists school morphology, acoustic transects and penguin GPS/acceleration, but repository descriptions label GPS/acceleration 2015 and acoustics 2016; inspect chronology and original article before assuming contemporaneous pairing. No raw data acquired. Source availability is not a biological result.
## Reproduce
The accompanying `barents_v29_summary.json` records factual printed values and all derived contrasts. The following Python reproduces the primary and sensitivity calculations from that JSON (scipy/numpy).
```python
import json,itertools,numpy as np
from scipy.stats import spearmanr,linregress
d=json.load(open("barents_v29_summary.json"))
r=d["annual"]
get=lambda k: np.array([v[k] for v in r])
f,b=get("fish_mean"),get("bird_mean")
fs,bs=[1/(1+get(k)**2) for k in ("fish_cv","bird_cv")]
fss=1/(1+(get("fish_n")-1)/get("fish_n")*get("fish_cv")**2)
bss=1/(1+(get("bird_n")-1)/get("bird_n")*get("bird_cv")**2)
def ranks_all(a):
    groups=[np.where(a==v)[0] for v in sorted(set(a))]
    opts=[list(itertools.permutations(g)) for g in groups]
    for combo in itertools.product(*opts):
        order=[i for group in combo for i in group]
        ranks=np.empty(len(a)); ranks[order]=np.arange(1,len(a)+1)
        yield ranks
for a,b_,a2,b2 in [(f,b,f,b),(f,fs,f,fss),(f,bs,f,bss),(fs,bs,fss,bss)]:
    loo=[spearmanr(np.delete(a,i),np.delete(b_,i)).statistic for i in range(len(r))]
    ties=[np.corrcoef(u,v)[0,1] for u in ranks_all(a) for v in ranks_all(b_)]
    print(spearmanr(a,b_).statistic, min(loo),max(loo),min(ties),max(ties),spearmanr(a2,b2).statistic)
print(linregress(np.log10(f),np.log10(b)))
```
The numeric receipt was independently cross-checked with Python/SciPy and JavaScript arithmetic. No earlier successful analysis was rerun, no raw-data model or inference interval added. No universal Boids law asserted.
