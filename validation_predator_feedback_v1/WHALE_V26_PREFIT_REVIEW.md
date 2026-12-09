# V26 pre-fit implementation review

Recorded 2026-12-06 (Asia/Tokyo), before executing any v26 model on the original
whale data. The scientific protocol and unmodified original source were already
committed locally as `748ce16fd4dd2f8568c38095d64ab986cb2d52a8`; its exact tree
was mirrored in GitHub object `9c11058426d12c6376c34ac6c879901418d8d234` before
biological fitting.

## Reviewed design

An independent code review and a root review found no substantive discrepancy
between `whale_v26.py` and `WHALE_V26_FREEZE.md`. Checked items include the exact
source worksheet and row admission, retention of repeated values, binary lunge
outcome, fixed log1p depth/IPD terms, whole-whale withholding, equal training-whale
mass, training-only standardization and prevalence, all three penalties, the
unpenalized intercept, convergence gates, and all four signed whale gains.

The implementation imports the reviewed pike logistic helpers without executing
their analysis. The required helper SHA256 is
`461fdcea4eab44d59516b990f73079fe2ed2a72e91438fcade996c127224d260`.
Biological execution requires all three numerical thread variables below to be
`1`, and refuses to replace an already completed summary.

## Synthetic verification

The implementer and independent reviewer each ran only the new v26 synthetic
suite. **All 11 tests passed** (reported test durations 0.163 and 0.170 seconds).
No real-whale model was fitted in either test run.

```bash
OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 \
  PYTHONPATH=validation_predator_feedback_v1 \
  python -m unittest validation_predator_feedback_v1/test_whale_v26.py -v
```

The tests exercise unequal whale sample sizes, source row preservation despite
internal blanks and repeated values, invalid measurement rejection, lunge rather
than duration as outcome, complete model/penalty/fold coverage, exclusion of held-
out labels and covariates from that fold's fit, independently derived weighted
training moments and prevalence, excluded metadata, probability-derived losses,
and per-whale versus per-dive aggregation.

## Independent saved-output audit

`audit_whale_v26_outputs.py` was prepared before scoring. It imports neither
analysis module nor optimizer. It independently reads the original XLSX and
reconstructs each fitted model's training scalers, parameters on original terms,
penalized objective and gradient, then every held-out probability, log loss,
Brier score, aggregate and contrast. It verifies source, code, protocol, helper
and saved-output hashes and full row/fold coverage. It does not refit models or
compute intervals or p-values.

The source-only audit confirmed 578 original rows, four whale IDs and 251
lunge-positive records. The full saved-output audit is pending the single
biological execution. Figure code is likewise prepared to read saved scores,
without fitting.
