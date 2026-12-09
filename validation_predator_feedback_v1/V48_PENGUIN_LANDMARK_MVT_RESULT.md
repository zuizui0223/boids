# V48 — Fixed-landmark foraging histories do not reproduce the anticipated MVT-like directions
2026-12-07 JST. Original Petrovski et al. 2023 DOI 10.1098/rsos.221595, data 10.5061/dryad.5qfttdz9d, Zenodo 8245099. Same GI 2016 camera ethograms as V36/V37, not a new independent sample. Exact archive SHA256 bed1af1d67a0bca565aaffb5989049197d08cc5dbbb7a2dac0b9c9e7e1debedb. Frozen protocol and code ae0610ca3d845001acbb8a15cb008616f88c9d88; [successful run 47755849070](https://github.com/zuizui0223/boids/actions/runs/47755849070), job 146418901071. New endpoint only; V37 adverse fish-state result unchanged.
## Support
9,547,180 frame records / 422 continuous segments, 1,881 D annotation runs, 1,657 complete DE-D-AS sequences. 268 without immediately previous complete D episode and 51 current D<=5s excluded. All 1,338 eligible landmarks, 22 conservative bird groups, admitted. 44/1338 with handling onsets in first 5s, 506/1338 with positive previous-cycle handling annotation rate; 15 bird groups have both variables varying. Meets predeclared minimum support but current positives are rare. LP23 and LP23b merged conservatively; not proven same individual. Complete-episode selection is retrospective; no true capture, energy, prey density, dive depth or physiological limit measured.
## Predictive result and direction
At fixed 5s landmark, target log1p(remaining observed D seconds), complete episodes only; B = current descent duration, previous D duration, observed prior-cycle time, BL = B+current early handling onsets, BH = B+prior handling annotation rate, BLH = both. Whole-bird holdout, train-only normalization, equal bird weights. 
| Model | Equal-bird MSE at lambda=.01 |
|---|---:|
| B | 0.420218 |
| BL | 0.374257 |
| BH | 0.420336 |
| BLH | 0.373910 |
Current early handling adds 10.94% relative predictive improvement, 17/22 birds at .01, positive mean at all three penalties (16/22 at .1). This is a secondary contrast of observable behavioral annotation, not resource quality. Primary BL−BLH prior-history gain 0.00034653, 0.093% relative, 12/22 positive, omission range crosses zero at all penalties, **frozen gate FAIL**. 
All 22 joint-model training folds at each penalty show NEGATIVE early handling coefficient and POSITIVE previous rate coefficient, opposite the anticipated MVT-like signs. At .01 standardized coefficient ranges L -0.230195 to -0.187797, H 0.030849 to 0.052173. This is sign consistency of dependent fitted folds, not 22 independent demonstrations. The H added-information primary fails despite fitted signs. No p-values/CI. Synthetic episode onset checks and normal equations passed. Full fold coefficients and landmarks in workflow artifact; compact receipt preserves all scores and per-bird contrasts.
## Ecological meaning and limits
Unlike published Watanabe et al. 2014 DOI 10.1098/rspb.2013.2376 (Adélie penguin–krill), the observable early handling count here is not independent patch quality and prior-cycle count/time is not landscape opportunity cost. Early capture annotation may indicate satiation, a rapidly encountered prey, shorter shallow dives, or observation geometry; depth, prey quantity, energetic gain and alternative patches are unmeasured. It may also simply mark a more advanced behavioral stage. Do not conclude failure of the MVT, reversal of an ecological causal effect, or a general difference between penguin species. The advantage is a leakage-resistant landmark design without current final duration as denominator; the outcome is remaining annotated D duration, not patch leaving. All prior scores preserved. Next test needs true independent prey measurements before choice, travel/search costs, marginal returns or experimentally varied outside opportunity, and independent sites/species.
## All prespecified contrasts
| Penalty | Pair | Gain | Positive groups | Omission range |
|---:|---|---:|---:|---|
| 0.001 | BL-BLH | 0.00034025 | 12/22 | -0.00030253 to 0.00136887 |
| 0.001 | B-BL | 0.04590571 | 17/22 | 0.03329979 to 0.05138343 |
| 0.001 | B-BH | -0.00012496 | 11/22 | -0.00069036 to 0.00077611 |
| 0.001 | BH-BLH | 0.04637091 | 17/22 | 0.03367026 to 0.05152924 |
| 0.001 | B-BLH | 0.04624596 | 16/22 | 0.03348809 to 0.05145003 |
| 0.01 | BL-BLH | 0.00034653 | 12/22 | -0.00030971 to 0.00137887 |
| 0.01 | B-BL | 0.04596148 | 17/22 | 0.03345444 to 0.05125238 |
| 0.01 | B-BH | -0.00011707 | 11/22 | -0.00069976 to 0.00079148 |
| 0.01 | BH-BLH | 0.04642508 | 17/22 | 0.03382382 to 0.05139606 |
| 0.01 | B-BLH | 0.04630801 | 16/22 | 0.03365303 to 0.05132669 |
| 0.1 | BL-BLH | 0.00046551 | 13/22 | -0.00030742 to 0.00151255 |
| 0.1 | B-BL | 0.04632678 | 16/22 | 0.03473697 to 0.05002411 |
| 0.1 | B-BH | 0.00001078 | 12/22 | -0.00071382 to 0.00096442 |
| 0.1 | BH-BLH | 0.04678151 | 16/22 | 0.03510497 to 0.05016723 |
| 0.1 | B-BLH | 0.04679229 | 16/22 | 0.03509177 to 0.05023956 |
