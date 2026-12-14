"""Small synthetic benchmark for the correlation-uncertainty estimator.

Run from the repository root with:
    python scripts/benchmark_uncertainty.py

This benchmark is a diagnostic, not proof of validity for all financial data.
"""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from marketmesh.uncertainty import BlockBootstrapCorrelation


def make_returns(
    seed: int,
    observations: int,
    phi: float,
    group_correlations: tuple[float, float] = (0.75, 0.75),
    innovations: str = "gaussian",
    volatility: str = "ar1",
    assets: int = 6,
) -> tuple[pd.DataFrame, np.ndarray]:
    """Create two equicorrelated groups with Gaussian/t innovations and AR(1) or clustered volatility."""
    rng = np.random.default_rng(seed)
    if assets < 4 or assets % 2:
        raise ValueError("assets must be an even number of at least four")
    group_size = assets // 2
    minimum_correlation = -1.0 / (group_size - 1)
    if any(not minimum_correlation < rho < 1.0 for rho in group_correlations):
        raise ValueError(f"group correlations must be between {minimum_correlation:.4f} and 1")
    covariance = np.eye(assets)
    covariance[:group_size, :group_size] = group_correlations[0]
    covariance[group_size:, group_size:] = group_correlations[1]
    np.fill_diagonal(covariance, 1.0)
    if innovations == "gaussian":
        shocks = rng.multivariate_normal(np.zeros(assets), covariance, size=observations)
    elif innovations == "student5":
        normal = rng.multivariate_normal(np.zeros(assets), covariance, size=observations)
        scale = np.sqrt(3.0 / rng.chisquare(5, size=observations))
        shocks = normal * scale[:, None]
    else:
        raise ValueError("innovations must be 'gaussian' or 'student5'")
    values = np.empty_like(shocks)
    values[0] = shocks[0]
    if volatility == "ar1":
        scale = np.sqrt(1.0 - phi**2)
        for t in range(1, observations):
            values[t] = phi * values[t - 1] + scale * shocks[t]
    elif volatility == "garch":
        # A common scalar GARCH(1,1) volatility factor preserves the known
        # unconditional cross-asset correlation while clustering return variance.
        omega, alpha, beta = 0.02, 0.08, 0.90
        variance = np.ones(observations)
        for t in range(1, observations):
            variance[t] = omega + alpha * np.mean(values[t - 1] ** 2) + beta * variance[t - 1]
            values[t] = np.sqrt(variance[t]) * shocks[t]
    else:
        raise ValueError("volatility must be 'ar1' or 'garch'")
    names = [f"Asset {index + 1}" for index in range(assets)]
    return pd.DataFrame(values, columns=names), covariance


