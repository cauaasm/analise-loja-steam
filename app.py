import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import numpy as np
import os
import json

# ─────────────────────────────────────────────
# CONFIGURAÇÕES DA PÁGINA
# ─────────────────────────────────────────────
st.set_page_config(layout="wide", page_title="Steam Dashboard", page_icon="🎮")

# ─────────────────────────────────────────────
# SISTEMA DE INTERNACIONALIZAÇÃO (i18n)
# ─────────────────────────────────────────────
@st.cache_data
def carregar_traducao(lang: str) -> dict:
    """Carrega o arquivo JSON de tradução para o idioma selecionado."""
    diretorio_atual = os.path.dirname(os.path.abspath(__file__))
    caminho = os.path.join(diretorio_atual, 'locales', f'{lang}.json')
    with open(caminho, 'r', encoding='utf-8') as f:
        return json.load(f)

def t(chave: str) -> str:
    """Atalho para acessar a tradução de uma chave."""
    return st.session_state.traducao.get(chave, chave)

# Inicializa idioma no session_state (padrão: português)
if 'lang' not in st.session_state:
    st.session_state.lang = 'pt'

# Carrega as traduções
st.session_state.traducao = carregar_traducao(st.session_state.lang)

# ─────────────────────────────────────────────
# CONSTANTES
# ─────────────────────────────────────────────
# R3: Chaves sempre em inglês (padrão do CSV/scraper).
# A busca de jogos agora usa df_raw, então o emoji é resolvido
# antes da tradução — sem necessidade de mapear PT e EN aqui.
EMOJIS_STATUS = {
    'Overwhelmingly Positive': '🏆',
    'Very Positive':           '🤩',
    'Positive':                '😁',
    'Mostly Positive':         '🙂',
    'Mixed':                   '😐',
    'Mostly Negative':         '🙁',
    'Negative':                '😡',
    'Very Negative':           '🤬',
    'Overwhelmingly Negative': '☠️',
}

# Sentimentos originais do scraper (sempre em inglês no CSV).
# O mapeamento para exibição é construído dinamicamente a partir dos JSONs
# — sem hardcode aqui. Veja: aplicar_traducao_sentimentos()
SENTIMENTOS_EN = [
    'Overwhelmingly Positive', 'Very Positive', 'Positive', 'Mostly Positive',
    'Mixed', 'Mostly Negative', 'Negative', 'Very Negative', 'Overwhelmingly Negative',
]

# ─────────────────────────────────────────────
# CARREGAR E PREPARAR DADOS
# ─────────────────────────────────────────────
@st.cache_data
def carregar_dados() -> pd.DataFrame:
    """Carrega o dataset e cria colunas auxiliares (faixa de preço, score)."""
    diretorio_atual = os.path.dirname(os.path.abspath(__file__))
    caminho_arquivo = os.path.join(diretorio_atual, 'data', 'steam_dataset_final.csv')

    try:
        df = pd.read_csv(caminho_arquivo)
    except FileNotFoundError:
        st.error("❌ Arquivo CSV não encontrado na pasta 'data'. Rode o scraper.py primeiro.")
        st.stop()

    # Cria colunas de faixa de preço (rótulos fixos, a tradução é aplicada depois)
    bins   = [0, 1, 30, 80, 150, float('inf')]
    labels = ['free', '1-30', '30-80', '80-150', '150+']
    df['faixa_key'] = pd.cut(df['preco'], bins=bins, labels=labels, include_lowest=True)

    # Score de custo-benefício (só para jogos pagos)
    df['score_cb'] = np.nan
    mask_pagos = df['preco'] > 0
    df.loc[mask_pagos, 'score_cb'] = (
        df.loc[mask_pagos, 'aprovacao_pct'] / df.loc[mask_pagos, 'preco'] * 10
    ).round(2)

    return df

df_raw = carregar_dados()

