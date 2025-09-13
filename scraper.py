import time
import csv
import unicodedata
from collections import Counter
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager

# ---------- CONFIGURAÇÃO SELENIUM ----------
options = webdriver.ChromeOptions()
options.add_argument("--start-maximized")
driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)

# ---------- FUNÇÕES AUXILIARES ----------
def normalizar(texto: str) -> str:
    texto = texto.strip().lower()
    texto = unicodedata.normalize("NFD", texto)
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    return texto.replace(" ", "").replace(".", "")

def fechar_modal():
    try:
        time.sleep(2)
        modal_close = driver.find_element(By.CSS_SELECTOR, "#driver-popover-content .driver-popover-close-btn")
        driver.execute_script("arguments[0].click();", modal_close)
        print("✅ Modal fechado!")
        time.sleep(1)
    except:
        print("ℹ️ Modal não encontrado.")

def scroll_ate_botao(botao):
    while True:
        try:
            driver.execute_script("arguments[0].scrollIntoView(true);", botao)
            time.sleep(0.5)
            if botao.is_displayed():
                break
        except:
            time.sleep(0.5)

def buscar_notebooks(loja=None, max_paginas=2):
    driver.get("https://www.comprasparaguai.com.br/")  
    time.sleep(2)
    fechar_modal()

    search_box = driver.find_element(By.NAME, "q")
    search_box.clear()
    search_box.send_keys("notebook")
    search_box.send_keys(Keys.ENTER)
    time.sleep(3)

    if loja:
        try:
            lojas_labels = driver.find_elements(By.CSS_SELECTOR, "ul.categ-ul-list li label")
            mapa_lojas = {normalizar(l.text): l for l in lojas_labels}
            loja_norm = normalizar(loja)
            if loja_norm in mapa_lojas:
                driver.execute_script("arguments[0].click();", mapa_lojas[loja_norm])
                time.sleep(3)
                print(f"✅ Filtro aplicado: {loja}")
            else:
                print(f"⚠️ Loja {loja} não encontrada!")
        except Exception as e:
            print(f"Erro filtro {loja}: {e}")

    resultados = []
    pagina_atual = 0

    while pagina_atual < max_paginas:
        pagina_atual += 1
        print(f"📄 Coletando página {pagina_atual} da loja {loja or 'geral'}")

        driver.execute_script("window.scrollTo(0, document.body.scrollHeight/2);")
        time.sleep(1)

        produtos = driver.find_elements(By.CSS_SELECTOR, ".promocao-produtos-item-text")
        for p in produtos:
            try:
                nome = p.find_element(By.CSS_SELECTOR, ".promocao-item-nome a").text
                preco = p.find_element(By.CSS_SELECTOR, ".promocao-item-preco-text").text
                link = p.find_element(By.CSS_SELECTOR, ".promocao-item-nome a").get_attribute("href")
                resultados.append((nome, preco, link))
            except:
                continue

        try:
            proximo = driver.find_element(By.CSS_SELECTOR, ".pagination a.next")
            scroll_ate_botao(proximo)
            driver.execute_script("arguments[0].click();", proximo)
            time.sleep(3)
        except:
            print("ℹ️ Próxima página não encontrada ou fim de páginas.")
            break

    return resultados

def coletar_configuracoes(link):
    driver.get(link)
    time.sleep(2)
    try:
        nome = driver.find_element(By.CSS_SELECTOR, "div.header-product-info--title h1").text
    except:
        nome = "Não encontrado"

    try:
        codigo = driver.find_element(By.CSS_SELECTOR, "div.header-product-info--price p").text
    except:
        codigo = "Não encontrado"

    try:
        preco_usd = driver.find_element(By.CSS_SELECTOR, "div.header-product-info--price div.flex span").text
    except:
        preco_usd = "Não encontrado"

    try:
        preco_brl = driver.find_element(By.CSS_SELECTOR, "div.header-product-info--currency span").text
    except:
        preco_brl = "Não encontrado"

    return f"Nome: {nome}\nCódigo: {codigo}\nPreço USD: {preco_usd}\nPreço BRL: {preco_brl}"

# ---------- COLETA DE DADOS ----------
dados = buscar_notebooks()
lojas = ["Cellshop", "Visão Vip", "Matrix.com"]
for loja in lojas:
    dados.extend(buscar_notebooks(loja))

# ---------- SALVAR TODOS OS NOTEBOOKS ----------
with open("notebooks_todos.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.writer(f)
    writer.writerow(["Nome", "Preço", "Link"])
    writer.writerows(dados)

print("✅ Arquivo notebooks_todos.csv gerado!")

# ---------- RANKING ----------
nomes = [d[0] for d in dados]
ranking = Counter(nomes).most_common()
print("\n--- Ranking dos mais frequentes ---")
for produto, freq in ranking[:10]:
    print(f"{produto} - {freq} vezes")

# ---------- PEGAR TOP 5 E CONFIGS ----------
top_5 = ranking[:5]
detalhes_produtos = []
for nome, _ in top_5:
    for d in dados:
        if d[0] == nome:
            configs = coletar_configuracoes(d[2])
            detalhes_produtos.append({
                "Nome": d[0],
                "Preço": d[1],
                "Link": d[2],
                "Configurações": configs
            })
            break

with open("notebooks_top5_detalhes.csv", "w", newline="", encoding="utf-8") as f:
    writer = csv.DictWriter(f, fieldnames=["Nome", "Preço", "Link", "Configurações"])
    writer.writeheader()
    writer.writerows(detalhes_produtos)

print("✅ Arquivo notebooks_top5_detalhes.csv gerado!")
driver.quit()