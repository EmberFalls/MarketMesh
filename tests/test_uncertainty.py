import numpy as np
import pandas as pd
import pytest

from marketmesh.uncertainty import BlockBootstrapCorrelation


def test_classifier_marks_supported_uncertain_and_below_threshold_pairs():
    labels = ["A", "B", "C", "D"]
    correlation = pd.DataFrame(np.eye(4), index=labels, columns=labels)
    lower = correlation.copy()
    upper = correlation.copy()
    for left, right, estimate, lo, hi in [
        ("A", "B", 0.80, 0.70, 0.90),
        ("A", "C", 0.55, 0.40, 0.70),
        ("B", "C", 0.20, 0.05, 0.35),
    ]:
        correlation.loc[left, right] = correlation.loc[right, left] = estimate
        lower.loc[left, right] = lower.loc[right, left] = lo
        upper.loc[left, right] = upper.loc[right, left] = hi
    result = BlockBootstrapCorrelation.classify(correlation, lower, upper, 0.60)
    assert result.loc["A", "B"] == "supported"
    assert result.loc["A", "C"] == "uncertain"
    assert result.loc["B", "C"] == "below threshold"
    assert result.loc["A", "D"] == "below threshold"


def test_classifier_supports_negative_threshold_edges_and_undefined_values():
    labels = ["A", "B", "C"]
    correlation = pd.DataFrame([[1.0, -0.8, 0.0], [-0.8, 1.0, np.nan], [0.0, np.nan, 1.0]], index=labels, columns=labels)
    lower = pd.DataFrame([[1.0, -0.9, -0.1], [-0.9, 1.0, np.nan], [-0.1, np.nan, 1.0]], index=labels, columns=labels)
    upper = pd.DataFrame([[1.0, -0.7, 0.1], [-0.7, 1.0, np.nan], [0.1, np.nan, 1.0]], index=labels, columns=labels)
    status = BlockBootstrapCorrelation.classify(correlation, lower, upper, 0.6, include_negative=True)
    assert status.loc["A", "B"] == "supported"
    assert status.loc["A", "C"] == "below threshold"
    assert status.loc["B", "C"] == "undefined"


def test_joint_block_bootstrap_is_reproducible_and_keeps_isolated_vertices():
    rng = np.random.default_rng(41)
    shared = rng.normal(size=240)
    returns = pd.DataFrame({
        "A": shared + rng.normal(scale=0.25, size=240),
        "B": shared + rng.normal(scale=0.25, size=240),
        "C": rng.normal(size=240),
    })
    kwargs = dict(threshold=0.50, bootstrap_replicates=120, block_length=5, random_state=19)
    first = BlockBootstrapCorrelation.estimate(returns, **kwargs)
    second = BlockBootstrapCorrelation.estimate(returns, **kwargs)
    pd.testing.assert_frame_equal(first.lower, second.lower)
    pd.testing.assert_frame_equal(first.upper, second.upper)
    certain, possible = first.graphs()
    assert list(certain.nodes) == list(returns.columns)
    assert list(possible.nodes) == list(returns.columns)
    assert set(certain.edges).issubset(set(possible.edges))
    assert first.observations == len(returns)
    assert first.lower.loc["A", "B"] <= first.correlation.loc["A", "B"] <= first.upper.loc["A", "B"]


def test_constant_series_is_undefined_and_not_added_to_graph():
    rng = np.random.default_rng(5)
    returns = pd.DataFrame({"A": rng.normal(size=100), "B": rng.normal(size=100), "flat": np.ones(100)})
    result = BlockBootstrapCorrelation.estimate(returns, bootstrap_replicates=100, block_length=4)
    assert result.status.loc["A", "flat"] == "undefined"
    certain, possible = result.graphs()
    assert "flat" in certain.nodes
    assert "flat" in possible.nodes
    assert not certain.has_edge("A", "flat")
    assert not possible.has_edge("A", "flat")


@pytest.mark.parametrize("kwargs, message", [
    ({"bootstrap_replicates": 99}, "at least 100"),
    ({"block_length": 0}, "positive integer"),
    ({"block_length": 20}, "shorter than"),
    ({"confidence_level": 1.0}, "less than 1"),
    ({"threshold": 1.1}, "between 0 and 1"),
])
def test_estimator_rejects_invalid_controls(kwargs, message):
    returns = pd.DataFrame(np.random.default_rng(3).normal(size=(20, 2)), columns=["A", "B"])
    with pytest.raises(ValueError, match=message):
        BlockBootstrapCorrelation.estimate(returns, **kwargs)


def test_estimator_rejects_small_nonfinite_duplicate_and_oversized_inputs():
    with pytest.raises(ValueError, match="At least 20"):
        BlockBootstrapCorrelation.estimate(pd.DataFrame(np.ones((19, 2)), columns=["A", "B"]))
    nonfinite = pd.DataFrame(np.ones((30, 2)), columns=["A", "B"])
    nonfinite.iloc[0, 0] = np.nan
    with pytest.raises(ValueError, match="finite"):
        BlockBootstrapCorrelation.estimate(nonfinite)
    duplicate = pd.DataFrame(np.ones((30, 2)), columns=["A", "A"])
    with pytest.raises(ValueError, match="unique"):
        BlockBootstrapCorrelation.estimate(duplicate)
    oversized = pd.DataFrame(np.ones((30, BlockBootstrapCorrelation.MAX_ASSETS + 1)))
    with pytest.raises(ValueError, match="at most 100"):
        BlockBootstrapCorrelation.estimate(oversized)


def test_edge_table_has_each_unordered_pair_once():
    rng = np.random.default_rng(22)
    data = pd.DataFrame(rng.normal(size=(60, 3)), columns=["A", "B", "C"])
    result = BlockBootstrapCorrelation.estimate(data, bootstrap_replicates=100, block_length=3)
    table = result.edge_table()
    assert len(table) == 3
    assert set(table["Status"]).issubset({"supported", "uncertain", "below threshold", "undefined"})
