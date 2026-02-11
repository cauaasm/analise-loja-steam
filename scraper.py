import requests
from bs4 import BeautifulSoup
import re
import pandas as pd
import time
import random
import os

# CONFIGURAÇÕES GERAIS
# URL filtrada por "Global Top Sellers" para garantir relevância
URL_BASE = "https://store.steampowered.com/search/?filter=globaltopsellers&os=win"

# Simula um navegador real para evitar bloqueios (Anti-Bot simples)
HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
}

# Define a profundidade da busca (10 páginas * 50 jogos = 500 jogos)
PAGINAS_PARA_RASPAR = 10 

# FUNÇÕES DE LIMPEZA 
def limpar_preco(texto_preco):
    """
    Converte o texto sujo (ex: 'R$ 1.200,50') em float Python (1200.50).
    Trata casos de jogos grátis e formatação brasileira.
    """
    if not texto_preco: return None
    
    # Tratamento de jogos gratuitos
    if "Free" in texto_preco or "Grátis" in texto_preco: 
        return 0.0
    
    # Limpeza de formatação monetária
    # Remove "R$" e espaços
    texto_limpo = texto_preco.replace("R$", "").strip()
    
    # Remove o ponto de milhar ANTES de lidar com a vírgula
    # Ex: "1.099,00" vira "1099,00"
    texto_limpo = texto_limpo.replace(".", "")
    
    # Troca vírgula decimal por ponto 
    # Ex: "1099,00" vira "1099.00"
    texto_limpo = texto_limpo.replace(",", ".")
    
    try:
        # Regex para garantir que pegamos apenas o número, ignorando lixo extra
        match = re.search(r"(\d+\.?\d*)", texto_limpo)
        if match:
            return float(match.group(1))
        return None
    except ValueError:
        return None

def processar_review(texto_review):
    """
    Extrai o sentimento (texto), a porcentagem de aprovação (int) 
    e o total de reviews (int) do tooltip HTML da Steam.
    """
    if not texto_review or "Sem avaliações" in texto_review: 
        return None, None, None
    
    # Extrai o Sentimento (ex: "Muito Positivas")
    # A estrutura varia se tem <br> ou não, tratamos ambos
    if "<br>" in texto_review:
        sentimento = texto_review.split("<br>")[0]
    else:
        sentimento = texto_review.split(" - ")[0]

    # Extrai a Porcentagem (ex: "95%")
    match_porc = re.search(r"(\d+)%", texto_review)
    porcentagem = int(match_porc.group(1)) if match_porc else None
    
    # Extrai o Total Numérico (ex: "12,345 user reviews")
    match_total = re.search(r"([\d,]+) user reviews", texto_review)
    if match_total:
        # Remove a vírgula do milhar para converter pra int
        total_reviews = int(match_total.group(1).replace(",", "").replace(".", ""))
    else:
        total_reviews = None
        
    return sentimento, porcentagem, total_reviews

# LOOP PRINCIPAL (CRAWLER)
print(f"--- INICIANDO COLETA DE DADOS STEAM ---")
print(f"Alvo: {PAGINAS_PARA_RASPAR} páginas (~{PAGINAS_PARA_RASPAR * 50} jogos)")
dados_totais = []

for pagina in range(0, PAGINAS_PARA_RASPAR):
    start_count = pagina * 50
    url_final = f"{URL_BASE}&start={start_count}"
    
    print(f"⏳ Processando página {pagina + 1}/{PAGINAS_PARA_RASPAR}...", end="")
    
    try:
        response = requests.get(url_final, headers=HEADERS, timeout=10) 
        
        if response.status_code != 200:
            print(f" ❌ Erro {response.status_code}! Pulando...")
            continue

        soup = BeautifulSoup(response.text, 'html.parser')
        # Seletor específico das linhas de jogos da Steam
        jogos = soup.find_all('a', class_='search_result_row')
        
        count_pagina = 0
        
        for jogo in jogos:
            titulo = jogo.find('span', class_='title').text
            
            # ESTRATÉGIA DE EXTRAÇÃO DE PREÇO (PRIORIDADE: PREÇO ORIGINAL)
            texto_preco_bruto = ""
            
            # TENTATIVA 1: Busca preço riscado (<strike>), indicando promoção.
            # Queremos o preço original (base), não o promocional.
            container_preco = jogo.find('div', class_='search_price')
            if container_preco:
                tag_riscada = container_preco.find('strike')
                if tag_riscada:
                    texto_preco_bruto = tag_riscada.text
                else:
                    texto_preco_bruto = container_preco.text.strip()
            
            # TENTATIVA 2: Classes CSS alternativas (Fallback)
            if not texto_preco_bruto:
                div_original = jogo.find('div', class_='discount_original_price')
                if div_original:
                    texto_preco_bruto = div_original.text
            
            if not texto_preco_bruto:
                div_final = jogo.find('div', class_='discount_final_price')
                if div_final:
                    texto_preco_bruto = div_final.text

            # Aplica a limpeza
            preco = limpar_preco(texto_preco_bruto)
            
            # EXTRAÇÃO DE REVIEWS 
            elemento_review = jogo.find('span', class_='search_review_summary')
            # O texto real fica escondido num atributo data-tooltip-html
            review_texto = elemento_review.get('data-tooltip-html') if elemento_review else None
            sentimento, porc_aprovacao, total_reviews = processar_review(review_texto)

            # Só salva se tiver Preço e Reviews válidos
            if preco is not None and total_reviews is not None:
                dados_totais.append({
                    'titulo': titulo,
                    'preco': preco,
                    'sentimento': sentimento,
                    'aprovacao_pct': porc_aprovacao,
                    'total_reviews': total_reviews
                })
                count_pagina += 1
        
        print(f" ✅ Sucesso! (+{count_pagina} jogos coletados)")
        
        # Delay aleatório para parecer comportamento humano e evitar bloqueio de IP
        time.sleep(random.uniform(1.0, 2.5))
        
    except Exception as e:
        print(f"\n⚠️ Erro na página {pagina + 1}: {e}")
        continue


# SALVAMENTO E EXPORTAÇÃO
if dados_totais:
    df = pd.DataFrame(dados_totais)
    
    # Remove duplicatas (jogos podem aparecer em duas páginas se o ranking mudar durante a raspagem)
    df = df.drop_duplicates(subset='titulo')
    
    # Garante que a pasta 'data' existe 
    caminho_base = os.path.join(os.getcwd(), 'data')
    os.makedirs(caminho_base, exist_ok=True)
    caminho_arquivo = os.path.join(caminho_base, 'steam_dataset_final.csv')
    
    df.to_csv(caminho_arquivo, index=False, encoding='utf-8')
    
    print(f"\n" + "="*50)
    print(f"SCRAPING CONCLUÍDO COM SUCESSO!")
    print(f"Total de jogos únicos: {len(df)}")
    print(f"Arquivo salvo em: {caminho_arquivo}")
    print("="*50)
    print("\nAmostra dos dados:")
    print(df.head())
else:
    print("\n❌ FALHA CRÍTICA: Nenhum dado foi coletado.")