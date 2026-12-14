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


def make_returns(seed: int, observations: int, phi: float) -> tuple[pd.DataFrame, np.ndarray]:
    """Create two correlated three-asset groups with stationary AR(1) returns."""
    rng = np.random.default_rng(seed)
    covariance = np.eye(6)
    covariance[:3, :3] = 0.75
    covariance[3:, 3:] = 0.75
    np.fill_diagonal(covariance, 1.0)
    innovations = rng.multivariate_normal(np.zeros(6), covariance, size=observations)
    values = np.empty_like(innovations)
    values[0] = innovations[0]
    scale = np.sqrt(1.0 - phi**2)
    for t in range(1, observations):
        values[t] = phi * values[t - 1] + scale * innovations[t]
    names = ["A", "B", "C", "D", "E", "F"]
    return pd.DataFrame(values, columns=names), covariance


def run_benchmark(replicates: int, bootstrap_replicates: int, observations: int, block_length: int, phi: float) -> dict[str, float]:
    """Measure simultaneous coverage and supported-edge recovery."""
    true_data = make_returns(0, 1, phi)[1]
    upper_i, upper_j = np.triu_indices(len(true_data), k=1)
    true_pairs = true_data[upper_i, upper_j]
    target_edges = np.abs(true_pairs) >= 0.5
    covered_runs = 0
    recovered = 0
    missed = 0
    false_supported = 0
    true_non_edges = 0

    for seed in range(replicates):
        returns, truth = make_returns(seed + 100, observations, phi)
        result = BlockBootstrapCorrelation.estimate(
            returns,
            threshold=0.5,
            include_negative=True,
            bootstrap_replicates=bootstrap_replicates,
            block_length=block_length,
            confidence_level=0.95,
            random_state=seed + 1000,
        )
        lower = result.lower.to_numpy()[upper_i, upper_j]
        upper = result.upper.to_numpy()[upper_i, upper_j]
        correlations = result.correlation.to_numpy()[upper_i, upper_j]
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
    return {
        "simultaneous_interval_coverage": covered_runs / replicates,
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
    args = parser.parse_args()
    if args.replicates < 1:
        parser.error("--replicates must be positive")
    if args.observations < BlockBootstrapCorrelation.MIN_OBSERVATIONS:
        parser.error(f"--observations must be at least {BlockBootstrapCorrelation.MIN_OBSERVATIONS}")
    if not -1 < args.phi < 1:
        parser.error("--phi must be strictly between -1 and 1")
    if not 1 <= args.block_length < args.observations:
        parser.error("--block-length must be positive and shorter than --observations")
    if args.bootstrap_replicates < BlockBootstrapCorrelation.MIN_REPLICATES:
        parser.error(f"--bootstrap-replicates must be at least {BlockBootstrapCorrelation.MIN_REPLICATES}")
    metrics = run_benchmark(args.replicates, args.bootstrap_replicates, args.observations, args.block_length, args.phi)
    print(f"Synthetic AR(1) diagnostic: windows={args.replicates}, n={args.observations}, block={args.block_length}, phi={args.phi:.2f}")
    for name, value in metrics.items():
        print(f"{name}: {value:.3f}")
    print("Interpret these metrics as a diagnostic for this simulation setup, not as general calibration evidence.")


if __name__ == "__main__":
    main()
