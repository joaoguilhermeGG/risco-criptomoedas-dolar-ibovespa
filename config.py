from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_PROCESSED = ROOT / "data" / "processed"
OUTPUTS = ROOT / "outputs"
START_DATE = "2017-01-01"
END_DATE = "2025-12-31"
# O parâmetro end do yfinance é exclusivo.
YF_END_DATE = "2026-01-01"
TRADING_DAYS = 252
ROLLING_WINDOW = 60
