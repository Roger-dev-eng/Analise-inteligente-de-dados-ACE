from datetime import date, timedelta
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st


PASTA_TRATADA = Path(__file__).resolve().parent / "dados_streamlit"
FONTE_OLIST = "https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce"
MEIOS = {
    "credit_card": "Cartão de crédito", "debit_card": "Cartão de débito",
    "boleto": "Boleto", "voucher": "Vale", "not_defined": "Não definido",
}
CORES = ["#88462E", "#25605C", "#AF7741", "#635675"]
LOCALE_BR = alt.NumberLocale(decimal=",", thousands=".", grouping=[3], currency=["R$ ", ""])

st.set_page_config(page_title="Jhullymaison | Painel de análises", page_icon="🎁", layout="wide")


def numero(valor, casas=0):
    if pd.isna(valor):
        return "—"
    return f"{valor:,.{casas}f}".translate(str.maketrans({",": ".", ".": ","}))


def real(valor):
    return f"R$ {numero(valor, 2)}" if pd.notna(valor) else "—"


def percentual(valor):
    return f"{numero(valor * 100, 1)}%" if pd.notna(valor) else "—"


def exibir_grafico(grafico):
    st.altair_chart(
        grafico.configure(locale=alt.Locale(number=LOCALE_BR))
        .configure_view(stroke=None).configure_axis(gridColor="#EBE4DB"),
        width="stretch",
    )


def barras(dados, categoria, valor, eixo, *, ordem="-x", formato=",.0f"):
    return alt.Chart(dados).mark_bar(color=CORES[0], cornerRadiusEnd=4).encode(
        x=alt.X(f"{valor}:Q", title=eixo, axis=alt.Axis(format=formato)),
        y=alt.Y(f"{categoria}:N", title=None, sort=ordem),
        tooltip=[alt.Tooltip(f"{categoria}:N", title="Grupo"),
                 alt.Tooltip(f"{valor}:Q", title=eixo, format=formato)],
    ).properties(height=max(180, min(345, 29 * len(dados))))


@st.cache_data(show_spinner="Carregando as tabelas tratadas da Olist…")
def carregar_dados(pasta, versao):
    clientes, pedidos, itens, pagamentos, avaliacoes = (
        pd.read_parquet(pasta / f"{nome}.parquet")
        for nome in ("clientes", "pedidos", "itens", "pagamentos", "avaliacoes")
    )
    itens = itens.assign(
        preco_centavos=itens["preco_item"].mul(100).round().astype("Int64"),
        frete_centavos=itens["valor_frete_item"].mul(100).round().astype("Int64"),
    )
    totais = itens.groupby("id_pedido")[["preco_centavos", "frete_centavos"]].sum(min_count=1)
    totais = totais.div(100).rename(columns={
        "preco_centavos": "subtotal_produtos", "frete_centavos": "frete_pedido",
    })
    notas = avaliacoes.groupby("id_pedido")["nota_avaliacao"].mean().rename("nota_pedido")
    pedidos = (pedidos
        .merge(clientes, on="id_cliente_pedido", how="left", validate="many_to_one")
        .join(totais, on="id_pedido", validate="one_to_one")
        .join(notas, on="id_pedido", validate="one_to_one"))
    pedidos["dia_compra"] = pedidos["data_compra_pedido"].dt.normalize()
    pedidos["valor_total"] = pedidos["subtotal_produtos"] + pedidos["frete_pedido"]
    pedidos["frete_sobre_produtos"] = pedidos["frete_pedido"].div(
        pedidos["subtotal_produtos"].where(pedidos["subtotal_produtos"].gt(0))
    )
    pedidos["prazo_dias"] = (
        pedidos["data_entrega_cliente"] - pedidos["data_compra_pedido"]
    ).dt.total_seconds() / 86400
    entrega = pedidos["data_entrega_cliente"].dt.normalize()
    prevista = pedidos["data_prevista_entrega"].dt.normalize()
    pedidos["atrasado"] = entrega.gt(prevista).astype("boolean").where(entrega.notna() & prevista.notna())
    return pedidos, itens, pagamentos


