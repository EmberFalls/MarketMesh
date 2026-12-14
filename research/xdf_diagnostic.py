"""Exploratory xDF baseline for simultaneous correlation intervals.

This follows Afyouni, Smith & Nichols (2019), Eq. (2), and their published
reference implementation's adaptive truncation and variance floor, with a
Bonferroni normal interval for familywise coverage. Adaptive truncation is an
explicit xDF option, not the MATLAB function's default (which uses all lags).
The xDF variance derivation assumes stationary Gaussian series; this is a
diagnostic baseline, not production inference or a novelty claim.

Run from the repository root:
    python research/xdf_diagnostic.py --replicates 500
"""

from __future__ import annotations

import argparse
from statistics import NormalDist
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.benchmark_uncertainty import make_returns


def _acf_pair(x: np.ndarray, y: np.ndarray, max_lag: int) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Biased, full-sample-normalized auto- and directional cross-correlations."""
    n = len(x)
    x = x - x.mean()
    y = y - y.mean()
    sx = np.sqrt(np.mean(x * x))
    sy = np.sqrt(np.mean(y * y))
    x, y = x / sx, y / sy
    acf_x = np.empty(max_lag + 1)
    acf_y = np.empty(max_lag + 1)
    cross_positive = np.empty(max_lag + 1)
    cross_negative = np.empty(max_lag + 1)
    acf_x[0] = acf_y[0] = cross_positive[0] = cross_negative[0] = 1.0
    for lag in range(1, max_lag + 1):
        acf_x[lag] = np.dot(x[lag:], x[:-lag]) / n
        acf_y[lag] = np.dot(y[lag:], y[:-lag]) / n
        cross_positive[lag] = np.dot(x[lag:], y[:-lag]) / n
        cross_negative[lag] = np.dot(x[:-lag], y[lag:]) / n
    return acf_x, acf_y, np.stack((cross_positive, cross_negative))


def _adaptive_cutoff(acf: np.ndarray, n: int) -> int:
    """First lag not significant under the paper's approximate 1/sqrt(n) rule."""
    cutoff = NormalDist().inv_cdf(0.975) / np.sqrt(n)
    insignificant = np.flatnonzero(np.abs(acf[1:]) <= cutoff)
    return int(insignificant[0] + 1) if len(insignificant) else len(acf)


def xdf_intervals(values: np.ndarray, alpha: float = 0.05, truncation: str = "none"):
    """Return pair indices, raw correlations and Bonferroni xDF intervals."""
    if truncation not in {"none", "adaptive"}:
        raise ValueError("truncation must be 'none' or 'adaptive'")
    n, assets = values.shape
    pair_i, pair_j = np.triu_indices(assets, 1)
    pairs = len(pair_i)
    correlations = np.empty(pairs)
    variances = np.empty(pairs)

    for p, (i, j) in enumerate(zip(pair_i, pair_j)):
        x, y = values[:, i], values[:, j]
        xc, yc = x - x.mean(), y - y.mean()
        correlations[p] = np.dot(xc, yc) / np.sqrt(np.dot(xc, xc) * np.dot(yc, yc))

        # The reference implementation estimates through lag T-2. Adaptive
        # truncation is an optional mode; without it, all available lags enter.
        max_lag = n - 2
        acf_x, acf_y, cross = _acf_pair(x, y, max_lag)
        if truncation == "adaptive":
            cut_x = min(_adaptive_cutoff(acf_x, n), max_lag)
            cut_y = min(_adaptive_cutoff(acf_y, n), max_lag)
            # FindBreakPoint in xDF.m returns the last significant lag, one less
            # than the first insignificant lag. Its cross-correlation taper uses
            # that retained-lag count as well.
            cut_cross = max(cut_x, cut_y) - 1
            acf_x[cut_x:] = 0.0
            acf_y[cut_y:] = 0.0
        else:
            cut_cross = max_lag
        rho = correlations[p]
        # Match the xDF.m variance formula: T-1 leading term, lag weight
        # T-2,...,1 and a floor at the textbook independent-observation variance.
        variance_numerator = (n - 1) * (1.0 - rho**2) ** 2
        for lag in range(1, cut_cross + 1):
            weight = n - 1 - lag
            rxy_pos, rxy_neg = cross[:, lag]
            variance_numerator += weight * (
                rho**2 * (acf_x[lag] ** 2 + acf_y[lag] ** 2 + rxy_pos**2 + rxy_neg**2)
                - 2.0 * rho * (acf_x[lag] + acf_y[lag]) * (rxy_pos + rxy_neg)
                + 2.0 * (acf_x[lag] * acf_y[lag] + rxy_pos * rxy_neg)
            )
        variances[p] = max(variance_numerator / n**2, (1.0 - rho**2) ** 2 / n)

    # xDF's Fisher-scale variance is Var(r)/(1-r^2)^2. Use the same
    # delta-method standard error with a Bonferroni familywise critical value.
    clipped = np.clip(correlations, -1 + 1e-10, 1 - 1e-10)
    fisher = np.arctanh(clipped)
    se_fisher = np.sqrt(variances) / np.maximum(1.0 - clipped**2, 1e-10)
    critical = NormalDist().inv_cdf(1.0 - alpha / (2.0 * pairs))
    lower = np.tanh(fisher - critical * se_fisher)
    upper = np.tanh(fisher + critical * se_fisher)
    return pair_i, pair_j, correlations, lower, upper


