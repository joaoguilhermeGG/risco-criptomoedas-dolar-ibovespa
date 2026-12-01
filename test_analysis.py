import numpy as np
import pandas as pd
import pytest

from src.analysis import build_common_prices, calculate_returns, calculate_metrics


def sample_raw():
    idx = pd.bdate_range("2020-01-01", periods=100)
    return pd.DataFrame({
        "BTC_BRL": np.linspace(100, 180, len(idx)),
        "IBOV": np.linspace(100, 120, len(idx)),
        "USD_BRL": np.linspace(4.0, 5.0, len(idx)),
        "CDI_DAILY": np.full(len(idx), 0.02),
    }, index=idx)


def test_build_common_prices_creates_cdi_index():
    prices = build_common_prices(sample_raw())
    assert list(prices.columns) == ["BTC_BRL", "IBOV", "USD_BRL", "CDI"]
    assert prices["CDI"].iloc[-1] > prices["CDI"].iloc[0]


def test_returns_are_finite_and_have_one_fewer_row():
    prices = build_common_prices(sample_raw())
    returns = calculate_returns(prices)
    assert len(returns) == len(prices) - 1
    assert np.isfinite(returns.to_numpy()).all()


def test_rejects_non_positive_prices():
    raw = sample_raw()
    raw.iloc[0, 0] = 0
    with pytest.raises(ValueError):
        build_common_prices(raw)


def test_metrics_has_expected_columns():
    prices = build_common_prices(sample_raw())
    returns = calculate_returns(prices)
    metrics = calculate_metrics(prices, returns)
    assert "volatilidade_anualizada_pct" in metrics.columns
    assert "drawdown_maximo_pct" in metrics.columns
    assert set(metrics.index) == {"BTC_BRL", "IBOV", "USD_BRL", "CDI"}
