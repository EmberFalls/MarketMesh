import math

import pytest

from server import portfolio_analysis


def sample_payload():
    return {
        "dataset": "extended",
        "stocks": ["AXISBANK", "HCLTECH", "HDFCBANK", "ICICIBANK", "INFY"],
        "start": "2024-01-01",
        "end": "2026-01-01",
        "weights": {"AXISBANK": 2, "HCLTECH": 2, "HDFCBANK": 1, "ICICIBANK": 1, "INFY": 1},
        "riskFreeRate": 0.02,
    }


def test_portfolio_analysis_normalizes_weights_and_returns_comparison_metrics():
    result = portfolio_analysis(sample_payload())

    assert result["stocks"] == sample_payload()["stocks"]
    assert result["observations"] > 100
    assert math.isclose(sum(result["weights"].values()), 1.0)
    assert math.isclose(result["weights"]["AXISBANK"], 2 / 7)
    for portfolio in (result["portfolio"], result["equalWeight"]):
        for key in ("cumulativeReturn", "annualizedReturn", "annualizedVolatility", "maximumDrawdown", "dailyVaR95", "dailyCVaR95"):
            assert math.isfinite(portfolio[key])
    assert len(result["assetCorrelations"]) == len(result["stocks"])
    assert "do not predict future returns" in result["warning"]


def test_portfolio_analysis_rejects_negative_weights():
    payload = sample_payload()
    payload["weights"]["AXISBANK"] = -1

    with pytest.raises(ValueError, match="Weights must be nonnegative"):
        portfolio_analysis(payload)


def test_portfolio_analysis_rejects_invalid_risk_free_rate():
    payload = sample_payload()
    payload["riskFreeRate"] = 0.5

    with pytest.raises(ValueError, match="risk-free assumption"):
        portfolio_analysis(payload)
