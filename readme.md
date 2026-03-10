# 🎮 Steam Market Analysis

> *"Why pay R$300 for a game when a R$20 one might be better?"*

An interactive data dashboard that answers this question using real data scraped directly from the Steam store. Built as a personal portfolio project to practice web scraping, data analysis, and dashboard development end-to-end.

![Python](https://img.shields.io/badge/Python-3776AB?style=flat&logo=python&logoColor=white) 
![Streamlit](https://img.shields.io/badge/Streamlit-FF4B4B?style=flat&logo=streamlit&logoColor=white) 
![Pandas](https://img.shields.io/badge/Pandas-150458?style=flat&logo=pandas&logoColor=white) 
![License](https://img.shields.io/badge/License-MIT-green?style=flat)

---

## 📸 Demo

https://github.com/user-attachments/assets/f1e19f0e-a5fe-4b58-b1d3-61681b416331

---

## ✨ Features

- 🌐 **Full Internationalization (i18n)** — The entire UI toggles between 🇧🇷 Portuguese and 🇺🇸 English via `locales/pt.json` and `locales/en.json`. Sentiment values from the CSV are mapped dynamically to display labels through a zero-hardcode architecture (`en_para_chave_json()`).
- 🕷️ **Robust Web Scraper** — Collects ~1,000 games across 20 pages with anti-blocking headers, randomized delays, and a curated blacklist to filter out DLCs, bundles, season passes, and cosmetic packs — tested against real dataset entries.
- 📈 **Advanced Scatter Plot** — Fixed-size markers colored by a red-to-green approval gradient (X = Price, Y = Popularity on a log scale, Color = Approval %). A linear regression trendline calculated with `np.log1p` / `np.expm1` remains mathematically correct on the logarithmic axis.
- 🏆 **Price Range Verdict** — Compares average community approval across four price tiers (R$1–30, R$30–80, R$80–150, R$150+) with an auto-generated data-driven insight and dynamic golden highlight on the winning range.
- 💎 **Best Value Leaderboard** — Ranks the Top 10 paid games by a custom Cost-Benefit Score (`Approval% ÷ Price × 10`), surfacing hidden gems over expensive AAA titles.
- 🎛️ **Dynamic Filters** — Sidebar controls for free-to-play exclusion, review type selection, and price range sliders, all reflected live across every chart and KPI.

---

## 🚀 Getting Started

### Prerequisites

- Python
- pip

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/cauaasm/analise-loja-steam.git
cd analise-loja-steam

# 2. Install dependencies
pip install -r requirements.txt

# 3. Launch the dashboard
streamlit run app.py
```

> ✅ **The dataset is already included** in `data/steam_dataset_final.csv` — the dashboard works out of the box. No need to run the scraper unless you want to refresh the data.

### Refreshing the Dataset (Optional)

If you want to collect fresh data from Steam:

```bash
python scraper.py
```

This will overwrite `data/steam_dataset_final.csv` with up-to-date entries (~1,000 games).

---

## 📁 Project Structure

```
steam-analise/
│
├── app.py                      # Streamlit dashboard — UI, charts, KPIs, filters
├── scraper.py                  # Web scraper — data collection and cleaning
├── analise.py                  # Static visualizations — Heatmap, Boxplot, Wordcloud
│
├── locales/
│   ├── pt.json                 # Portuguese UI strings (77 keys)
│   └── en.json                 # English UI strings (77 keys)
│
├── data/
│   └── steam_dataset_final.csv # Processed dataset (included)
│
├── requirements.txt
├── .gitignore
└── README.md
```

---

## 🧑‍💻 Tech Stack

| Category | Tools |
|---|---|
| Language | Python |
| Web Scraping | `BeautifulSoup4`, `Requests` |
| Data Manipulation | `Pandas`, `NumPy` |
| Interactive Dashboard | `Streamlit` |
| Interactive Charts | `Plotly` |
| Static Visualizations | `Matplotlib`, `Seaborn`, `WordCloud` |
| Internationalization | Custom JSON i18n (`locales/`) |

---

## 📊 Dataset

The included dataset was collected from Steam's **Global Top Sellers** page and contains the following columns:

| Column | Description |
|---|---|
| `titulo` | Game title |
| `preco` | Price in BRL (R$) — original price before discounts |
| `sentimento` | Community review category (e.g., Very Positive) |
| `aprovacao_pct` | Approval percentage (0–100) |
| `total_reviews` | Total number of user reviews (proxy for sales volume) |

---

## 📄 License

This project is licensed under the MIT License. See [LICENSE](LICENSE) for details.

---

Developed by [Cauã](https://github.com/cauaasm).
