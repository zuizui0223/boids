# Guppy access-to-feeding conversion — 2026-12-09 JST

Snijders et al. (2026), Oikos DOI [10.1002/oik.12639](https://doi.org/10.1002/oik.12639), OSF 75vtn, 2019 field experiment. New within-presentation arrival-order and observed-feeding accounting, not an independent replication of the original study or proof of adaptive sociality. Protocol c9353034c1ee2cf4a61eb5467c99652a3ed7ffdd, implementation e3dff1362fd824be2f06aa27d8ea1d2557fbce12, workflow ea76ba8dd47efc0d841a7b3812107bc82efe44c7. [Completed run 48074415226](https://github.com/zuizui0223/boids/actions/runs/48074415226), job 147505477735. No previous successful analysis rerun.

## Admission and complete denominator
Exact source SHA256 9bc469ddac7f3a083b71bece6de8dad140d99a579aa74dff40693e0778f15c63. 33,481 rows, 4,303 presentations, 140 original individual IDs, 18 batches, 4 pools. Source and code admission run 48074127747 verified 4,303 unique trial keys, no duplicate trial-individual rows, roster counts agree with group size (7 or 8) in every trial. Exclude 2,160 control presentations, six Food PROBLEM=2 with unknown individual bites, and one Food PROBLEM=0 (OID.3830) with redundant Total.fish inconsistent with explicit member presence. No inference of unknown bites as zero. All remaining 2,136 food trials have explicit member Presence; arrived members have known binary Bite and a complete, unique arrival rank sequence. Absent members contribute zero observed feeding logically, not an imputed missing arrival. No mass, bite count or energetic intake measured in this table.

| Pool | Food presentations | Member-presentations | Arrivals | Feeders | Arrival fraction | Feeding given arrival | Feeding fraction |
|---|---:|---:|---:|---:|---:|---:|---:|
| P1 | 714 | 5592 | 1995 | 1322 | 0.356760 | 0.662657 | 0.236409 |
| P2 | 359 | 2872 | 308 | 116 | 0.107242 | 0.376623 | 0.040390 |
| P3 | 703 | 5521 | 925 | 612 | 0.167542 | 0.661622 | 0.110849 |
| P4 | 360 | 2640 | 624 | 488 | 0.236364 | 0.782051 | 0.184848 |
| Pooled | 2136 | 16625 | 3852 | 2538 | 0.231699 | 0.658879 | 0.152662 |

Pooled group detection 1230/2136 = 57.5843%; per-member arrival 23.1699%; conditional observed feeding 65.8879%; per-member feeding 15.2662%. Count identity exact. Mean observed feeders per presentation 1.1882. Among detected presentations only F1/F2 arrival fraction .400565/.401377 and feeding conditional on arrival .635952/.683280; descriptive, not causal time or treatment comparison.

## Primary matched arrival order
897 presentations with >=2 arrivals, all 18 batches and 4 pools pass support. Within-presentation first binary Bite minus mean later Bite; equal presentation, then batch, then pool. First fraction 0.567220458, later fraction 0.471491230, difference 0.095729228 (+9.5729 pp). 13/18 positive batches, 4/4 positive pools, omission means 0.065144145 to 0.117082607. Frozen descriptive gate PASS.
| Pool | Batches | First minus later |
|---|---:|---:|
| P1 | 6 | 0.187484476 |
| P2 | 3 | 0.124920974 |
| P3 | 6 | 0.031669091 |
| P4 | 3 | 0.038842371 |

## Secondary observed crowding
Within batch × session × group-size strata, >=3 food presentations in each arm (one arrival vs >=2 arrivals); 35 strata, 1186 presentations, 18 batches, 4 pools. Equal strata within batch, equal batches within pool, equal pools. First-arriver observed feeding fraction one arrival 0.435991815, multiple arrivals 0.559952692. Difference 0.123960878 (+12.3961 pp), 13/18 positive batches and 4/4 positive pools. Omission means 0.105798651 to 0.158009030. Descriptive secondary, no directional gate claimed.
| Pool | Batches | Multiple minus single |
|---|---:|---:|
| P1 | 6 | 0.169782876 |
| P2 | 3 | 0.021816419 |
| P3 | 6 | 0.178447558 |
| P4 | 3 | 0.125796657 |

## Interpretation
Earlier access is associated with a greater probability of at least one observed bite at the same resource. Multiple arrivals are also associated with greater first-arriver feeding probability, not a universal loss of prior access. Both patterns coexist; neither identifies the causal role of social information or competition. Earlier arrivals have more time in the 15 s presentation. Unobserved motivation, resource attractiveness and arrival timing may jointly explain both associations, later arrivals may occur after the first bite, and conditioning on discovered patches/arrival creates selection. No inference of individual quantity, priority-induced exclusion, defense, net benefit, optimality, or a causal crowding effect. Only four pools, repeated groups and fish; no independent-presentation p-values or population CI. Pool omission summaries are arithmetic sensitivity not CI. Original published results remain distinct.

Saved numerical receipt guppy_access_conversion_20261208_summary.json; 300 arithmetic checks PASS from saved output without refitting. The 2018 group-size experiment's original trial and roster tables remain verified; BORIS event folder inventory run 48063309169 hit the bounded listing limit (stop receipt retained), no bite-count analysis. No integrated manuscript.