def data_pascoa(ano):
    """Calcula a data da Páscoa no calendário gregoriano."""
    a = ano % 19
    b = ano // 100
    c = ano % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mes = (h + l - 7 * m + 114) // 31
    dia = (h + l - 7 * m + 114) % 31 + 1
    return date(ano, mes, dia)


def datas_comemorativas(ano):
    primeiro_maio = date(ano, 5, 1)
    dia_das_maes = primeiro_maio + timedelta(days=(6 - primeiro_maio.weekday()) % 7 + 7)
    primeiro_agosto = date(ano, 8, 1)
    dia_dos_pais = primeiro_agosto + timedelta(days=(6 - primeiro_agosto.weekday()) % 7 + 7)
    return {
        "Dia das Mães": dia_das_maes, "Dia dos Namorados": date(ano, 6, 12),
        "Dia dos Pais": dia_dos_pais, "Páscoa": data_pascoa(ano),
    }


def mostrar_sazonalidade(pedidos, inicio, fim):
    st.subheader("Demanda perto de datas comemorativas")
    festa = st.selectbox("Data comemorativa", list(datas_comemorativas(inicio.year)))
    janelas = []
    for ano in range(inicio.year, fim.year + 1):
        dia = datas_comemorativas(ano)[festa]
        primeiro, ultimo = dia - timedelta(days=14), dia + timedelta(days=7)
        if inicio <= primeiro and ultimo <= fim:
            dias = pd.date_range(primeiro, ultimo)
            volume = pedidos.groupby("dia_compra").size().reindex(dias, fill_value=0)
            janelas.append(pd.DataFrame({
                "dia_relativo": (dias - pd.Timestamp(dia)).days,
                "pedidos": volume.to_numpy(), "ano": str(ano),
            }))
    if not janelas:
        st.info("Os dados deste recorte não cobrem a janela completa da data comemorativa.")
        return
    dados = pd.concat(janelas, ignore_index=True)
    linha = alt.Chart(dados).mark_line(point=True).encode(
        x=alt.X("dia_relativo:Q", title="Dias em relação à data comemorativa", axis=alt.Axis(tickMinStep=1)),
        y=alt.Y("pedidos:Q", title="Pedidos entregues"),
        color=alt.Color("ano:N", title="Ano", scale=alt.Scale(range=CORES)),
        tooltip=["ano:N", "dia_relativo:Q", "pedidos:Q"],
    )
    marco = alt.Chart(pd.DataFrame({"dia_relativo": [0]})).mark_rule(
        color="#635675", strokeDash=[5, 4],
    ).encode(x="dia_relativo:Q")
    exibir_grafico((linha + marco).properties(height=245))
    st.caption("O dia 0 marca a data comemorativa. A contagem usa a data da compra e inclui janelas completas dentro do período selecionado.")


