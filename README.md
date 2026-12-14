# MarketMesh

**A Discrete Mathematics-Based Stock Market Network Analyzer**

MarketMesh turns selected stock closing-price series into a graph by calculating daily returns, comparing Pearson correlations, and adding an undirected edge when a selected threshold is met. It then demonstrates graph theory, recurrence relations, generating functions, and modular arithmetic in one classroom application.

This is an educational discrete mathematics project. It does not predict prices, provide trading recommendations, optimize portfolios, or connect to a brokerage. Included CSV files contain historical NSE data; separately generated examples in `data/synthetic-demo/` are synthetic and labeled as such.

## Problem statement

Financial markets contain securities whose historical movements may exhibit stronger or weaker relationships. Modeling selected stocks as vertices and sufficiently strong historical return relationships as edges makes the structure visible and allows graph-theoretic analysis. Recurrence relations, generating functions, and modular arithmetic extend the exploration to discrete sequences, graph walks, and simulated repeating cycles.

## Objective

Demonstrate how discrete mathematics concepts can be applied to stock relationship data: construct a relationship graph, analyze its structure, count walks, represent walk sequences with generating polynomials, simulate recurrence relations, and solve cycle-alignment congruences with the Chinese Remainder Theorem.

## Syllabus mapping

| Unit | Topics | MarketMesh feature |
| --- | --- | --- |
| 4 | Recurrence relations, homogeneous and non-homogeneous examples, Fibonacci, generating functions, counting | Recurrence Lab, walk counting through adjacency powers, truncated ordinary generating polynomial |
| 5 | Divisibility, Euclidean and extended Euclidean algorithms, inverse, primes, factorization, Euler phi, Fermat, congruences, CRT | Modular Cycle Analyzer |
| 6 | Graph representations, degree, components, paths, cycles, Euler/Hamiltonian properties, trees, bipartite graphs | Graph Analysis, sector graph, and Stress Test |

## Architecture

- `marketmesh/data_manager.py`: CSV discovery, cleaning, date alignment, and daily returns.
- `marketmesh/relationship.py`: Pearson correlations and threshold rules.
- `marketmesh/graph_engine.py`: graph construction, adjacency and incidence matrices.
- `marketmesh/graph_algorithms.py`: BFS, DFS, paths, cycles, Euler checks, Hamiltonian backtracking, trees, bipartite coloring.
- `marketmesh/walk_analysis.py` and `generating_function.py`: binary adjacency powers, walk sequences, finite generating polynomials.
- `marketmesh/recurrence.py`: first- and second-order linear recurrence simulators.
- `marketmesh/modular.py`: Euclid, extended Euclid, inverse, repeated-squaring modular power, primes, phi, Fermat, congruences, and CRT.
- `marketmesh/stress_test.py`: vertex and edge removal comparisons.
- `app.py`: Streamlit user interface and interactive graph visualization.

## Setup

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Choose a dataset, stocks, date range, and correlation threshold in the sidebar. **Use classroom demo** resets to all ten stocks and a 0.50 threshold for a more connected example. Pages cover the graph dashboard, graph algorithms and matrices, walk counts and generating functions, recurrence simulation, modular arithmetic and CRT, threshold comparison, rolling-window comparison, exploratory edge-uncertainty analysis, graph stress tests, and math explanations.

## Data format

Each CSV requires a date and close-price column; common NSE headings such as `Date` / `Close Price` and `CH_TIMESTAMP` / `CLOSE_PRICE` are accepted. The original `data/` files are NSE EQ-series daily closes for January–March 2024. The separate `data/extended/` dataset contains Yahoo Finance daily closes for January 2022–November 2026, retrieved on December 4, 2026; it maps Yahoo's current `TMPV.NS` history to the project's `TATAMOTORS` label. Refresh that dataset with `python scripts/fetch_extended_history.py` (or pass `--from YYYY-MM-DD --to YYYY-MM-DD`). Refresh the original NSE sample with `python scripts/fetch_nse_history.py`. Check the providers' current data terms before redistributing either dataset. Synthetic educational examples can be regenerated separately with `python generate_demo_data.py` into `data/synthetic-demo/`. To use other real data, upload CSVs in the app sidebar. The filename (without `.csv`) is used as the symbol; uploaded files override the selected dataset's local files with matching names. MarketMesh aligns selected series on common dates and calculates percentage returns before correlation.

