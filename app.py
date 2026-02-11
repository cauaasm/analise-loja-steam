import streamlit as st
import pandas as pd
import plotly.express as px
import os

# CONFIGURAÇÕES
st.set_page_config(layout="wide", page_title="Dashboard Loja Steam", page_icon="🎮")

# Dicionário de Emojis para o Status 
EMOJIS_STATUS = {
    'Extremamente Positivas': '🏆',
    'Muito Positivas': '🤩',
    'Positivas': '😁',
    'Ligeiramente Positivas': '🙂',
    'Neutras': '😐',
    'Ligeiramente Negativas': '🙁',
    'Negativas': '😡',
    'Muito Negativas': '🤬',
    'Extremamente Negativas': '☠️'
}

# CARREGAR DADOS
@st.cache_data
def carregar_dados():
    """
    Carrega o dataset, trata caminhos de arquivo para compatibilidade (OS)
    e realiza a tradução inicial dos sentimentos.
    """
    diretorio_atual = os.path.dirname(os.path.abspath(__file__))
    caminho_arquivo = os.path.join(diretorio_atual, 'data', 'steam_dataset_final.csv')
    
    try:
        tabela = pd.read_csv(caminho_arquivo)

        # Tradução dos sentimentos
        traducoes = {
            'Overwhelmingly Positive': 'Extremamente Positivas',
            'Very Positive': 'Muito Positivas',
            'Positive': 'Positivas',
            'Mostly Positive': 'Ligeiramente Positivas',
            'Mixed': 'Neutras',
            'Mostly Negative': 'Ligeiramente Negativas',
            'Negative': 'Negativas',
            'Very Negative': 'Muito Negativas',
            'Overwhelmingly Negative': 'Extremamente Negativas'
        }
        tabela['sentimento'] = tabela['sentimento'].replace(traducoes)

        return tabela
    except FileNotFoundError:
        st.error("❌ Erro: Arquivo CSV não encontrado na pasta 'data'.")
        st.stop()

df = carregar_dados()

# SIDEBAR - Filtros
st.sidebar.header("🎛️ Central de Filtros")

# SIDEBAR - Filtros - Jogos Gratuitos
# Permite focar a análise apenas em jogos pagos
st.sidebar.subheader("Geral")
df_filtrado = df.copy()

ignorar_gratis = st.sidebar.checkbox("Ignorar jogos gratuitos", value = True)

if ignorar_gratis:
    df_filtrado = df_filtrado[df_filtrado['preco'] > 0]

# SIDEBAR - Filtros - Tipos de Avaliações

st.sidebar.subheader("Tipos de Avaliação 👥")
lista_sentimentos = df['sentimento'].unique()

sentimentos_selecionados = st.sidebar.multiselect(
    "Selecione as Avaliações",
    options=lista_sentimentos,
    default=lista_sentimentos
)

if sentimentos_selecionados:
    # O comando .isin() significa "está dentro da lista"
    df_filtrado = df_filtrado[df_filtrado['sentimento'].isin(sentimentos_selecionados)]

# SIDEBAR - Filtros - Faixa de Preço
# Descobre o preço mais caro do banco de dados para ser o teto do slider
preco_maximo_db = float(df['preco'].max())

st.sidebar.subheader("Faixa de Preço (R$) 💰")

# Cria o Slider (Barrinha)
faixa_preco = st.sidebar.slider(
    "Deslize a barra",
    min_value=0.0,
    max_value=preco_maximo_db,
    value=(0.0, preco_maximo_db), 
    step=10.0
)

df_filtrado = df_filtrado[
    (df_filtrado['preco'] >= faixa_preco[0]) & 
    (df_filtrado['preco'] <= faixa_preco[1])
]

# DASHBOARD 
st.title("📊 Análise de Mercado Steam")
st.write("Seja bem vindo ao meu projeto pessoal de dashboard profissional!")

# DASHBOARD - KPIs (Key Performance Indicators)
col1, col2, col3 = st.columns(3)
col1.metric("🎮 Total de Jogos Exibidos", len(df_filtrado))
col2.metric("💰 Preço Médio", f"R$ {df_filtrado['preco'].mean():.2f}")
col3.metric("⭐ Aprovação Média", f"{df_filtrado['aprovacao_pct'].mean():.1f}%")

st.divider()

# DASHBOARD - Visualizações
# Separando os gráficos em abas
# Cria as abas
aba1, aba2 = st.tabs(["📈 Gráfico de Dispersão", "📊 Distribuição de Preços"])