def run_benchmark(
    replicates: int,
    bootstrap_replicates: int,
    observations: int,
    block_length: int,
    phi: float,
    threshold: float = 0.5,
    group_correlations: tuple[float, float] = (0.75, 0.75),
    innovations: str = "gaussian",
    volatility: str = "ar1",
    assets: int = 6,
) -> dict[str, float]:
    """Measure simultaneous coverage and supported-edge recovery."""
    true_data = make_returns(0, 1, phi, group_correlations, innovations, volatility, assets)[1]
    upper_i, upper_j = np.triu_indices(len(true_data), k=1)
    true_pairs = true_data[upper_i, upper_j]
    target_edges = np.abs(true_pairs) >= threshold
    covered_runs = 0
    recovered = 0
    missed = 0
    false_supported = 0
    true_non_edges = 0

    for seed in range(replicates):
        returns, truth = make_returns(seed + 100, observations, phi, group_correlations, innovations, volatility, assets)
        result = BlockBootstrapCorrelation.estimate(
            returns,
            threshold=threshold,
            include_negative=True,
            bootstrap_replicates=bootstrap_replicates,
            block_length=block_length,
            confidence_level=0.95,
            random_state=seed + 1000,
        )
        lower = result.lower.to_numpy()[upper_i, upper_j]
        upper = result.upper.to_numpy()[upper_i, upper_j]
        true_values = truth[upper_i, upper_j]
        valid = np.isfinite(lower) & np.isfinite(upper)
        covered_runs += int(valid.all() and np.all((lower <= true_values) & (true_values <= upper)))
        statuses = result.status.to_numpy()[upper_i, upper_j]
        supported = statuses == "supported"
        recovered += int(np.count_nonzero(supported & target_edges))
        missed += int(np.count_nonzero(~supported & target_edges))
        true_non_edges += int(np.count_nonzero(~target_edges))
        false_supported += int(np.count_nonzero(supported & ~target_edges))

    edge_total = recovered + missed
    coverage = covered_runs / replicates
    return {
        "simultaneous_interval_coverage": coverage,
        "simultaneous_coverage_monte_carlo_se": float(np.sqrt(coverage * (1.0 - coverage) / replicates)),
        "supported_edge_recall": recovered / edge_total if edge_total else float("nan"),
        "false_supported_edges_per_run": false_supported / replicates,
        "true_non_edges_per_run": true_non_edges / replicates,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replicates", type=int, default=100)
    parser.add_argument("--bootstrap-replicates", type=int, default=300)
    parser.add_argument("--observations", type=int, default=250)
    parser.add_argument("--block-length", type=int, default=5)
    parser.add_argument("--phi", type=float, default=0.25, help="AR(1) coefficient between -1 and 1")
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument(
        "--innovations",
        choices=("gaussian", "student5"),
        default="gaussian",
        help="Standardized Gaussian or variance-one multivariate Student-t innovations (5 degrees of freedom)",
    )
    parser.add_argument(
        "--volatility",
        choices=("ar1", "garch"),
        default="ar1",
        help="AR(1) returns or a common stationary GARCH(1,1) volatility factor",
    )
    parser.add_argument(
        "--assets",
        type=int,
        default=6,
        help="Even number of assets, split evenly between two correlation groups",
    )
    parser.add_argument(
        "--group-correlations",
        type=float,
        nargs=2,
        default=(0.75, 0.75),
        metavar=("RHO1", "RHO2"),
        help="Within-group correlations for the two three-asset groups",
    )
    args = parser.parse_args()
    if args.replicates < 1:
        parser.error("--replicates must be positive")
    if args.observations < BlockBootstrapCorrelation.MIN_OBSERVATIONS:
        parser.error(f"--observations must be at least {BlockBootstrapCorrelation.MIN_OBSERVATIONS}")
    if not -1 < args.phi < 1:
        parser.error("--phi must be strictly between -1 and 1")
    if not 0 <= args.threshold <= 1:
        parser.error("--threshold must be between 0 and 1")
    if args.assets < 4 or args.assets > BlockBootstrapCorrelation.MAX_ASSETS or args.assets % 2:
        parser.error(f"--assets must be an even number between 4 and {BlockBootstrapCorrelation.MAX_ASSETS}")
    minimum_group_correlation = -1.0 / (args.assets // 2 - 1)
    if any(not minimum_group_correlation < rho < 1 for rho in args.group_correlations):
        parser.error(f"For groups of {args.assets // 2}, correlations must be between {minimum_group_correlation:.4f} and 1")
    if not 1 <= args.block_length < args.observations:
        parser.error("--block-length must be positive and shorter than --observations")
    if args.bootstrap_replicates < BlockBootstrapCorrelation.MIN_REPLICATES:
        parser.error(f"--bootstrap-replicates must be at least {BlockBootstrapCorrelation.MIN_REPLICATES}")
    metrics = run_benchmark(
        args.replicates,
        args.bootstrap_replicates,
        args.observations,
        args.block_length,
        args.phi,
        args.threshold,
        tuple(args.group_correlations),
        args.innovations,
        args.volatility,
        args.assets,
    )
    print(
        f"Synthetic correlation diagnostic: windows={args.replicates}, n={args.observations}, "
        f"block={args.block_length}, phi={args.phi:.2f}, threshold={args.threshold:.2f}, "
        f"assets={args.assets}, groups={tuple(args.group_correlations)}, innovations={args.innovations}, volatility={args.volatility}"
    )
    for name, value in metrics.items():
        print(f"{name}: {value:.3f}")
    print("Interpret these metrics as a diagnostic for this simulation setup, not as general calibration evidence.")


if __name__ == "__main__":
    main()
