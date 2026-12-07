# V33d — Paired effort/return transfer and colony composition (exploratory)
2026-12-07 JST. V33c saved summary only; no new fits. Source commit ebc87983d1106ee724f1f1d8665f856507ce16c9, blob 640f6da9718f657922cc7c4ad82de39830d669ee. All four outcomes and three fixed penalties retained. Original source Sutton & Arnould (2022) DOI 10.1098/rsos.211171, 84 patches with >1 capture, 20 birds. Density observed during bout. This is a selected sample, not a population estimate of foraging efficiency.
## Stratified descriptive gains
Equal-bird B−BD MSE (positive count/total), where B is prey category and colony and BD adds numerical density. The subsets are evaluation subsets of existing whole-bird holdouts, **not** independently trained colony models or colony holdout. Leave-one-bird-out range recalculates the arithmetic mean only, not a CI or refit. Outcome units differ, so do not compare raw gains as biological effect sizes.
| Outcome | lambda | All birds | Gabo Island | London Bridge | One-bird omission range |
|---|---:|---:|---:|---:|---|
| residence | 0.001 | 1.279581 (17/20) | 1.563768 (10/11) | 0.932242 (7/9) | 1.117974 to 1.374233 |
| residence | 0.01 | 1.274395 (17/20) | 1.560049 (10/11) | 0.925263 (7/9) | 1.113910 to 1.368210 |
| residence | 0.1 | 1.219645 (17/20) | 1.515228 (10/11) | 0.858378 (7/9) | 1.069183 to 1.306088 |
| capture_rate | 0.001 | 0.354174 (14/20) | 0.491291 (9/11) | 0.186586 (5/9) | 0.249709 to 0.411123 |
| capture_rate | 0.01 | 0.353655 (14/20) | 0.489677 (9/11) | 0.187407 (5/9) | 0.250211 to 0.409256 |
| capture_rate | 0.1 | 0.345035 (14/20) | 0.471850 (9/11) | 0.190038 (5/9) | 0.250622 to 0.389706 |
| capture_count | 0.001 | 0.251201 (13/20) | 0.268487 (8/11) | 0.230074 (5/9) | 0.196087 to 0.286187 |
| capture_count | 0.01 | 0.249911 (13/20) | 0.268472 (8/11) | 0.227226 (5/9) | 0.196520 to 0.284401 |
| capture_count | 0.1 | 0.237424 (14/20) | 0.265821 (8/11) | 0.202717 (6/9) | 0.197766 to 0.267685 |
| dives | 0.001 | 1.089445 (15/20) | 1.322381 (10/11) | 0.804746 (5/9) | 0.978706 to 1.191656 |
| dives | 0.01 | 1.085433 (15/20) | 1.319198 (10/11) | 0.799721 (5/9) | 0.980110 to 1.186250 |
| dives | 0.1 | 1.042671 (18/20) | 1.281601 (10/11) | 0.750646 (8/9) | 0.947273 to 1.131736 |
At primary lambda=.01, density improves both residence and dives for 15/20 birds (10/11 GI, 5/9 LB), but only 8 of these 15 also improve both capture count and count/time. Thus 7/15 exhibit a separation of effort from at least one return endpoint. The arithmetic omission ranges remain positive for all four mean gains; the original sign gate still fails for both return endpoints. This is predictive heterogeneity, not evidence that those seven birds lose capture efficiency as density increases. Rate is log(count)−log(minutes), not an independent biological response; do not treat the outcomes as independent replicates. More favorable sign patterns in GI are exploratory; colony, prey mix, individual sample counts and observation conditions may differ.
## Reproduce with saved scores only
```python
import json
from statistics import mean
d=json.load(open("sutton_v33c_summary.json"))
for a in d["results"]:
    v=a["gain_by_bird"]
    assert len(v)==20
    y=list(v.values())
    loo=[mean(y[:i]+y[i+1:]) for i in range(len(y))]
    def stat(x): return mean(x),sum(z>0 for z in x),len(x)
    print(a["outcome"],a["lam"],stat(y),
        *(stat([z for k,z in v.items() if k.startswith(c)]) for c in ("GI","LB")),
        min(loo),max(loo))
s={a["outcome"]:a["gain_by_bird"] for a in d["results"] if a["lam"]==.01}
e=[k for k in s["residence"] if s["residence"][k]>0 and s["dives"][k]>0]
b=[k for k in e if s["capture_count"][k]>0 and s["capture_rate"][k]>0]
assert (len(e),len(b),len(e)-len(b))==(15,8,7)
```
## Biological next step
A genuine macro comparison needs independent predator populations and *all* observed attempts, including failures. Behavioral aggregation, realized return and energy acquisition should remain separate. V31c regional transfer, V28 encounter denominator reversal, and V33c patch effort are complementary but are not exchangeable meta-analytic effects. A candidate independent year is the Gabo Island 2016 deployment in Petrovski et al. (2023), DOI 10.1098/rsos.221595, dataset DOI 10.5061/dryad.5qfttdz9d (Zenodo 8245099). London Bridge 2015 may overlap Sutton's 2014–15 deployments, so no independent-replication assumption. V35 source gate checks the small official files first; no biological fit before actual schema and provenance admission.
