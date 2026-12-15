"""Dependence-aware uncertainty estimates for thresholded correlation graphs.

The intervals produced here are an exploratory moving-block bootstrap
approximation. They are not guaranteed to be calibrated for every financial
return process and should be validated for the data and window being studied.
"""

from __future__ import annotations

from dataclasses import dataclass
import math
import warnings

import networkx as nx
import numpy as np
import pandas as pd


@dataclass(frozen=True)
class CorrelationUncertaintyResult:
    """Observed correlations, simultaneous intervals, and threshold status."""

    correlation: pd.DataFrame
    lower: pd.DataFrame
    upper: pd.DataFrame
    status: pd.DataFrame
    observations: int
    bootstrap_replicates: int
    block_length: int
    confidence_level: float
    simultaneous_critical_value: float

    def edge_table(self) -> pd.DataFrame:
        """Return one row per unordered pair, sorted by absolute correlation."""
        rows = []
        symbols = list(self.correlation.columns)
        for i, left in enumerate(symbols):
            for right in symbols[i + 1 :]:
                rows.append({
                    "Company A": left,
                    "Company B": right,
                    "Correlation": self.correlation.loc[left, right],
                    "Lower bound": self.lower.loc[left, right],
                    "Upper bound": self.upper.loc[left, right],
                    "Status": self.status.loc[left, right],
                })
        table = pd.DataFrame(rows)
        if table.empty:
            return table
        return table.sort_values("Correlation", key=lambda values: values.abs(), ascending=False, na_position="last").reset_index(drop=True)

    def graphs(self) -> tuple[nx.Graph, nx.Graph]:
        """Return (supported-edge graph, supported-or-uncertain graph)."""
        certain = nx.Graph()
        possible = nx.Graph()
        symbols = list(self.correlation.columns)
        certain.add_nodes_from(symbols)
        possible.add_nodes_from(symbols)
        for i, left in enumerate(symbols):
            for right in symbols[i + 1 :]:
                status = self.status.loc[left, right]
                if status not in {"supported", "uncertain"}:
                    continue
                attrs = {
                    "weight": float(self.correlation.loc[left, right]),
                    "lower": float(self.lower.loc[left, right]),
                    "upper": float(self.upper.loc[left, right]),
                    "status": status,
                }
                possible.add_edge(left, right, **attrs)
                if status == "supported":
                    certain.add_edge(left, right, **attrs)
        return certain, possible


