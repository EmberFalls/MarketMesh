"""Reproducible stress suite for thresholded correlation-network intervals.

This is an audit harness, not production inference. It compares:
* MarketMesh's circular moving-block max-t intervals (fixed block length),
* circular and stationary max-t intervals with Politis-White selected lengths,
* Newey-West/Bartlett HAC influence-function Bonferroni intervals,
* dependent-wild-multiplier max-T intervals for the correlation influence series,
* iid Fisher-z Bonferroni intervals, and
* the exploratory xDF translation already documented in xdf_diagnostic.py.

Politis-White block selection is ported from the algorithm documented by the
`arch` package (which cites Politis & White, 2004, and Patton et al., 2009).
For this multivariate graph application we apply the scalar selector to each
pair's correlation influence series and take the maximum selected length. This
is a conservative heuristic for choosing one joint block length; it has no
independent calibration guarantee and is itself evaluated by this suite.

Example smoke run (small counts, for code-path checks only):
    python research/benchmark_suite.py --dgps iid_gaussian ar1 student5 garch regime \\
      --observations 100 --assets 6 --methods circular_fixed circular_pw stationary_pw hac fisher \\
      --outer 30 --inner 100 --output research/benchmark_smoke.csv

For calibration claims, use at least 1,000 outer windows and report Monte Carlo
uncertainty. The full factorial design is intentionally opt-in because it is
computationally expensive.
"""

from __future__ import annotations

import argparse
import csv
from dataclasses import dataclass
from math import ceil, log10, sqrt
from pathlib import Path
from statistics import NormalDist
import sys
import time

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from research.xdf_diagnostic import xdf_intervals
from marketmesh.uncertainty import BlockBootstrapCorrelation


DGP_NAMES = ("iid_gaussian", "ar1", "student5", "garch", "regime")
METHOD_NAMES = ("circular_fixed", "circular_pw", "stationary_pw", "hac", "dwb_max", "fisher", "xdf")


@dataclass(frozen=True)
class Case:
    n: int
    assets: int
    dgp: str
    phi: float
    rule: str
    threshold: float
    rho_levels: tuple[float, ...]
    regime_shift: float
    seed: int


