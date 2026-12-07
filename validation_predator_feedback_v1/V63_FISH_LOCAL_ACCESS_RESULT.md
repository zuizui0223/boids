# V63 — Second-nearest forager adds information about recorded food consumption timing only in the six-fish panel
2026-12-07 JST. Harpaz & Schneidman 2020, DOI 10.7554/eLife.56196, [author repository](https://github.com/schneidmanlab/zebrafishForaging/tree/776a08eba27c30abd6a3a5648901ceb707db6b6a). V62 verified exact three author MAT git blobs, 34 source experiments. First V62 run 47763405761 stopped at YAML validation, repair 4a3ad984572f3e32221c49a0aa80a1de38fc9ccd only changed run scalar; successful V62 run 47763481173/job 146443189534. Cirillo 2025 (10.3390/fishes10070340) Mendeley metadata endpoint requested by V62 returned 404; source not admitted, no effect scored. This does not establish that the dataset itself is unavailable. Original Harpaz et al. deliberately dispersed food to reduce monopolization and already report social information, efficient foraging and inequality; present fixed-landmark prediction is a new derived analysis of the same original data, not independent replication or proof of defense. 
V63 frozen before scores at 556cced7ae1d28404d0a5b87324e27f5053d7a4a. [Successful run 47763845555](https://github.com/zuizui0223/boids/actions/runs/47763845555), job 146444352974. Exact V62 SHA256 checked again for new endpoint, no successful earlier model rerun. Synthetic one-based landmark and active-item boundary check PASS. Source event label is contact and disappearance, not verified digestion or equal mass; only already-recorded completed events included. 
## Sample and fixed contrasts
Landmark appearance + 1s, require remaining observed lifetime positive, finite geometry. Current visible target, nearest and second-nearest distance, other visible items and local items within two mean body lengths. All current information except source selection of completed events; no predictor derived from target's final duration. One six-fish trial (6_8) fails exact disappearance versus consumption timestamp multiset check, excluded before scoring; original excluded count not estimated. Single-fish 1_5 has only four admissible items and fails five-event support. 32 trials/561 events in total, not 561 independent experimental replicates. 
B = nearest distance, number of other recorded active flakes and elapsed time. BC adds second-nearest distance; BA adds local alternative count; BCA both. Predict log1p remaining seconds; equal trial weights, leave-trial-out separately within size, train-only standardization. Fixed lambda .001/.01/.1. Primary B−BC for groups of 3 and 6; no-rival one-fish B−BA comparison. Both multi-fish gates required for cross-size claim.
| Size | Admitted trials | Events | Primary contrast | Relative MSE reduction (.01) | Positive trials | Gate |
|---:|---:|---:|---|---:|---:|---|
| 1 | 13 | 132 | B-BA | 2.6103% | 8/13 | FAIL |
| 3 | 10 | 179 | B-BC | -0.5291% | 5/10 | FAIL |
| 6 | 9 | 250 | B-BC | 2.0076% | 6/9 | PASS |
For six fish .01 B=.761040673, BC=.745762377, gain +.015278296; 6/9 trials positive, all penalty mean gains and omission ranges positive. Three fish .01 B=1.002611794, BC=1.007916592, gain -.005304797, 5/10 positive; gate FAIL. Both multi-fish size criterion FAIL. No direct test of group-size moderation. At .01, second-distance standardized coefficients all positive in three fish (.115803–.464310) and six fish (.161981–.253623). Conditional on baseline, closer second forager associated with shorter remaining observed flake lifetime, consistent with access by multiple potential consumers; no identification of pursuit interference vs social information vs parallel search. Overlapping folds not independent coefficient tests. 
Alternative local items B−BA at .01: one fish +.051725 (8/13, fails sign gate), three -.001186 (7/10), six -.006037 (7/9). Adding local alternatives after second distance worsens average MSE for both multi-fish sizes at all penalties. Alternative coefficients negative in single-fish BA and positive in groups' BA, but no stable heldout alternative effect, not evidence of a causal strategy switch. 
## V57/V61 link and limits
The directly observed endpoint is depletion timing at particular food items rather than number of competitors displaced. Shorter lifetime with more nearby foragers can arise even without a defense strategy, and collective consumption can increase while individuals' secured shares decrease. This is relevant to the access-time component of V57 and competition/processing component of V61, but neither individual secure access nor alternative reward, energy, aggression, monopolization, stock flow manipulation or costs was measured. Do not interpret a gate for six-fish depletion time as empirical confirmation of economic defendability, or failed three-fish gate as evidence of no effect. Next distinct question is verified eater identity and individual acquisition shares, including nonconsuming members and prior known geometry. Source consuming_fish_id exists; mapping to exact flake row/order not verified in V63, unused. Need prospective identity validation before analyzing who receives resources. 
## All comparisons
| Size | Lambda | Contrast | Mean MSE reduction | Positive trials | Arithmetic omission means |
|---:|---:|---|---:|---:|---|
| 1 | 0.001 | B-BA | 0.05190072 | 8/13 | 0.01272751 to 0.10966573 |
| 1 | 0.01 | B-BA | 0.05172539 | 8/13 | 0.01310743 to 0.10917374 |
| 1 | 0.1 | B-BA | 0.04976003 | 8/13 | 0.01485439 to 0.10303877 |
| 3 | 0.001 | B-BC | -0.00846690 | 5/10 | -0.02416078 to 0.03149897 |
| 3 | 0.001 | B-BA | -0.00126681 | 7/10 | -0.00388731 to 0.00561688 |
| 3 | 0.001 | BC-BCA | -0.00179229 | 7/10 | -0.00420899 to 0.00351544 |
| 3 | 0.001 | BA-BCA | -0.00899238 | 5/10 | -0.02443768 to 0.02939752 |
| 3 | 0.01 | B-BC | -0.00530480 | 5/10 | -0.02242343 to 0.03398754 |
| 3 | 0.01 | B-BA | -0.00118570 | 7/10 | -0.00374549 to 0.00555732 |
| 3 | 0.01 | BC-BCA | -0.00177062 | 7/10 | -0.00415250 to 0.00346965 |
| 3 | 0.01 | BA-BCA | -0.00588971 | 5/10 | -0.02276875 to 0.03189987 |
| 3 | 0.1 | B-BC | 0.01461899 | 5/10 | -0.00714153 to 0.04952431 |
| 3 | 0.1 | B-BA | -0.00096320 | 7/10 | -0.00305880 to 0.00469704 |
| 3 | 0.1 | BC-BCA | -0.00179273 | 6/10 | -0.00385961 to 0.00283873 |
| 3 | 0.1 | BA-BCA | 0.01378946 | 5/10 | -0.00777587 to 0.04766599 |
| 6 | 0.001 | B-BC | 0.01533656 | 6/9 | 0.00923539 to 0.02322967 |
| 6 | 0.001 | B-BA | -0.00631459 | 7/9 | -0.01361042 to 0.00843903 |
| 6 | 0.001 | BC-BCA | -0.01650887 | 4/9 | -0.02298679 to -0.00277508 |
| 6 | 0.001 | BA-BCA | 0.00514228 | 6/9 | -0.00197872 to 0.01715064 |
| 6 | 0.01 | B-BC | 0.01527830 | 6/9 | 0.00889574 to 0.02357818 |
| 6 | 0.01 | B-BA | -0.00603721 | 7/9 | -0.01327630 to 0.00857207 |
| 6 | 0.01 | BC-BCA | -0.01603697 | 4/9 | -0.02237725 to -0.00258477 |
| 6 | 0.01 | BA-BCA | 0.00527854 | 6/9 | -0.00226110 to 0.01767146 |
| 6 | 0.1 | B-BC | 0.01631343 | 6/9 | 0.00794815 to 0.02817950 |
| 6 | 0.1 | B-BA | -0.00375496 | 6/9 | -0.01034010 to 0.00967263 |
| 6 | 0.1 | BC-BCA | -0.01262441 | 4/9 | -0.01791010 to -0.00115397 |
| 6 | 0.1 | BA-BCA | 0.00744397 | 6/9 | -0.00287845 to 0.02314772 |
All per-trial gains and coefficients saved, independent arithmetic audit reconstructs aggregate means, signs and omission minima/maxima without fitting. No p-values/CI; no new threshold fitting.
