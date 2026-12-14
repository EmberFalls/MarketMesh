# AADM fit and uncertainty-method audit

**Status:** Preliminary research audit, 14 December 2026  
**Repository state reviewed:** `codex/temporal-network-uncertainty`, commit `1d6b652` (`Add exploratory correlation uncertainty analysis`). This branch now has a research audit note and an expanded synthetic benchmark driver. No changes were made to `main` or the production estimator.

## Executive finding

The current joint circular moving-block bootstrap estimator should **not** be presented as providing calibrated 95% simultaneous confidence bands. In an AR(1) diagnostic with persistent returns, observed simultaneous coverage was far below 95%, including at 1,000 bootstrap replications. Changing the fixed block length did not resolve the failure. The inference feature needs to be withdrawn or redesigned and independently validated before it can support research conclusions.

MarketMesh has broad topical overlap with AADM because the journal includes graph theory, network models, and computational/applied discrete mathematics. The current manuscript does not yet make the kind of research contribution its scope calls for: it presents a classroom application integrating standard graph algorithms, generating functions, recurrence relations, and modular arithmetic. It has no new graph-theoretic result or validated statistical method. The uncertainty addition does not currently fix that gap, and related work already exists on financial-network bootstrap reliability.

## What was inspected

- Feature-branch implementation: `marketmesh/uncertainty.py`, `scripts/benchmark_uncertainty.py`, tests, README, and the Streamlit page in `app.py`.
- Current manuscript at `E:\ZProjects\DBMS - DataForge\MarketMesh_Final_2026_Turnitout_Output.docx` (read-only).
- AADM’s live [aims and scope](https://pphmjopenaccess.com/aadm/about) and [author guidelines](https://pphmjopenaccess.com/aadm/for-authors).
- Literature on financial correlation-network construction, bootstrap stability, simultaneous inference, and dependent-data block resampling.

## Method checks and observed results

The estimator resamples whole date rows in circular blocks, estimates all pairwise correlations, calculates a common max-absolute-t critical value, and uses that multiplier for symmetric intervals in the raw-correlation scale. The advertised graph status is then based on whether the interval clears or overlaps the edge threshold.

The repository benchmark’s default case is one six-series Gaussian AR(1) design, 250 observations, block length 5, and 300 bootstrap draws. I reran its diagnostic with more simulation settings. Since `networkx` is absent from the available Python environment, these estimator-only diagnostics used a minimal in-memory `networkx` import stub; no graph behavior was tested by that stub. The estimator, NumPy, and pandas executed normally.

To make the near-threshold test reproducible, `scripts/benchmark_uncertainty.py` now accepts `--threshold` and `--group-correlations RHO1 RHO2`, passes those values to each generated simulation, and reports the Monte Carlo standard error for simultaneous coverage. It reproduces the default benchmark (`0.890` coverage; Monte Carlo SE `0.031`) and the boundary setup (`--replicates 150 --bootstrap-replicates 300 --observations 250 --block-length 20 --phi 0.6 --threshold 0.5 --group-correlations 0.55 0.45`: `0.733` coverage; SE `0.036`). `py_compile` and `git diff --check` passed. Full project tests and app execution were not run because `networkx` is missing from the available environment and package-index DNS is unavailable; the estimator-only benchmark used the described import stub.

| Design | Windows | Bootstrap draws | Block length | Simultaneous coverage (nominal 95%) |
|---|---:|---:|---:|---:|
| Gaussian AR(1), φ=0.00, n=250 | 200 | 300 | 1 | 0.930 |
| Gaussian AR(1), φ=0.25, n=250 | 200 | 300 | 5 | 0.895 |
| Gaussian AR(1), φ=0.60, n=250 | 200 | 300 | 5 | 0.780 |
| Gaussian AR(1), φ=0.60, n=250 | 100 | 1,000 | 5 | 0.750 |
| Gaussian AR(1), φ=0.60, n=250 | 100 | 1,000 | 20 | 0.770 |
| Gaussian AR(1), φ=0.60, n=1,000 | 100 | 250 | 20 | 0.890 |

For φ=0.60, n=250, 150 windows and 400 bootstrap draws, coverage fell as blocks got longer: 0.793 at block 10; 0.773 at 20; 0.733 at 30; 0.700 at 40; 0.613 at 50; 0.500 at 75; and 0.427 at 100. This is a diagnostic, not a full validation study, but the gaps from 0.95 are too large to dismiss as Monte Carlo noise. Increasing bootstrap draws did not repair the coverage.

An exploratory Fisher-z transformation of the correlation estimates gave 0.740 joint coverage versus 0.760 for raw-scale bands in the same 200-window AR(1) setup (n=250, φ=0.60, block length 20, 500 draws). A basic HAC/Wald + Bonferroni comparison, with Bartlett lag lengths from 5 to 60, gave 0.79 down to 0.57 joint coverage in a 300-window run. These quick alternatives also failed this demanding design; neither should be adopted without careful independent implementation and validation.

In a separate 200-window run of the current estimator at the same n, φ, and block length (500 draws), average marginal coverage over the 15 pairs was 97.4%, while all-pair simultaneous coverage was only 76%. Thus the primary observed defect is the joint max-statistic calibration, even though marginal bands look conservative on average. The feature’s explicit “simultaneous” claim is the failing target.

Further diagnosis on those same settings compared the outer-simulation max statistic (maximum across all 15 pairs of absolute correlation error divided by the bootstrap SE) with the per-window bootstrap critical values. The empirical max-statistic 90th/95th/97.5th percentiles were 3.47/3.84/4.09, while the bootstrap critical value averaged 2.86 (outer 5th–95th percentile: 2.74–3.00). This directly explains the joint undercoverage: the bootstrap is underestimating the tail of the maximum statistic, not merely drawing too few replicates. The average bootstrap SE for cross-group zero-correlation pairs was also about 0.081 versus an across-window SD of the point estimates of about 0.094. These are diagnostics for this specific AR(1) model, not a universal bias factor.

A threshold-boundary diagnostic used two independent equicorrelated asset groups (true within-group correlations 0.55 and 0.45), threshold 0.50, n=250, φ=0.60, block length 20, 300 draws, and 150 outer windows. Joint coverage was 0.733. Of the six true 0.55 edges, only 7.3% were labeled `supported`; 92.7% were `uncertain`. No 0.45 edge was falsely labeled `supported`, but 25% were also `uncertain`. This indicates the current interval-based classifier is very low-power near the chosen cutoff in this design, in addition to its joint undercoverage. The 0.45/0.55 gaps are deliberately narrow; these results are diagnostic and should not be treated as a general power estimate.

### Interpretation

- The current default block length and estimator are not adequate for the documented inferential claim under moderate-to-strong serial dependence.
- More bootstrap repetitions reduce Monte Carlo error in the resampling quantile; they do not correct method bias or dependence mismatch.
- The expanded diagnostic now includes Gaussian and standardized Student-t5 innovations, correlations just below and above the threshold, common-factor volatility clustering, and asset counts of 6, 10, and 20. It still omits regime changes, changing universes, and a broad range of dependence structures; all asset experiments use a simple two-group equicorrelation structure.
- The current status labels (`supported`, `uncertain`, `below threshold`) therefore inherit unverified interval calibration.
- The test suite checks software behavior and edge-classification invariants; it does not provide a statistical coverage guarantee.

### Additional stress checks and method conclusion

The benchmark driver now also supports standardized multivariate Student-t innovations with 5 degrees of freedom. A larger rerun used 500 outer windows and B=500 for each setting:

| Design | n | φ | Blocks | Innovations | All-pair coverage (nominal 95%) | Monte Carlo SE | Recall for true 0.55 edges at τ=0.50 |
|---|---:|---:|---:|---|---:|---:|---:|
| Two groups, ρ=0.55/0.45, τ=0.50 | 250 | 0.60 | 20 | Gaussian | 0.738 | 0.020 | 0.085 |
| Same | 250 | 0.60 | 20 | Student-t5 | 0.690 | 0.021 | 0.081 |
| Two groups, ρ=0.75/0.75, τ=0.50 | 250 | 0.25 | 5 | Gaussian | 0.888 | 0.014 | 1.000 |

The final row is close to the repository's original easy design, where recall is uninformative because true edges are far above the cutoff and nonedges are zero. Even there, simultaneous coverage is only 88.8%. The near-threshold tests combine undercoverage with very low power to call true 0.55 edges supported. The 500-window runs make Monte Carlo noise an implausible explanation for the gap from 95%: approximate 95% Monte Carlo intervals are 0.699–0.777 for the Gaussian boundary case and 0.649–0.731 for Student-t5. These remain synthetic diagnostics, not a final financial-data validation study. They can be reproduced via `run_benchmark(500, 500, 250, 20, 0.6, 0.5, (0.55, 0.45), 'gaussian')`, changing the last argument to `'student5'`; the demonstration environment needed a minimal `networkx` import stub because that dependency is not installed, but the tested estimator code used NumPy and pandas directly.

An exploratory effective-sample-size Fisher-z + Bonferroni calculation, using pair-specific lag-1 autocorrelation estimates and Student-t critical values, achieved joint coverage 0.950–0.966 in four Gaussian AR(1) settings (φ=0, 0.25, and 0.60; group correlations 0.55/0.45 and 0.75/0.75; n=250; 1,000 windows). Under standardized Student-t5 innovations at φ=0.60 and correlations 0.55/0.45, coverage fell to 0.769. This was an inline exploratory implementation, not production code or an independently reviewed benchmark. Its success in the Gaussian cases is not enough to endorse it: finite-sample effective-sample-size formulas have known assumptions, and richer approaches for autocorrelated correlation inference already exist. Bretherton et al. discuss effective sample size and the effects of finite records and non-normal data; Cliff et al. derive broader modified tests for multivariate dependence under covariance stationarity. These are useful baselines to reproduce faithfully, not novelty claims.
A further stress check added a stationary common-factor GARCH(1,1) volatility process to the benchmark. Its variance recursion uses \(\omega=0.02, \alpha=0.08, \beta=0.90\); the common scalar volatility preserves the known unconditional contemporaneous correlations while clustering squared returns. A 100,000-observation generator check gave empirical within-group correlations 0.552 and 0.450 against targets 0.55 and 0.45, cross-group correlation 0.006 against zero, and lag-one autocorrelation 0.204 in average squared-return energy. In 500 outer windows with 500 bootstrap draws, n=250, group correlations 0.55/0.45 and threshold 0.50, all-pair coverage was 0.886 (MC SE 0.014; approximate 95% MC interval 0.859–0.913) at block length 5, 0.806 (0.018; 0.771–0.841) at 20, and 0.660 (0.021; 0.619–0.701) at 40. Thus even the best of these three tested block lengths remained below 95%; longer blocks sharply worsened coverage in this volatility-persistent design. Supported-edge recall for true 0.55 edges was 0.063, 0.086, and 0.114 respectively. The configuration is reproducible with `run_benchmark(500, 500, 250, block_length, 0.0, 0.5, (0.55, 0.45), "gaussian", "garch")` for block lengths 5, 20, and 40. This is one synthetic GARCH design, not a universal statement about financial returns.
### Pair-family-size stress check

To test how joint calibration changes with the number of intervals, the benchmark now supports even asset counts split into two equicorrelated groups. At n=250, \(\phi=0.60\), \(\tau=0.50\), group correlations 0.55/0.45, block length 20, and B=500, a 500-window run gave:

| Assets | Pair intervals | Simultaneous coverage (nominal 95%) | Monte Carlo SE | Approximate 95% MC interval | Recall for true 0.55 edges |
|---:|---:|---:|---:|---:|---:|
| 6 | 15 | 0.738 | 0.020 | 0.699–0.777 | 0.085 |
| 10 | 45 | 0.672 | 0.021 | 0.632–0.712 | 0.047 |
| 20 | 190 | 0.442 | 0.022 | 0.399–0.485 | 0.030 |

This suggests the current max-statistic calibration degrades as the simultaneous family grows in this particular DGP. The 20-asset result is nowhere near nominal coverage, and its Monte Carlo interval is far from 0.95. These are repeated draws from one covariance structure, not an exhaustive dependence-model study. Reproduce with `run_benchmark(500, 500, 250, 20, 0.6, 0.5, (0.55, 0.45), "gaussian", "ar1", assets)` using `assets` 6, 10, and 20. The script's CLI and README now expose the same settings.

The most defensible current conclusion is that **no validated novel inference method has been established**. Keep the existing bootstrap feature exploratory, remove or prominently qualify its 95% simultaneous/edge-support interpretation in any research-facing release, and do not make it the paper contribution. A follow-up method study would need to implement established baselines from their published derivations and compare them on a prespecified grid with at least 1,000 outer simulations, including heavy tails, volatility clustering, and regimes. For financial returns, a stationary Gaussian AR(1) benchmark alone is not an adequate validation domain.

#### Independent-size rerun of the near-threshold AR(1) diagnostic (14 December 2026)

To check that the previously observed undercoverage was not an artifact of using only 500 outer windows, reran the current circular moving-block max-statistic procedure with 1,000 windows and 500 bootstrap resamples per window. The design uses six assets, n=250, Gaussian innovations, AR(1) persistence phi=0.60, two population-correlation groups (0.55 and 0.45), and edge threshold 0.50. With block length 5, simultaneous all-pair coverage was 0.777 (Monte Carlo SE 0.013); with block length 20, it was 0.748 (SE 0.014). Approximate 95% Monte Carlo intervals are 0.752–0.802 and 0.721–0.775, respectively. These intervals are far below nominal 0.95, so the undercoverage in this operating point is not plausibly explained by outer-simulation noise. Supported-edge recall was 0.078 and 0.085; false-supported nonedges averaged 0.005 and 0.003 per window. This remains a deliberately narrow confirmation, not validation or a claim about all DGPs. Commands:

```powershell
.venv\Scripts\python.exe scripts\benchmark_uncertainty.py --replicates 1000 --bootstrap-replicates 500 --observations 250 --block-length 5 --phi 0.6 --threshold 0.5 --group-correlations 0.55 0.45 --assets 6
.venv\Scripts\python.exe scripts\benchmark_uncertainty.py --replicates 1000 --bootstrap-replicates 500 --observations 250 --block-length 20 --phi 0.6 --threshold 0.5 --group-correlations 0.55 0.45 --assets 6
```

As an iid-Gaussian contrast using the same n, population correlations, threshold, block length, and replicate counts, simultaneous coverage was 0.902 (Monte Carlo SE 0.009; approximate 95% interval 0.884–0.920), with edge recall 0.076 and 0.001 false-supported nonedges per run. Therefore, the current nominal 95% max-statistic bands also undercovered in this iid operating point; serial dependence alone does not explain the issue. Reproduce with:

```powershell
.venv\Scripts\python.exe scripts\benchmark_uncertainty.py --replicates 1000 --bootstrap-replicates 500 --observations 250 --block-length 5 --phi 0 --threshold 0.5 --group-correlations 0.55 0.45 --assets 6
```

### xDF published-baseline diagnostic (14 December 2026)

Added `research/xdf_diagnostic.py` to compare a published autocorrelation-aware variance estimator against the same near-threshold benchmark. The implementation follows Afyouni, Smith, and Nichols (2019), Eq. (2), and the authors' reference MATLAB implementation (`xDF.m`) with its explicit adaptive-truncation option, lag weights, and variance floor. The MATLAB function's default is to use all lags; adaptive truncation is a separately requested option. Source inspection found and corrected an off-by-one error in the Python translation's retained cross-correlation lags. The final script applies Fisher transformation and a Bonferroni normal critical value across all 15 pair intervals. The cited paper derives xDF under stationary Gaussian time-series assumptions and includes within-series autocorrelation and lagged cross-correlation; it is a relevant Gaussian baseline, not a universal financial-return solution. The Python translation has been checked against the published source logic, but has not been numerically cross-checked against MATLAB on identical inputs.

Using 2,000 outer windows, n=250, six assets, phi=0.60, two equicorrelation groups (0.55 and 0.45), and threshold 0.50, both the MATLAB reference's all-lag default and explicit adaptive truncation were compared:

| Truncation | Innovations | Simultaneous coverage | Monte Carlo SE | Marginal coverage | Edge recall | Mean interval width |
|---|---|---:|---:|---:|---:|---:|
| All lags (MATLAB default) | Gaussian | 0.9245 | 0.0059 | 0.9942 | 0.0253 | 0.4555 |
| All lags (MATLAB default) | Standardized Student-t5 | 0.6920 | 0.0103 | 0.9656 | 0.0618 | 0.4524 |
| Adaptive | Gaussian | 0.9355 | 0.0055 | 0.9952 | 0.0215 | 0.4576 |
| Adaptive | Standardized Student-t5 | 0.7115 | 0.0101 | 0.9692 | 0.0547 | 0.4557 |

At phi=0.25 under Gaussian innovations (1,000 windows), the all-lag default had simultaneous coverage 0.9320 (MC SE 0.0080), marginal coverage 0.9949, edge recall 0.0303, and mean width 0.3487. Approximate Monte Carlo 95% intervals are 0.913–0.936 (all-lag Gaussian), 0.672–0.712 (all-lag Student-t5), 0.925–0.946 (adaptive Gaussian), and 0.692–0.731 (adaptive Student-t5). Adaptive truncation modestly improves coverage in this design but remains below nominal; the heavy-tail undercoverage is pronounced. The near-threshold edge recall is very low and intervals are wide, so neither configuration is a practical replacement for app labels.

The all-lag xDF default was also checked across window lengths at phi=0.60. Each row uses six assets, within-group correlations 0.55/0.45, threshold 0.50, and Bonferroni Fisher-z intervals:

| Innovations | n | Outer windows | Simultaneous coverage | Monte Carlo SE | Mean interval width |
|---|---:|---:|---:|---:|---:|
| Gaussian | 100 | 1,000 | 0.8770 | 0.0104 | 0.6628 |
| Gaussian | 250 | 2,000 | 0.9245 | 0.0059 | 0.4555 |
| Gaussian | 500 | 1,000 | 0.9260 | 0.0083 | 0.3323 |
| Gaussian | 1,000 | 2,000 | 0.9405 | 0.0053 | 0.2391 |
| Student-t5 | 250 | 2,000 | 0.6920 | 0.0103 | 0.4524 |
| Student-t5 | 500 | 1,000 | 0.7170 | 0.0142 | 0.3305 |
| Student-t5 | 1,000 | 1,000 | 0.7320 | 0.0140 | 0.2387 |

For Gaussian data, coverage approaches nominal and interval width shrinks as n grows; at n=1,000 the approximate 95% Monte Carlo interval is 0.930–0.951, which includes 0.95. For standardized Student-t5 data, simultaneous coverage remains roughly 0.69–0.73 even at n=1,000 (approximate MC interval 0.705–0.759 at n=1,000), despite marginal coverage near 0.97. This is a clear limitation outside xDF's stationary-Gaussian derivation, rather than evidence that it fails under every assumption. Reproduce the length sweep with the `--observations` and `--innovations` options; the exact commands are the values shown in the table and `research/xdf_diagnostic.py`.

Reproduce the n=250 all-lag rows with `python research/xdf_diagnostic.py --replicates 2000 --truncation none` and `python research/xdf_diagnostic.py --replicates 2000 --innovations student5 --truncation none`; add `--truncation adaptive` to reproduce the adaptive rows. The sample-length rows were run with:

```powershell
python research/xdf_diagnostic.py --replicates 1000 --observations 100 --truncation none
python research/xdf_diagnostic.py --replicates 1000 --observations 500 --truncation none
python research/xdf_diagnostic.py --replicates 2000 --observations 1000 --truncation none
python research/xdf_diagnostic.py --replicates 1000 --observations 500 --innovations student5 --truncation none
python research/xdf_diagnostic.py --replicates 1000 --observations 1000 --innovations student5 --truncation none
```

The phi=0.25 run is `python research/xdf_diagnostic.py --replicates 1000 --phi 0.25 --truncation none`. The script was corrected after source comparison and all reported rows were run in the repository `.venv`. The Python translation remains benchmark-only and has not been independently code-reviewed or numerically cross-checked against MATLAB. The results strengthen the case for a comparative study but do **not** establish that xDF is calibrated for MarketMesh or support a new-method claim.

Primary source: Afyouni, S., Smith, S. M., & Nichols, T. E. (2019). “Effective degrees of freedom of the Pearson's correlation coefficient under autocorrelation.” *NeuroImage*, 199, 609–625. https://doi.org/10.1016/j.neuroimage.2019.05.011. The full text and author implementation are available at https://pmc.ncbi.nlm.nih.gov/articles/PMC6693558/ and https://github.com/asoroosh/xDF.

## Journal-side assessment

AADM explicitly lists graph theory and network structures in scope and says submissions must demonstrate a clear mathematical contribution, methodological rigor, originality, and relevance. Its aims page welcomes expository articles, but the author guide lists Research Article, Survey/Critical Survey Article, and Review as the submission types. Research articles must report original research with thorough analysis; surveys should cover the present state and future directions, while reviews should be authoritative and high-interest. The expanded nine-reference teaching exposition still does not cleanly satisfy a listed article type; ask the editor which category they would consider before expanding it further. The guide describes local screening followed by expert referees and says reports are requested within three weeks. Submission formatting requires a title with each word capitalized, an abstract up to 250 words, the latest MSC, 3–6 keywords, numbered citations, and an alphabetically ordered reference list with DOIs where available. Clarivate's Master Journal List currently identifies AADM in the Emerging Sources Citation Index (ESCI); do not describe ESCI as SCIE or infer anything about acceptance odds from indexing. Compliance is necessary but will not compensate for a missing contribution.

The manuscript presently:

- Has a 380-word abstract and 12 comma-separated keywords, and no Mathematics Subject Classification.
- Does not mention bootstrap, uncertainty, confidence intervals, or the new feature.
- Frames its contributions as a course-project architecture, syllabus coverage, textbook computations, and a verified implementation. These are valid project goals but do not, by themselves, establish original discrete-mathematics research.
- Includes substantial unrelated modules (Euler/Hamiltonian analysis, walk generating functions, recurrence relations, and CRT) without a single focused research question tying them to the stock-network analysis.
- Contains extensive repeated filler phrases and malformed prose, so a line edit alone will not be enough; the paper needs a full rewrite.

The fit is **topic: yes; current manuscript: not ready; proposed short exposition: category and threshold for acceptance unclear**. Recent AADM examples show applied network topics can appear in the journal, but successful framing still needs a precise mathematical model or algorithm and substantive analysis. See, for example, its [2026 resilient-placement article](https://pphmjopenaccess.com/aadm/article/download/5378/3269) and [2024 MRI graph application](https://pphmjopenaccess.com/aadm/article/download/2138/1295). There is no responsible way to estimate the acceptance probability from public information; acceptance cannot be promised. On the evidence available, sending the current manuscript as an original research article would carry a high desk-rejection risk because its stated contributions are implementation and syllabus coverage rather than original mathematical results.

### Prior-art screen for the proposed exposition

A targeted search confirms that the draft's subject and mathematical result are established rather than new:

- Thresholded correlation “market graphs” and the use of clique/independent-set methods on them were already described by Boginski, Butenko, and Pardalos in *Mining Market Data: A Network Approach* (2005/2006), DOI 10.1016/j.cor.2005.01.027. Thus, “construct a stock graph from pairwise correlations and study its graph properties” cannot be the research contribution here.
- The admissibility interval for a third correlation given two correlations sharing a variable was published by Canal and Micciolo (2007), DOI 10.1007/s00362-006-0333-8. The angular proof and its two-threshold graph translation are suitable exposition but do not establish a new theorem.
- Bootstrap-based reliability of links in correlation-based financial networks was studied by Tumminello et al. (2007), including an application to 300 NYSE stocks. This rules out claiming bootstrap edge reliability in correlation networks as a new idea.
- xDF's authors already report that autocorrelation correction changes thresholded and weighted graph-theoretic measures in connectomes. A financial application could still be useful empirically, but it would need a distinct question, justified financial dependence model, a validated method, and a formal comparison against existing financial-network literature; merely applying xDF to a second domain is not a new method.
- The 2025 review by Masuda et al. and the 2025 review/bibliometric analysis by Esmalifalak et al. already cover correlation-network construction, thresholding, hierarchical filtering, and related approaches. The current nine-reference draft is still not a critical survey: it lacks a reproducible search strategy, broad synthesis, and a well-developed future-research agenda.

The current defensible contribution is therefore narrowly **pedagogical and expository**: one coherent, reproducible teaching sequence that derives an established geometric constraint, translates it into a graph statement, and works through an explicitly limited sample. This is a truthful contribution description, not evidence that AADM will accept the article. The journal's official aims welcome expository articles, but its author guide lacks a dedicated expository article type. Its 2026 graph/optimization article, for example, combines established extremal theory with integer/greedy methods, complexity analysis, and computational comparisons. That example does not define an acceptance rule, but reinforces that a project demo alone is a weak original-research submission.

**Journal gate:** retain the prepared pre-submission inquiry and ask the editor if a focused educational exposition with no new theorem fits, and under which category. Do not submit the current manuscript as original research unless a new, independently verified mathematical or statistical result is developed. If the editor declines the expository route, choose a more suitable venue or begin a new research project rather than relabeling the existing exposition.

## Novelty screen and a defensible research path

The idea “bootstrap the correlations and keep edges that look stable” is not original by itself. Financial correlation-network literature already discusses bootstrap validation and stability of filtered structures; a foundational example is [Mantegna et al., *Correlation, hierarchies, and networks in financial markets*](https://www.sciencedirect.com/science/article/pii/S0167268110000077), and bootstrap reliability for correlation-based spanning trees was studied in [Tumminello et al.](https://arxiv.org/abs/physics/0605116). The recent [finance-network review](https://onlinelibrary.wiley.com/doi/full/10.1111/joes.12655) also surveys threshold, hierarchical, MST/PMFG, and partial-correlation approaches.

An initial candidate for a focused paper is **simultaneous uncertainty in threshold-graph topology over time**, with a theorem-backed graph-filtration formulation and an empirical study. It is only a candidate, not a novelty claim: threshold filtrations, uncertain graphs, and persistent topology each have mature prior literatures. Before choosing it, a formal literature search must determine whether there is a specific, nontrivial result left to prove. If the only result is the immediate inclusion `G_lower ⊆ G ⊆ G_upper`, that is too elementary to serve as the paper’s contribution.

The first focused novelty scan weakens the filtration candidate further. Statistical confidence sets for persistence diagrams are established ([Fasy et al.](https://arxiv.org/abs/1303.7117)); persistent homology has been applied to correlation networks across multiple fields, including finance, and recent reviews describe threshold filtrations as a way to inspect robustness across thresholds ([2025 correlation-networks review](https://pmc.ncbi.nlm.nih.gov/articles/PMC12345407/)). Signed stock-network structural balance is also established, including multi-market empirical work ([Loss of structural balance in stock markets](https://pmc.ncbi.nlm.nih.gov/articles/PMC8190088/)), with newer work linking balance to systemic risk ([2025 financial-network study](https://www.sciencedirect.com/science/article/abs/pii/S0378437125003504)) and a recent preprint on statistically validated balanced stock modules ([2025 preprint](https://arxiv.org/abs/2508.04970)). The Indian-market application alone also is not a gap: work already compares Indian stock-market TDA with network measures ([Kulkarni et al., 2024](https://www.sciencedirect.com/science/article/pii/S0378437124002942)), analyzes a decade of Indian equity-network topology ([Bhattacharjee & Maiti, 2025](https://www.mdpi.com/2227-9091/13/4/76)), and studies communicability/connectivity during Indian market crises ([2025 study](https://academic.oup.com/comnet/article-abstract/13/5/cnaf026/8244714)). These are potential background areas, not defensible novelty claims for MarketMesh without a distinct theorem or research question.

The empirical question could be: *How much do uncertainty in dependence estimates and threshold choice change graph-level conclusions (components, connectivity, hubs, or spanning backbone) in a point-in-time universe of Indian equities?* A strong study would need a larger point-in-time stock universe, justified corporate-action-adjusted returns, market-regime comparisons, and baselines such as threshold graphs, MST/PMFG, and an established inference/stability method. It must distinguish co-movement from causation and avoid prediction claims.

This direction only becomes AADM-suitable as an original research article if it yields a real mathematical contribution: a nontrivial theorem, a genuinely new graph algorithm with correctness/complexity analysis, or a method whose novelty and validity survive literature review and comparative evaluation. A possible *research question* (not a contribution yet) is whether simultaneous edge selection for correlation-threshold networks can be calibrated under serial dependence and heavy tails, with a proved error guarantee and comparisons to published inference methods. This is a substantial statistical-methods project; it needs a current, systematic literature review and expert guidance before anyone claims a gap. If the team does not have the capacity to prove and validate a new method, the nearest defensible AADM pathway is a focused expository/survey-style article: present a self-contained worked sequence for translating equity co-movement data into weighted/signed graphs, show exactly how threshold choice changes components and other graph properties, and provide the app as a reproducibility/teaching aid. Its contribution would be the curated mathematical explanation and reproducible teaching material, not a new network method. AADM's aims page welcomes exposition, but its author-guideline article-type list does not name a separate expository category; this route should be confirmed with the editor and will still not assure acceptance. A software/teaching paper or empirical finance/network-science study may fit a different journal better.

The subsequent targeted search did not reveal a ready-made novelty gap for that research question. Simultaneous inference for autocorrelated series is established; high-dimensional covariance/correlation estimation under temporal dependence has established theory ([Shu & Nan, 2019](https://doi.org/10.1214/18-AOS1716)); and network-edge inference already uses multiple-testing control, including a broad 2025 correlation-network review that surveys construction, inference, and thresholding limitations ([Masuda et al., 2025](https://doi.org/10.1016/j.physrep.2025.06.002)). A 2021 paper derives effective-degree-of-freedom adjustments for multivariate correlation-based dependence tests under covariance stationarity ([Cliff et al.](https://doi.org/10.1103/PhysRevResearch.3.013145)). Recent work also studies time-varying correlation-network FDR. The same 2025 review explicitly states a correlation-transitivity lower bound (its Eq. 9), so translating it into a two-step threshold-graph inclusion is a useful exposition, **not** a novel theorem claim. Therefore “we add simultaneous uncertainty to stock graphs” is not enough to establish originality. A defensible research contribution would need a sharper theorem/problem not covered by these lines of work, and a specialist should review the novelty search.

The checked-in ten-stock example does support a narrower expository result. Recomputing on common dates gives 62 close-price rows from 2024-01-01 through 2024-03-28 and 61 daily returns. Under the positive-only Pearson threshold rule, edge counts/components are: τ=0.30 (11, 2), 0.40 (8, 5), 0.50 (6, 7), 0.65 (4, 7), and 0.80 (0, 10). At τ=0.50, TCS, INFY, WIPRO, and HCLTECH form a 4-clique; six other securities are isolated. A graph-geometric exposition can center on the established bound \(\rho_{uw}\geq2\tau^2-1\) for two correlations \(\rho_{uv},\rho_{vw}\geq\tau\), then derive the consequence that for \(\tau\geq1/\sqrt{2}\), the neighbors of a vertex in \(G_\tau\) form a clique at the lower threshold \(2\tau^2-1\). In the sample at τ=0.71, INFY's three neighbors are TCS, WIPRO, and HCLTECH; their pairwise correlations 0.610, 0.639, and 0.705 all exceed the bound 0.0082. Because the underlying inequality is already in the literature, the possible contribution is pedagogical: a transparent proof, graph translation, worked financial example, and reproducible exercises—not new mathematics. See the planning note [AADM_SUBMISSION_STRATEGY.md](AADM_SUBMISSION_STRATEGY.md).

## Next validation gate

Do not update the manuscript’s claims yet. First, construct a reproducible benchmark suite and compare established alternatives across a prespecified grid:

1. DGPs: iid Gaussian, AR(1) over a range of persistence, heavy-tailed innovations, GARCH-like volatility clustering, and regime changes.
2. Sizes: at least `n ∈ {100, 250, 500, 1000}` and multiple asset counts, including larger pair families than six assets.
3. Truths: correlations below, at, and above the selected threshold; both positive and negative edge rules.
4. Methods: current procedure; calibrated block-bootstrap alternatives with defensible block selection; HAC-based simultaneous inference; Fisher-z where appropriate; and a conservative multiplicity baseline.
5. Outcomes: simultaneous and per-pair coverage, false-supported-edge rate, missed-edge rate, graph-property error, interval width, and runtime. Report Monte Carlo uncertainty around every coverage estimate.
6. Use an independent implementation review and enough outer simulations (for example, 1,000–2,000) for final calibration claims. If no approach reaches its nominal coverage with useful width across a stated operating domain, remove the inferential claim and report resampling stability descriptively.

Only after the method passes that gate should the team settle the mathematical novelty, expand the empirical data, and rewrite the paper to AADM format. A mathematical-statistics or graph-theory mentor should review both the inference and the claimed theorem before submission.

### Recent AADM comparison

A quick comparison with recent accepted graph papers reinforces the scope issue. The 2025 paper “Independent Vertex Neighborhood Polynomials: Behavior of Graphs and Some Applications” defines/establishes a graph polynomial and investigates its behavior for standard graph families; the 2024 paper “Weakly Pancyclic Polynomial of a Graph” defines a graph invariant and studies it. These are much closer to theorem-centered discrete mathematics than MarketMesh’s current integration of standard algorithms. They do not prove that AADM rejects expositions, but they show why the application-only manuscript needs either a substantive original graph result or a clear editorial path as an expository/survey article. See [AADM 2025 example](https://pphmjopenaccess.com/aadm/article/download/2241/1392/3409) and [AADM 2024 example](https://pphmjopenaccess.com/aadm/article/download/1350/1049/4943).

## Follow-up verification of the expository draft (14 December 2026)

Recomputed the sample results directly from the checked-in `data/*.csv` files through `StockDataManager.align_close_prices` and `calculate_returns`. The result is 62 common close observations, 2024-01-01 through 2024-03-28, and 61 returns for the ten listed symbols. At threshold 0.71, INFY correlations with TCS, WIPRO, and HCLTECH are 0.738995, 0.727228, and 0.711232. The corresponding neighbor-pair correlations are 0.610134, 0.639121, and 0.704672. These reproduce the rounded values in `AADM_EXPOSITORY_DRAFT.md`.

A mathematical precision issue was corrected in the internal draft: the interval from Cauchy–Schwarz is a necessary bound in ambient dimension at least two, but every interior value is attainable only when the perpendicular subspace has dimension at least two (ambient dimension at least three). The centered sample vectors lie in dimension 60, so that condition holds for the example. This verifies the calculation and fixes wording; it does not establish novelty or substitute for a graph-theory expert's review.

The editor inquiry remains an unsent draft. The author page currently presents three article types (Research Article, Survey/Critical Survey, Review) and requires a survey to address the topic's present status and future directions. The aims page separately welcomes expository articles. The current nine-reference draft is a focused teaching exposition, not a critical survey, so editor guidance on category and fit remains the key journal-side gate before expanding it into a submission.

### Follow-up search of AADM's recent applied-graph record (14 December 2026)

A targeted search found a recent AADM article, “Extremal Problems in Graph Theory: A Combinatorial Optimization Approach,” that combines integer-programming/greedy formulations with complexity analysis and experimental comparison against classical extremal bounds. This supports that applied/computational work can be in scope when it has a defined algorithmic framework and mathematical analysis. It does not establish that AADM accepts short teaching expositions without an original result; no close AADM teaching or stock-correlation-network precedent was found in this search. The live author guidance therefore remains decisive: the editor should classify the proposed article before the team invests in a full submission.

The project currently has neither a new graph algorithm nor an experimental comparison of its graph algorithms against a meaningful baseline. If the editor will only consider an original Research Article, a stronger path is a new focused research study with a mathematical or algorithmic contribution, not adding more standard graph examples. If an expository/survey-type submission is acceptable, the current narrow draft will need a much broader critical literature section, pedagogical framing, and documented teaching exercises before it can be credible as such.

## Exploratory established-baseline check: HAC influence-function bands (14 December 2026)

To compare the failed block bootstrap with a conventional asymptotic approach, added `research/hac_bonferroni_diagnostic.py`. It computes the first-order influence function for each sample Pearson correlation, estimates each long-run variance with a Bartlett-kernel HAC estimator, and applies a two-sided Bonferroni normal critical value across all asset pairs. This is a diagnostic implementation of a standard baseline, not a new estimator and not a production replacement.

With 500 outer windows, n=250, six assets in two equicorrelated groups (0.55, 0.45), the observed simultaneous coverage for nominal 95% bands was:

| AR(1) phi | HAC bandwidth 5 | Bandwidth 10 | Bandwidth 20 |
|---:|---:|---:|---:|
| 0.00 | 0.902 (MC SE 0.013) | 0.882 (0.014) | 0.816 (0.017) |
| 0.25 | 0.890 (0.014) | 0.874 (0.015) | 0.802 (0.018) |
| 0.60 | 0.772 (0.019) | 0.770 (0.019) | 0.750 (0.019) |

The average marginal coverage ranged from 0.992 at phi=0, bandwidth 5 to 0.977 at phi=0.60, bandwidth 20, but simultaneous coverage was materially lower. Longer bandwidths worsened the result in these settings. This quick check does not validate the implementation as a literature-faithful procedure: it uses asymptotic normal critical values, an estimated HAC variance, and a limited DGP grid. It does show that a naive HAC/Bonferroni substitution does not solve the calibration problem. Before recommending any alternative, implement a published procedure faithfully, check it independently, add sample-size/heavy-tail/regime settings, and report both simultaneous and marginal coverage, interval width, runtime, and Monte Carlo error. Reproduce with:

```powershell
.venv\Scripts\python.exe research\hac_bonferroni_diagnostic.py --replicates 500 --observations 250 --assets 6 --phi 0.6 --bandwidths 5 10 20 40
```

### Literature check on a nonparametric time-series alternative

Also reviewed the 2024 truncated time-shift (TTS) test for dependence between stationary time series. The paper proves type-I error control when one series is strict-sense stationary and reports its simulation comparison, while noting a power-versus-rigor trade-off. TTS tests the null of independence/dependence, not the nonzero effect-size null required by MarketMesh's edge rule \(\rho\geq\tau\) for a user-selected positive threshold. It therefore cannot simply replace the current confidence intervals without changing the graph definition. A separate FDR-controlled graph of detected dependence could be explored, but would need its own assumptions, multiplicity analysis, and power validation; with only 61 observations, the finite number of shifts constrains p-value resolution. The TTS statistic is B/(r+1); even a very large truncation radius leaves very few aligned observations and gives a coarse minimum attainable value, making sparse-edge discovery after correction for 45 pairs unlikely. The paper itself highlights this power-versus-rigor trade-off. Source: [Yuan and Shou, “A rigorous and versatile statistical test for correlations between stationary time series,” PLOS Biology (2024)](https://doi.org/10.1371/journal.pbio.3002758).

## Prespecified benchmark harness and focused 1,000-window grid (14 December 2026)

Added `research/benchmark_suite.py`, an opt-in benchmark harness with explicit generators for iid Gaussian, stationary Gaussian AR(1), variance-one Student-t5 innovations, common-factor GARCH-like volatility clustering, and a two-regime covariance shift. The default design spans n={100, 250, 500, 1,000}, 6/10/20 assets, AR persistence 0/0.3/0.6, positive-only, negative-only, and absolute-magnitude edge rules, and pair-block population correlations 0.45/0.50/0.55 and -0.45/-0.50/-0.55 at threshold 0.50. It compares the production circular moving-block max-t method at a fixed length, circular and stationary max-t bootstraps with a Politis–White selected length, Bartlett/Newey–West influence-function Bonferroni intervals, and iid Fisher-z Bonferroni intervals. xDF remains available as a selectable method and is also assessed in the separate diagnostic above.

The selected lengths port the documented automatic selector from `arch.bootstrap.optimal_block_length`, based on Politis & White (2004) and the Patton, Politis & White (2009) correction. For one joint graph length, the suite applies the scalar selector to each pairwise correlation influence series and takes the maximum estimated length. This multivariate maximum rule is an explicit conservative heuristic—not a theorem-backed calibration guarantee—and its empirical performance is being measured rather than assumed. References: [Politis & White (2004)](https://doi.org/10.1081/ETC-120028836), [Patton, Politis & White (2009)](https://doi.org/10.1080/07474930802459016), [arch selector implementation and documentation](https://arch.readthedocs.io/en/stable/_modules/arch/bootstrap/base.html).

Ran a focused grid with 1,000 outer windows and 500 inner bootstrap draws for each of five DGPs, n=250, 12 assets (66 simultaneous pair intervals), absolute threshold 0.50, and target pair correlations spanning the below/at/above positive and negative boundaries. The table reports nominal 95% simultaneous all-pair coverage; every cell's Monte Carlo 95% interval is in `research/benchmark_n250_assets12.csv`.

| DGP | Fixed circular | PW circular | PW stationary | HAC Bonferroni | Fisher-z Bonferroni |
|---|---:|---:|---:|---:|---:|
| iid Gaussian | 0.846 | 0.808 | 0.791 | 0.843 | 0.938 |
| AR(1), phi=0.60 | 0.639 | 0.560 | 0.499 | 0.661 | 0.290 |
| Student-t5 | 0.745 | 0.654 | 0.616 | 0.774 | 0.334 |
| GARCH-like volatility | 0.841 | 0.761 | 0.745 | 0.834 | 0.935 |
| Regime shift | 0.867 | 0.815 | 0.802 | 0.856 | 0.951 |

The fixed circular method's simultaneous coverage MC intervals exclude 0.95 in all five cases (approximately [0.609, 0.669] for AR(1), [0.718, 0.772] for Student-t5, [0.818, 0.864] for GARCH, [0.824, 0.868] for iid Gaussian, and [0.846, 0.888] for the regime shift). The selected-block variants and HAC bands are also materially below nominal in this design. Fisher-z Bonferroni is near nominal for iid Gaussian (MC interval [0.923, 0.953]) but badly undercovers for AR(1) and Student-t5; this is consistent with its iid Gaussian assumptions and does not make it a general replacement. All methods have high marginal coverage (roughly 0.967–0.999), illustrating why marginal intervals alone conceal the familywise failure. Mean widths, graph errors, false-supported rates, missed-edge rates, per-window runtime, block selections, and both marginal and simultaneous MC errors are recorded in the CSV.

At the selected threshold, all five absolute-rule methods rarely support any of the four true near-boundary edges in this pair-block design: missed-edge rates are 0.955–0.995 and the false-supported rate is zero to the reported precision. This is an intentionally demanding boundary problem; an interval that contains a population correlation equal to the threshold generally cannot also establish that the correlation exceeds it. In a separate 1,000-window negative-only AR(1) case, n=250, 12 assets, phi=0.60, the fixed circular, HAC, and Fisher intervals had simultaneous coverage 0.639, 0.661, and 0.290 (MC intervals [0.609, 0.669], [0.632, 0.690], and [0.262, 0.318]); their missed-negative-edge rates were 0.976, 0.980, and 0.962. Reproduce the full focused grid with:

```powershell
.venv\Scripts\python.exe research\benchmark_suite.py --dgps iid_gaussian ar1 student5 garch regime --observations 250 --assets 12 --phis 0.6 --rules absolute --methods circular_fixed circular_pw stationary_pw hac fisher --outer 1000 --inner 500 --fixed-block 5 --output research\benchmark_n250_assets12.csv
.venv\Scripts\python.exe research\benchmark_suite.py --dgps ar1 --observations 250 --assets 12 --phis 0.6 --rules negative --methods circular_fixed hac fisher --outer 1000 --inner 500 --fixed-block 5 --output research\benchmark_n250_assets12_negative.csv
```

The harness and all five DGP/method code paths pass the compact smoke run, and the script passes `py_compile`. This is a substantial but incomplete validation: the 1,000-window focused grid is only at n=250 and 12 assets, the full size/family-size factorial design has not yet been run, and no independent statistician/code reviewer has reviewed the implementation. The Politis–White selector has been source-compared with the documented `arch` implementation, but no package-level parity test is currently available. No method should be promoted to calibrated app inference based on these results.

The five generators were checked separately with 100,000 observations each at 12 assets; the largest absolute difference between sample and target pair correlations was 0.0074 (iid Gaussian), 0.0094 (AR(1)), 0.0137 (Student-t5), 0.0078 (GARCH-like), and 0.0085 (regime shift). This supports that the simulated processes approximate their declared targets and that the regime target is the equal-weight pooled correlation. It is a generator check, not evidence of interval calibration.

### Current estimator size and pair-family sweeps

To test whether the fixed-length production bootstrap improves with sample size, ran the production benchmark at n=100, 250, 500, and 1,000; six assets; phi=0.60; group correlations 0.55/0.45; threshold 0.50; block length 5; 1,000 outer windows and 500 bootstrap draws. Simultaneous coverage was 0.671 (MC SE 0.015), 0.777 (0.013), 0.829 (0.012), and 0.861 (0.011), respectively. Approximate 95% Monte Carlo intervals are [0.641, 0.701], [0.751, 0.803], [0.806, 0.852], and [0.840, 0.882]. Coverage rises with n in this design but remains clearly below 0.95 even at n=1,000. Supported-edge recall was 0.068, 0.078, 0.102, and 0.171; increased sample size improves detection somewhat, but recall remains low for population edges at 0.55 with threshold 0.50.

At n=250 and the same DGP, increasing the graph from 6 to 10 to 20 assets (15, 45, and 190 pair intervals) reduced simultaneous coverage to 0.777 (MC SE 0.013; MC 95% interval [0.751, 0.803]), 0.721 (0.014; [0.693, 0.749]), and 0.562 (0.016; [0.531, 0.593]). Supported-edge recall declined from 0.068 to 0.047 to 0.026, while false-supported edges averaged 0.014, 0.014, and 0.026 per window. Thus the familywise failure is not confined to the 66-pair pair-block design; it worsens in this separate dense two-group structure as the pair family grows. The four commands used to produce the size and family sweeps are:

```powershell
.venv\Scripts\python.exe scripts\benchmark_uncertainty.py --replicates 1000 --bootstrap-replicates 500 --observations 100 --block-length 5 --phi 0.6 --threshold 0.5 --group-correlations 0.55 0.45 --assets 6
.venv\Scripts\python.exe scripts\benchmark_uncertainty.py --replicates 1000 --bootstrap-replicates 500 --observations 500 --block-length 5 --phi 0.6 --threshold 0.5 --group-correlations 0.55 0.45 --assets 6
.venv\Scripts\python.exe scripts\benchmark_uncertainty.py --replicates 1000 --bootstrap-replicates 500 --observations 1000 --block-length 5 --phi 0.6 --threshold 0.5 --group-correlations 0.55 0.45 --assets 6
.venv\Scripts\python.exe scripts\benchmark_uncertainty.py --replicates 1000 --bootstrap-replicates 500 --observations 250 --block-length 5 --phi 0.6 --threshold 0.5 --group-correlations 0.55 0.45 --assets 10
.venv\Scripts\python.exe scripts\benchmark_uncertainty.py --replicates 1000 --bootstrap-replicates 500 --observations 250 --block-length 5 --phi 0.6 --threshold 0.5 --group-correlations 0.55 0.45 --assets 20
```

### HAC and Fisher baseline size/family sweep

To check baseline behavior beyond the n=250/12-asset grid, ran HAC/Bonferroni and iid Fisher-z/Bonferroni at n=100, 500, and 1,000 with 6 and 20 assets (15 and 190 pair intervals), under iid Gaussian, phi=0.60 Gaussian AR(1), and Student-t5 innovations. Each case used 1,000 outer windows, the same below/at/above signed pair truths, and the absolute edge rule. Full results and Monte Carlo intervals are in `research/benchmark_asymptotic_size_family.csv`.

### Added short-sample comparison across all edge rules

To cover the lower end of the declared sample-size grid and both AR persistence settings, ran the fixed circular bootstrap, HAC/Bonferroni, and Fisher-z/Bonferroni at (n=100), six assets (15 pair intervals), 1,000 outer windows, and 500 bootstrap draws for the bootstrap methods. The design included iid Gaussian, AR(1) at (phi=0.30) and (0.60), Student-t5, common-factor GARCH-like volatility, and a two-regime covariance shift. Positive-only, negative-only, and absolute edge rules were each evaluated; the all-pair coverage value is identical across edge rules because it is a property of the same interval family, while graph-recovery metrics are rule-specific. Full 54 method/rule rows and MC intervals are in `research/benchmark_n100_assets6.csv`.

| DGP | Method | Simultaneous coverage (95% MC interval) | Marginal coverage | Mean interval width |
|---|---|---:|---:|---:|
| iid Gaussian | Fixed circular | 0.821 [0.797, 0.845] | 0.986 | 0.530 |
|  | HAC/Bonferroni | 0.808 [0.784, 0.832] | 0.985 | 0.528 |
|  | Fisher-z/Bonferroni | 0.950 [0.936, 0.964] | 0.997 | 0.547 |
| AR(1), (phi=0.30) | Fixed circular | 0.784 [0.758, 0.810] | 0.984 | 0.561 |
|  | HAC/Bonferroni | 0.764 [0.738, 0.790] | 0.982 | 0.559 |
|  | Fisher-z/Bonferroni | 0.905 [0.887, 0.923] | 0.993 | 0.546 |
| AR(1), (phi=0.60) | Fixed circular | 0.653 [0.623, 0.683] | 0.970 | 0.666 |
|  | HAC/Bonferroni | 0.630 [0.600, 0.660] | 0.967 | 0.666 |
|  | Fisher-z/Bonferroni | 0.564 [0.533, 0.595] | 0.958 | 0.542 |
| Student-t5 | Fixed circular | 0.733 [0.706, 0.760] | 0.979 | 0.671 |
|  | HAC/Bonferroni | 0.702 [0.674, 0.730] | 0.976 | 0.672 |
|  | Fisher-z/Bonferroni | 0.611 [0.581, 0.641] | 0.956 | 0.542 |
| GARCH-like | Fixed circular | 0.833 [0.810, 0.856] | 0.988 | 0.531 |
|  | HAC/Bonferroni | 0.817 [0.793, 0.841] | 0.986 | 0.528 |
|  | Fisher-z/Bonferroni | 0.945 [0.931, 0.959] | 0.996 | 0.547 |
| Regime shift | Fixed circular | 0.832 [0.809, 0.855] | 0.987 | 0.538 |
|  | HAC/Bonferroni | 0.821 [0.797, 0.845] | 0.987 | 0.538 |
|  | Fisher-z/Bonferroni | 0.944 [0.930, 0.958] | 0.996 | 0.547 |

For the production bootstrap and HAC method, every 95% MC interval lies below nominal 0.95 in these six-asset cells. Fisher-z behaves as expected for iid Gaussian pairs, but its MC intervals exclude 0.95 under both AR settings and Student-t5. Its near-nominal results under this particular GARCH and regime design do not establish general validity; the n=250/12-asset and n=100/20-asset comparisons also show family-size and process sensitivity. Marginal coverage remains much higher than simultaneous coverage, again demonstrating that per-pair performance is not a substitute for familywise validation. This is a short-sample size extension, not a full factorial completion or an independent implementation review.

Reproduce with:

```powershell
.venv\Scripts\python.exe research\benchmark_suite.py --dgps iid_gaussian ar1 student5 garch regime --observations 100 --assets 6 --phis 0.3 0.6 --rules positive negative absolute --methods circular_fixed hac fisher --outer 1000 --inner 500 --fixed-block 5 --output research\benchmark_n100_assets6.csv
```

### n=500 persistence and selected-block follow-up

To see whether the short-sample undercoverage resolves with more observations, reran the production fixed circular max-t bootstrap at n=500 for six assets (15 pairs), with 1,000 outer windows and 500 inner draws. The same grid covered iid Gaussian, AR(1) at phi=0.30 and 0.60, Student-t5, common-factor GARCH-like volatility, and a two-regime covariance shift. A separate run compared Politis–White selected circular and stationary block lengths on the same cases. Full rows, including marginal coverage, edge-recovery measures, interval widths, selected lengths, runtimes, and Monte Carlo uncertainty, are in `research/benchmark_n500_assets6_current.csv` and `research/benchmark_n500_assets6_selected.csv`.

| DGP | Method | Simultaneous coverage (95% MC interval) | Marginal coverage |
|---|---|---:|---:|
| iid Gaussian | Fixed circular | 0.933 [0.918, 0.948] | 0.995 |
|  | Selected circular | 0.944 [0.930, 0.958] | 0.996 |
|  | Selected stationary | 0.932 [0.916, 0.948] | 0.995 |
| AR(1), phi=0.30 | Fixed circular | 0.910 [0.892, 0.928] | 0.993 |
|  | Selected circular | 0.917 [0.900, 0.934] | 0.994 |
|  | Selected stationary | 0.903 [0.885, 0.921] | 0.993 |
| AR(1), phi=0.60 | Fixed circular | 0.840 [0.817, 0.863] | 0.988 |
|  | Selected circular | 0.865 [0.844, 0.886] | 0.990 |
|  | Selected stationary | 0.847 [0.825, 0.869] | 0.988 |
| Student-t5 | Fixed circular | 0.888 [0.868, 0.908] | 0.992 |
|  | Selected circular | 0.882 [0.862, 0.902] | 0.991 |
|  | Selected stationary | 0.885 [0.865, 0.905] | 0.991 |
| GARCH-like | Fixed circular | 0.936 [0.921, 0.951] | 0.996 |
|  | Selected circular | 0.937 [0.922, 0.952] | 0.996 |
|  | Selected stationary | 0.934 [0.919, 0.949] | 0.995 |
| Regime shift | Fixed circular | 0.936 [0.921, 0.951] | 0.995 |
|  | Selected circular | 0.946 [0.932, 0.960] | 0.996 |
|  | Selected stationary | 0.941 [0.926, 0.956] | 0.996 |

At n=500, selected-block methods still do not restore nominal familywise coverage in the two AR settings or Student-t5; all corresponding Monte Carlo intervals exclude 0.95. The fixed circular method likewise undercovers in those cases. Results are near nominal in iid Gaussian, GARCH-like, and this regime-shift design, so performance is process-dependent rather than robust. Marginal coverage stays around 0.988–0.996 despite familywise shortfall. Selected-block methods used longer blocks under stronger persistence and took about 0.051–0.062 seconds per window versus 0.035–0.039 seconds for the fixed method in this run, without resolving the principal coverage failures. These findings strengthen the case to present current edge and stability outputs as exploratory/descriptive, not calibrated simultaneous inference. They do not establish that every alternative method fails, and this benchmark remains a single implementation without independent statistical code review.


### Dependent wild multiplier max-T diagnostic

Added `dwb_max` to the research harness as another established-method comparator. It applies the first-order influence series for Pearson correlation, estimates pointwise standard errors with a Bartlett long-run variance, and calibrates the maximum absolute studentized error using Gaussian dependent multipliers with Bartlett autocorrelation. The multiplier bandwidth is `round(n^(1/3))`. This is a direct benchmark adaptation of dependent-wild / high-dimensional Gaussian-multiplier ideas; it has no project-specific theorem or validity guarantee, and is not a production method. Shao's dependent wild bootstrap treats smooth-function statistics under stationarity; Zhang and Wu develop Gaussian approximation and multiplier inference for means of weakly dependent high-dimensional series. Applying an influence expansion to all pairwise Pearson correlations and these DGPs still requires its own assumptions and calibration assessment.

The corrected run used 1,000 outer windows, 500 multiplier draws, six assets (15 pair intervals), the absolute 0.50 edge rule, and n=100/500. DGPs were iid Gaussian, AR(1) phi=0.30/0.60, Student-t5, common-factor GARCH-like volatility, and two-regime covariance shift. The raw rows for DWB max-T and matched current/HAC baselines are in `research/benchmark_n100_n500_dwb.csv`.

| DGP | n | DWB max-T coverage (95% MC interval) | Fixed circular | HAC/Bonferroni |
|---|---:|---:|---:|---:|
| iid Gaussian | 100 | 0.807 [0.783, 0.831] | 0.821 | 0.808 |
| AR(1), phi=0.30 | 100 | 0.761 [0.735, 0.787] | 0.784 | 0.764 |
| AR(1), phi=0.60 | 100 | 0.616 [0.586, 0.646] | 0.653 | 0.630 |
| Student-t5 | 100 | 0.694 [0.665, 0.723] | 0.733 | 0.702 |
| GARCH-like | 100 | 0.817 [0.793, 0.841] | 0.833 | 0.817 |
| Regime shift | 100 | 0.826 [0.803, 0.849] | 0.832 | 0.821 |
| iid Gaussian | 500 | 0.930 [0.914, 0.946] | 0.933 | 0.928 |
| AR(1), phi=0.30 | 500 | 0.913 [0.896, 0.930] | 0.910 | 0.914 |
| AR(1), phi=0.60 | 500 | 0.862 [0.841, 0.883] | 0.840 | 0.873 |
| Student-t5 | 500 | 0.893 [0.874, 0.912] | 0.888 | 0.902 |
| GARCH-like | 500 | 0.928 [0.912, 0.944] | 0.936 | 0.934 |
| Regime shift | 500 | 0.943 [0.929, 0.957] | 0.936 | 0.943 |

The DWB procedure does not attain nominal familywise coverage at n=100 in any tested case. At n=500, its Monte Carlo intervals remain below 0.95 for iid Gaussian, both AR settings, Student-t5, and this GARCH-like design; the interval includes 0.95 only for the regime-shift case. Relative to the existing methods, it produces no consistent coverage improvement: it is slightly higher at AR(1) phi=0.60 and n=500 but still substantially undercovers. Runtime was about 0.001 seconds per n=100 window and 0.005–0.007 seconds per n=500 window, but speed does not remedy calibration. This rules out presenting this unreviewed implementation as a fix. It does provide an additional reproducible baseline for an eventual comparative educational paper.

References: Shao (2010), “The Dependent Wild Bootstrap,” *Journal of the American Statistical Association*, 105(489), 218–235, https://doi.org/10.1198/jasa.2009.tm08744; Zhang & Wu (2017), “Gaussian Approximation for High Dimensional Time Series,” *The Annals of Statistics*, 45(5), 1895–1919, https://doi.org/10.1214/16-AOS1512.

## Novelty and AADM fit follow-up (14 December 2026)

The targeted literature check did not identify a new theorem or statistical method in the present project. The correlation-transitivity inequality used in the exposition is already discussed as an established property of correlation networks in Masuda et al.'s 2025 review. The angular proof and translation into a threshold-graph statement are useful teaching steps, but should not be presented as a new theorem. More broadly, representing graphs by vectors with thresholded dot products is established graph theory: Kang and Müller (2012) study recognition and representation complexity for k-dot-product graphs and k-sphere graphs. A standalone “correlation graphs are geometric graphs” claim is unlikely to be novel without a precise, literature-backed distinction.

The AADM sample confirms that an application alone is not a contribution: a 2025 AADM paper on the connected resolving number states an algorithmic graph problem and proves its properties, while a 2025 extremal-graph paper connects optimization formulations to classical graph bounds and experimentation. The present app demonstrates standard graph concepts on a short market dataset; it has no comparable new algorithm, theorem, or validated empirical finding. These examples indicate the kind of mathematical center the journal has published, not a guarantee or formal acceptance rule.

The project's defensible contribution is therefore limited to an educational/reproducibility artifact: a compact sequence of graph-theory exercises using one precisely documented threshold-correlation example to connect data alignment, graph construction, threshold sensitivity, components, and a correctly attributed correlation-transitivity bound. That is honest as a teaching repository or for a suitable education venue. For AADM, it is only a **conditional expository/survey candidate**, and only if materially expanded into an authoritative critical account with literature coverage, a transparent review method, and future research directions. The current nine-reference teaching draft does not meet that bar. AADM's scope welcomes exposition, but the author guide lists Research Article, Survey/Critical Survey Article, and Review rather than a separate teaching/expository type. Resolve this mismatch with an editor before investing in a full rewrite.

### Decision after benchmark gate

The benchmark gate has produced negative evidence for the inferential method, not evidence that a better method is ready. Across the focused bootstrap/HAC/Fisher comparison and wider sample-size/pair-family sweeps, the tested methods do not provide nominal simultaneous coverage across the intended dependence and tail settings. The product-facing stability exploration can remain as a clearly labeled descriptive resampling sensitivity view; it must not describe the resampling bands as calibrated confidence intervals, label edges as statistically supported, or treat the counts as research findings. This conclusion is supported by the reported Monte Carlo intervals, not merely by point estimates.

The benchmark is **not a complete factorial execution** of its declared design. The 1,000-window comparisons cover the five-DGP n=250, 12-asset case plus specific size/family sweeps, but not every combination of n, asset count, AR persistence, edge rule, and method. The audit also lacks an independent statistician's implementation review, and the Python xDF translation has not been numerically matched to its published/reference implementation. These remain required before any positive calibration claim. Since tested methods already fail the stated operating-domain goal, more grid runs would map failure boundaries; they would not justify preserving a 95% inferential claim. Withdrawing that claim is justified now.

### Recommended journal decision tree

1. Keep the current project paper out of AADM's Research Article category unless a new, independently checked theorem/algorithm or a stronger empirical research contribution is developed.
2. Send the prepared category/fit inquiry only after the authors approve it. Ask whether the editor would consider a focused educational exposition, which listed article type it belongs to, how much literature synthesis is expected, and whether a paper explicitly claiming no new theorem is suitable. No message has been sent.
3. If the editor signals fit, develop the exposition into a critical survey/teaching paper with a reproducible literature search, balanced comparison with existing correlation-network reviews and geometric graph representation results, original worked exercises/solutions, verified data rights, and independent mathematical review. Do not imply classroom effectiveness without an evaluation.
4. If the editor expects original research, first choose and validate a genuinely new question. Graph realizability/stability of thresholded sample-correlation graphs under temporal dependence is a possible **research direction**, not an established contribution. It needs a precise target, a literature-backed novelty claim, and independent validation.

### Literature checked in this follow-up

- Masuda et al., “Introduction to correlation networks: Interdisciplinary approaches beyond thresholding,” *Physics Reports* 1136 (2025), DOI: [10.1016/j.physrep.2025.06.002](https://doi.org/10.1016/j.physrep.2025.06.002). The review gives the correlation-transitivity lower bound and surveys threshold choices and alternatives.
- Kang and Müller, “Sphere and Dot Product Representations of Graphs,” *Discrete & Computational Geometry* 47 (2012), 548–568, [publisher page](https://link.springer.com/article/10.1007/s00454-012-9394-8). They define k-dot-product graph recognition and establish NP-hardness/representation-complexity results.
- Hausawi et al., “Algorithm for Finding Connected Resolving Number of a Graph,” *Advances and Applications in Discrete Mathematics* 42(1) (2025), 69–77, [article](https://pphmjopenaccess.com/aadm/article/download/2438/1400/3430). A recent AADM algorithmic graph-theory example.
- Lekha, “A Comprehensive Review of Disjunctive Domination in Graphs,” *Universal Journal of Mathematics and Mathematical Sciences* 20(2) (2024), 163–172, [article](https://pphmjopenaccess.com/index.php/ujmms/article/download/2431/1396/3419). A PPH review in a sibling journal, not evidence of AADM acceptance.


### Primary attribution check (14 December 2026)

Added the primary correlation-transitivity source to the working exposition: Langford, Schwertman, and Owens (2001), “Is the Property of Being Positively Correlated Transitive?”, *The American Statistician* 55(4), 322–325, DOI 10.1198/000313001753272286. Its abstract says the authors prove a general inequality relating the three correlations, directly establishing that the manuscript’s central inequality is prior work. Canal and Micciolo (2007) remain the source for admissibility intervals. The manuscript now names these results as established and labels the two-threshold graph statement as an application, with no novelty claim. Bibliographic details were cross-checked against JSTOR and PubMed Central metadata.


## Review-scope and benchmark-design update (14 December 2026)

A focused follow-up search found additional adjacent literature that narrows the defensible journal path. Masuda et al. (2025) already comprehensively review methods for turning correlation matrices into networks, threshold variants, and practice recommendations. The 2023 Kim–Zhou method and 2025 Kim–Lu–Zhou follow-up use thresholded-correlation cliques for latent-factor recovery, under explicit assumptions. A 2026 preprint by Fakhar et al. studies PSD correlation matrices with exact graph-prescribed zero patterns; that is a support/sparsity graph, not the MarketMesh rule “edge iff sample correlation clears a cutoff.” A separate 2026 preprint by Damase and Pascoe studies entrywise threshold functions designed to preserve PSD. Lauritzen's Gaussian graphical-model theory makes precision-matrix zeros a conditional-independence graph under Gaussian assumptions. These constructions need to be distinguished, not treated as interchangeable examples of a single graph.

The best conditional Survey/Critical Survey concept is now framed as: **what does an edge mean in a graph built from correlation data, and which graph or statistical conclusions follow from that choice?** Its possible synthesis would contrast thresholded association graphs, covariance/support graphs, and precision/conditional-dependence graphs; map PSD and unit-vector geometry to the right object; and give counterexamples to invalid transfers of interpretation. This is only a promising review question. No systematic search has been completed, and Masuda et al. is a close competing broad review, so a distinct contribution and AADM fit remain unverified. The detailed internal map is in `research/AADM_REVIEW_SCOPE_AND_NOVELTY.md`.

A benchmark-code inspection found that the default six-asset design uses only three correlation blocks, and the original level order assigns those blocks +0.45, +0.50, +0.55. Consequently, negative-rule runs at six assets had no true negative edges, while absolute-rule six-asset runs had no negative edges. This does **not** alter the all-pair simultaneous-coverage calculation for those runs: every one of the 15 pair correlations was included, and coverage was assessed against the correct generating matrix. It does make the reported negative/absolute edge recovery, false-supported, and component-error summaries for those six-asset cases invalid or uninformative. Larger 12-asset cases use all six configured levels and do include both signs. The suite now assigns rule-specific levels for smaller families and records `rho_levels`, regime shift, and base seed in each output row. The corrected iid-Gaussian n=250 six-asset run and its interpretation are documented in `research/BENCHMARK_DESIGN_REVIEW.md`, with raw rows in `research/benchmark_rule_rebalanced_iid_n250_assets6.csv`.


The corrected run's 1,000-window iid Gaussian results are recorded in `research/BENCHMARK_DESIGN_REVIEW.md` and the raw rows in `research/benchmark_rule_rebalanced_iid_n250_assets6.csv`. They confirm under-coverage of fixed-block and HAC intervals at n=250 (90.7% and 89.9% simultaneous coverage) while Fisher-z/Bonferroni is near nominal under the iid Gaussian assumptions (95.0%). The exact-threshold pair also makes edge-recovery scores hard to interpret; report threshold-margin power separately from coverage.