def truth_matrix(assets: int, rho_levels: tuple[float, ...]) -> np.ndarray:
    """Pair-block covariance cycling through configured correlation levels."""
    if assets < 6:
        raise ValueError("Use at least six assets to include below/at/above and both signs.")
    if not rho_levels:
        raise ValueError("At least one pairwise correlation level is required.")
    cov = np.eye(assets)
    for pair_index in range(assets // 2):
        rho = rho_levels[pair_index % len(rho_levels)]
        i = 2 * pair_index
        if i + 1 >= assets:
            break
        cov[i, i + 1] = cov[i + 1, i] = rho
    return cov


def rule_specific_levels(
    rule: str, assets: int, threshold: float, rho_levels: tuple[float, ...]
) -> tuple[float, ...]:
    """Ensure small families contain true edges of the rule being evaluated.

    With fewer than six pair-blocks, cycling through the default six levels
    previously selected only positive values for six assets. That left the
    negative-rule edge-recovery metrics with no true negative edges. Larger
    designs keep the full configured grid; smaller designs reorder/select
    levels so each rule gets below/at/above-threshold cases when available.
    """
    if assets >= 12 or len(rho_levels) < 6:
        return rho_levels
    pair_blocks = assets // 2
    positives = sorted((r for r in rho_levels if r >= 0), key=abs)
    negatives = sorted((r for r in rho_levels if r < 0), key=abs)
    if rule == "positive":
        ordered = positives + negatives
    elif rule == "negative":
        ordered = negatives + positives
    else:
        def pick(values: list[float], predicate) -> float | None:
            return next((value for value in values if predicate(value)), None)

        below_pos = pick(positives, lambda r: abs(r) < threshold)
        at_neg = pick(negatives, lambda r: np.isclose(abs(r), threshold))
        above_pos = pick(positives, lambda r: abs(r) > threshold)
        preferred = [r for r in (below_pos, at_neg, above_pos) if r is not None]
        ordered = preferred + [r for r in (*positives, *negatives) if r not in preferred]
    return tuple(ordered[:pair_blocks])


def _covariance_for_regime(assets: int, rho_levels: tuple[float, ...], shift: float, regime: int) -> np.ndarray:
    cov = np.eye(assets)
    direction = 1.0 if regime == 0 else -1.0
    for pair_index in range(assets // 2):
        rho = rho_levels[pair_index % len(rho_levels)]
        i = 2 * pair_index
        if i + 1 >= assets:
            break
        adjusted = float(np.clip(rho + direction * shift, -0.95, 0.95))
        cov[i, i + 1] = cov[i + 1, i] = adjusted
    return cov


def generate(case: Case, seed: int) -> tuple[np.ndarray, np.ndarray]:
    """Generate aligned multivariate returns and the target pooled correlation."""
    rng = np.random.default_rng(seed)
    n, p = case.n, case.assets
    truth = truth_matrix(p, case.rho_levels)

    if case.dgp == "regime":
        # Equal-length covariance regimes make the pooled target the average of
        # the two unit-variance covariance matrices (n is required even).
        if n % 2:
            raise ValueError("Regime cases require an even observation count.")
        raw = np.empty((n, p))
        for regime, sl in enumerate((slice(0, n // 2), slice(n // 2, n))):
            cov = _covariance_for_regime(p, case.rho_levels, case.regime_shift, regime)
            raw[sl] = rng.multivariate_normal(np.zeros(p), cov, size=n // 2)
        return raw, truth

    if case.dgp in {"iid_gaussian", "ar1", "garch"}:
        shocks = rng.multivariate_normal(np.zeros(p), truth, size=n)
    elif case.dgp == "student5":
        normal = rng.multivariate_normal(np.zeros(p), truth, size=n)
        scale = np.sqrt(3.0 / rng.chisquare(5, size=n))
        shocks = normal * scale[:, None]
    else:
        raise ValueError(f"Unknown DGP: {case.dgp}")

    if case.dgp == "ar1":
        values = np.empty_like(shocks)
        values[0] = shocks[0]
        innovation_scale = sqrt(1.0 - case.phi**2)
        for t in range(1, n):
            values[t] = case.phi * values[t - 1] + innovation_scale * shocks[t]
        return values, truth

    if case.dgp == "garch":
        # A common volatility factor keeps the unconditional correlation target
        # while producing clustered squared returns.
        values = np.empty_like(shocks)
        variance = 1.0
        values[0] = shocks[0]
        for t in range(1, n):
            variance = 0.02 + 0.08 * np.mean(values[t - 1] ** 2) + 0.90 * variance
            values[t] = sqrt(variance) * shocks[t]
        return values, truth

    return shocks, truth


def pair_correlations(x: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    corr = np.corrcoef(x, rowvar=False)
    i, j = np.triu_indices(x.shape[1], 1)
    return i, j, corr[i, j]


def _influence_series(x: np.ndarray, i: np.ndarray, j: np.ndarray, rho: np.ndarray) -> np.ndarray:
    centered = x - x.mean(axis=0)
    scale = np.sqrt(np.mean(centered**2, axis=0))
    z = centered / np.maximum(scale, np.finfo(float).eps)
    return z[:, i] * z[:, j] - 0.5 * rho[None, :] * (z[:, i] ** 2 + z[:, j] ** 2)


def _politis_white_lengths(series: np.ndarray) -> tuple[float, float]:
    """Politis-White/Patton (stationary, circular) lengths for one series."""
    x = np.asarray(series, dtype=float)
    n = x.size
    eps = x - x.mean()
    b_max = min(3.0 * sqrt(n), n / 3.0)
    kn = max(5, int(log10(n)))
    m_max = int(ceil(sqrt(n))) + kn
    cv = 2.0 * sqrt(log10(n) / n)
    acv = np.zeros(m_max + 1)
    abs_acorr = np.zeros(m_max + 1)
    opt_m: int | None = None
    for lag in range(m_max + 1):
        # Match arch.bootstrap.base._single_optimal_block's lag conventions:
        # the cross-product uses n-lag terms, while its significance-band
        # denominator uses n-lag-1 terms (the implementation's documented
        # autocorrelation convention).
        left, right = eps[lag:], eps[: n - lag]
        cross = float(np.dot(left, right))
        acv[lag] = cross / n
        denom_left, denom_right = eps[lag + 1 :], eps[: -(lag + 1)]
        denominator = sqrt(float(np.dot(denom_left, denom_left) * np.dot(denom_right, denom_right)))
        abs_acorr[lag] = abs(cross) / denominator if denominator > 0 else 0.0
        if lag >= kn and opt_m is None and np.all(abs_acorr[lag - kn : lag] < cv):
            opt_m = lag - kn
    m = min(2 * max(opt_m, 1) if opt_m is not None else m_max, m_max)
    g = 0.0
    long_run_variance = acv[0]
    for lag in range(1, m + 1):
        lam = 1.0 if lag / m <= 0.5 else 2.0 * (1.0 - lag / m)
        g += 2.0 * lam * lag * acv[lag]
        long_run_variance += 2.0 * lam * acv[lag]
    d_cb = (4.0 / 3.0) * long_run_variance**2
    if d_cb <= np.finfo(float).tiny:
        return 1.0, 1.0
    b_sb = ((2.0 * g**2) / (2.0 * long_run_variance**2)) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
    b_cb = ((2.0 * g**2) / d_cb) ** (1.0 / 3.0) * n ** (1.0 / 3.0)
    return float(np.clip(b_sb, 1.0, b_max)), float(np.clip(b_cb, 1.0, b_max))


def selected_pair_block_lengths(x: np.ndarray, i: np.ndarray, j: np.ndarray, rho: np.ndarray) -> tuple[int, int]:
    influence = _influence_series(x, i, j, rho)
    # Taking the maximum creates a single joint length that does not discard
    # the longest pairwise dependence diagnostic in this family.
    selected = [_politis_white_lengths(influence[:, k]) for k in range(influence.shape[1])]
    stationary = max(pair_lengths[0] for pair_lengths in selected)
    circular = max(pair_lengths[1] for pair_lengths in selected)
    return (
        int(np.clip(round(stationary), 1, x.shape[0] - 1)),
        int(np.clip(round(circular), 1, x.shape[0] - 1)),
    )


def bootstrap_bands(
    x: np.ndarray, alpha: float, reps: int, block: int, seed: int, scheme: str
) -> tuple[np.ndarray, np.ndarray, int]:
    """Joint bootstrap max-t bands for every unordered correlation pair."""
    rng = np.random.default_rng(seed)
    n, p = x.shape
    i, j, observed = pair_correlations(x)
    draws = np.empty((reps, len(i)), dtype=float)
    batch_size = max(1, min(128, 1_000_000 // (n * p), reps))
    for start in range(0, reps, batch_size):
        size = min(batch_size, reps - start)
        if scheme == "circular":
            number = ceil(n / block)
            starts = rng.integers(0, n, size=(size, number))
            idx = ((starts[:, :, None] + np.arange(block)[None, None, :]) % n).reshape(size, -1)[:, :n]
        else:
            restart = rng.random((size, n)) < (1.0 / block)
            starts = rng.integers(0, n, size=(size, n))
            idx = np.empty((size, n), dtype=int)
            idx[:, 0] = starts[:, 0]
            for t in range(1, n):
                idx[:, t] = np.where(restart[:, t], starts[:, t], (idx[:, t - 1] + 1) % n)
        samples = x[idx]
        centered = samples - samples.mean(axis=1, keepdims=True)
        norm = np.sqrt(np.sum(centered**2, axis=1))
        numerator = np.sum(centered[:, :, i] * centered[:, :, j], axis=1)
        denominator = norm[:, i] * norm[:, j]
        with np.errstate(divide="ignore", invalid="ignore"):
            draws[start : start + size] = numerator / denominator
    se = draws.std(axis=0, ddof=1)
    valid = np.isfinite(se) & (se > np.finfo(float).eps)
    if not valid.any():
        return np.full_like(observed, np.nan), np.full_like(observed, np.nan), block
    t = np.abs((draws[:, valid] - observed[valid]) / se[valid])
    critical = float(np.quantile(np.max(t, axis=1), 1.0 - alpha, method="higher"))
    return np.clip(observed - critical * se, -1.0, 1.0), np.clip(observed + critical * se, -1.0, 1.0), block


def hac_bands(x: np.ndarray, alpha: float, bandwidth: int) -> tuple[np.ndarray, np.ndarray]:
    i, j, rho = pair_correlations(x)
    psi = _influence_series(x, i, j, rho)
    psi -= psi.mean(axis=0, keepdims=True)
    n, m = psi.shape
    lrv = np.sum(psi * psi, axis=0) / n
    for lag in range(1, min(bandwidth, n - 1) + 1):
        weight = 1.0 - lag / (bandwidth + 1.0)
        gamma = np.sum(psi[lag:] * psi[:-lag], axis=0) / n
        lrv += 2.0 * weight * gamma
    se = np.sqrt(np.maximum(lrv, 0.0) / n)
    critical = NormalDist().inv_cdf(1.0 - alpha / (2.0 * m))
    return np.clip(rho - critical * se, -1.0, 1.0), np.clip(rho + critical * se, -1.0, 1.0)


def dependent_wild_max_bands(
    x: np.ndarray, alpha: float, reps: int, bandwidth: int, seed: int
) -> tuple[np.ndarray, np.ndarray]:
    """Influence-function max-T bands using Bartlett dependent multipliers.

    The multiplier sequence is a moving average of iid standard normal draws,
    giving Bartlett autocorrelation through ``bandwidth - 1``.
    This is a research comparator based on the dependent wild bootstrap, not a
    validated production interval method.
    """
    i, j, rho = pair_correlations(x)
    psi = _influence_series(x, i, j, rho)
    psi -= psi.mean(axis=0, keepdims=True)
    n, m = psi.shape
    bandwidth = max(1, min(int(bandwidth), n))

    # Bartlett HAC estimate of the long-run covariance. Its diagonal supplies
    # the pointwise standard errors; max-T calibration uses dependent weights.
    omega = psi.T @ psi / n
    for lag in range(1, bandwidth):
        weight = 1.0 - lag / bandwidth
        gamma = psi[lag:].T @ psi[:-lag] / n
        omega += weight * (gamma + gamma.T)
    asymptotic_sd = np.sqrt(np.maximum(np.diag(omega), 0.0))
    se = asymptotic_sd / sqrt(n)
    valid = np.isfinite(se) & (se > np.finfo(float).eps)
    if not valid.any():
        return np.full_like(rho, np.nan), np.full_like(rho, np.nan)

    rng = np.random.default_rng(seed)
    batch_size = max(1, min(256, 1_000_000 // n, reps))
    maxima = np.empty(reps, dtype=float)
    for start in range(0, reps, batch_size):
        size = min(batch_size, reps - start)
        white = rng.standard_normal((size, n + bandwidth - 1))
        cumulative = np.concatenate((np.zeros((size, 1)), np.cumsum(white, axis=1)), axis=1)
        multipliers = (
            cumulative[:, bandwidth:] - cumulative[:, :-bandwidth]
        ) / sqrt(bandwidth)
        # This sum estimates sqrt(n) times the correlation error. Standardize
        # by the long-run SD (without another 1/sqrt(n) factor); the final
        # confidence-band width uses the usual raw-scale SE above.
        errors = multipliers @ psi / sqrt(n)
        standardized = np.abs(errors[:, valid] / asymptotic_sd[valid])
        maxima[start:start + size] = np.max(standardized, axis=1)
    critical = float(np.quantile(maxima, 1.0 - alpha, method="higher"))
    return np.clip(rho - critical * se, -1.0, 1.0), np.clip(rho + critical * se, -1.0, 1.0)


def fisher_bands(x: np.ndarray, alpha: float) -> tuple[np.ndarray, np.ndarray]:
    """Classical iid bivariate-normal Fisher-z with Bonferroni family control."""
    i, j, rho = pair_correlations(x)
    m = len(i)
    critical = NormalDist().inv_cdf(1.0 - alpha / (2.0 * m))
    z = np.arctanh(np.clip(rho, -1 + 1e-10, 1 - 1e-10))
    margin = critical / sqrt(max(x.shape[0] - 3, 1))
    return np.tanh(z - margin), np.tanh(z + margin)


def graph_components(n: int, edges: np.ndarray) -> int:
    parent = list(range(n))

    def find(v: int) -> int:
        while parent[v] != v:
            parent[v] = parent[parent[v]]
            v = parent[v]
        return v

    for i, j in np.argwhere(edges):
        ri, rj = find(int(i)), find(int(j))
        if ri != rj:
            parent[ri] = rj
    return len({find(v) for v in range(n)})


def evaluate_bands(
    lower: np.ndarray, upper: np.ndarray, truth: np.ndarray, threshold: float, rule: str, n_assets: int
) -> dict[str, float]:
    i, j = np.triu_indices(n_assets, 1)
    lo, hi, target = lower, upper, truth[i, j]
    covered = (lo <= target) & (target <= hi)
    if rule == "positive":
        true_edge = target >= threshold
        supported = lo >= threshold
    elif rule == "negative":
        true_edge = target <= -threshold
        supported = hi <= -threshold
    else:
        true_edge = np.abs(target) >= threshold
        supported = (lo >= threshold) | (hi <= -threshold)
    nonedge = ~true_edge
    tp = int(np.count_nonzero(supported & true_edge))
    fn = int(np.count_nonzero(~supported & true_edge))
    fp = int(np.count_nonzero(supported & nonedge))
    true_graph = np.zeros((n_assets, n_assets), dtype=bool)
    predicted_graph = np.zeros_like(true_graph)
    true_graph[i, j] = true_graph[j, i] = true_edge
    predicted_graph[i, j] = predicted_graph[j, i] = supported
    return {
        "simultaneous_coverage": float(bool(np.all(covered))),
        "marginal_coverage": float(np.mean(covered)),
        "false_supported_rate": fp / max(int(np.count_nonzero(nonedge)), 1),
        "missed_edge_rate": fn / max(int(np.count_nonzero(true_edge)), 1),
        "edge_count_abs_error": float(abs(int(supported.sum() // 2) - int(true_edge.sum() // 2))),
        "component_count_abs_error": float(abs(graph_components(n_assets, predicted_graph) - graph_components(n_assets, true_graph))),
        "mean_width": float(np.mean(hi - lo)),
        "true_edges": float(np.count_nonzero(true_edge)),
        "supported_edges": float(tp),
    }


def _method_bands(method: str, x: np.ndarray, case: Case, outer_seed: int, inner: int, fixed_block: int, alpha: float):
    i, j, rho = pair_correlations(x)
    if method == "circular_fixed":
        labels = [f"asset_{k}" for k in range(x.shape[1])]
        result = BlockBootstrapCorrelation.estimate(
            pd.DataFrame(x, columns=labels), threshold=case.threshold,
            include_negative=(case.rule != "positive"), bootstrap_replicates=inner,
            block_length=fixed_block, confidence_level=1.0 - alpha, random_state=outer_seed + 1,
        )
        lower = result.lower.to_numpy()[i, j]
        upper = result.upper.to_numpy()[i, j]
        return lower, upper, fixed_block
    if method == "circular_pw":
        _, length = selected_pair_block_lengths(x, i, j, rho)
        lo, hi, _ = bootstrap_bands(x, alpha, inner, length, outer_seed + 1, "circular")
        return lo, hi, length
    if method == "stationary_pw":
        length, _ = selected_pair_block_lengths(x, i, j, rho)
        lo, hi, _ = bootstrap_bands(x, alpha, inner, length, outer_seed + 1, "stationary")
        return lo, hi, length
    if method == "hac":
        bandwidth = max(1, int(round(x.shape[0] ** (1.0 / 3.0))))
        lo, hi = hac_bands(x, alpha, bandwidth)
        return lo, hi, bandwidth
    if method == "dwb_max":
        bandwidth = max(1, int(round(x.shape[0] ** (1.0 / 3.0))))
        lo, hi = dependent_wild_max_bands(x, alpha, inner, bandwidth, outer_seed + 1)
        return lo, hi, bandwidth
    if method == "fisher":
        lo, hi = fisher_bands(x, alpha)
        return lo, hi, 0
    if method == "xdf":
        _, _, _, lo, hi = xdf_intervals(x, alpha=alpha, truncation="none")
        return lo, hi, 0
    raise ValueError(f"Unknown method {method}")


def run_case(case: Case, methods: tuple[str, ...], outer: int, inner: int, fixed_block: int, alpha: float) -> list[dict[str, float | int | str]]:
    truth = truth_matrix(case.assets, case.rho_levels)
    # Regime truth is the equally weighted pooled correlation matrix by design.
    if case.dgp == "regime":
        truth = 0.5 * (_covariance_for_regime(case.assets, case.rho_levels, case.regime_shift, 0)
                       + _covariance_for_regime(case.assets, case.rho_levels, case.regime_shift, 1))
    rows = []
    for method in methods:
        records: list[dict[str, float]] = []
        durations = []
        selected_lengths = []
        for rep in range(outer):
            seed = case.seed + rep * 1009
            x, _ = generate(case, seed)
            start = time.perf_counter()
            lower, upper, block_used = _method_bands(method, x, case, seed, inner, fixed_block, alpha)
            durations.append(time.perf_counter() - start)
            selected_lengths.append(block_used)
            records.append(evaluate_bands(lower, upper, truth, case.threshold, case.rule, case.assets))
        values = {key: float(np.mean([r[key] for r in records])) for key in records[0]}
        coverage = values["simultaneous_coverage"]
        values["simultaneous_coverage_mcse"] = sqrt(coverage * (1 - coverage) / outer)
        marginal = values["marginal_coverage"]
        # Pair outcomes within one window are dependent, so estimate MCSE across
        # outer windows of pairwise coverage fractions, not by treating pairs
        # as independent Bernoulli trials.
        values["marginal_coverage_mcse"] = float(np.std([r["marginal_coverage"] for r in records], ddof=1) / sqrt(outer)) if outer > 1 else float("nan")
        values["simultaneous_coverage_mc95_low"] = max(0.0, coverage - 1.96 * values["simultaneous_coverage_mcse"])
        values["simultaneous_coverage_mc95_high"] = min(1.0, coverage + 1.96 * values["simultaneous_coverage_mcse"])
        values["marginal_coverage_mc95_low"] = max(0.0, marginal - 1.96 * values["marginal_coverage_mcse"])
        values["marginal_coverage_mc95_high"] = min(1.0, marginal + 1.96 * values["marginal_coverage_mcse"])
        values["runtime_seconds_per_window"] = float(np.mean(durations))
        values["selected_block_length_mean"] = float(np.mean(selected_lengths)) if method in {"circular_fixed", "circular_pw", "stationary_pw"} else float("nan")
        values["hac_bandwidth_mean"] = float(np.mean(selected_lengths)) if method in {"hac", "dwb_max"} else float("nan")
        rows.append({
            "dgp": case.dgp, "n": case.n, "assets": case.assets, "pairs": case.assets * (case.assets - 1) // 2,
            "phi": case.phi, "rule": case.rule, "threshold": case.threshold,
            "rho_levels": ";".join(f"{value:.6g}" for value in case.rho_levels),
            "regime_shift": case.regime_shift, "base_seed": case.seed, "method": method,
            "outer": outer, "inner": inner, **values,
        })
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dgps", nargs="+", choices=DGP_NAMES, default=["iid_gaussian"])
    parser.add_argument("--observations", nargs="+", type=int, default=[100, 250, 500, 1000])
    parser.add_argument("--assets", nargs="+", type=int, default=[6, 10, 20])
    parser.add_argument("--phis", nargs="+", type=float, default=[0.0, 0.3, 0.6])
    parser.add_argument("--rules", nargs="+", choices=("positive", "negative", "absolute"), default=["positive", "negative", "absolute"])
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--rho-levels", nargs="+", type=float, default=[0.45, 0.5, 0.55, -0.45, -0.5, -0.55])
    parser.add_argument("--regime-shift", type=float, default=0.15)
    parser.add_argument("--methods", nargs="+", choices=METHOD_NAMES, default=list(METHOD_NAMES[:-1]))
    parser.add_argument("--outer", type=int, default=1000)
    parser.add_argument("--inner", type=int, default=500)
    parser.add_argument("--fixed-block", type=int, default=5)
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--seed", type=int, default=20261214)
    parser.add_argument("--output", type=Path, default=ROOT / "research" / "benchmark_results.csv")
    parser.add_argument("--smoke", action="store_true", help="Use a compact non-inferential design for code-path checks")
    args = parser.parse_args()
    if args.smoke:
        args.observations, args.assets, args.phis = [100], [6], [0.3]
        args.dgps = ["iid_gaussian", "ar1", "student5", "garch", "regime"]
        args.methods = ["circular_fixed", "circular_pw", "stationary_pw", "hac", "dwb_max", "fisher"]
        args.rules, args.outer, args.inner = ["positive", "negative", "absolute"], 30, 100
    if any(n < 100 or n % 2 for n in args.observations):
        parser.error("observations must be even integers >= 100 (regime DGP uses two equal halves)")
    if any(p < 6 or p % 2 for p in args.assets):
        parser.error("asset counts must be even integers >= 6")
    if any(not -1 < phi < 1 for phi in args.phis):
        parser.error("AR(1) coefficients must lie strictly between -1 and 1")
    if args.outer < 1 or args.inner < 100:
        parser.error("outer must be positive and inner at least 100")
    if not 0 < args.threshold < 1 or not 0 < args.alpha < 1:
        parser.error("threshold and alpha must be strictly between zero and one")
    if any(not -0.95 < r < 0.95 for r in args.rho_levels):
        parser.error("rho levels must be between -0.95 and 0.95")
    if args.fixed_block < 1:
        parser.error("fixed block length must be positive")

    all_rows = []
    for dgp in args.dgps:
        for n in args.observations:
            for assets in args.assets:
                for phi in (args.phis if dgp == "ar1" else [0.0]):
                    for rule in args.rules:
                        levels = rule_specific_levels(rule, assets, args.threshold, tuple(args.rho_levels))
                        case = Case(n, assets, dgp, phi, rule, args.threshold, levels, args.regime_shift, args.seed)
                        block = min(args.fixed_block, n - 1)
                        print(f"Running dgp={dgp} n={n} assets={assets} pairs={assets*(assets-1)//2} phi={phi} rule={rule}", flush=True)
                        all_rows.extend(run_case(case, tuple(args.methods), args.outer, args.inner, block, args.alpha))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(all_rows[0])
    with args.output.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"Wrote {len(all_rows)} method-case rows to {args.output}")
    print("Coverage claims require the full prespecified design, 1,000+ outer windows, independent code review, and explicit MC intervals.")


if __name__ == "__main__":
    main()