def run(replicates: int, observations: int, assets: int, phi: float,
        group_correlations: tuple[float, float], innovations: str, truncation: str):
    truth = make_returns(0, 1, phi, group_correlations, "gaussian", "ar1", assets)[1]
    pair_i, pair_j = np.triu_indices(assets, 1)
    true_pairs = truth[pair_i, pair_j]
    simultaneous_covered = marginal_covered = edge_recovered = 0
    target_edges = np.abs(true_pairs) >= 0.5
    widths = []
    for seed in range(replicates):
        values, _ = make_returns(seed + 100, observations, phi, group_correlations, innovations, "ar1", assets)
        i, j, estimate, lower, upper = xdf_intervals(values.to_numpy(), truncation=truncation)
        covered = (lower <= true_pairs) & (true_pairs <= upper)
        simultaneous_covered += int(np.all(covered))
        marginal_covered += int(np.count_nonzero(covered))
        edge_recovered += int(np.count_nonzero((lower > 0.5) & target_edges))
        widths.append(float(np.mean(upper - lower)))
    coverage = simultaneous_covered / replicates
    pairs = len(true_pairs)
    return {
        "simultaneous_coverage": coverage,
        "simultaneous_coverage_mcse": float(np.sqrt(coverage * (1 - coverage) / replicates)),
        "marginal_coverage": marginal_covered / (replicates * pairs),
        "supported_edge_recall": edge_recovered / (replicates * int(np.count_nonzero(target_edges))),
        "mean_interval_width": float(np.mean(widths)),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replicates", type=int, default=500)
    parser.add_argument("--observations", type=int, default=250)
    parser.add_argument("--assets", type=int, default=6)
    parser.add_argument("--phi", type=float, default=0.6)
    parser.add_argument("--group-correlations", type=float, nargs=2, default=(0.55, 0.45))
    parser.add_argument("--innovations", choices=("gaussian", "student5"), default="gaussian")
    parser.add_argument("--truncation", choices=("none", "adaptive"), default="none",
                        help="Use the xDF.m default all-lag estimator or its adaptive-truncation option")
    args = parser.parse_args()
    result = run(args.replicates, args.observations, args.assets, args.phi,
                 tuple(args.group_correlations), args.innovations, args.truncation)
    print(f"xDF truncation={args.truncation}, Bonferroni Fisher-z intervals")
    print(f"DGP: two-group AR(1), innovations={args.innovations}, n={args.observations}, "
          f"assets={args.assets}, phi={args.phi}, rho={tuple(args.group_correlations)}, "
          f"outer_windows={args.replicates}")
    for name, value in result.items():
        print(f"{name}: {value:.4f}")
    print("Exploratory benchmark only; xDF variance derivation assumes stationary Gaussian series.")


if __name__ == "__main__":
    main()
