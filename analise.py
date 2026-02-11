import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from wordcloud import WordCloud
import os

# CONFIGURAÇÃO 
sns.set_theme(style="darkgrid")
plt.rcParams['figure.figsize'] = (12, 6)

caminho_arquivo = os.path.join('data', 'steam_dataset_final.csv')

try:
    df = pd.read_csv(caminho_arquivo)
    print(f"✅ Dados carregados! Total de jogos: {len(df)}")
except FileNotFoundError:
    print("❌ Erro: Arquivo CSV não encontrado. Rode o scraper.py primeiro.")
    exit()

os.makedirs('graficos_estaticos', exist_ok=True)

# GRÁFICO 1: SCATTER PLOT (PREÇO x VENDAS)
print("Gerando 1: Dispersão...")
plt.figure(figsize=(12, 6))

df_pagos = df[(df['preco'] > 0) & (df['total_reviews'] < 500000)]

sns.scatterplot(
    data=df_pagos, 
    x='preco', 
    y='total_reviews',
    hue='sentimento',
    size='aprovacao_pct',
    sizes=(20, 200),
    palette='viridis',
    alpha=0.7,
    linewidth=0
)

plt.title('Relação: Preço vs. Popularidade (Jogos Pagos)', fontsize=16)
plt.xlabel('Preço (R$)', fontsize=12)
plt.ylabel('Total de Reviews (Estimativa de Vendas)', fontsize=12)
plt.legend(bbox_to_anchor=(1.02, 1), loc='upper left', borderaxespad=0)
plt.tight_layout()
plt.savefig('graficos_estaticos/1_dispersao_preco_vendas.png', dpi=300)
plt.close()

# GRÁFICO 2: BOXPLOT (PREÇO POR TIPO DE AVALIAÇÃO)
print("Gerando 2: Boxplot...")
plt.figure(figsize=(14, 8))

ordem_sentimentos = [
    'Overwhelmingly Positive', 'Very Positive', 'Positive', 'Mostly Positive', 
    'Mixed', 'Mostly Negative', 'Negative', 'Very Negative'
]
ordem_presente = [s for s in ordem_sentimentos if s in df['sentimento'].unique()]

sns.boxplot(
    data=df,
    x='preco',
    y='sentimento',
    hue='sentimento',
    order=ordem_presente,
    palette="magma",
    legend=False
)

plt.title("Distribuição de Preços por Categoria de Avaliação", fontsize=16)
plt.xlabel("Preço (R$)", fontsize=12)
plt.tight_layout()
plt.savefig('graficos_estaticos/2_boxplot_preco_sentimento.png', dpi=300)
plt.close()


# GRÁFICO 3: HEATMAP 
print("Gerando 3: Heatmap de Correlação...")
plt.figure(figsize=(8, 6))

# Seleciona apenas as colunas numéricas para o cálculo
colunas_numericas = df[['preco', 'aprovacao_pct', 'total_reviews']]
matriz_correlacao = colunas_numericas.corr()

# Desenha o mapa de calor
sns.heatmap(
    matriz_correlacao, 
    annot=True,       # Escreve o número no quadrado
    cmap='coolwarm',  # Azul (Negativo) -> Vermelho (Positivo)
    fmt=".2f",        # 2 casas decimais
    vmin=-1, vmax=1   # Escala fixa de -1 a 1
)

plt.title("Matriz de Correlação de Pearson", fontsize=16)
plt.tight_layout()
plt.savefig('graficos_estaticos/3_heatmap_correlacao.png', dpi=300)
plt.close()


# GRÁFICO 4: WORDCLOUD (Nuvem de Palavras)
print("Gerando 4: WordCloud...")

todos_titulos = " ".join(titulo for titulo in df['titulo'])

wordcloud = WordCloud(
    width=1600, 
    height=800, 
    background_color='black', 
    colormap='Wistia',
    max_words=100
).generate(todos_titulos)

plt.figure(figsize=(12, 6))
plt.imshow(wordcloud, interpolation='bilinear')
plt.axis("off")
plt.title("Palavras-Chave nos Títulos", fontsize=16)
plt.tight_layout()
plt.savefig('graficos_estaticos/4_wordcloud_titulos.png', dpi=300)
plt.close()

print("\nProcesso concluído! Verifique a pasta 'graficos_estaticos'.")