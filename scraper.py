import requests
from bs4 import BeautifulSoup
import re
import pandas as pd
import time
import random
import os

# ─────────────────────────────────────────────────────────────────
# CONFIGURAÇÕES GERAIS
# ─────────────────────────────────────────────────────────────────

# URL em inglês para garantir que os gêneros venham padronizados (en)
URL_BASE = "https://store.steampowered.com/search/?filter=globaltopsellers&os=win&l=english"

# Simula um navegador real para evitar bloqueios (Anti-Bot simples)
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.4472.124 Safari/537.36',
    'Accept-Language': 'en-US,en;q=0.9',
    'Accept': 'text/html,application/xhtml+xml,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
}

# 20 páginas x 50 jogos = ~1000 jogos
PAGINAS_PARA_RASPAR = 20

# ── Filtro primário: URL ──────────────────────────────────────────
# A Steam diferencia o tipo de conteúdo pela estrutura da URL do resultado:
#   /app/XXXXX/   → jogo base (o que queremos)
#   /sub/XXXXX/   → pacote/bundle de jogos
#   /bundle/XXXXX → bundle promocional
# Este é o método mais confiável — independe do título ou de atributos
# HTML que a Steam nem sempre popula na página de busca.
TIPOS_VALIDOS_URL = ('/app/',)

# ── Filtro secundário: Blacklist de título (regex) ────────────────
# Segunda camada de segurança para conteúdo que eventualmente passa
# pelo filtro de URL (ex: DLCs vendidos como app separado na Steam).
# Usa \b (word boundary) para evitar falsos positivos:
#   "expansion" bloqueia, mas "Expedition" NÃO é bloqueado.
# NÃO inclui "edition" — jogos base legítimos usam esse termo
# (ex: Skyrim Special Edition, Sekiro GOTY Edition).
BLACKLIST_TITULO_REGEX = re.compile(
    r'\b('
    r'dlc'
    r'|soundtrack'
    r'|artbook'
    r'|season pass'
    r'|expansion pass'
    r'|character pass'
    r'|expansion pack'           # ex: "The Sims 4 Enchanted by Nature Expansion Pack"
    r'|content pack'             # ex: "Icarus: Homestead Content Pack"
    r'|champion pack'            # ex: "Space Marine 2 - Raven Guard Champion Pack"
    r'|season \d+ pass'          # ex: "Season 3 Pass"
    r'|year \d+ pass'            # ex: "The Crew Motorfest | Year 3 Pass"
    r'|upgrade to'               # ex: "Upgrade to Deluxe Edition"
    r'|anniversary upgrade'      # ex: "Skyrim Anniversary Upgrade"
    r'|activation bundle'        # ex: "Activation Bundle - The Division 2"
    r'|cargo pack'               # ex: "Bobcat Cargo Pack"
    r'|shady pack'               # ex: "The Division 2 – Shady Pack"
    r'|dedicated server'
    r'|playtest'
    r'|demo'
    r')\b'
    r'|(\bchapter\s+\d+\b)'      # ex: "Poppy Playtime - Chapter 5" / "Stranger Things Chapter 2"
    r'|(\bexpansion\s*$)'        # título que TERMINA com "Expansion" (ex: "Icarus: ... Expansion")
    r'|(\bpack\s*$)',             # título que TERMINA com "Pack" (ex: "Icarus: Pet Companions Pack")
    re.IGNORECASE
)

# Padrões de início de título que indicam expansão autônoma:
# ex: "Expansion - Hearts of Iron IV: ..."
# ex: "From The Ashes Expansion - Avatar: ..."
BLACKLIST_INICIO_TITULO_REGEX = re.compile(
    r'^(expansion\b|from the ashes)',
    re.IGNORECASE
)


# ─────────────────────────────────────────────────────────────────
# FUNÇÕES DE LIMPEZA
# ─────────────────────────────────────────────────────────────────

