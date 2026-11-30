# Jhullymaison — Análise Inteligente de Dados

Projeto de análise exploratória do **Brazilian E-Commerce Public Dataset by Olist**, desenvolvido para investigar vendas, catálogo, entregas, clientes e meios de pagamento. O repositório combina um notebook de análise e um dashboard interativo em **Streamlit**, com os dados preparados em arquivos Parquet para agilizar a navegação.

[Painel Streamlit](https://roger-dev-eng-analise-inteligente-de-dados-streamlit-app-pwfv5j.streamlit.app/)

## Conteúdo

- [Descrição](#descrição)
- [Objetivo](#objetivo)
- [Funcionalidades](#funcionalidades)
- [Estrutura do projeto](#estrutura-do-projeto)
- [Como executar localmente](#como-executar-localmente)
- [Como usar o dashboard](#como-usar-o-dashboard)
- [Fonte dos dados](#fonte-dos-dados)
- [Tecnologias utilizadas](#tecnologias-utilizadas)
- [Relatório](#relatório)

## Descrição

O painel apresenta uma visão geral da operação da loja **Jhullymaison** a partir dos pedidos entregues. Os filtros permitem selecionar o ano da compra e a UF do cliente. As análises são organizadas em quatro áreas:

- **Vendas:** evolução do volume de pedidos por mês ou semana, ticket médio e comportamento em torno de datas comemorativas.
- **Produtos:** categorias com maior quantidade de itens ou valor vendido e distribuição dos preços.
- **Entregas:** prazo observado, atraso em relação à data prevista, frete em relação aos produtos e relação entre atraso e avaliação.
- **Clientes:** distribuição geográfica, recompra e meios de pagamento utilizados.

## Objetivo

- Transformar os dados brutos da Olist em tabelas prontas para análise.
- Explorar o comportamento de vendas e do catálogo ao longo do tempo.
- Avaliar prazos de entrega e seus possíveis impactos nas avaliações.
- Identificar a origem dos pedidos, a recompra de clientes e os meios de pagamento.
- Disponibilizar os resultados em uma interface interativa e fácil de consultar.

## Funcionalidades

- Filtros por ano da compra e UF do cliente.
- Indicadores de pedidos, valor médio, prazos e frete.
- Gráficos interativos com Altair.
- Análise de sazonalidade em torno de datas comemorativas.
- Ranking de categorias por quantidade de itens ou valor dos produtos.
- Faixas de preço dos itens comprados.
- Comparação de avaliações médias entre pedidos pontuais e atrasados.
- Visualização dos principais destinos e meios de pagamento.
- Notebook com a análise exploratória e os dados originais em CSV.

## Estrutura do projeto

```text
Análise inteligente de dados ACE/
├── data/                              # Dados brutos da Olist em CSV
├── dados_streamlit/                   # Tabelas tratadas usadas pelo dashboard
│   ├── avaliacoes.parquet
│   ├── clientes.parquet
│   ├── itens.parquet
│   ├── pagamentos.parquet
│   └── pedidos.parquet
├── e_commerce_brasil.ipynb            # Análise exploratória
├── streamlit_app.py                   # Aplicação do dashboard
├── requirements.txt                   # Dependências Python
├── Relatorio_ACE_Jhullymaison_2026_2.docx # Relatório do projeto
└── README.md
```

## Como executar localmente

Pré-requisitos: **Python 3.10 ou superior** e `pip`.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
streamlit run streamlit_app.py
```

Depois, abra o endereço exibido pelo Streamlit, normalmente `http://localhost:8501`.

Para executar o notebook, instale também um kernel Jupyter, se necessário:

```powershell
pip install jupyter
jupyter notebook e_commerce_brasil.ipynb
```

## Como usar o dashboard

1. Escolha um ano ou mantenha **Todos os anos**.
2. Selecione uma ou mais UFs, ou deixe o filtro vazio para visualizar todas.
3. Navegue pelas abas **Vendas**, **Produtos**, **Entregas** e **Clientes**.
4. Use os controles dos gráficos para alternar agrupamentos e ordenações.

A análise considera pedidos com status `delivered`. O valor total é calculado pela soma dos preços e fretes dos itens do pedido; a entrega no dia previsto é considerada pontual.

## Fonte dos dados

Os dados são provenientes do [Brazilian E-Commerce Public Dataset by Olist no Kaggle](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce). A aplicação usa os arquivos CSV em `data/` como referência e as tabelas Parquet em `dados_streamlit/` para carregar o dashboard.

## Tecnologias utilizadas

- Python
- Pandas
- Streamlit
- Altair
- PyArrow e Parquet
- Jupyter Notebook

## Relatório

O relatório acadêmico do projeto está disponível em [`Relatorio_ACE_Jhullymaison_2026_2.docx`](Relatorio_ACE_Jhullymaison_2026_2.docx).

