# v62 completed — confinement alone fails, illumination-specific rule advantage persists

2026-11-29 JST. [Frozen protocol](V62_EMPIRICAL_CONFINEMENT_FREEZE.md) at 52e2157a2d5dac132ebc8b0f86d6143734cf5128. Original run [45971132960](https://github.com/zuizui0223/boids/actions/runs/45971132960), Dark job 140411566789 SUCCESS, Bright job 140411567227 SUCCESS. Same original Liu & Burbano 2025 study as v55–v61; no new independent replication. All 58 archive members reauthenticated. 19 original triads, 398 fixed 30-second starts (189 bright / 209 dark), three fixed train sets per original trial, same 8+8 training recordings, two models, two noise regimes, three envelopes, eight replicates. All original v61 long support scores exactly replayed (4536+5040=9576 field comparisons; max absolute 0), zero safety stops. No physical tank calibration or heldout-based envelope fitting.

## Fixed primary and all 30s quantile scores

Equal original trial means. Quantile loss = mean of nine squared standardized errors across three descriptor quantiles and three descriptors. Temporal loss = mean of six squared standardized errors of .2/1s RMS lag changes. Lower is better.

| Light | Residual | Envelope | M0 quantile | M3 quantile | M0−M3 positive trials / gate | M3 temporal |
|---|---|---|---:|---:|---|---:|
| Bright | group | free | .518758 | .252223 | 8/9 PASS | .027039 |
| Bright | group | rectangle | .468905 | .266429 | 8/9 PASS | .028397 |
| Bright | group | circle | .449377 | .266713 | 8/9 PASS | .026341 |
| Bright | block | free | .418589 | .313195 | 7/9 FAIL | .045846 |
| Bright | block | rectangle | .370367 | .257304 | 7/9 FAIL | .042032 |
| Bright | block | circle | .356638 | .252982 | 7/9 FAIL | .037202 |
| Dark | group | free | .299566 | .104061 | 10/10 PASS | .027407 |
| Dark | group | rectangle | .328138 | .152444 | 10/10 PASS | .031615 |
| Dark | group | circle | .349066 | .176930 | 10/10 PASS | .031046 |
| Dark | block | free | .243633 | .113696 | 10/10 PASS | .026183 |
| Dark | block | rectangle | .279700 | .149142 | 10/10 PASS | .029917 |
| Dark | block | circle | .301500 | .171728 | 10/10 PASS | .029447 |

Frozen primary Dark/block/M3 free-minus-circle quantile loss -0.05803172155373955 (3/10 positive, descriptive paired 95% [-.0999502595,-.0161645964], delete-one [-.0699167011,-.0471289595]): **CIRCLE_PROJECTION_QUANTILE_DIRECTION_NOT_SUPPORTED**. Mean loss worsens 51.04%. Rectangle worsens 31.18%; contrast -.0354457267 (4/10, [-.06944735,-.00144884]). Bright block M3 free-minus-circle +.0602133429 (6/9, [-.04299583,.15621361]) and rectangle +.0558906315 (6/9, [-.04317664,.14703945]); neither passes direction gate. Bright group projection point estimates worsen. These are same-study diagnostics, not a universal light-specific confinement effect.

The condition-dependent M3 advantage survives confinement in dark: every trial improves quantile and temporal loss relative to M0 under all three envelopes and both noise regimes. Dark block M0−M3 quantile free .12993715 [.08581227,.17915534], rectangle .13055799 [.09475802,.16885411], circle .12977236 [.09583938,.16563684]; temporal differences .00751345, .00681930, .00642996 respectively, all 10/10 and intervals above zero. This does not eliminate unmeasured behavioral state/day/tracking differences or establish vision-specific causal edges.

## Projection artifacts and independent postresult error decomposition

30s M3 with block noise:
| Light | Descriptor | Observed | Free | Rectangle | Circle |
|---|---|---:|---:|---:|---:|
| Bright | speed (native/s) | 416.64193 | 420.49195 | 375.01085 | 371.98895 |
| Bright | nearest distance (native) | 288.23657 | 370.51612 | 326.99982 | 316.26364 |
| Bright | polarization | .795560 | .840999 | .814387 | .814583 |
| Dark | speed (native/s) | 308.83703 | 290.27710 | 273.95997 | 271.92879 |
| Dark | nearest distance (native) | 738.24737 | 804.00036 | 680.73445 | 652.13158 |
| Dark | polarization | .561222 | .538812 | .538183 | .538590 |

Circle projection eliminates circular excursion by construction, but leaves rectangle excursion (3.01% bright,3.13% dark) because the envelopes differ. Circle M3 correction fractions 5.4222% bright,5.2009% dark, all corresponding fish-times lie numerically at the envelope surface; observed circle-surface fraction zero both. Rectangle surface fractions 4.1680%/4.0883%; observed zero. Original free circle excursion 28.2551%/25.9219%; observed 0%/.00556%. The training envelope is not a known physical wall. Mean position errors improve with projection while group statistics can worsen.

New postresult paired error decomposition, free-minus-circle quantile error contributions (speed, distance, polarization; 1/3 per descriptor), block M3: Bright +.03849615,+.01076307,+.01095413; Dark -.01312024,-.04479012,-.00012136. Dark nearest distance accounts for 77.18% of total worsening. Dark temporal loss worsening primarily polarization component -.00279478 of -.00326396 total. Hard projection introduces boundary pileups, speed deficits and excessive cohesion. The data do not establish a physical boundary response; test a learned continuous occupancy-relative response rather than selecting the better hard envelope.

## Provenance and numerical audit

Original Bright artifact 15184568424 ZIP SHA256 31be0524033ba24e4130edf8f3f61550e46ff5345f79344fe4ab945a034d5c7b, JSON 8f641804436240728954895a0c97059c8bffbad4a7dc073257eb536b1cec56bb; Dark 15185625795 ZIP 2d4b73a8787e94f65acd137d4023e85bd54117bac792b2b55db0f0c291121fc8, JSON 44e72aeef9a462667eaa5a8f6b611ebc85322d142c402f774798304f4b842fae. Both downloaded, ZIP and JSON SHA256 checked against original manifest and calculated member hashes; exact pinned v61 source receipts checked. Local reaggregation (not a new fit) verified 22568 numerical array/scalar comparisons, including 9576 original v61 fields, all original summary arrays, signed contrasts, bootstrap and direction gates, metric decompositions and occupancy consistency. Max absolute error 2.2737367544323206e-13. Audit JSON SHA256 f3e4b79533fcee9f19d0388befd5135ab47c8a6862ade5e87e0ec57d92db1d37. Main unchanged; draft PR #263. All previous adverse gates preserved.