def limpar_preco(texto_preco):
    """
    Converte o texto sujo (ex: 'R$ 1.200,50' ou '$19.99') em float Python.
    Trata casos de jogos grátis e múltiplas formatações monetárias.
    """
    if not texto_preco:
        return None

    texto = texto_preco.strip()

    # Jogos gratuitos
    if any(palavra in texto for palavra in ["Free", "Gratis", "Free to Play", "Play for Free"]):
        return 0.0

    # Remove símbolos monetários e espaços
    texto = re.sub(r'[R$\$\s]', '', texto)

    # Formatação brasileira: "1.099,00" -> "1099.00"
    if ',' in texto and '.' in texto:
        texto = texto.replace('.', '').replace(',', '.')
    elif ',' in texto:
        texto = texto.replace(',', '.')

    try:
        match = re.search(r'(\d+\.?\d*)', texto)
        if match:
            return float(match.group(1))
        return None
    except ValueError:
        return None


def processar_review(texto_review):
    """
    Extrai sentimento (str), aprovação (int) e total de reviews (int)
    do tooltip HTML da Steam.
    """
    if not texto_review or "No user reviews" in texto_review or "Sem avaliacoes" in texto_review:
        return None, None, None

    # Sentimento: vem antes do <br> ou do " - "
    if "<br>" in texto_review:
        sentimento = texto_review.split("<br>")[0].strip()
    else:
        sentimento = texto_review.split(" - ")[0].strip()

    # Remove possíveis tags HTML residuais do sentimento
    sentimento = re.sub(r'<[^>]+>', '', sentimento).strip()

    # Porcentagem de aprovação
    match_porc = re.search(r'(\d+)%', texto_review)
    porcentagem = int(match_porc.group(1)) if match_porc else None

    # Total de reviews (aceita vírgula ou ponto como separador de milhar)
    match_total = re.search(r'([\d,\.]+)\s+user reviews', texto_review)
    if match_total:
        total_reviews = int(re.sub(r'[,\.]', '', match_total.group(1)))
    else:
        total_reviews = None

    return sentimento, porcentagem, total_reviews





# ─────────────────────────────────────────────────────────────────
# LOOP PRINCIPAL (CRAWLER)
# ─────────────────────────────────────────────────────────────────

print("-" * 55)
print("  STEAM SCRAPER - COLETA DE DADOS")
print("-" * 55)
print(f"  Alvo    : {PAGINAS_PARA_RASPAR} paginas (~{PAGINAS_PARA_RASPAR * 50} jogos)")
print(f"  Campos  : titulo, preco, sentimento, aprovacao_pct, total_reviews")
print("-" * 55)

dados_totais = []

# P3: Session reutiliza a conexão TCP entre páginas, reduzindo latência
# e o risco de bloqueio por múltiplos handshakes rápidos.
sessao = requests.Session()
sessao.headers.update(HEADERS)

