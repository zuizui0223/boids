# V74 — Within-resident attack persistence is greater against a food competitor than against a potential egg predator
2026-12-07 JST. Kindinger (2015), DOI 10.1007/s10641-014-0279-y, validated BCO-DMO 10.1575/1912/bco-dmo.653031.1 and 10.1575/1912/bco-dmo.653159.1. Original paper already described different aggression modes by intruder species and responses to surgeonfish and grunt. V74 is a new paired response-mode summary on the same original observations, not independent replication or discovery of the published marginal differences. V73 source run 47818650564/job 146627177456, original files hashed; Thareja et al. (2026) DOI 10.1098/rspb.2025.1919 raw-data Dryad README download returned HTTP401, stop, no attempt to bypass or numerical reanalysis. Final article reports ~110% greater per-capita estimated algal consumption potential in large groups vs solitary; repository abstract ~80%, do not mix.
Frozen V74 at a298a782bdbc43c0abcc6a2bcfa2d21ced65b886; [successful run 47819139826](https://github.com/zuizui0223/boids/actions/runs/47819139826), job 146628825500. Exact source behavior CSV SHA256 a7f5fb956e6cd2d8f8f0df7bba213c9a7278e0b27521bbf8ecb8017a5b2cc595 (6797 bytes), companion attack CSV SHA256 959b21eb2190c56b29c3c4d9c3288c802c12e19489e6420c77ba079b1051952d (7453 bytes). All 200 rows per table, 40 residents, 20 per region, five treatments each. Cross-table exact key/geography match, but 2/200 binary disagreements (Bahamas 5 lionfish OR=0 vs attack=1; Caymans 23 grouper OR=1 vs attack=0). Preserve both; use only behavior-table logical OR and recorded mode for the primary; no habitat/exclusion estimate based on companion table. No earlier successful analyses rerun.
## Frozen primary
Among residents with at least one recorded mode against BOTH ocean surgeonfish (potential food competitor) and white grunt (potential egg predator), compare presence of continuous_attack (repeated charging). This is selection conditional on two observed responses, not an unconditional treatment effect. 17 Bahamas, 12 Caymans, total 29. 
| Region | Both responders | Surgeon continuous only | Grunt continuous only | Both continuous | Neither continuous | Paired difference (pp) | Omission means (pp) |
|---|---:|---:|---:|---:|---:|---:|---|
| Bahamas | 17 | 4 | 0 | 13 | 0 | 23.529 | 18.750 to 25.000 |
| Caymans | 12 | 4 | 1 | 7 | 0 | 25.000 | 18.182 to 36.364 |
Equal-region difference +24.265 pp, primary descriptive criterion PASS (>=8 dual responders in each region, positive means and all one-resident omission means positive). Pooled difference +24.138 pp; 28/29 vs 21/29 continuous labels. All 40 residents: any mode difference +27.5 pp (surgeonfish 40/40, grunt 29/40), continuous mode +45 pp (39/40 vs 21/40), also known marginal pattern. Other modes on dual responders surgeon-minus-grunt: charge -17.157 pp, nip -18.382 pp, butt -5.882 pp; modes not mutually exclusive. Coney grouper comparison (secondary) +94.444 pp continuous and -61.111 pp butt among dual responders, consistent with response type differences. Do not equate persistent attack with time/energy cost or success. 
## Source marginal counts
| Region | Treatment | Residents | Any recorded behavior | Charge | Nip | Butt | Continuous attack |
|---|---|---:|---:|---:|---:|---:|---:|
| Bahamas | surgeon | 20 | 20 | 1 | 13 | 3 | 20 |
| Bahamas | grunt | 20 | 17 | 3 | 12 | 4 | 13 |
| Bahamas | grouper | 20 | 10 | 0 | 7 | 10 | 0 |
| Bahamas | lionfish | 20 | 4 | 1 | 4 | 0 | 0 |
| Bahamas | control | 20 | 6 | 0 | 5 | 0 | 1 |
| Caymans | surgeon | 20 | 20 | 4 | 5 | 1 | 19 |
| Caymans | grunt | 20 | 12 | 4 | 7 | 0 | 8 |
| Caymans | grouper | 20 | 9 | 1 | 6 | 2 | 1 |
| Caymans | lionfish | 20 | 5 | 0 | 5 | 0 | 0 |
| Caymans | control | 20 | 3 | 0 | 3 | 0 | 0 |
## All paired comparisons
Percentage points, surgeonfish minus other treatment, all residents or dual-mode responders as labelled; equal region mean. Small dual responder samples for lionfish/control not confirmatory.
| Contrast | Bahamas n | Bahamas pp | Caymans n | Caymans pp | Equal region pp |
|---|---:|---:|---:|---:|---:|
| grunt_any_behavior_all | 20 | 15.000 | 20 | 40.000 | 27.500 |
| grunt_charge_all | 20 | -10.000 | 20 | 0.000 | -5.000 |
| grunt_charge_conditional | 17 | -17.647 | 12 | -16.667 | -17.157 |
| grunt_nip_all | 20 | 5.000 | 20 | -10.000 | -2.500 |
| grunt_nip_conditional | 17 | -11.765 | 12 | -25.000 | -18.382 |
| grunt_butt_all | 20 | -5.000 | 20 | 5.000 | 0.000 |
| grunt_butt_conditional | 17 | -11.765 | 12 | 0.000 | -5.882 |
| grunt_continuous_attack_all | 20 | 35.000 | 20 | 55.000 | 45.000 |
| grunt_continuous_attack_conditional | 17 | 23.529 | 12 | 25.000 | 24.265 |
| grouper_any_behavior_all | 20 | 50.000 | 20 | 55.000 | 52.500 |
| grouper_charge_all | 20 | 5.000 | 20 | 15.000 | 10.000 |
| grouper_charge_conditional | 10 | 0.000 | 9 | 0.000 | 0.000 |
| grouper_nip_all | 20 | 30.000 | 20 | -5.000 | 12.500 |
| grouper_nip_conditional | 10 | -20.000 | 9 | -44.444 | -32.222 |
| grouper_butt_all | 20 | -35.000 | 20 | -5.000 | -20.000 |
| grouper_butt_conditional | 10 | -100.000 | 9 | -22.222 | -61.111 |
| grouper_continuous_attack_all | 20 | 100.000 | 20 | 90.000 | 95.000 |
| grouper_continuous_attack_conditional | 10 | 100.000 | 9 | 88.889 | 94.444 |
| lionfish_any_behavior_all | 20 | 80.000 | 20 | 75.000 | 77.500 |
| lionfish_charge_all | 20 | 0.000 | 20 | 20.000 | 10.000 |
| lionfish_charge_conditional | 4 | -25.000 | 5 | 20.000 | -2.500 |
| lionfish_nip_all | 20 | 45.000 | 20 | 0.000 | 22.500 |
| lionfish_nip_conditional | 4 | -25.000 | 5 | -100.000 | -62.500 |
| lionfish_butt_all | 20 | 15.000 | 20 | 5.000 | 10.000 |
| lionfish_butt_conditional | 4 | 0.000 | 5 | 0.000 | 0.000 |
| lionfish_continuous_attack_all | 20 | 100.000 | 20 | 95.000 | 97.500 |
| lionfish_continuous_attack_conditional | 4 | 100.000 | 5 | 100.000 | 100.000 |
| control_any_behavior_all | 20 | 70.000 | 20 | 85.000 | 77.500 |
| control_charge_all | 20 | 5.000 | 20 | 20.000 | 12.500 |
| control_charge_conditional | 6 | 0.000 | 3 | 33.333 | 16.667 |
| control_nip_all | 20 | 40.000 | 20 | 10.000 | 25.000 |
| control_nip_conditional | 6 | -33.333 | 3 | -33.333 | -33.333 |
| control_butt_all | 20 | 15.000 | 20 | 5.000 | 10.000 |
| control_butt_conditional | 6 | 0.000 | 3 | 0.000 | 0.000 |
| control_continuous_attack_all | 20 | 95.000 | 20 | 95.000 | 95.000 |
| control_continuous_attack_conditional | 6 | 83.333 | 3 | 100.000 | 91.667 |
All 36 prespecified contrast summaries and discordance cells retained (no p values, CI or independent population replication). Separate JS arithmetic reconstructs all 36 comparisons and 72 region summaries. Companion disagreements mean the "any mode" indicator is not synonymous with original attack flag. Observed responses to bottled stimuli cannot establish actual displacement, defended area, nutrient payoff, marginal value or defense cost. Intruder species, ecological role, recognition and possible risk are confounded; native grouper can also compete for shelter, grunt may consume eggs, and same stimuli reused. Only two regions. No inference of superiority of territorial defense over group foraging.
Optional V74 source-only legacy dataset 3992 DOI 10.1575/1912/bco-dmo.3992.1 admitted 200 rows, SHA256 dab4d8ae7ee15f5043add0e5256f3095518d77d3b0a02606a06685c5751c6d38. Includes treatment-specific attack counts at distances, max attack distance, site, length, habitat/date, but no explicit unique resident ID. No guessed join with V74; no fit. Prefer provider 653082 with verified individual identifier for any later distance test.
