# v63 completed — learned radial features reduce excursions, but dark generative fidelity fails joint gate

2026-11-29 JST. Frozen protocol [V63_LEARNED_BOUNDARY_RESPONSE_FREEZE.md](V63_LEARNED_BOUNDARY_RESPONSE_FREEZE.md), commit 16242065946fbdf2c875949c3ed8868be3582d55. Same Liu & Burbano 2025 original illumination experiment, not independent replication. Original [run 46273039649](https://github.com/zuizui0223/boids/actions/runs/46273039649), Dark job 141378029611 SUCCESS, Bright job 141378029920 SUCCESS. All 58 archive members reauthenticated, 19 triads, 398 long-window starts, three fixed balanced 8+8 training sets per original trial, same .2s grid and v62 noise. All 12312 v62 free-rollout fields replayed exactly (max abs 0), zero safety stops. No physical calibration or new causal inference.

## 30s M3 outcomes (mean of original trials, not independent start/fit samples)
| Light | Noise | Model | Quantile loss | Temporal loss | Circle excursion % |
|---|---|---|---:|---:|---:|
| Bright | group | original free | .252223 | .027039 | 22.9957 |
| Bright | group | shared E free | .329767 | .025310 | 2.0587 |
| Bright | group | light E free | .315434 | .025031 | 2.2020 |
| Bright | block | original free | .313195 | .045846 | 28.2551 |
| Bright | block | shared E free | .281705 | .028306 | 3.0686 |
| Bright | block | light E free | .272610 | .029010 | 3.2651 |
| Dark | group | original free | .104061 | .027407 | 26.7062 |
| Dark | group | shared E free | .137915 | .033099 | 4.1532 |
| Dark | group | light E free | .137952 | .033816 | 3.9573 |
| Dark | block | original free | .113696 | .026183 | 25.9219 |
| Dark | block | shared E free | .148145 | .031647 | 4.1168 |
| Dark | block | light E free | .150019 | .032306 | 3.9304 |

Frozen dark M3 block shared-E joint endpoint: quantile improvement -0.034448557756 (3/10 positive, bootstrap [-.072596216,.002779240], delete-one [-.043048791,-.024714621]); circle excursion improvement +.218050915905 (10/10, [.213754188,.222110985], delete-one [.217002046,.219152252]). **CONTINUOUS_RESPONSE_JOINT_DIRECTION_NOT_SUPPORTED**. Quantile loss increases 30.30%; excursions decrease 84.12%. Temporal improvement -0.005463797403 (2/10, [-.008257661,-.002518474]). Bright block M3 shared-E excursion improvement +.251865569273 (9/9, [.243421492,.261210587]); temporal improvement +.017539761819 (9/9, [.010460834,.025371768]), quantile improvement +.031490499104 (5/9, interval crosses zero). No universal improvement claim. Bright and dark observed circle excursions 0 and .0055556%, respectively. Learned free model still exceeds observed support; the envelope is not calibrated tank wall. No forced projection in these free comparisons.

## Conditional rule advantage within the learned E generator
Dark M3 vs M0 shared-E free: block quantile improvement +.048123575897 (9/10 gate PASS), temporal +.003514884884 (10/10 PASS); group quantile +.090858601848 (9/10 PASS), temporal +.004113496849 (9/10 PASS). Bright shared-E M3 quantile improvements block +.162428964051 (8/9 PASS), group +.247510709305 (8/9 PASS). Dark M3 has MORE circle excursion than M0 under shared E, so cannot call M3 globally superior. Condition-specific E not universally superior to shared E; no equivalence or best-subset claim.

## Prediction-generation gap and postresult error decomposition
Shared E improves the heldout original M3 short vector MSE in all 19 trials: mean bright 2.867926% (9/9), dark 3.101140% (10/10); delayed means 4.014113% and 4.783228%, likewise all positive. Same original heldout trials, same selected train sets. This is a forecast result, not evidence of realistic integration.

| Light | Observed speed / distance / P | Original free | Shared E free (block) |
|---|---|---|---|
| Bright | 416.641932 / 288.236570 / .795560 | 420.491949 / 370.516121 / .840999 | 357.085465 / 346.612856 / .785137 |
| Dark | 308.837025 / 738.247368 / .561222 | 290.277096 / 804.000364 / .538812 | 262.268434 / 752.987543 / .533583 |

Speed change shared-E minus original is negative in every one of 19 trials for both group and block residual regimes. Block means bright -63.406484 native units/s, dark -28.008662. Dark block original-minus-shared-E quantile-error components speed -.031038004, nearest distance -.002491809, polarization -.000918745; speed accounts for 90.10% of aggregate worsening. Temporal error components +.002557072,-.000218845,-.007802025; negative alignment contribution dominates. Bright block quantile components +.007606275,+.011027880,+.012856345; bright group -.078916304,+.012001549,-.010628982. This is descriptive error attribution, not causal identification of braking or turning. The new fitted model refits all coefficients and uses the original M0 residual noise; speed suppression could be a property of this vector prediction and integration, not an estimate of biological wall response. Next: freeze and evaluate direction/magnitude factorization of the two velocity proposals on identical generated states, retaining all failures.

## Actual independent audit and provenance
Downloaded original Bright artifact 15315445477 ZIP SHA256 b690c8cf92c7d22b702ea1ab4388abed7a38e96053a6c25f2306e0bbb6a22352, JSON 48b4067e35f61ac2b76b0962b50999cf4f99bd010e50f027dce689bcfadd32d5; Dark artifact 15314992355 ZIP SHA256 98a77d4ce630b03600431a00e3f95a5fc9923763ce5b664c354775175da24d9e, JSON 502f78ca5bf08825194674b728f178cdf15c5f42300743d027224aae644ef177. Verified ZIP digests, prior v62 SHA and v59 training IDs. Local audit reaggregated all per-fit MSEs, descriptor losses, summary vectors, direction gates, bootstrap and leave-one statistics, and signed error components; 51328 numeric assertions, including 24624 prior free and circle field comparisons, max absolute discrepancy 1.5006662579253316e-11. No independent refit claimed. Executed audit script SHA256 7cb324ffcf7de2b3c2760a75c7d62981e490fc7994ed2b7508ace1451ef80bd2; result JSON SHA256 7f1950ef321c5f9a0594751bf71cb9bfcf064e2c25801592ba3b8f43f68ecf41. All prior adverse gates retained, common-state STOP remains. Main unchanged, draft PR #264.