for pagina in range(0, PAGINAS_PARA_RASPAR):
    start_count = pagina * 50
    url_final = f"{URL_BASE}&start={start_count}"

    print(f"Pagina {pagina + 1:>2}/{PAGINAS_PARA_RASPAR}...", end=" ", flush=True)

    try:
        response = sessao.get(url_final, timeout=15)  # headers já estão na Session

        if response.status_code != 200:
            print(f"ERRO HTTP {response.status_code}. Pulando...")
            continue

        soup = BeautifulSoup(response.text, 'html.parser')
        jogos = soup.find_all('a', class_='search_result_row')

        if not jogos:
            print("Nenhum jogo encontrado nesta pagina. Possivel bloqueio.")
            time.sleep(random.uniform(3.0, 5.0))
            continue

        count_pagina = 0

        for jogo in jogos:

            # Titulo
            tag_titulo = jogo.find('span', class_='title')
            if not tag_titulo:
                continue
            titulo = tag_titulo.get_text(strip=True)

            # ── Filtro primário: tipo de conteúdo pela URL (B5) ───────────
            # /app/ = jogo base | /sub/ = pacote | /bundle/ = bundle promo
            href = jogo.get('href', '')
            if not any(tipo in href for tipo in TIPOS_VALIDOS_URL):
                continue

            # ── Filtro secundário: blacklist de título com regex (B5) ─────
            # Captura DLCs vendidos como /app/ separado (ex: skins, passes)
            titulo_lower = titulo.lower()
            if BLACKLIST_TITULO_REGEX.search(titulo_lower):
                continue
            if BLACKLIST_INICIO_TITULO_REGEX.search(titulo_lower):
                continue

            # Preco (prioridade: preco original antes do desconto)
            texto_preco_bruto = ""

            container_preco = jogo.find('div', class_='search_price')
            if container_preco:
                tag_riscada = container_preco.find('strike')
                if tag_riscada:
                    texto_preco_bruto = tag_riscada.get_text(strip=True)
                else:
                    texto_preco_bruto = container_preco.get_text(strip=True)

            # Fallbacks para layouts alternativos
            if not texto_preco_bruto:
                for classe in ['discount_original_price', 'discount_final_price']:
                    div = jogo.find('div', class_=classe)
                    if div:
                        texto_preco_bruto = div.get_text(strip=True)
                        break

            preco = limpar_preco(texto_preco_bruto)

            # Reviews
            elemento_review = jogo.find('span', class_='search_review_summary')
            review_texto = elemento_review.get('data-tooltip-html') if elemento_review else None
            sentimento, porc_aprovacao, total_reviews = processar_review(review_texto)


            # Salva apenas registros completos (B4: sentimento None descartado)
            if preco is not None and total_reviews is not None and sentimento is not None:
                dados_totais.append({
                    'titulo':        titulo,
                    'preco':         preco,
                    'sentimento':    sentimento,
                    'aprovacao_pct': porc_aprovacao,
                    'total_reviews': total_reviews,
                })
                count_pagina += 1

        print(f"+{count_pagina} jogos")

        # Delay humano entre paginas
        time.sleep(random.uniform(1.5, 3.0))

    except requests.exceptions.Timeout:
        print(f"Timeout na pagina {pagina + 1}. Pulando...")
        continue
    except requests.exceptions.ConnectionError:
        print(f"Erro de conexao na pagina {pagina + 1}. Verifique sua internet.")
        time.sleep(random.uniform(3.0, 5.0))
        continue
    except requests.exceptions.TooManyRedirects:
        print(f"Redirecionamentos excessivos na pagina {pagina + 1}. Pulando...")
        continue
    except requests.exceptions.RequestException as e:
        print(f"Erro de rede na pagina {pagina + 1}: {e}")
        continue
    except Exception as e:
        # Bug no código de parsing — não é erro de rede
        print(f"Erro inesperado (parsing) na pagina {pagina + 1}: {e}")
        continue


# ─────────────────────────────────────────────────────────────────
# SALVAMENTO E EXPORTAÇÃO
# ─────────────────────────────────────────────────────────────────

if dados_totais:
    df = pd.DataFrame(dados_totais)

    # Remove duplicatas pelo titulo
    total_antes = len(df)
    df = df.drop_duplicates(subset='titulo')
    total_depois = len(df)
    duplicatas = total_antes - total_depois

    # Garante a pasta data/
    caminho_base = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')
    os.makedirs(caminho_base, exist_ok=True)
    caminho_arquivo = os.path.join(caminho_base, 'steam_dataset_final.csv')

    df.to_csv(caminho_arquivo, index=False, encoding='utf-8')

    print()
    print("-" * 55)
    print("  SCRAPING CONCLUIDO!")
    print("-" * 55)
    print(f"  Jogos coletados      : {total_antes}")
    print(f"  Duplicatas removidas : {duplicatas}")
    print(f"  Jogos unicos         : {total_depois}")
    print(f"  Arquivo salvo em     : {caminho_arquivo}")
    print("-" * 55)
    print("\nAmostra dos dados:")
    print(df[['titulo', 'preco', 'sentimento', 'aprovacao_pct', 'total_reviews']].head(10).to_string(index=False))

else:
    print()
    print("-" * 55)
    print("  FALHA CRITICA: Nenhum dado foi coletado.")
    print("  Verifique sua conexao ou se a Steam bloqueou o IP.")
    print("-" * 55)