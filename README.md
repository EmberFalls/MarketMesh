# MarketMesh

**A Discrete Mathematics-Based Stock Market Network Analyzer**

MarketMesh turns selected stock closing-price series into a graph by calculating daily returns, comparing Pearson correlations, and adding an undirected edge when a selected threshold is met. It then demonstrates graph theory, recurrence relations, generating functions, and modular arithmetic in one classroom application.

This is an educational discrete mathematics project. It does not predict prices, provide trading recommendations, optimize or recommend portfolios, or connect to a brokerage. Its Portfolio Lab only compares historical outcomes for user-entered long-only weights against equal weights. Included CSV files contain historical NSE data; separately generated examples in `data/synthetic-demo/` are synthetic and labeled as such.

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
- `server.py`: lightweight standard-library web server, JSON API, SQLite accounts, and market analysis endpoint.
- `web/`: regular HTML, CSS, and JavaScript frontend; no Streamlit runtime or frontend build step.

## Interactive analysis tools

The standalone analyzer includes the existing graph overview and structure view, plus threshold sweeps, rolling windows, a circular-block edge-uncertainty diagnostic, node/edge stress tests, binary-adjacency walk counts, recurrence generation, modular arithmetic, and a descriptive up/down/flat return-transition matrix. The Portfolio Lab compares a custom long-only allocation with equal weights over the selected historical dates. It reports compounded return, annualized return and volatility, maximum drawdown, Sharpe and Sortino ratios, daily 95% VaR/CVaR, and asset-return correlations. Weights are reset to their target each trading day. It is a historical calculator, not a personalized recommendation or future-performance estimate. The Math Lab also includes a pathwise correlation-bound calculator and a small graph-feasibility explorer. The latter uses alternating convex projections to search for a positive-semidefinite, unit-diagonal correlation matrix whose threshold graph matches a selected pattern. Its positive-margin output is a numerical witness subject to solver tolerance. A zero margin or a failure to converge does not prove infeasibility.

The uncertainty bands are exploratory. The project benchmark work found undercoverage in several tested simulation settings, so the bands are not calibrated confidence intervals and must not be used as inferential evidence. Threshold sweeps, rolling windows, transition counts, and graph stress tests are descriptive of the selected historical sample.

## Setup

Python 3.11 or newer is recommended.

```bash
python -m venv .venv
# Windows PowerShell
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

## Run the web app

```bash
python app.py
```

Open `http://127.0.0.1:8767` in a browser. The app uses a small Python HTTP server and a local SQLite database (`marketmesh.sqlite3`) for working signup and login. Account passwords are stored as salted PBKDF2 hashes. New accounts persist across restarts on this computer.

Demo profile:

- Email: `demo@marketmesh.local`
- Password: `MeshDemo2026!`

The analyzer provides dataset and stock selection, a date range, correlation threshold controls, and a network view with relationship metrics, correlation values, components, degree, traversal, paths, cycles, and a compact mathematics guide. The underlying market-analysis modules remain reusable Python code.

The app opens on a responsive landing page. The background artwork is served from `web/assets/marketmesh-landing-bg.jpg`; the analyzer has a return link to the landing page.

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

## Tests

Install the requirements and run:

```bash
pytest
```

The unit tests cover CSV cleaning and alignment, graph algorithms, walk counts, recurrence generation, and modular arithmetic examples.

## Future extensions

Rolling correlation networks, directed lagged relationships, weighted path analysis, centrality measures, live data providers, and exportable reports can be considered after the core educational application.

## Screenshot

The default dashboard visualizes the selected historical relationship network:

![MarketMesh historical relationship network](assets/dashboard-network.png)
