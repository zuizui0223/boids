# v64 completed — direction is important for occupancy, but the joint fidelity endpoint remains unsupported

2026-11-29 JST. Frozen [V64_DIRECTION_MAGNITUDE_FREEZE.md](V64_DIRECTION_MAGNITUDE_FREEZE.md) commit 017170aa517ea7a8eead5eb6e3672358ee1b2cde. Same original Liu & Burbano 2025 experiment as v55–63, not independent replication. Original [run 46274153228](https://github.com/zuizui0223/boids/actions/runs/46274153228), Bright job 141381491889 SUCCESS, Dark job 141381492216 SUCCESS. All 58 original archive members authenticated; 19 original heldout triads, 398 fixed 30s starts, three fixed 8+8 training sets, 2 masks, 2 residual regimes, 4 proposal variants, 8 replicates. 912 trial-fit-mask-regime-variant simulations, 684 complete and 228 safety stops. Original and full learned proposal endpoints replayed (11880 bright +13200 dark prior field checks; max abs 4.688445187639445e-10). All prior failed scientific endpoints retained.

## Primary: dark M3 block noise 30s, direction-only versus original free

At identical generated state, U = original fitted velocity proposal plus shared noise, W = learned-E proposal plus the SAME noise. turn-only = |U| unit(W); speed-only = |W| unit(U). Full model coefficients were refitted for E; these are nonlinear hybrid predictors, not isolated causal wall-force components. Speed is conserved at a common input state for turn-only, not necessarily over trajectories. No physical calibration or forced position correction. Exact zero-direction fallback count zero in completed 30s rollouts.

| Light | Noise | Variant | Quantile loss | Temporal loss | Circular excursion % |
|---|---|---|---:|---:|---:|
| Bright | group | original | .252223119 | .027039417 | 22.995738 |
| Bright | group | shared E | .329766857 | .025310267 | 2.058740 |
| Bright | group | turn-only | .233211920 | .020111725 | 4.895209 |
| Bright | block | original | .313195007 | .045845986 | 28.255144 |
| Bright | block | shared E | .281704508 | .028306224 | 3.068587 |
| Bright | block | turn-only | .244932689 | .024884839 | 6.813541 |
| Dark | group | original | .104060536 | .027406611 | 26.706158 |
| Dark | group | shared E | .137915436 | .033098930 | 4.153163 |
| Dark | group | turn-only | .119185723 | .027009242 | 7.382352 |
| Dark | block | original | .113696207 | .026182759 | 25.921898 |
| Dark | block | shared E | .148144765 | .031646557 | 4.116807 |
| Dark | block | turn-only | .123294819 | .025848073 | 7.190982 |

Speed-only STOP for all 228 trial-fit-mask-regime combinations across both illuminations (108 bright,120 dark). First safety stops at step 10 through 49 (2–9.8 s); not valid complete 10/30s comparisons. Evaluator stops if either velocity proposal or integrated state is nonfinite or exceeds absolute 1e9 native-unit cap; therefore this is a numerical safety failure of this diagnostic, not proof that biological speed regulation is destabilizing or even that every stopped integrated trajectory itself exceeded the cap. No replacement of failed runs, no post-hoc clipping.

Dark block M3 turn-only primary quantile improvement original minus turn = -.00959861137643275 (5/10 positive, descriptive bootstrap [-.024382686681585435,.0039307307411276336]); circular excursion improvement +.1873091610549944 (10/10 positive, [.18167478204665702,.19218646905563566]). **TURN_ONLY_JOINT_DIRECTION_NOT_SUPPORTED**. Occupancy improvement 72.26%, but quantile loss mean increases 8.44%. Temporal difference +.000334686 (4/10; interval includes zero). Bright block turn-only reduces quantile loss by .068262317 (7/9; [.03126807,.10432355], fails >=80% sign gate), temporal loss by .020961147 (9/9; [.01422374,.02806087], passes), excursion by .214416030 (9/9). Bright group quantile contrast .019011199 (6/9, interval includes zero). Dark group quantile contrast -.015125187 (1/10, interval below zero). No universal distributional improvement.

## Speed preservation and remaining tradeoff

30s block M3 observed / original / shared E / turn-only speed and nearest distance (native units):
- Bright speed 416.6419 /420.4919 /357.0855 /405.5765; distance 288.2366 /370.5161 /346.6129 /339.3594.
- Dark speed 308.8370 /290.2771 /262.2684 /288.4132; distance 738.2474 /804.0004 /752.9875 /733.3706.
- Dark turn-only versus shared E temporal loss improves .005798484 (10/10, descriptive 95% [.004086113,.007399661]); quantile improvement .024849946 (7/10, interval includes zero); excursion worsens .030741755 (all 10 adverse).
- Dark turn-only M3 vs M0: quantile improvement .112427008 (10/10, [.080457228,.148294738]), temporal improvement .004326624 (10/10, [.003465603,.005425566]); M3 excursion exceeds M0 by .028623048 in all 10. Earlier condition-dependent rule advantage persists for these fidelity metrics, not all metrics simultaneously.
- Noiseless direct heldout short vector MSE improvement (M3, same fixed three train sets) original vs turn-only: bright +2.789179% (9/9), dark +2.760897% (10/10). Speed-only short gains +.220130% bright (7/9, interval crosses zero) and +.592847% dark (10/10). Speed-only's small short-horizon gain coexists with universal rollout safety failure. Full-E direct improvements +2.867926%/+3.101140%. Delayed turn-only +3.250374%/+3.744962%. These are predictors, not independent validation or measured mechanisms.

## Post-v63 same-envelope reaggregation (separate descriptive analysis)

Authenticated both v63 ZIPs/member hashes and compared learned-E plus circle projection versus original plus SAME circle projection, matched original fits and source trial. 512 numeric array checks. Circular excursions zero by construction in both. For M3 block 30s, correction/surface fractions bright 5.422203% ->1.632569% (9/9 reduction); dark 5.200914% ->2.101901% (10/10). This is improvement in avoiding the need for forced correction, not physical-wall validation. Bright quantile loss .252982 ->.286396 (4/9 improved), temporal .037202 ->.028466 (9/9). Dark quantile .171728 ->.151645 (7/10; descriptive interval of improvement [.003812,.038412]), temporal .029447 ->.031460 (2/10; interval of improvement negative). Mean position error worsens dark in all 10. Only 2/10 dark and 4/9 bright improve both quantile and temporal losses. Group-noise correction reduction also all 19, with distinct metric tradeoffs. These are postresult diagnostics, not a replacement primary. Executed script SHA256 5eff736a55c5f2f2a4ed92e424dca5c5e528a1553a1a715e77d849d726b63f36, result JSON SHA256 3be1edb04e4bffe41272d7a089ef6432854e1c455ff63b9a5e743f3eebd9b339.

## Actual independent audit and provenance
Downloaded and verified original artifact Bright 15315547097 ZIP SHA256 8ccf4d0804192254843b3c9ee51d0dc6d4f0c0d3510ab6b6e2547e5afa60a690, JSON bd779ff38244041106aa0cf92218ec9d32729978c5b7196f17f2af99a28ee923; Dark 15315331843 ZIP SHA256 2e64703ff86f64dc41e96a7f9b78465f0745f9af2bc2fdd3f503b69be71b8d9f, JSON 5e1523a9b5ca8e2d86678e40bd772e28a05f3633f31a8657eaef5cf2d9c56896. Local independent score audit authenticated both v63 receipts, checked all 25080 prior fields, verified trial/train IDs, all original stored endpoint losses, status/stop counts, descriptor and temporal errors, summary vectors, directional criteria, bootstrap quantiles and delete-one means. 34368 numeric comparisons, max absolute discrepancy 5.838955985382199e-10. Audit script SHA256 e8029d5254956b1a68a7b4ce92cef5211190e470efaf4f2d203de9843b3dd9cc, JSON SHA256 992bea830cd7a432471068761481f2bc79cbde22e78885fd550051306171522a. No independent refit. 
Main unchanged, draft PR #265. Next design should model bounded rotation and speed dynamics separately in a physically meaningful state representation, with train-only support and explicit stability testing, or use a new independently calibrated arena dataset. Do not infer that a fish's true wall reaction has been recovered. The present work still uses a single study with unknown physical calibration and limited overlap of illumination states.
