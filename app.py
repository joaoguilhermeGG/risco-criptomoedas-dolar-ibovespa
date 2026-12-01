"""Painel interativo para explorar os resultados da pesquisa."""
from pathlib import Path
import sys
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from src.config import OUTPUTS, DATA_PROCESSED
from src.collect import collect_all
from src.analysis import build_outputs

st.set_page_config(page_title="Risco comparado: BTC, dólar, Ibovespa e CDI", page_icon="📊", layout="wide")
st.title("Risco comparado: Bitcoin, dólar, Ibovespa e CDI")
st.caption("Pesquisa acadêmica — período de 2017 a 2025 | Dados públicos | Resultados calculados pelo pipeline")

if st.button("Atualizar dados e executar análise", type="primary"):
    with st.spinner("Coletando dados nas fontes públicas e calculando métricas..."):
        try:
            raw = collect_all()
            build_outputs(raw)
            st.success("Análise atualizada. Os arquivos também foram salvos no projeto.")
        except Exception as exc:
            st.error(f"Não foi possível atualizar os dados: {exc}")

metrics_path = OUTPUTS / "metricas_risco.csv"
prices_path = DATA_PROCESSED / "precos_comuns.parquet"
if not metrics_path.exists() or not prices_path.exists():
    st.info("Execute primeiro `python -m src.pipeline` ou clique em 'Atualizar dados e executar análise'.")
    st.stop()

metrics = pd.read_csv(metrics_path, index_col=0)
prices = pd.read_parquet(prices_path)
prices.index = pd.to_datetime(prices.index)
returns = prices.pct_change(fill_method=None).dropna()
normalized = prices / prices.iloc[0] * 100

labels = {"BTC_BRL": "Bitcoin (R$)", "IBOV": "Ibovespa", "USD_BRL": "Dólar (USD/BRL)", "CDI": "CDI"}
selected = st.multiselect("Séries exibidas", list(labels), default=list(labels), format_func=lambda x: labels[x])
if not selected:
    st.warning("Selecione ao menos uma série.")
    st.stop()

st.subheader("Métricas de risco")
st.dataframe(metrics.style.format({
    "retorno_acumulado_pct": "{:.2f}%",
    "volatilidade_anualizada_pct": "{:.2f}%",
    "drawdown_maximo_pct": "{:.2f}%",
    "sharpe_vs_cdi": "{:.3f}",
}), use_container_width=True)

c1, c2 = st.columns(2)
with c1:
    st.subheader("Evolução — base 100")
    fig = px.line(normalized[selected], labels={"value": "Índice (base 100)", "index": "Data", "variable": "Série"}, title="Desempenho acumulado normalizado")
    st.plotly_chart(fig, use_container_width=True)
with c2:
    st.subheader("Drawdown")
    wealth = (1 + returns[selected]).cumprod()
    dd = wealth / wealth.cummax() - 1
    fig = px.line(dd * 100, labels={"value": "Drawdown (%)", "index": "Data", "variable": "Série"}, title="Quedas em relação ao pico anterior")
    st.plotly_chart(fig, use_container_width=True)

st.subheader("Simulação de carteira")
st.caption("Simulação histórica simples, sem custos, impostos, rebalanceamento ou slippage. Pesos somam 100%.")
weights = {}
cols = st.columns(len(selected))
remaining = 100.0
for i, asset in enumerate(selected):
    default = 100.0 / len(selected)
    with cols[i]:
        weights[asset] = st.number_input(labels[asset], min_value=0.0, max_value=100.0, value=round(default, 2), step=1.0, key=f"weight_{asset}")
total = sum(weights.values())
if not np.isclose(total, 100.0, atol=0.05):
    st.warning(f"A soma dos pesos está em {total:.2f}%. Ajuste para 100%.")
else:
    w = pd.Series(weights)
    portfolio_returns = returns[selected].mul(w / 100.0).sum(axis=1)
    portfolio_wealth = (1 + portfolio_returns).cumprod() * 100
    portfolio_vol = portfolio_returns.std() * np.sqrt(252) * 100
    portfolio_dd = (portfolio_wealth / portfolio_wealth.cummax() - 1).min() * 100
    m1, m2, m3 = st.columns(3)
    m1.metric("Retorno acumulado", f"{(portfolio_wealth.iloc[-1] / 100 - 1) * 100:.2f}%")
    m2.metric("Volatilidade anualizada", f"{portfolio_vol:.2f}%")
    m3.metric("Drawdown máximo", f"{portfolio_dd:.2f}%")
    st.plotly_chart(px.line(portfolio_wealth, title="Evolução simulada da carteira (base 100)", labels={"value": "Valor do índice", "index": "Data"}), use_container_width=True)

st.subheader("Matriz de correlação")
st.plotly_chart(px.imshow(returns[selected].corr(), text_auto=".2f", aspect="auto", title="Correlação dos retornos diários"), use_container_width=True)
st.caption("A correlação mede associação linear, não causalidade nem proteção garantida. Resultados dependem das fontes e da janela escolhida.")
