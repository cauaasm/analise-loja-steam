# 🎮 Steam Market Analysis

Dashboard interativo de inteligência de mercado para analisar preços e avaliações de jogos na Steam.

## 🚀 Como Rodar

1. Clone o repositório:
```bash
git clone https://github.com/cauaasm/analise-loja-steam.git
```

2. Instale as dependências:
```bash
pip install -r requirements.txt
```

3. Execute o dashboard
```bash
streamlit run app.py
```

## 📊 Estrutura do Projeto
- scraper.py: Robô que coleta dados da loja Steam em tempo real.

- app.py: Dashboard interativo feito com Streamlit.

- analise.py: Gera visualizações estatísticas avançadas (Heatmap, Wordcloud).

- data/: Contém o dataset processado (steam_dataset_final.csv)

## 🧑‍💻 Tecnologias
- Python (Pandas, Numpy)

- Web Scraping (BeautifulSoup, Requests)

- Visualização (Plotly, Seaborn, Matplotlib)

- Web App (Streamlit)

---

Desenvolvido por Cauã.