# Contributing to bstats

## Principles

1. **Pure functions**: mathematical code in `src/` must not depend on I/O or mutable global state.
2. **Zero external dependencies** in the core library (especially in `src/viz/`).
3. **No stubs**: every integrated function must be completely implemented and tested end-to-end.

## Workflow & Testing

- Every new function or module must include:
  - Unit tests in `tests/unit/` validated against exact R results.
  - Edge cases (empty inputs, constant values, `NaN`/`None`, minimum sample sizes, error paths).
  - Where applicable, a check in `tests/compare/` executed against a live R, C, or Python reference library.
- Explicitly document the numerical tolerances (`abs_tol` / `rel_tol`) used in every floating-point assertion.

## Commit Conventions

Use [Conventional Commits](https://www.conventionalcommits.org/):
- `feat(timeseries): add ARIMA(p,d,q) MLE fitting`
- `fix(tests): adjust Shapiro-Wilk AS R94 small-sample branch`
- `test(compare): validate OLS against R lm()`
- `docs: update ARCHITECTURE.md`
