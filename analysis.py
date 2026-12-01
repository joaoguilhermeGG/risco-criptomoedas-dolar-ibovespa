"""Transformação, métricas de risco, validação e exportação."""
from __future__ import annotations

import logging
import numpy as np
import pandas as pd

from .config import DATA_PROCESSED, OUTPUTS, ROLLING_WINDOW, TRADING_DAYS

LOGGER = logging.getLogger(__name__)
ASSETS = ["BTC_BRL", "IBOV", "USD_BRL", "CDI"]


def build_common_prices(raw: pd.DataFrame) -> pd.DataFrame:
    """Cria CDI acumulado e alinha as quatro séries em datas comuns.

    A série SGS 12 é tratada como taxa percentual diária: 0,05 significa 0,05%.
    Não são criados retornos zero para dias sem cotação.
    """
    required = {"BTC_BRL", "IBOV", "USD_BRL", "CDI_DAILY"}
    missing = required.difference(raw.columns)
    if missing:
        raise ValueError(f"Colunas ausentes na base bruta: {sorted(missing)}")
    data = raw.copy()
    data.index = pd.to_datetime(data.index).tz_localize(None).normalize()
    data = data[~data.index.duplicated(keep="last")].sort_index()
    for col in ["BTC_BRL", "IBOV", "USD_BRL"]:
        data[col] = pd.to_numeric(data[col], errors="coerce")
    cdi_daily = pd.to_numeric(data["CDI_DAILY"], errors="coerce") / 100.0
    data["CDI"] = (1.0 + cdi_daily).cumprod() * 100.0
    data = data[["BTC_BRL", "IBOV", "USD_BRL", "CDI"]]
    data = data.replace([np.inf, -np.inf], np.nan)
    data = data.dropna(subset=ASSETS)
    if data.empty:
        raise ValueError("Não há datas comuns válidas entre as quatro séries.")
    if (data[ASSETS] <= 0).any().any():
        raise ValueError("Foram encontrados preços/índices não positivos.")
    return data


def calculate_returns(prices: pd.DataFrame) -> pd.DataFrame:
    returns = prices[ASSETS].pct_change(fill_method=None).dropna(how="any")
    returns = returns.replace([np.inf, -np.inf], np.nan).dropna()
    return returns


def calculate_metrics(prices: pd.DataFrame, returns: pd.DataFrame,
                      annualization: int = TRADING_DAYS) -> pd.DataFrame:
    rows = []
    cdi_returns = returns["CDI"]
    for asset in ASSETS:
        series = returns[asset]
        wealth = (1.0 + series).cumprod()
        running_peak = wealth.cummax()
        drawdown = wealth / running_peak - 1.0
        excess = series - cdi_returns
        std = series.std(ddof=1)
        excess_std = excess.std(ddof=1)
        rows.append({
            "ativo": asset,
            "observacoes": int(series.count()),
            "retorno_acumulado_pct": float((wealth.iloc[-1] - 1.0) * 100.0),
            "volatilidade_anualizada_pct": float(std * np.sqrt(annualization) * 100.0),
            "drawdown_maximo_pct": float(drawdown.min() * 100.0),
            "sharpe_vs_cdi": float((excess.mean() / excess_std) * np.sqrt(annualization)) if excess_std and np.isfinite(excess_std) else np.nan,
        })
    return pd.DataFrame(rows).set_index("ativo")


def build_outputs(raw: pd.DataFrame, rolling_window: int = ROLLING_WINDOW):
    prices = build_common_prices(raw)
    returns = calculate_returns(prices)
    if len(returns) < rolling_window:
        raise ValueError(f"Amostra insuficiente: {len(returns)} retornos para janela de {rolling_window} dias.")
    # Normaliza cada série no primeiro dia comum (base 100).
    normalized = prices / prices.iloc[0] * 100.0
    metrics = calculate_metrics(prices, returns)
    drawdowns = (1.0 + returns).cumprod().div((1.0 + returns).cumprod().cummax()).sub(1.0)
    rolling_vol = returns.rolling(rolling_window).std() * np.sqrt(TRADING_DAYS) * 100.0
    rolling_corr = returns["BTC_BRL"].rolling(rolling_window).corr(returns[["IBOV", "USD_BRL", "CDI"]])
    rolling_corr.columns = ["BTC_IBOV", "BTC_USD_BRL", "BTC_CDI"]

    DATA_PROCESSED.mkdir(parents=True, exist_ok=True)
    OUTPUTS.mkdir(parents=True, exist_ok=True)
    prices.to_parquet(DATA_PROCESSED / "precos_comuns.parquet")
    returns.to_parquet(DATA_PROCESSED / "retornos_diarios.parquet")
    normalized.to_csv(OUTPUTS / "indices_base_100.csv", index_label="date")
    metrics.to_csv(OUTPUTS / "metricas_risco.csv")
    returns.to_csv(OUTPUTS / "retornos_diarios.csv", index_label="date")
    drawdowns.to_csv(OUTPUTS / "drawdowns.csv", index_label="date")
    rolling_vol.to_csv(OUTPUTS / "volatilidade_movel.csv", index_label="date")
    rolling_corr.to_csv(OUTPUTS / "correlacao_movel_bitcoin.csv", index_label="date")
    quality = quality_report(raw, prices, returns)
    quality.to_csv(OUTPUTS / "relatorio_qualidade.csv", index=False)
    return {"prices": prices, "returns": returns, "normalized": normalized,
            "metrics": metrics, "drawdowns": drawdowns,
            "rolling_vol": rolling_vol, "rolling_corr": rolling_corr,
            "quality": quality}


def quality_report(raw: pd.DataFrame, prices: pd.DataFrame, returns: pd.DataFrame) -> pd.DataFrame:
    checks = [
        ("base bruta não vazia", not raw.empty, f"{len(raw)} linhas"),
        ("datas únicas na base tratada", prices.index.is_unique, f"{prices.index.nunique()} datas"),
        ("preços/índices positivos", bool((prices[ASSETS] > 0).all().all()), "BTC, IBOV, USD/BRL e CDI"),
        ("sem valores infinitos nos retornos", bool(np.isfinite(returns.to_numpy()).all()), f"{len(returns)} retornos"),
        ("período dentro do recorte", bool(prices.index.min() >= pd.Timestamp("2017-01-01") and prices.index.max() <= pd.Timestamp("2025-12-31")), f"{prices.index.min().date()} a {prices.index.max().date()}"),
        ("datas comuns entre séries", bool(len(prices) > 1), f"{len(prices)} observações comuns"),
    ]
    return pd.DataFrame(checks, columns=["teste", "aprovado", "detalhe"])