def mostrar_vendas(pedidos, inicio, fim):
    st.subheader("Como o volume de pedidos muda ao longo do tempo?")
    a, b, c = st.columns(3)
    a.metric("Pedidos entregues", numero(len(pedidos)))
    total_produtos = pedidos["subtotal_produtos"].sum(min_count=1)
    valor_exibido = f"R$ {numero(total_produtos / 1_000_000, 2)} mi" if total_produtos >= 1_000_000 else real(total_produtos)
    b.metric("Valor dos produtos", valor_exibido, help=f"Valor exato dos produtos: {real(total_produtos)}.")
    c.metric("Ticket médio com frete", real(pedidos["valor_total"].mean()))
    st.caption("O valor dos produtos exclui frete. O ticket usa pedidos com valor calculável a partir dos itens.")
    frequencia = st.radio("Agrupar por", ["Mês", "Semana"], horizontal=True)
    periodo = pedidos["dia_compra"].dt.to_period("M" if frequencia == "Mês" else "W-SUN")
    calendario = pd.period_range(inicio, fim, freq=periodo.dtype.freq)
    volume = periodo.value_counts().reindex(calendario, fill_value=0)
    evolucao = pd.DataFrame({"inicio": calendario.start_time, "pedidos": volume.to_numpy()})
    exibir_grafico(alt.Chart(evolucao).mark_line(color=CORES[1], point=True).encode(
        x=alt.X("inicio:T", title=f"Início da {frequencia.lower()}" if frequencia == "Semana" else "Mês", axis=alt.Axis(format="%m/%Y")),
        y=alt.Y("pedidos:Q", title="Pedidos entregues"),
        tooltip=[alt.Tooltip("inicio:T", title="Início do período", format="%d/%m/%Y"),
                 alt.Tooltip("pedidos:Q", title="Pedidos entregues", format=",.0f")],
    ).properties(height=265))
    st.caption("A primeira e a última semana ou mês podem cobrir apenas parte do período selecionado.")
    mostrar_sazonalidade(pedidos, inicio, fim)


def mostrar_produtos(itens):
    st.subheader("Quais categorias vendem mais?")
    indicador = st.radio("Ordenar categorias por", ["Quantidade de itens", "Valor dos produtos"], horizontal=True)
    ranking = (
        itens.assign(categoria=itens["categoria_produto"].fillna("Não informada"))
        .groupby("categoria")
        .agg(quantidade=("id_pedido", "size"), valor=("preco_centavos", "sum"))
        .reset_index()
    )
    ranking["categoria"] = ranking["categoria"].str.replace("_", " ").str.capitalize()
    ranking["valor"] = ranking["valor"].div(100)
    campo = "quantidade" if indicador == "Quantidade de itens" else "valor"
    exibir_grafico(barras(ranking.nlargest(10, campo), "categoria", campo, indicador,
                         formato=",.0f" if campo == "quantidade" else "$,.2f"))
    st.caption("O ranking usa categorias da Olist e preços dos itens, excluindo frete.")

    st.subheader("Em que faixas de preço estão os itens comprados?")
    faixas = ["Até R$ 50", "Mais de R$ 50 a R$ 100", "Mais de R$ 100 a R$ 200", "Mais de R$ 200 a R$ 500", "Acima de R$ 500"]
    grupos = pd.cut(itens["preco_item"], bins=[0, 50, 100, 200, 500, float("inf")],
                    labels=faixas, include_lowest=True)
    distribuicao = grupos.value_counts(sort=False).rename_axis("faixa").reset_index(name="itens")
    distribuicao["faixa"] = distribuicao["faixa"].astype(str)
    exibir_grafico(barras(distribuicao, "faixa", "itens", "Itens vendidos", ordem=faixas))
    st.caption("As faixas são fixas para comparar períodos. Cada item entra em uma única faixa.")


