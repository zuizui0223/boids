# v23 execution repair — 2026-12-06

The original run [47641604617](https://github.com/zuizui0223/boids/actions/runs/47641604617), job 146057013195, failed after source replay/admission and before producing any v23 result. It raised a NumPy output-casting exception in `aggregate` for a distance band with no eligible links: an empty weighted `bincount` can return an integer array, so the corresponding `zeros_like` output buffer rejected the floating-point division.

The repair explicitly allocates a floating-point output buffer. A focused regression reproduces the original failure and checks empty bands, an all-excluded neighbor filter, and no edges. Nonempty-band counts and means are exactly unchanged in the focused check. Synthetic common-anchor checks also verify preserved location IDs/context, valid stratum references, and the paired contrast identities. The workflow runs the embedded synthetic checks with the originally pinned NumPy 2.1.3.

A separate diagnostic-only improvement retains full matched-stratum keys, deterministic stratum IDs, matched location IDs and M labels, and survey-level values in the full JSON artifact, as required for the frozen support audit. The compact log omits these row-level tables. Noon timestamps and repeated coordinate/timestamp rows are counted descriptively; no records are removed on those criteria.

The original freeze, source hashes, admitted records, distance/time bins, lag choice, outcomes, weights, bootstrap seed and directional criteria are unchanged. This is an execution repair and an audit-output completion made before inspecting any v23 ecological result. The failed attempt remains part of the execution history.
