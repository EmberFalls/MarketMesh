"""Small correlation-threshold graph geometry helpers."""

from __future__ import annotations

import math

import numpy as np


def path_correlation_bound(threshold: float, length: int) -> dict:
    """Return the sharp PSD-implied endpoint correlation bound for a path."""
    threshold = float(threshold)
    if isinstance(length, bool) or int(length) != float(length):
        raise ValueError("Path length must be a whole number of edges.")
    length = int(length)
    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be between 0 and 1.")
    if not 1 <= length <= 20:
        raise ValueError("Path length must be between 1 and 20 edges.")
    angle = math.acos(threshold)
    endpoint_bound = math.cos(min(length * angle, math.pi))
    return {
        "threshold": threshold,
        "length": length,
        "edgeAngleDegrees": math.degrees(angle),
        "endpointLowerBound": endpoint_bound,
        "guaranteedAtThreshold": endpoint_bound >= threshold - 1e-12,
        "formula": "cos(min(L arccos(tau), pi))",
    }


def _project_psd(matrix: np.ndarray) -> np.ndarray:
    eigenvalues, eigenvectors = np.linalg.eigh((matrix + matrix.T) / 2)
    return (eigenvectors * np.maximum(eigenvalues, 0.0)) @ eigenvectors.T


def _dykstra_feasible(n: int, edge_mask: np.ndarray, threshold: float, margin: float,
                      max_iterations: int = 1200, tolerance: float = 2e-7):
    """Find a PSD, unit-diagonal witness by alternating convex projections.

    A positive returned margin is a numerical witness. Failure to converge is
    reported as indeterminate, never as a proof of infeasibility.
    """
    lower = np.where(edge_mask, threshold + margin, -1.0)
    upper = np.where(edge_mask, 1.0, threshold - margin)
    x = np.eye(n, dtype=float)
    corrections = [np.zeros_like(x) for _ in range(3)]
    for iteration in range(1, max_iterations + 1):
        previous = x.copy()
        y = x + corrections[0]
        projected = _project_psd(y)
        corrections[0] = y - projected
        x = projected

        y = x + corrections[1]
        projected = y.copy()
        np.fill_diagonal(projected, 1.0)
        corrections[1] = y - projected
        x = projected

        y = x + corrections[2]
        projected = y.copy()
        for i in range(n):
            for j in range(i + 1, n):
                value = float(np.clip(y[i, j], lower[i, j], upper[i, j]))
                projected[i, j] = projected[j, i] = value
        corrections[2] = y - projected
        x = projected

        off_diag = ~np.eye(n, dtype=bool)
        edge_violations = np.maximum(0.0, lower[edge_mask] - x[edge_mask])
        nonedge_violations = np.maximum(0.0, x[off_diag & ~edge_mask] - upper[off_diag & ~edge_mask])
        min_eigenvalue = float(np.linalg.eigvalsh((x + x.T) / 2).min())
        residual = max(float(edge_violations.max(initial=0)), float(nonedge_violations.max(initial=0)),
                       max(0.0, -min_eigenvalue), float(np.max(np.abs(np.diag(x) - 1))))
        if residual <= tolerance and np.max(np.abs(x - previous)) <= 1e-5:
            return True, x, iteration, residual
    return False, x, max_iterations, residual


def realize_threshold_graph(nodes: list[str], edges: list[list[str]], threshold: float) -> dict:
    """Search a small graph's maximum strict edge/nonedge threshold margin."""
    threshold = float(threshold)
    if not 0 <= threshold <= 1:
        raise ValueError("Threshold must be between 0 and 1.")
    if not 3 <= len(nodes) <= 10 or len(set(nodes)) != len(nodes):
        raise ValueError("Choose 3–10 distinct vertices.")
    index = {node: i for i, node in enumerate(nodes)}
    mask = np.zeros((len(nodes), len(nodes)), dtype=bool)
    for pair in edges:
        if len(pair) != 2 or pair[0] not in index or pair[1] not in index or pair[0] == pair[1]:
            raise ValueError("Every edge must join two different selected vertices.")
        i, j = index[pair[0]], index[pair[1]]
        mask[i, j] = mask[j, i] = True

    max_margin = min(threshold + 1.0, 1.0 - threshold)
    low, high, best = 0.0, max_margin, None
    total_iterations = 0
    for _ in range(14):
        candidate = (low + high) / 2
        feasible, witness, iterations, residual = _dykstra_feasible(len(nodes), mask, threshold, candidate)
        total_iterations += iterations
        if feasible:
            low, best = candidate, (witness, residual)
        else:
            high = candidate
    if best is None:
        zero_feasible, witness, iterations, residual = _dykstra_feasible(len(nodes), mask, threshold, 0.0)
        total_iterations += iterations
        if not zero_feasible:
            return {"status": "indeterminate", "message": "The numerical projection did not converge. Try fewer vertices."}
        best = (witness, residual)
        low = 0.0
    matrix, residual = best
    status = "witness found" if low > 5e-6 and residual <= 2e-7 else "boundary / inconclusive"
    return {
        "status": status,
        "margin": float(low),
        "marginInterpretation": "Approximate lower bound on the maximum strict separation margin, found by bisection.",
        "residual": float(residual),
        "tolerance": 2e-7,
        "iterations": total_iterations,
        "nodes": nodes,
        "matrix": [[round(float(value), 10) for value in row] for row in matrix],
        "interpretation": "A positive margin gives a numerical correlation-matrix witness, up to the displayed solver tolerance. The matrix has dimension at most the number of vertices. A zero margin or failure to converge does not prove that no realization exists.",
    }
