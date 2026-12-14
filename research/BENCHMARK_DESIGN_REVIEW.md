# Method Benchmark Design Review

**Date:** 14 December 2026
**Scope:** Focused review of `research/benchmark_suite.py` and the corrected six-asset iid run. This does not replace an external statistical code review or a complete factorial study.

## Design issue found and fixed

The default truth levels are `(0.45, 0.50, 0.55, -0.45, -0.50, -0.55)`. A six-asset matrix has only three pair-blocks, so ordinary prefix cycling assigned only the positive levels. Negative-rule experiments therefore had no true negative edges; absolute-rule six-asset experiments had no negative edges. Simultaneous coverage itself was still computed across all 15 pair correlations against the correct population matrix, so the earlier coverage findings remain valid. But negative/absolute edge-recovery, false-supported, and component-error summaries from those six-asset rows were not informative about negative-edge recovery.

`rule_specific_levels` now selects rule-appropriate levels for fewer than six pair-blocks:

| Edge rule | Six-asset truth levels |
|---|---|
| positive | `0.45, 0.50, 0.55` |
| negative | `-0.45, -0.50, -0.55` |
| absolute | `0.45, -0.50, 0.55` |

Twelve-asset and larger designs retain all six configured levels. Each new CSV row now records the selected levels, regime shift, and base seed. The earlier output files remain historical results under their original design; their all-pair coverage rows can still be used, but six-asset edge-recovery metrics should be ignored.

## Corrected iid Gaussian control

Run configuration:

```powershell
.venv\Scripts\python.exe research\benchmark_suite.py --dgps iid_gaussian --observations 250 --assets 6 --rules positive negative absolute --methods circular_fixed hac fisher --outer 1000 --inner 500 --seed 20261214 --output research\benchmark_rule_rebalanced_iid_n250_assets6.csv
```

This uses 1,000 independent outer samples, 500 interval replicates, six assets, and all 15 pairwise correlation intervals. Each population has three nonzero pair blocks; for positive/negative/absolute rules the levels are shown above. The result is a controlled iid Gaussian method check, not market evidence.

| Edge rule | Method | Simultaneous coverage | 95% Monte Carlo interval | Marginal coverage | Mean missed-edge rate | Mean component-count error |
|---|---|---:|---:|---:|---:|---:|
| positive | Fixed circular, block 5 | 0.907 | 0.889–0.925 | 0.993 | 0.957 | 1.913 |
| positive | HAC/Bonferroni | 0.899 | 0.880–0.918 | 0.992 | 0.958 | 1.915 |
| positive | Fisher-z/Bonferroni | 0.950 | 0.936–0.964 | 0.996 | 0.979 | 1.957 |
| negative | Fixed circular, block 5 | 0.907 | 0.889–0.925 | 0.993 | 0.957 | 1.913 |
| negative | HAC/Bonferroni | 0.899 | 0.880–0.918 | 0.992 | 0.958 | 1.915 |
| negative | Fisher-z/Bonferroni | 0.950 | 0.936–0.964 | 0.996 | 0.979 | 1.957 |
| absolute | Fixed circular, block 5 | 0.907 | 0.889–0.925 | 0.993 | 0.957 | 1.913 |
| absolute | HAC/Bonferroni | 0.899 | 0.880–0.918 | 0.992 | 0.958 | 1.915 |
| absolute | Fisher-z/Bonferroni | 0.950 | 0.936–0.964 | 0.996 | 0.979 | 1.957 |

The identical rows across the three rules are expected here: each method returns the same all-pair correlation intervals, and the Gaussian DGP is sign-symmetric. Monte Carlo intervals show that the current fixed-block procedure and this HAC/Bonferroni implementation under-cover the full family in this finite-sample iid check. Fisher-z/Bonferroni is consistent with nominal coverage in this iid Gaussian control; this does not license it for dependent or heavy-tailed returns.

## Interpret edge-recovery metrics carefully

The default threshold is 0.50 and one population level is exactly 0.50. Since a supported edge requires the confidence interval to clear the threshold, a population correlation exactly at the boundary is intrinsically difficult to classify and should not be merged into a generic “true-edge recall” score. In this run, the rule defines two edges (`|rho| >= 0.50`), but one sits exactly at the boundary. The high missed-edge rates and component-count error therefore combine (a) expected ambiguity at the boundary and (b) low power for the 0.55 pair under simultaneous intervals. Future classification benchmarks should report boundary pairs separately and include margin cases, for example true edges at `tau + delta` and nonedges at `tau - delta`; simultaneous interval coverage remains the primary calibration measure.

The sample has only six assets and a block-diagonal correlation structure. This corrected run tests the code path and iid control, not realism. The broader AR, Student-t, volatility-clustering, regime-shift, asset-count, and dependence scenarios remain required for a complete performance characterization. Earlier simulations already show under-coverage in AR and Student-t scenarios, so the proper current product/research claim remains: no calibrated simultaneous-edge inference method has passed the intended domain.