@st.cache_data
def aplicar_traducao_sentimentos(df: pd.DataFrame, lang: str) -> pd.DataFrame:
    """
    Traduz a coluna 'sentimento' do inglês (padrão do CSV/scraper) para o
    idioma ativo. O parâmetro lang é usado como chave de cache — quando o
    idioma muda, o Streamlit recalcula; caso contrário, retorna do cache.
    P1: @st.cache_data evita recriar o DataFrame a cada rerun desnecessariamente.
    """
    df = df.copy()
    def en_para_chave_json(s: str) -> str:
        return 'sentiment_' + s.lower().replace(' ', '_')

    traducao_atual = carregar_traducao(lang)
    mapa = {s: traducao_atual.get(en_para_chave_json(s), s) for s in SENTIMENTOS_EN}
    df['sentimento'] = df['sentimento'].replace(mapa)
    return df

def label_faixa(key: str) -> str:
    """Converte a chave de faixa para o rótulo traduzido."""
    mapa = {
        'free':  t('price_range_free'),
        '1-30':  t('price_range_1'),
        '30-80': t('price_range_2'),
        '80-150':t('price_range_3'),
        '150+':  t('price_range_4'),
    }
    return mapa.get(key, key)

df = aplicar_traducao_sentimentos(df_raw, st.session_state.lang)

# ─────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.header(t('sidebar_title'))

    # ── Idioma ──────────────────────────────
    st.subheader(t('sidebar_language'))
    col_flag1, col_flag2 = st.columns(2)
    with col_flag1:
        if st.button("🇧🇷 Português", use_container_width=True,
                     type="primary" if st.session_state.lang == 'pt' else "secondary"):
            st.session_state.lang = 'pt'
            st.rerun()
    with col_flag2:
        if st.button("🇺🇸 English", use_container_width=True,
                     type="primary" if st.session_state.lang == 'en' else "secondary"):
            st.session_state.lang = 'en'
            st.rerun()

    st.divider()

    # ── Filtro: Jogos Gratuitos ──────────────
    st.subheader(t('sidebar_general'))
    ignorar_gratis = st.checkbox(t('sidebar_ignore_free'), value=True)

    df_filtrado = df.copy()
    if ignorar_gratis:
        df_filtrado = df_filtrado[df_filtrado['preco'] > 0]

    # ── Filtro: Tipos de Avaliação ───────────
    st.subheader(t('sidebar_review_types'))
    lista_sentimentos = df['sentimento'].unique()
    sentimentos_selecionados = st.multiselect(
        t('sidebar_review_select'),
        options=lista_sentimentos,
        default=lista_sentimentos
    )
    if sentimentos_selecionados:
        df_filtrado = df_filtrado[df_filtrado['sentimento'].isin(sentimentos_selecionados)]

    # ── Filtro: Faixa de Preço ───────────────
    preco_maximo_db = float(df['preco'].max())
    st.subheader(t('sidebar_price_range'))
    faixa_preco = st.slider(
        t('sidebar_price_slide'),
        min_value=0.0,
        max_value=preco_maximo_db,
        value=(0.0, preco_maximo_db),
        step=10.0
    )
    df_filtrado = df_filtrado[
        (df_filtrado['preco'] >= faixa_preco[0]) &
        (df_filtrado['preco'] <= faixa_preco[1])
    ]

# ─────────────────────────────────────────────
# CABEÇALHO
# ─────────────────────────────────────────────
st.title(t('main_title'))
st.write(t('main_subtitle'))

# ─────────────────────────────────────────────
# KPIs
# ─────────────────────────────────────────────
# Calcula melhor faixa de preço para o KPI
faixas_kpi = (
    df_filtrado[df_filtrado['preco'] > 0]
    .groupby('faixa_key', observed=True)['aprovacao_pct']
    .mean()
)
melhor_faixa_key  = faixas_kpi.idxmax() if not faixas_kpi.empty else '-'
melhor_faixa_label = label_faixa(melhor_faixa_key) if melhor_faixa_key != '-' else '-'