def mostrar_entregas(pedidos):
    st.subheader("Que prazos os pedidos tiveram na prática?")
    entregas = pedidos.dropna(subset=["atrasado"])
    a, b, c = st.columns(3)
    prazo = pedidos["prazo_dias"].median()
    a.metric("Prazo mediano", f"{numero(prazo, 1)} dias" if pd.notna(prazo) else "—")
    b.metric("Entregas com atraso", percentual(entregas["atrasado"].mean()))
    c.metric("Frete mediano sobre os produtos", percentual(pedidos["frete_sobre_produtos"].median()))
    st.caption(f"{numero(len(entregas))} entregas com datas real e prevista. O prazo vai da compra à entrega.")
    st.subheader("Como a nota varia com o atraso?")
    com_nota = entregas.dropna(subset=["nota_pedido"]).copy()
    if com_nota.empty:
        st.info("Neste recorte, não há pedidos com avaliação e as duas datas de entrega.")
    else:
        com_nota["pontualidade"] = com_nota["atrasado"].map({False: "No prazo", True: "Com atraso"})
        resumo = com_nota.groupby("pontualidade").agg(
            nota_media=("nota_pedido", "mean"), pedidos_avaliados=("id_pedido", "size"),
        ).reset_index()
        ordem = ["No prazo", "Com atraso"]
        exibir_grafico(alt.Chart(resumo).mark_bar(color=CORES[1], cornerRadiusEnd=4).encode(
            x=alt.X("nota_media:Q", title="Nota média (de 1 a 5)", scale=alt.Scale(domain=[0, 5])),
            y=alt.Y("pontualidade:N", title=None, sort=ordem),
            tooltip=[alt.Tooltip("pontualidade:N", title="Pontualidade"),
                     alt.Tooltip("nota_media:Q", title="Nota média", format=".2f"),
                     alt.Tooltip("pedidos_avaliados:Q", title="Pedidos com nota", format=",.0f")],
        ).properties(height=160))
        st.caption("Cada pedido contribui com a média de suas avaliações. A entrega no dia previsto conta como pontual.")

    prazos = pedidos["prazo_dias"].dropna()
    if not prazos.empty:
        st.subheader("Distribuição dos prazos de entrega")
        prazos_exibidos = prazos.loc[prazos.between(0, 100)]
        if prazos_exibidos.empty:
            st.info("Não há prazos entre 0 e 100 dias neste recorte.")
        else:
            limites = [100 * indice / 35 for indice in range(36)]
            intervalos = pd.cut(
                prazos_exibidos, bins=limites, include_lowest=True,
            ).value_counts(sort=False)
            histograma = pd.DataFrame({
                "inicio_faixa": [max(0, faixa.left) for faixa in intervalos.index],
                "fim_faixa": [faixa.right for faixa in intervalos.index],
                "pedidos": intervalos.to_numpy(),
            })
            exibir_grafico(alt.Chart(histograma).mark_bar(color=CORES[0]).encode(
                x=alt.X(
                    "inicio_faixa:Q", bin="binned", title="Dias entre compra e entrega",
                    scale=alt.Scale(domain=[0, 100]),
                ),
                x2="fim_faixa:Q", y=alt.Y("pedidos:Q", title="Pedidos"),
                tooltip=[alt.Tooltip("inicio_faixa:Q", title="Dias (início da faixa)"),
                         alt.Tooltip("fim_faixa:Q", title="Dias (fim da faixa)"),
                         alt.Tooltip("pedidos:Q", title="Pedidos", format=",.0f")],
            ).properties(height=250))
            st.caption("O gráfico exibe prazos de 0 a 100 dias; valores fora desse intervalo não são mostrados.")


def mostrar_clientes(pedidos, pagamentos):
    st.subheader("De onde vêm os pedidos e como são pagos?")
    compras = pedidos.groupby("id_cliente_unico")["id_pedido"].nunique()
    registros = pagamentos.assign(
        meio=pagamentos["tipo_pagamento"].map(MEIOS).fillna(pagamentos["tipo_pagamento"]),
    )
    parcelas = pd.to_numeric(registros["quantidade_parcelas"], errors="coerce")
    cartao = registros["tipo_pagamento"].eq("credit_card") & parcelas.ge(1)
    percentual_parcelado = percentual(parcelas[cartao].gt(1).mean()) if cartao.any() else "—"
    a, b, c, d = st.columns(4)
    a.metric("Clientes únicos", numero(len(compras)))
    b.metric("Clientes com recompra no recorte", numero(compras.gt(1).sum()))
    c.metric("Taxa de recompra no recorte", percentual(compras.gt(1).mean()))
    d.metric("Registros de crédito em 2 ou mais parcelas", percentual_parcelado)
    st.caption("Recompra significa dois ou mais pedidos entregues do mesmo cliente no período exibido.")
    geografia, meios = st.columns(2)
    with geografia:
        nivel = st.radio("Ver pedidos por", ["UF", "Cidade"], horizontal=True)
        if nivel == "Cidade":
            local = pedidos["cidade_cliente"].str.title().str.cat(pedidos["uf_cliente"], sep=" · ")
        else:
            local = pedidos["uf_cliente"]
        destinos = local.value_counts().head(10).rename_axis("destino").reset_index(name="pedidos")
        if destinos.empty:
            st.info("Sem destino registrado para este recorte.")
        else:
            exibir_grafico(
                barras(destinos, "destino", "pedidos", "Pedidos entregues").properties(height=290)
            )
    with meios:
        st.markdown("**Pedidos por meio de pagamento**")
        uso = registros.groupby("meio")["id_pedido"].nunique().reset_index(name="pedidos")
        if uso.empty:
            st.info("Sem registros de pagamento neste recorte.")
        else:
            exibir_grafico(
                barras(uso, "meio", "pedidos", "Pedidos com esse meio").properties(height=290)
            )
            st.caption("Um pedido que usou dois meios aparece uma vez em cada meio.")


