"""Exploratory HAC/Bonferroni baseline for simultaneous correlation coverage.

This is a benchmark-only implementation. It uses the influence function of
sample Pearson correlation and a Bartlett-kernel HAC estimate of its
long-run variance, followed by a Bonferroni normal critical value. It is not
production inference and is not claimed as a new method.

Run from the repository root:
    python research/hac_bonferroni_diagnostic.py --replicates 500
"""

from __future__ import annotations

import argparse
from pathlib import Path
from statistics import NormalDist
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.benchmark_uncertainty import make_returns


def hac_correlation_intervals(values: np.ndarray, bandwidth: int, alpha: float = 0.05):
    """Return Fisher-untransformed Pearson estimates and Bonferroni HAC bands."""
    n, assets = values.shape
    i, j = np.triu_indices(assets, 1)
    centered = values - values.mean(axis=0)
    scales = np.sqrt(np.mean(centered**2, axis=0))
    z = centered / scales
    corr = np.mean(z[:, i] * z[:, j], axis=0)

    # First-order influence function for Pearson correlation with estimated
    # means and variances, evaluated at the sample standardized observations.
    influence = z[:, i] * z[:, j] - 0.5 * corr[None, :] * (z[:, i] ** 2 + z[:, j] ** 2)
    influence -= influence.mean(axis=0, keepdims=True)

    long_run_variance = np.mean(influence**2, axis=0)
    max_lag = min(bandwidth, n - 1)
    for lag in range(1, max_lag + 1):
        weight = 1.0 - lag / (max_lag + 1.0)
        autocov = np.sum(influence[lag:] * influence[:-lag], axis=0) / n
        long_run_variance += 2.0 * weight * autocov
    standard_error = np.sqrt(np.maximum(long_run_variance, 0.0) / n)

    pairs = len(i)
    critical = NormalDist().inv_cdf(1.0 - alpha / (2.0 * pairs))
    lower = np.clip(corr - critical * standard_error, -1.0, 1.0)
    upper = np.clip(corr + critical * standard_error, -1.0, 1.0)
    return i, j, lower, upper


def run(replicates: int, observations: int, assets: int, phi: float, bandwidths: list[int]):
    truth = make_returns(0, 1, phi, (0.55, 0.45), "gaussian", "ar1", assets)[1]
    i, j = np.triu_indices(assets, 1)
    true_pairs = truth[i, j]
    rows = []
    for bandwidth in bandwidths:
        covered = 0
        marginal_covered = 0
        pair_total = 0
        widths = []
        for seed in range(replicates):
            frame, _ = make_returns(seed + 100, observations, phi, (0.55, 0.45), "gaussian", "ar1", assets)
            pi, pj, lower, upper = hac_correlation_intervals(frame.to_numpy(), bandwidth)
            pair_covered = (lower <= true_pairs) & (true_pairs <= upper)
            covered += int(np.all(pair_covered))
            marginal_covered += int(np.count_nonzero(pair_covered))
            pair_total += len(pair_covered)
            widths.append(float(np.mean(upper - lower)))
        estimate = covered / replicates
        rows.append((bandwidth, estimate, np.sqrt(estimate * (1 - estimate) / replicates), marginal_covered / pair_total, np.mean(widths)))
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replicates", type=int, default=500)
    parser.add_argument("--observations", type=int, default=250)
    parser.add_argument("--assets", type=int, default=6)
    parser.add_argument("--phi", type=float, default=0.6)
    parser.add_argument("--bandwidths", type=int, nargs="+", default=[5, 10, 20, 40])
    args = parser.parse_args()
    print("Bartlett-HAC influence-function standard errors + Bonferroni normal intervals")
    print(f"DGP: Gaussian two-group AR(1), rho=(0.55, 0.45), n={args.observations}, assets={args.assets}, phi={args.phi}, windows={args.replicates}")
    print("bandwidth, simultaneous_coverage, Monte_Carlo_SE, marginal_coverage, mean_pair_interval_width")
    for bandwidth, coverage, mcse, marginal, width in run(args.replicates, args.observations, args.assets, args.phi, args.bandwidths):
        print(f"{bandwidth},{coverage:.4f},{mcse:.4f},{marginal:.4f},{width:.4f}")


if __name__ == "__main__":
    main()
