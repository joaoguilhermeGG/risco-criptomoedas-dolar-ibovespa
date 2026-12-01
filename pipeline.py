"""Ponto de entrada para executar coleta e análise completas."""
import logging

from .collect import collect_all
from .analysis import build_outputs
from .config import START_DATE, END_DATE


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s | %(levelname)s | %(message)s")
    print(f"Coletando dados de {START_DATE} até {END_DATE}...")
    raw = collect_all(START_DATE, END_DATE)
    print("Calculando métricas e exportando resultados...")
    result = build_outputs(raw)
    print("\nMétricas de risco:")
    print(result["metrics"].round(4).to_string())
    print("\nQualidade dos dados:")
    print(result["quality"].to_string(index=False))
    print("\nArquivos gerados nas pastas data/processed e outputs/.")


if __name__ == "__main__":
    main()