st.title("Jhullymaison")
st.markdown("**Painel de vendas, catálogo e entregas**")

arquivos = sorted(PASTA_TRATADA.glob("*.parquet"))
esperados = {f"{nome}.parquet" for nome in ("clientes", "pedidos", "itens", "pagamentos", "avaliacoes")}
if not esperados.issubset({arquivo.name for arquivo in arquivos}):
    st.error("Execute a célula de exportação das tabelas tratadas no notebook para carregar o painel.")
    st.stop()
assinatura = tuple((arquivo.name, arquivo.stat().st_mtime_ns) for arquivo in arquivos)
todos_pedidos, todos_itens, todos_pagamentos = carregar_dados(PASTA_TRATADA, assinatura)
entregues = todos_pedidos.loc[todos_pedidos["status_pedido"].eq("delivered")]
minimo = entregues["dia_compra"].min().date()
maximo = entregues["dia_compra"].max().date()
anos_disponiveis = sorted(entregues["dia_compra"].dt.year.dropna().unique().astype(int))
ufs_disponiveis = sorted(entregues["uf_cliente"].dropna().unique())
campo_ano, campo_uf = st.columns(2)
with campo_ano:
    ano = st.selectbox("Ano da compra", ["Todos os anos", *anos_disponiveis])
with campo_uf:
    ufs = st.multiselect("UF do cliente", ufs_disponiveis, placeholder="Todas as UFs")
inicio, fim = minimo, maximo
if ano != "Todos os anos":
    inicio = max(minimo, date(int(ano), 1, 1))
    fim = min(maximo, date(int(ano), 12, 31))
pedidos = entregues.loc[entregues["dia_compra"].between(pd.Timestamp(inicio), pd.Timestamp(fim))]
if ufs:
    pedidos = pedidos.loc[pedidos["uf_cliente"].isin(ufs)]
if pedidos.empty:
    st.info("Nenhum pedido entregue corresponde aos filtros selecionados.")
else:
    ids = pedidos["id_pedido"]
    vendas, produtos, entrega, clientes = st.tabs([
        "Vendas e sazonalidade", "Produtos", "Entregas e satisfação", "Clientes e pagamentos",
    ])
    with vendas:
        mostrar_vendas(pedidos, inicio, fim)
    with produtos:
        mostrar_produtos(todos_itens.loc[todos_itens["id_pedido"].isin(ids)])
    with entrega:
        mostrar_entregas(pedidos)
    with clientes:
        mostrar_clientes(pedidos, todos_pagamentos.loc[todos_pagamentos["id_pedido"].isin(ids)])

with st.expander("Fonte e critérios dos indicadores"):
    st.markdown(
        f"**Fonte:** [Brazilian E-Commerce Public Dataset by Olist]({FONTE_OLIST}), licença "
        "[CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/). "
        "Painel acadêmico com os dados tratados no notebook."
    )
    st.write("Os filtros usam o ano da compra e a UF do cliente. A análise inclui pedidos entregues. "
             "O total de cada pedido é calculado somando os preços e fretes de seus itens.")
