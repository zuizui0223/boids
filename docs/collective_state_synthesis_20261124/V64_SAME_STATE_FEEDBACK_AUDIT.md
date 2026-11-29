# Post-v64 state feedback audit
2026-11-29 JST. Reaggregation from authenticated v64 Bright/Dark artifacts 15315547097/15315331843; original ZIP SHA256 8ccf4d0804192254843b3c9ee51d0dc6d4f0c0d3510ab6b6e2547e5afa60a690 / 2e64703ff86f64dc41e96a7f9b78465f0745f9af2bc2fdd3f503b69be71b8d9f. Independently recomputed per-trial means from three heldout fit records and matched stored summary arrays. No new fit or causal inference.
M3 30s, equal trial means. Same-state predicted E-minus-original speed difference (native units/s), followed by angle between proposals (radians):
|Light|Noise|Original-generated states|E-generated states|Turn-only-generated states|
|---|---|---|---|---|
|Bright|group|+1.24743 / .209082|-5.16068 / .089213|-4.89574 / .087458|
|Bright|block|+7.25345 / .250427|-5.87923 / .089544|-5.83363 / .087877|
|Dark|group|+5.94204 / .255360|-5.67767 / .112767|-4.93261 / .109869|
|Dark|block|+5.33084 / .251096|-5.28663 / .113766|-4.58624 / .110480|
Original-minus-E-state differences for both quantities positive in all 19 trials under each noise regime. These contrasts condition on different generated state distributions; they are not causal estimates of E alone, nor biological measurements of braking/turning. E fits refit all coefficients. State feedback matters; v64 joint primary remains unsupported. Local audit JSON SHA256 37e464f4295e0184ed5ac0a9b73bea38f4ebb6e9bf4de75e8ff71e9223d6c790.
