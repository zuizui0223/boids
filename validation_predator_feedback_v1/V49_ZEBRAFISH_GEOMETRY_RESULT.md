# V49 — Whole-shoal geometry adds small but consistent future-order information across archived zebrafish sizes
2026-12-07 JST. Collignon et al. 2019 DOI 10.1371/journal.pone.0216798; original Zenodo 1470446. Exact archive SHA256 03a754d8e6d9084bd8944540189c65a20d63644063e127bf586feb5c4eacdfe0. V47 source manifest 52 text trials; four nontrial metadata files omitted. Publication and archive trial counts differ; archive-only inference. Frozen V49 protocol at 76d7b912e34526b14375f3e5a455932a8e152964; first run 47756079800 stopped at archive inventory count assertion. Repaired selection of exact frozen trial filenames (not biological conditions) at 09a9afae16b93465e1ba1ae8bb88d8c31f8f9193. [Successful run 47756345440](https://github.com/zuizui0223/boids/actions/runs/47756345440), job 146420479504. All 52 trials admitted, zero trial exclusions, 12468 common moving anchors. No prior successful analysis rerun. 
## Frozen primary
B=current polarization, speed and centroid position; L=log nearest-neighbor distance; G=log RMS radius about centroid. Whole trial held out within size; train-only scaling, equal trial weights, fixed lambda .001/.01/.1. Predict polarization from displacement 4–5 seconds after anchor, conditional on nonzero current and future displacements, not unconditional live forecast. 
| Fish per shoal | Trials | Anchors | BL MSE | BLG MSE | Gain | Relative reduction | Positive trials | Gate |
|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 2 | 10 | 2399 | 0.05495970 | 0.05495993 | -0.00000024 | -0.0004% | 5/10 | FAIL |
| 3 | 12 | 2877 | 0.05753939 | 0.05731849 | 0.00022090 | 0.3839% | 10/12 | PASS |
| 5 | 10 | 2396 | 0.06524090 | 0.06488235 | 0.00035856 | 0.5496% | 8/10 | PASS |
| 7 | 12 | 2880 | 0.07007512 | 0.06916500 | 0.00091012 | 1.2988% | 11/12 | PASS |
| 10 | 8 | 1916 | 0.06702496 | 0.06522743 | 0.00179753 | 2.6819% | 8/8 | PASS |
All four nonredundant sizes pass frozen descriptive criterion, surpassing required 3/4. Positive primary means at all three penalties, arithmetic single-trial omission means remain positive for n>=3. These are correlated CV folds, not independent tests, no p values or confidence intervals. At two fish G=L/2 exactly, BL and BG predictions equal to machine precision; adding duplicate predictors changes effective ridge shrinkage, not new information. Two-fish BL−BLG gate fails as expected. The increasing descriptive magnitude across n=3,5,7,10 is not a formal size-effect test, particularly because dates, cohort composition, possible animal reuse across sizes and geometry distributions differ. 
## Interpretive limits and connection to V45
Global extent contributes beyond current motion and local distance in these lab coordinates. Gains are modest (<3% at .01), not evidence of explicit global sensing, interaction forces, causality or improved field survival. No predator context, calibrated energetic consequences, independent species replication of the same prospective endpoint or unconditional forecasting. V45's lab stickleback simultaneous polarization result provides complementary, different information. Neither series is a validation of marginal value theory. Do not pool effect sizes. V48 penguin prior-history primary failed and V50 orca next-dive primary failed, so the behavioral link to alternative-patch opportunities remains open. 
## All fixed contrasts
| Size | Penalty | Model pair | Gain | Positive trials | Omission range |
|---:|---:|---|---:|---:|---|
| 2 | 0.001 | BL-BLG | -0.00000004 | 5/10 | -0.00000020 to 0.00000025 |
| 2 | 0.001 | B-BL | 0.00178686 | 9/10 | 0.00150028 to 0.00228155 |
| 2 | 0.001 | B-BG | 0.00178686 | 9/10 | 0.00150028 to 0.00228155 |
| 2 | 0.001 | BL-BG | 0.00000000 | 0/10 | 0.00000000 to 0.00000000 |
| 2 | 0.001 | BG-BLG | -0.00000004 | 5/10 | -0.00000020 to 0.00000025 |
| 2 | 0.01 | BL-BLG | -0.00000024 | 5/10 | -0.00000182 to 0.00000265 |
| 2 | 0.01 | B-BL | 0.00178815 | 9/10 | 0.00150451 to 0.00227717 |
| 2 | 0.01 | B-BG | 0.00178815 | 9/10 | 0.00150451 to 0.00227717 |
| 2 | 0.01 | BL-BG | 0.00000000 | 0/10 | -0.00000000 to 0.00000000 |
| 2 | 0.01 | BG-BLG | -0.00000024 | 5/10 | -0.00000182 to 0.00000265 |
| 2 | 0.1 | BL-BLG | 0.00001091 | 6/10 | -0.00000208 to 0.00003494 |
| 2 | 0.1 | B-BL | 0.00178608 | 9/10 | 0.00152666 to 0.00222700 |
| 2 | 0.1 | B-BG | 0.00178608 | 9/10 | 0.00152666 to 0.00222700 |
| 2 | 0.1 | BL-BG | 0.00000000 | 0/10 | 0.00000000 to 0.00000000 |
| 2 | 0.1 | BG-BLG | 0.00001091 | 6/10 | -0.00000208 to 0.00003494 |
| 3 | 0.001 | BL-BLG | 0.00022010 | 10/12 | 0.00015428 to 0.00035696 |
| 3 | 0.001 | B-BL | 0.00175645 | 10/12 | 0.00115055 to 0.00202561 |
| 3 | 0.001 | B-BG | 0.00200380 | 10/12 | 0.00136493 to 0.00237463 |
| 3 | 0.001 | BL-BG | 0.00024736 | 10/12 | 0.00019300 to 0.00034903 |
| 3 | 0.001 | BG-BLG | -0.00002725 | 7/12 | -0.00003941 to 0.00000794 |
| 3 | 0.01 | BL-BLG | 0.00022090 | 10/12 | 0.00016935 to 0.00033556 |
| 3 | 0.01 | B-BL | 0.00175404 | 10/12 | 0.00115268 to 0.00201951 |
| 3 | 0.01 | B-BG | 0.00200110 | 10/12 | 0.00136617 to 0.00236674 |
| 3 | 0.01 | BL-BG | 0.00024705 | 10/12 | 0.00019381 to 0.00034723 |
| 3 | 0.01 | BG-BLG | -0.00002615 | 6/12 | -0.00003107 to -0.00001167 |
| 3 | 0.1 | BL-BLG | 0.00019980 | 10/12 | 0.00014213 to 0.00027954 |
| 3 | 0.1 | B-BL | 0.00170725 | 9/12 | 0.00114582 to 0.00194330 |
| 3 | 0.1 | B-BG | 0.00194911 | 10/12 | 0.00134998 to 0.00227327 |
| 3 | 0.1 | BL-BG | 0.00024186 | 10/12 | 0.00019767 to 0.00032997 |
| 3 | 0.1 | BG-BLG | -0.00004206 | 5/12 | -0.00006203 to -0.00000920 |
| 5 | 0.001 | BL-BLG | 0.00035829 | 7/10 | 0.00024832 to 0.00044363 |
| 5 | 0.001 | B-BL | 0.00017400 | 6/10 | 0.00005739 to 0.00036558 |
| 5 | 0.001 | B-BG | 0.00055640 | 8/10 | 0.00033919 to 0.00083533 |
| 5 | 0.001 | BL-BG | 0.00038240 | 8/10 | 0.00028180 to 0.00047061 |
| 5 | 0.001 | BG-BLG | -0.00002411 | 6/10 | -0.00004056 to 0.00001575 |
| 5 | 0.01 | BL-BLG | 0.00035856 | 8/10 | 0.00025026 to 0.00044380 |
| 5 | 0.01 | B-BL | 0.00017433 | 6/10 | 0.00005905 to 0.00036297 |
| 5 | 0.01 | B-BG | 0.00055509 | 8/10 | 0.00033959 to 0.00083088 |
| 5 | 0.01 | BL-BG | 0.00038076 | 8/10 | 0.00028054 to 0.00046923 |
| 5 | 0.01 | BG-BLG | -0.00002220 | 6/10 | -0.00003704 to 0.00001400 |
| 5 | 0.1 | BL-BLG | 0.00033997 | 8/10 | 0.00024079 to 0.00042499 |
| 5 | 0.1 | B-BL | 0.00016980 | 6/10 | 0.00006561 to 0.00033528 |
| 5 | 0.1 | B-BG | 0.00053395 | 8/10 | 0.00033337 to 0.00078386 |
| 5 | 0.1 | BL-BG | 0.00036414 | 8/10 | 0.00026776 to 0.00045345 |
| 5 | 0.1 | BG-BLG | -0.00002417 | 5/10 | -0.00002845 to -0.00000920 |
| 7 | 0.001 | BL-BLG | 0.00090918 | 11/12 | 0.00083001 to 0.00113637 |
| 7 | 0.001 | B-BL | 0.00059676 | 8/12 | 0.00040914 to 0.00071791 |
| 7 | 0.001 | B-BG | 0.00148826 | 11/12 | 0.00130333 to 0.00177703 |
| 7 | 0.001 | BL-BG | 0.00089150 | 11/12 | 0.00081219 to 0.00109295 |
| 7 | 0.001 | BG-BLG | 0.00001768 | 8/12 | -0.00000841 to 0.00007020 |
| 7 | 0.01 | BL-BLG | 0.00091012 | 11/12 | 0.00083367 to 0.00113350 |
| 7 | 0.01 | B-BL | 0.00059648 | 8/12 | 0.00040939 to 0.00071703 |
| 7 | 0.01 | B-BG | 0.00148820 | 11/12 | 0.00130146 to 0.00177658 |
| 7 | 0.01 | BL-BG | 0.00089171 | 11/12 | 0.00081452 to 0.00109258 |
| 7 | 0.01 | BG-BLG | 0.00001840 | 8/12 | -0.00000485 to 0.00006649 |
| 7 | 0.1 | BL-BLG | 0.00087993 | 11/12 | 0.00081118 to 0.00107838 |
| 7 | 0.1 | B-BL | 0.00059007 | 9/12 | 0.00040870 to 0.00070471 |
| 7 | 0.1 | B-BG | 0.00147557 | 11/12 | 0.00127731 to 0.00175898 |
| 7 | 0.1 | BL-BG | 0.00088550 | 11/12 | 0.00081860 to 0.00108003 |
| 7 | 0.1 | BG-BLG | -0.00000557 | 7/12 | -0.00001103 to 0.00001525 |
| 10 | 0.001 | BL-BLG | 0.00179816 | 8/8 | 0.00167506 to 0.00204000 |
| 10 | 0.001 | B-BL | 0.00028074 | 5/8 | 0.00008411 to 0.00047978 |
| 10 | 0.001 | B-BG | 0.00206875 | 8/8 | 0.00186681 to 0.00227750 |
| 10 | 0.001 | BL-BG | 0.00178800 | 8/8 | 0.00172664 to 0.00184883 |
| 10 | 0.001 | BG-BLG | 0.00001016 | 5/8 | -0.00007306 to 0.00025105 |
| 10 | 0.01 | BL-BLG | 0.00179753 | 8/8 | 0.00167564 to 0.00202462 |
| 10 | 0.01 | B-BL | 0.00028144 | 5/8 | 0.00008564 to 0.00048012 |
| 10 | 0.01 | B-BG | 0.00206757 | 8/8 | 0.00186667 to 0.00227802 |
| 10 | 0.01 | BL-BG | 0.00178613 | 8/8 | 0.00172233 to 0.00184834 |
| 10 | 0.01 | BG-BLG | 0.00001139 | 6/8 | -0.00006608 to 0.00023831 |
| 10 | 0.1 | BL-BLG | 0.00172892 | 8/8 | 0.00161368 to 0.00185337 |
| 10 | 0.1 | B-BL | 0.00028912 | 5/8 | 0.00010188 to 0.00048339 |
| 10 | 0.1 | B-BG | 0.00204077 | 8/8 | 0.00184688 to 0.00226274 |
| 10 | 0.1 | BL-BG | 0.00175164 | 8/8 | 0.00166968 to 0.00182348 |
| 10 | 0.1 | BG-BLG | -0.00002272 | 6/8 | -0.00005849 to 0.00010837 |
Full compact numerical receipt and original workflow artifacts retain primary trial scores and all aggregates; no additional fit.
