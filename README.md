# Criptomoedas, dólar e Ibovespa: risco comparado

Projeto de pesquisa aplicada do curso de Sistemas de Informação — Universidade Tiradentes (UNIT).

**Autor:** João Guilherme Ribeiro da Conceição  
**Orientador:** Sergio Roberto Santos Santana  
**Período estudado:** 01/01/2017 a 31/12/2025

## 1. Objetivo

Comparar o risco histórico do Bitcoin com o Ibovespa, o dólar norte-americano frente ao real e o CDI. O pipeline coleta séries públicas, padroniza datas, integra as observações disponíveis e calcula retorno acumulado, volatilidade anualizada, drawdown máximo, índice de Sharpe em relação ao CDI e correlações móveis.

O repositório implementa o protocolo descrito no artigo. **Os números não são pré-preenchidos:** eles são produzidos quando o usuário executa a coleta e o processamento. Assim, não há resultados inventados ou tabelas fictícias.

## 2. Fontes e convenções

| Série | Fonte | Identificação / transformação |
|---|---|---|
| Bitcoin | Yahoo Finance | `BTC-USD`, convertido para reais usando USD/BRL do SGS na mesma data |
| Ibovespa | Yahoo Finance | `^BVSP`, fechamento diário ajustado retornado pelo provedor |
| Dólar | Banco Central (SGS) | Série 1: dólar americano, venda, diária (R$/US$) |
| CDI | Banco Central (SGS) | Série 12: taxa diária; convertida de percentual para fator diário e capitalizada |

O Yahoo Finance é acessado pela biblioteca `yfinance`, que utiliza dados disponibilizados publicamente pelo Yahoo Finance. O BCB é consultado diretamente pela API do SGS, sem chave de API. Para tornar a coleta histórica integral de 2017–2025 executável sem credenciais pagas, este repositório operacionaliza o Bitcoin pelo ticker `BTC-USD` do Yahoo Finance, em vez do endpoint histórico da CoinGecko indicado como fonte preferencial no tema. Essa escolha deve ser registrada no artigo como decisão operacional de fonte.

**Comparabilidade:** o Bitcoin negocia continuamente, enquanto Ibovespa, câmbio e CDI seguem dias úteis/divulgação bancária. A análise principal usa a interseção de datas válidas das quatro séries. Dessa forma, fins de semana e feriados sem observação em alguma fonte não são preenchidos artificialmente com retorno zero. O retorno do Bitcoin entre duas datas comuns pode, portanto, incorporar a variação acumulada do intervalo.

**CDI:** o código interpreta a observação diária da série SGS 12 como percentual diário e calcula o fator `1 + taxa/100`. A série acumulada é normalizada junto aos demais índices. Confirme a unidade da série no SGS na data da execução e registre qualquer alteração de metodologia.

**Bitcoin em reais:** `BTC-USD × USD/BRL`. O preço em USD é convertido pela cotação de venda do dólar publicada pelo BCB. O cálculo não inclui spread, taxas de negociação, custódia ou tributos.

## 3. Métricas calculadas

- **Retorno acumulado:** produto dos fatores diários de retorno menos 1.
- **Volatilidade anualizada:** desvio-padrão dos retornos diários multiplicado por `√252`.
- **Drawdown máximo:** menor queda percentual do índice acumulado em relação ao pico anterior.
- **Sharpe vs. CDI:** média do retorno excedente diário (retorno do ativo menos CDI diário), dividida pelo desvio-padrão do excedente e anualizada por `√252`.
- **Correlação móvel:** correlação entre o retorno do Bitcoin e cada referencial em janela de 60 observações comuns.

A convenção de 252 observações é aplicada à amostra alinhada em dias úteis. Os resultados são históricos e não constituem recomendação de investimento. Correlação não demonstra causalidade nem garante proteção de carteira.

## 4. Estrutura do projeto

```text
risco-cripto-github/
├── app.py                         # painel interativo Streamlit
├── requirements.txt               # dependências
├── README.md                      # este guia
├── src/
│   ├── config.py                  # período e caminhos
│   ├── collect.py                 # coleta Yahoo Finance e BCB/SGS
│   ├── analysis.py                # tratamento, métricas e exportação
│   └── pipeline.py                # execução ponta a ponta
├── docs/
│   └── dicionario_dados.md        # descrição das variáveis
├── tests/
│   └── test_analysis.py           # testes automatizados
├── data/
│   ├── raw/                       # respostas e dados brutos (não versionados)
│   └── processed/                 # bases tratadas (não versionadas)
└── outputs/                       # tabelas e gráficos exportados (não versionados)
```

## 5. Como reproduzir a análise

### Requisitos

- Python 3.10 ou superior (recomendado 3.11 ou 3.12).
- Conexão com a internet para consultar Yahoo Finance e Banco Central.
- Git (opcional, para clonar o repositório).

### Passo 1 — obter o projeto