class BlockBootstrapCorrelation:
    """Estimate simultaneous correlation bands from joint circular blocks."""

    MIN_OBSERVATIONS = 20
    MAX_ASSETS = 100
    MIN_REPLICATES = 100

    @staticmethod
    def classify(
        correlation: pd.DataFrame,
        lower: pd.DataFrame,
        upper: pd.DataFrame,
        threshold: float,
        include_negative: bool = False,
    ) -> pd.DataFrame:
        """Classify each pair using interval overlap with the edge rule."""
        if not 0 <= threshold <= 1:
            raise ValueError("The correlation threshold must be between 0 and 1.")
        if not correlation.index.equals(correlation.columns) or not lower.index.equals(correlation.index) or not upper.index.equals(correlation.index):
            raise ValueError("Correlation and interval matrices must use matching row and column labels.")
        labels = list(correlation.columns)
        if list(lower.columns) != labels or list(upper.columns) != labels:
            raise ValueError("Correlation and interval matrices must use matching row and column labels.")
        status = pd.DataFrame("self", index=labels, columns=labels, dtype=object)
        for i, left in enumerate(labels):
            for right in labels[i + 1 :]:
                estimate = correlation.loc[left, right]
                lo, hi = lower.loc[left, right], upper.loc[left, right]
                if not np.isfinite([estimate, lo, hi]).all():
                    label = "undefined"
                elif include_negative:
                    confirmed = lo >= threshold or hi <= -threshold
                    possible = hi >= threshold or lo <= -threshold
                    label = "supported" if confirmed else "uncertain" if possible else "below threshold"
                else:
                    label = "supported" if lo >= threshold else "uncertain" if hi >= threshold else "below threshold"
                status.loc[left, right] = label
                status.loc[right, left] = label
        return status

    @classmethod
    def estimate(
        cls,
        returns: pd.DataFrame,
        threshold: float = 0.5,
        include_negative: bool = False,
        bootstrap_replicates: int = 300,
        block_length: int = 5,
        confidence_level: float = 0.95,
        random_state: int | None = 0,
    ) -> CorrelationUncertaintyResult:
        """Estimate correlation bands by joint moving-block resampling.

        Resampling whole date rows keeps same-day cross-asset dependence. The
        circular block scheme retains short-range temporal structure while
        allowing every position in the observed window to begin a block.
        """
        if not isinstance(returns, pd.DataFrame) or returns.shape[1] < 2:
            raise ValueError("Provide a DataFrame with at least two return series.")
        if not returns.columns.is_unique:
            raise ValueError("Return-series column names must be unique.")
        if returns.shape[1] > cls.MAX_ASSETS:
            raise ValueError(f"Select at most {cls.MAX_ASSETS} assets for this bootstrap analysis.")
        if not 0 <= threshold <= 1:
            raise ValueError("The correlation threshold must be between 0 and 1.")
        if not isinstance(bootstrap_replicates, (int, np.integer)) or bootstrap_replicates < cls.MIN_REPLICATES:
            raise ValueError(f"Use at least {cls.MIN_REPLICATES} bootstrap replicates.")
        if not isinstance(block_length, (int, np.integer)) or block_length < 1:
            raise ValueError("Block length must be a positive integer.")
        if not 0 < confidence_level < 1:
            raise ValueError("Confidence level must be greater than 0 and less than 1.")

        try:
            values = returns.to_numpy(dtype=float, copy=True)
        except (TypeError, ValueError) as exc:
            raise ValueError("All return-series values must be numeric.") from exc
        if not np.isfinite(values).all():
            raise ValueError("Returns must contain only finite, aligned observations.")
        n_observations, n_assets = values.shape
        if n_observations < cls.MIN_OBSERVATIONS:
            raise ValueError(f"At least {cls.MIN_OBSERVATIONS} return observations are required.")
        if block_length >= n_observations:
            raise ValueError("Block length must be shorter than the observation window.")

        with warnings.catch_warnings():
            warnings.simplefilter("ignore", RuntimeWarning)
            observed_matrix = np.corrcoef(values, rowvar=False)
        labels = list(returns.columns)
        observed = pd.DataFrame(observed_matrix, index=labels, columns=labels)
        upper_i, upper_j = np.triu_indices(n_assets, k=1)
        observed_pairs = observed_matrix[upper_i, upper_j]
        n_pairs = len(upper_i)
        bootstrap_pairs = np.full((bootstrap_replicates, n_pairs), np.nan, dtype=np.float32)
        rng = np.random.default_rng(random_state)
        blocks_per_sample = math.ceil(n_observations / block_length)
        offsets = np.arange(block_length)

        for replicate in range(bootstrap_replicates):
            starts = rng.integers(0, n_observations, size=blocks_per_sample)
            indices = ((starts[:, None] + offsets[None, :]) % n_observations).reshape(-1)[:n_observations]
            sample = values[indices, :]
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                sample_corr = np.corrcoef(sample, rowvar=False)
            bootstrap_pairs[replicate] = sample_corr[upper_i, upper_j]

        finite_boot = np.isfinite(bootstrap_pairs)
        counts = finite_boot.sum(axis=0)
        standard_errors = np.full(n_pairs, np.nan, dtype=float)
        for pair_index in range(n_pairs):
            pair_values = bootstrap_pairs[finite_boot[:, pair_index], pair_index]
            if pair_values.size >= 2:
                standard_errors[pair_index] = pair_values.std(ddof=1)

        valid = np.isfinite(observed_pairs) & (counts >= max(2, bootstrap_replicates // 2))
        positive_se = valid & np.isfinite(standard_errors) & (standard_errors > np.finfo(float).eps)
        standardized = np.zeros_like(bootstrap_pairs, dtype=float)
        standardized[:, positive_se] = np.abs(
            (bootstrap_pairs[:, positive_se] - observed_pairs[positive_se]) / standard_errors[positive_se]
        )
        if positive_se.any():
            standardized[~finite_boot] = np.nan
            with warnings.catch_warnings():
                warnings.simplefilter("ignore", RuntimeWarning)
                max_statistics = np.nanmax(standardized[:, positive_se], axis=1)
            max_statistics = max_statistics[np.isfinite(max_statistics)]
            if max_statistics.size < max(2, bootstrap_replicates // 2):
                raise ValueError("Too many bootstrap samples were degenerate to estimate the simultaneous band.")
            critical = float(np.quantile(max_statistics, confidence_level, method="higher"))
        else:
            critical = 0.0

        lower_pairs = np.full(n_pairs, np.nan, dtype=float)
        upper_pairs = np.full(n_pairs, np.nan, dtype=float)
        valid_interval = valid & (positive_se | (standard_errors == 0))
        lower_pairs[valid_interval] = np.clip(
            observed_pairs[valid_interval] - critical * standard_errors[valid_interval], -1.0, 1.0
        )
        upper_pairs[valid_interval] = np.clip(
            observed_pairs[valid_interval] + critical * standard_errors[valid_interval], -1.0, 1.0
        )

        lower_matrix = np.full((n_assets, n_assets), np.nan, dtype=float)
        upper_matrix = np.full((n_assets, n_assets), np.nan, dtype=float)
        lower_matrix[upper_i, upper_j] = lower_pairs
        lower_matrix[upper_j, upper_i] = lower_pairs
        upper_matrix[upper_i, upper_j] = upper_pairs
        upper_matrix[upper_j, upper_i] = upper_pairs
        np.fill_diagonal(lower_matrix, 1.0)
        np.fill_diagonal(upper_matrix, 1.0)
        lower = pd.DataFrame(lower_matrix, index=labels, columns=labels)
        upper = pd.DataFrame(upper_matrix, index=labels, columns=labels)
        status = cls.classify(observed, lower, upper, threshold, include_negative)
        return CorrelationUncertaintyResult(
            correlation=observed,
            lower=lower,
            upper=upper,
            status=status,
            observations=n_observations,
            bootstrap_replicates=bootstrap_replicates,
            block_length=block_length,
            confidence_level=confidence_level,
            simultaneous_critical_value=critical,
        )