col1, col2, col3, col4 = st.columns(4)
col1.metric(t('kpi_total_games'),   len(df_filtrado))
col2.metric(t('kpi_avg_price'),     f"R$ {df_filtrado['preco'].mean():.2f}")
col3.metric(t('kpi_avg_approval'),  f"{df_filtrado['aprovacao_pct'].mean():.1f}%")
col4.metric(t('kpi_best_value'),    melhor_faixa_label)

st.divider()

# ─────────────────────────────────────────────
# ABAS PRINCIPAIS
# ─────────────────────────────────────────────
aba_scatter, aba_hist, aba_veredicto, aba_melhores = st.tabs([
    t('tab_scatter'),
    t('tab_price_dist'),
    t('tab_verdict'),
    t('tab_best_picks'),
])

# ══════════════════════════════════════════════
# ABA 1 — SCATTER: Preço vs. Aprovação
# ══════════════════════════════════════════════
with aba_scatter:
    st.subheader(t('scatter_title'))
    st.caption(t('scatter_caption'))

    if not df_filtrado.empty:
        df_scatter = df_filtrado[df_filtrado['preco'] > 0].copy()

        # Linha de tendência (regressão linear simples via numpy)
        if len(df_scatter) >= 2:
            coef = np.polyfit(df_scatter['preco'], df_scatter['aprovacao_pct'], 1)
            x_trend = np.linspace(df_scatter['preco'].min(), df_scatter['preco'].max(), 200)
            y_trend = np.polyval(coef, x_trend)

        # Gráfico principal 
        fig_scatter = px.scatter(
            df_scatter,
            x='preco',
            y='aprovacao_pct',
            color='aprovacao_pct',
            color_continuous_scale='RdYlGn',
            range_color=[50, 100],
            opacity=0.3, 
            hover_name='titulo',
            hover_data={
                'preco': True,
                'aprovacao_pct': True,
                'total_reviews': True,
                'sentimento': True,
                'faixa_key': False,
                'score_cb': False,
            },
            labels={
                'preco':         t('scatter_x'),
                'aprovacao_pct': t('scatter_color'), 
                'total_reviews': t('scatter_hover_reviews'),
                'sentimento':    'Status',
            },
            template='plotly_dark',
            height=550, 
        )

        # Ajusta os marcadores: tamanho menor e sem borda para melhorar a sobreposição
        fig_scatter.update_traces(
            marker=dict(size=8), 
            selector=dict(mode='markers')
        )

        # Linha de tendência adicionada dentro do mesmo bloco
        if len(df_scatter) >= 2:
            fig_scatter.add_trace(go.Scatter(
                x=x_trend,
                y=y_trend,
                mode='lines',
                name=t('scatter_trendline_label'),
                line=dict(color='#FFD700', width=2.5, dash='dash'),
                hoverinfo='skip',
            ))

        fig_scatter.update_layout(
            coloraxis_colorbar=dict(title=t('scatter_color')),
            xaxis_title=t('scatter_x'),
            yaxis_title=t('scatter_color'), 
            legend=dict(orientation='h', yanchor='bottom', y=1.02, xanchor='right', x=1),
        )

        st.plotly_chart(fig_scatter, use_container_width=True, key="grafico_dispersao")
    else:
        st.warning(t('warning_no_data'))

# ══════════════════════════════════════════════
# ABA 2 — HISTOGRAMA: Distribuição de Preços
# ══════════════════════════════════════════════
with aba_hist:
    st.subheader(t('hist_title'))
    st.caption(t('hist_caption'))

    if not df_filtrado.empty:
        fig_hist = px.histogram(
            df_filtrado,
            x='preco',
            nbins=20,
            template='plotly_dark',
            labels={'preco': t('hist_x')},
            color_discrete_sequence=['#00CC96'],
            height=500,
        )
        fig_hist.update_layout(yaxis_title=t('hist_y'))
        st.plotly_chart(fig_hist, use_container_width=True, key="grafico_histograma")
    else:
        st.warning(t('warning_no_data'))