```bash
git clone https://github.com/SEU-USUARIO/SEU-REPOSITORIO.git
cd SEU-REPOSITORIO
```

Ou baixe o ZIP pelo GitHub e extraia a pasta.

### Passo 2 — criar ambiente virtual

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Windows (Prompt de Comando):

```bat
.venv\Scripts\activate.bat
```

Linux/macOS:

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### Passo 3 — instalar dependências

```bash
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Passo 4 — executar coleta, tratamento e análise

Na raiz do projeto:

```bash
python -m src.pipeline
```

O programa consulta as fontes, grava os dados brutos em `data/raw/`, gera as bases tratadas em `data/processed/` e salva os resultados em `outputs/`. A primeira execução pode levar alguns minutos, dependendo das fontes e da conexão.

### Passo 5 — abrir o painel interativo

```bash
streamlit run app.py
```

O Streamlit abrirá o painel no navegador. Se não abrir automaticamente, acesse o endereço local informado no terminal (normalmente `http://localhost:8501`). O botão **Atualizar dados e executar análise** refaz a coleta e os cálculos.

### Passo 6 — executar os testes

```bash
pytest -q
```

Os testes verificam a construção do índice CDI, o cálculo dos retornos, a rejeição de preços não positivos e a estrutura das métricas.

O dicionário das variáveis está em [`docs/dicionario_dados.md`](docs/dicionario_dados.md).

## 6. Arquivos de saída

| Arquivo | Conteúdo |
|---|---|
| `data/processed/precos_comuns.parquet` | Séries de preços/índices nas datas comuns |
| `data/processed/retornos_diarios.parquet` | Retornos diários alinhados |
| `outputs/metricas_risco.csv` | Retorno, volatilidade, drawdown e Sharpe por série |
| `outputs/indices_base_100.csv` | Evolução normalizada a partir de 100 |
| `outputs/retornos_diarios.csv` | Retornos usados nas métricas |
| `outputs/drawdowns.csv` | Drawdown ao longo do tempo |
| `outputs/volatilidade_movel.csv` | Volatilidade móvel anualizada |
| `outputs/correlacao_movel_bitcoin.csv` | Correlação móvel do BTC com os demais referenciais |
| `outputs/relatorio_qualidade.csv` | Verificações básicas de qualidade |

Os arquivos de dados e resultados são gerados localmente e ignorados pelo Git para evitar versionar bases grandes ou resultados desatualizados. Para compartilhar uma execução específica, anexe os CSVs relevantes a uma release ou registre a data de coleta e as versões das bibliotecas.

## 7. Limitações e cuidados

1. Yahoo Finance e CoinGecko/BCB podem revisar dados ou alterar disponibilidade. O projeto usa Yahoo Finance para BTC e Ibovespa e SGS para câmbio e CDI; essa decisão deve ser mencionada na versão final do artigo.
2. O Yahoo Finance é uma fonte de terceiros e `yfinance` não é afiliada nem endossada pelo Yahoo. Consulte os termos aplicáveis ao uso dos dados.
3. A série CDI é uma taxa de referência, não um ativo negociado com preço de mercado. O dólar é uma cotação cambial e o Ibovespa é um índice teórico; as quatro séries têm naturezas diferentes.
4. O Sharpe usa o CDI diário como referência e é sensível à convenção de frequência e ao alinhamento das datas.
5. A simulação de carteira do painel é uma combinação ponderada dos retornos observados, sem custos, impostos, slippage ou rebalanceamento. É ilustrativa, não uma estratégia executável.
6. O painel não deve ser interpretado como aconselhamento financeiro.

## 8. Relação com o artigo

O código atende ao tema 15 do documento da atividade: **“Criptomoedas, dólar e Ibovespa: risco comparado”**. Ele operacionaliza a pergunta de pesquisa sobre volatilidade e pior drawdown do Bitcoin frente ao Ibovespa, dólar e CDI, no recorte de 2017 a 2025. Após executar o pipeline, atualize a seção de resultados do artigo com os valores efetivamente produzidos, a quantidade de observações, a data de coleta e os gráficos. Não afirme conclusões antes de conferir os arquivos gerados.

## 9. Referências e documentação

- Banco Central do Brasil. Sistema Gerenciador de Séries Temporais (SGS): https://www3.bcb.gov.br/sgspub/ e API: https://api.bcb.gov.br/dados/serie/bcdata.sgs.1/dados?formato=json
- Yahoo Finance / yfinance: https://pypi.org/project/yfinance/ e https://ranaroussi.github.io/yfinance/
- B3. Ibovespa B3: https://www.b3.com.br/pt_br/market-data-e-indices/indices/indices-amplos/ibovespa-b3.htm
- CoinGecko API (fonte alternativa indicada no projeto acadêmico): https://www.coingecko.com/en/api

---

**Aviso:** este repositório é um projeto acadêmico e educacional. Os dados e resultados dependem das fontes externas e da data de execução.
