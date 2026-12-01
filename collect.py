"""Coleta dados históricos do Yahoo Finance e do SGS/ Banco Central."""
from __future__ import annotations

import json
import logging
from datetime import datetime
from pathlib import Path

import pandas as pd
import requests
import yfinance as yf

from .config import DATA_RAW, START_DATE, YF_END_DATE

LOGGER = logging.getLogger(__name__)
BCB_URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{code}/dados"


def _save_json(payload, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as file:
        json.dump(payload, file, ensure_ascii=False, indent=2)


def fetch_yahoo(ticker: str, name: str, start: str = START_DATE,
                end: str = YF_END_DATE) -> pd.Series:
    """Baixa fechamento diário ajustado e devolve série indexada por data."""
    LOGGER.info("Baixando %s (%s) do Yahoo Finance", name, ticker)
    frame = yf.download(
        ticker, start=start, end=end, interval="1d", auto_adjust=True,
        progress=False, threads=False, multi_level_index=False,
    )
    if frame is None or frame.empty:
        raise RuntimeError(f"Nenhum dado retornado para {ticker}. Verifique a conexão/fonte.")
    close_col = "Close"
    if close_col not in frame.columns:
        raise RuntimeError(f"Coluna Close não encontrada para {ticker}: {list(frame.columns)}")
    series = pd.to_numeric(frame[close_col], errors="coerce").dropna()
    series.index = pd.to_datetime(series.index).tz_localize(None).normalize()
    series = series[~series.index.duplicated(keep="last")].sort_index()
    series.name = name
    raw_path = DATA_RAW / f"yahoo_{name.lower()}_{datetime.now():%Y%m%d_%H%M%S}.csv"
    raw_path.parent.mkdir(parents=True, exist_ok=True)
    series.rename("close").to_csv(raw_path, index_label="date")
    return series


def fetch_bcb_sgs(code: int, name: str, start: str = START_DATE,
                  end: str = "2025-12-31") -> pd.Series:
    """Consulta uma série diária do SGS. Datas são enviadas no padrão brasileiro."""
    params = {
        "formato": "json",
        "dataInicial": pd.Timestamp(start).strftime("%d/%m/%Y"),
        "dataFinal": pd.Timestamp(end).strftime("%d/%m/%Y"),
    }
    url = BCB_URL.format(code=code)
    LOGGER.info("Consultando SGS %s (%s)", code, name)
    response = requests.get(url, params=params, timeout=60)
    response.raise_for_status()
    try:
        payload = response.json()
    except ValueError as exc:
        raise RuntimeError(f"Resposta não JSON do SGS para a série {code}.") from exc
    if not isinstance(payload, list) or not payload:
        raise RuntimeError(f"A série SGS {code} ({name}) retornou vazia.")
    _save_json(payload, DATA_RAW / f"sgs_{code}_{name.lower()}.json")
    frame = pd.DataFrame(payload)
    frame["data"] = pd.to_datetime(frame["data"], dayfirst=True, errors="coerce")
    frame["valor"] = pd.to_numeric(frame["valor"].astype(str).str.replace(",", "."), errors="coerce")
    frame = frame.dropna(subset=["data", "valor"]).drop_duplicates("data").set_index("data").sort_index()
    series = frame["valor"]
    series.name = name
    return series


def collect_all(start: str = START_DATE, end: str = "2025-12-31") -> pd.DataFrame:
    """Obtém BTC/USD e IBOV no Yahoo; USD/BRL e CDI no SGS."""
    # yfinance usa data final exclusiva.
    yf_end = (pd.Timestamp(end) + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
    btc_usd = fetch_yahoo("BTC-USD", "BTC_USD", start, yf_end)
    ibov = fetch_yahoo("^BVSP", "IBOV", start, yf_end)
    usd_brl = fetch_bcb_sgs(1, "USD_BRL", start, end)
    cdi = fetch_bcb_sgs(12, "CDI_DAILY", start, end)

    # O BTC é convertido para reais pela cotação de venda USD/BRL do mesmo dia.
    # A união interna posterior usa apenas datas com observação válida nas quatro fontes.
    prices = pd.concat([btc_usd, ibov, usd_brl, cdi], axis=1).sort_index()
    prices["BTC_BRL"] = prices["BTC_USD"] * prices["USD_BRL"]
    prices = prices[["BTC_BRL", "IBOV", "USD_BRL", "CDI_DAILY"]]
    prices = prices.loc[pd.Timestamp(start):pd.Timestamp(end)]
    prices.to_csv(DATA_RAW / "coleta_integrada_inicial.csv", index_label="date")
    return prices