# ══════════════════════════════════════════════
# ABA 3 — VEREDICTO: Faixas de Preço
# ══════════════════════════════════════════════
with aba_veredicto:
    st.subheader(t('verdict_title'))
    st.caption(t('verdict_caption'))

    if not df_filtrado.empty:
        df_pago = df_filtrado[df_filtrado['preco'] > 0].copy()
        df_pago['faixa_label'] = df_pago['faixa_key'].astype(str).apply(
            lambda k: label_faixa(k) if k not in ('free', 'nan') else None
        )
        df_pago = df_pago[df_pago['faixa_label'].notna()]

        resumo = (
            df_pago.groupby('faixa_label', sort=False)
            .agg(
                aprovacao_media=('aprovacao_pct', 'mean'),
                contagem=('aprovacao_pct', 'count')
            )
            .reset_index()
        )

        # Ordena pelas faixas definidas
        ordem_faixas = [
            t('price_range_1'), t('price_range_2'),
            t('price_range_3'), t('price_range_4')
        ]
        resumo['faixa_label'] = pd.Categorical(resumo['faixa_label'], categories=ordem_faixas, ordered=True)
        resumo = resumo.sort_values('faixa_label')

        # Destaca a melhor faixa
        resumo['destaque'] = resumo['aprovacao_media'] == resumo['aprovacao_media'].max()
        resumo['cor'] = resumo['destaque'].apply(lambda x: '#FFD700' if x else '#4a9eff')

        fig_veredicto = go.Figure()
        fig_veredicto.add_trace(go.Bar(
            x=resumo['faixa_label'],
            y=resumo['aprovacao_media'].round(1),
            marker_color=resumo['cor'],
            text=resumo['aprovacao_media'].round(1).astype(str) + '%',
            textposition='outside',
            customdata=resumo['contagem'],
            hovertemplate=(
                '<b>%{x}</b><br>' +
                t('verdict_y') + ': %{y:.1f}%<br>' +
                t('verdict_count') + ': %{customdata}<extra></extra>'
            ),
        ))

        fig_veredicto.update_layout(
            template='plotly_dark',
            xaxis_title=t('verdict_x'),
            yaxis_title=t('verdict_y'),
            yaxis=dict(range=[70, 100]),
            height=450,
            showlegend=False,
        )

        st.plotly_chart(fig_veredicto, use_container_width=True, key="grafico_veredicto")

        # Insight automático
        melhor_row = resumo.loc[resumo['aprovacao_media'].idxmax()]
        st.info(
            f"**{t('verdict_insight_title')}**\n\n" +
            t('verdict_insight_text').format(
                total=len(df_pago),
                best_range=melhor_row['faixa_label'],
                best_pct=melhor_row['aprovacao_media']
            )
        )
    else:
        st.warning(t('warning_no_data'))

# ══════════════════════════════════════════════
# ABA 4 — MELHORES ACHADOS (Top 10 custo-benefício)
# ══════════════════════════════════════════════
with aba_melhores:
    st.subheader(t('best_picks_title'))
    st.caption(t('best_picks_caption'))

    if not df_filtrado.empty:
        df_cb = df_filtrado[df_filtrado['preco'] > 0].copy()
        df_cb = df_cb.dropna(subset=['score_cb'])
        top10 = df_cb.nlargest(10, 'score_cb').reset_index(drop=True)

        # Tabela estilizada
        top10_display = pd.DataFrame({
            t('best_picks_col_rank'):     [f"#{i+1}" for i in range(len(top10))],
            t('best_picks_col_title'):    top10['titulo'],
            t('best_picks_col_price'):    top10['preco'].apply(lambda x: f"R$ {x:.2f}"),
            t('best_picks_col_approval'): top10['aprovacao_pct'].apply(lambda x: f"{x}%"),
            t('best_picks_col_reviews'):  top10['total_reviews'].apply(lambda x: f"{x:,}"),
            t('best_picks_col_score'):    top10['score_cb'],
        })

        st.dataframe(
            top10_display,
            column_config={
                t('best_picks_col_score'): st.column_config.ProgressColumn(
                    t('best_picks_col_score'),
                    min_value=0,
                    max_value=float(df_cb['score_cb'].max()),
                    format="%.2f"
                )
            },
            use_container_width=True,
            hide_index=True,
        )

        st.caption(t('best_picks_free_excluded'))
    else:
        st.warning(t('warning_no_data'))