## Mathematical notes

- Correlation threshold is adjustable and is not a universal definition of a relationship.
- Graph walk counts use the **binary** adjacency matrix, never correlation weights.
- Hamiltonian search uses exact backtracking and is limited to 12 vertices.
- Generating functions derived from finite walk samples are truncated polynomials, not claimed rational closed forms.
- CRT currently requires pairwise-coprime moduli.
- The cycle analyzer models simulated periodic constraints; it does not identify or forecast market cycles.
- The extended Yahoo Finance dataset uses the provider's daily `Close` field and may differ from the NSE archive sample's unadjusted `Close Price` values.
- Threshold and rolling-window comparisons describe sensitivity in historical samples; they are not future relationship estimates.
- The Edge Uncertainty page is an exploratory resampling diagnostic based on joint circular moving-block bootstrap bands for pairwise return correlations. Its labels describe how the estimated bands relate to the selected threshold; they are not calibrated statistical evidence. Synthetic stress runs found substantial undercoverage, so the bands must not be presented as validated confidence intervals or used for research conclusions.

## Edge uncertainty diagnostic

Open **Edge Uncertainty**, choose an exploratory band level, bootstrap count, block length, and threshold, then submit the form. Whole date rows are resampled in circular blocks so same-day cross-stock observations remain together. The page describes each pair's band as above, overlapping, or below the selected threshold. These labels are descriptive outputs of an unvalidated procedure, not proof that a relationship is statistically supported. Constant series are labeled `undefined`; isolated stocks remain as vertices. At most 100 assets and at least 20 complete return observations are accepted.

Run the included synthetic diagnostic from the repository root:

```bash
python scripts/benchmark_uncertainty.py
```

To reproduce the 500-window GARCH stress setting at a 20-day block length, run:

```bash
python scripts/benchmark_uncertainty.py --replicates 500 --bootstrap-replicates 500 --observations 250 --block-length 20 --phi 0 --threshold 0.5 --group-correlations 0.55 0.45 --volatility garch
```

To reproduce the 20-asset persistent AR(1) stress setting, run:

```bash
python scripts/benchmark_uncertainty.py --replicates 500 --bootstrap-replicates 500 --observations 250 --block-length 20 --phi 0.6 --threshold 0.5 --group-correlations 0.55 0.45 --assets 20
```

Change `--assets` to 10 or 6 for the matched smaller cases.

The script reports simultaneous interval coverage and edge recovery for simulations with known correlations, split into two equicorrelated asset groups. It supports Gaussian or standardized Student-t5 innovations, AR(1) dependence or a common GARCH(1,1) volatility process, and even asset counts from 4 through 100. In a 500-window volatility-clustering stress test, nominal 95% all-pair coverage was 66%, 81%, and 89% for block lengths 40, 20, and 5, respectively. In a matched persistent AR(1) design, coverage was 74%, 67%, and 44% for 6, 10, and 20 assets (15, 45, and 190 pairs). Other heavy-tailed settings also under-covered. These diagnostics show the prototype is not calibrated well enough for research conclusions; results are specific to the tested simulation settings, and the method needs correction and independent validation.

## Tests

Install the requirements and run:

```bash
pytest
```

The unit tests cover CSV cleaning and alignment, graph algorithms, walk counts, recurrence generation, and modular arithmetic examples.

## Future extensions

Directed lagged relationships, weighted path analysis, centrality measures, live data providers, and exportable reports can be considered after the core educational application. A journal claim based on Edge Uncertainty still requires a literature review, statistical validation, and a distinct mathematical contribution.

## Screenshot

The default dashboard visualizes the selected historical relationship network:

![MarketMesh historical relationship network](assets/dashboard-network.png)