with aba1:
    st.subheader("Preço vs. Quantidade de Reviews")
    st.caption("Jogos mais caros vendem menos?")

    if not df_filtrado.empty:
        fig_scatter = px.scatter(
            df_filtrado,
            x='preco',
            y='total_reviews',
            color='sentimento',
            size='aprovacao_pct',
            hover_data=['titulo'],
            log_y=True, # Log Scale: Essencial para dados com alta variância (Como no caso do CS:GO)
            labels={
                'preco': 'Preço (R$)',
                'total_reviews': 'Total de Avaliações',
                'sentimento': 'Status',
                'aprovacao_pct': 'Nota (%)'
            },
            template="plotly_dark",
            height=500
        )
        st.plotly_chart(fig_scatter, use_container_width=True, key="grafico_dispersao")
    else:
        st.warning("⚠️ Nenhum dado para exibir com os filtros atuais.")

with aba2:
    st.subheader("Frequência de Preços")
    st.caption("Qual é a faixa de preço mais comum na Steam?")

    if not df_filtrado.empty:
        fig_hist = px.histogram(
            df_filtrado,
            x='preco',
            nbins=20,
            template="plotly_dark",
            labels={'preco': 'Preço (R$)'},
            color_discrete_sequence=['#00CC96'], 
            height=500,
        )
        fig_hist.update_layout(yaxis_title="Quantidade de Jogos")
        st.plotly_chart(fig_hist, use_container_width=True, key="grafico_histograma")
    else:
        st.warning("⚠️ Nenhum dado para exibir.")

# DASHBOARD - Busca de Jogos
st.divider()

st.subheader("🔍 Busca de Jogos")

lista_jogos = df['titulo'].unique()
jogo_selecionado = st.selectbox("Pesquise um jogo específico:", lista_jogos, index=None, placeholder="Digite o nome do jogo (ex: Counter Strike)...")

if jogo_selecionado:
    # Filtra os dados do jogo selecionado
    dados_jogo = df[df['titulo'] == jogo_selecionado].iloc[0]
    
    # Recupera o emoji do dicionário global
    emoji_atual = EMOJIS_STATUS.get(dados_jogo['sentimento'], '🎮')
    
    col_dados, col_grafico = st.columns([2, 1]) # Coluna da esquerda é maior
    
    with col_dados:
        st.markdown(f"## {emoji_atual} {jogo_selecionado}")
        st.caption(f"Análise detalhada do título.")
        
        m1, m2 = st.columns(2)
        m1.metric("💰 Preço Oficial", f"R$ {dados_jogo['preco']:.2f}")
        m2.metric("👥 Total Reviews", f"{dados_jogo['total_reviews']:,}")
        
        st.markdown("**🏷️ Status da Comunidade:**")
        st.subheader(f"{dados_jogo['sentimento']}")
        
        st.divider()
        
        # Barra de Progresso visual para a nota
        st.write(f"**Taxa de Aprovação:** {dados_jogo['aprovacao_pct']}%")
        st.progress(int(dados_jogo['aprovacao_pct']))
        
        # Cálculo de Receita Estimada 
        if dados_jogo['preco'] > 0:
            receita_est = dados_jogo['preco'] * dados_jogo['total_reviews']
            st.info(f"💡 **Curiosidade:** Se cada review fosse uma venda, este jogo teria movimentado **R$ {receita_est:,.2f}** (estimativa bruta).")

    with col_grafico:
        # Gráfico de Rosca (Donut Chart)
        # Cria um mini-dataframe só para esse gráfico
        df_pizza = pd.DataFrame({
            'Opinião': ['Aprovação', 'Rejeição'],
            'Valor': [dados_jogo['aprovacao_pct'], 100 - dados_jogo['aprovacao_pct']]
        })
        
        fig_pizza = px.pie(
            df_pizza,
            values='Valor',
            names='Opinião',
            hole=0.5, # Faz o buraco no meio (Donut)
            color='Opinião',
            color_discrete_map={'Aprovação': '#00CC96', 'Rejeição': '#EF553B'}, 
            title="Divisão da Comunidade"
        )
        # Tira a legenda para ficar limpo e ajusta margens
        fig_pizza.update_layout(showlegend=False, margin=dict(t=30, b=0, l=0, r=0))
        st.plotly_chart(fig_pizza, use_container_width=True)

else:
    st.info("👆 Selecione um jogo acima para ver os detalhes.")

# TABELA DE DADOS
st.divider()

with st.expander("📂 Ver Tabela Detalhada"):
    st.dataframe(
        df_filtrado,
        column_config={
            "preco": st.column_config.NumberColumn("Preço", format="R$ %.2f"),
            "aprovacao_pct": st.column_config.ProgressColumn("Aprovação", format="%d%%"),
        },
        use_container_width=True
    )