# ─────────────────────────────────────────────
# BUSCA DE JOGOS
# ─────────────────────────────────────────────
st.divider()
st.subheader(t('search_title'))

# R3: selectbox opera sobre df_raw (sentimentos em inglês) — evita que
# EMOJIS_STATUS precise mapear chaves em PT e EN ao mesmo tempo.
lista_jogos = df_raw['titulo'].unique()
jogo_selecionado = st.selectbox(
    t('search_title'),
    lista_jogos,
    index=None,
    placeholder=t('search_placeholder'),
    label_visibility='collapsed'
)

if jogo_selecionado:
    # Busca no raw (inglês) e depois pega o sentimento já traduzido do df
    dados_jogo_raw = df_raw[df_raw['titulo'] == jogo_selecionado].iloc[0]
    dados_jogo     = df[df['titulo'] == jogo_selecionado].iloc[0]

    # Emoji usa sentimento em inglês (df_raw) — chave sempre consistente
    emoji_atual = EMOJIS_STATUS.get(dados_jogo_raw['sentimento'], '🎮')

    col_dados, col_grafico = st.columns([2, 1])

    with col_dados:
        st.markdown(f"## {emoji_atual} {jogo_selecionado}")
        st.caption(t('search_detail_caption'))

        m1, m2 = st.columns(2)
        m1.metric(t('search_price'),   f"R$ {dados_jogo['preco']:.2f}")
        m2.metric(t('search_reviews'), f"{dados_jogo['total_reviews']:,}")

        st.markdown(f"**{t('search_status')}**")
        st.subheader(dados_jogo['sentimento'])

        st.divider()

        st.write(f"**{t('search_approval_label')}** {dados_jogo['aprovacao_pct']}%")
        # B3: clamp garante que aprovacao_pct nunca cause ValueError no st.progress
        # (dado sujo do scraper pode vir como NaN ou valor fora de [0, 100])
        aprovacao_segura = min(max(int(dados_jogo['aprovacao_pct'] or 0), 0), 100)
        st.progress(aprovacao_segura)

        if dados_jogo['preco'] > 0:
            receita_est = dados_jogo['preco'] * dados_jogo['total_reviews']
            st.info(t('search_revenue_info').format(value=f"{receita_est:,.2f}"))

    with col_grafico:
        df_pizza = pd.DataFrame({
            'Opinião': [t('search_donut_approval'), t('search_donut_rejection')],
            'Valor':   [dados_jogo['aprovacao_pct'], 100 - dados_jogo['aprovacao_pct']]
        })
        fig_pizza = px.pie(
            df_pizza,
            values='Valor',
            names='Opinião',
            hole=0.5,
            color='Opinião',
            color_discrete_map={
                t('search_donut_approval'): '#00CC96',
                t('search_donut_rejection'): '#EF553B'
            },
            title=t('search_donut_title')
        )
        fig_pizza.update_layout(showlegend=False, margin=dict(t=30, b=0, l=0, r=0))
        st.plotly_chart(fig_pizza, use_container_width=True)
else:
    st.info(t('search_empty'))

# ─────────────────────────────────────────────
# TABELA DE DADOS
# ─────────────────────────────────────────────
st.divider()

with st.expander(t('table_title')):
    st.dataframe(
        df_filtrado,
        column_config={
            "preco":         st.column_config.NumberColumn(t('table_col_price'), format="R$ %.2f"),
            "aprovacao_pct": st.column_config.ProgressColumn(t('table_col_approval'), format="%d%%"),
        },
        use_container_width=True
    )