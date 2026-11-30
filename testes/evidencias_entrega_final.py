"""Evidências finais de funcionamento (Entrega Final): captura as 10 telas em execução, as telas no celular e as
comparações antes/depois das correções do SCRUM-59. Usa a data real do dia (os status dos avisos acompanham a data).
Uso: python testes/evidencias_entrega_final.py [pasta-da-versao-anterior]
Saída: docs/evidencias-entrega-final/"""
import subprocess, sys, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from playwright.sync_api import sync_playwright

RAIZ = Path(__file__).resolve().parents[1]
ANTES = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
SAIDA = RAIZ / "docs" / "evidencias-entrega-final"
SAIDA.mkdir(parents=True, exist_ok=True)


def servidor(pasta, porta):
    return subprocess.Popen([sys.executable, "-m", "http.server", str(porta), "--directory", str(pasta)],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def cadastrar(page, base, nome, email, tipo):
    page.goto(base + "cadastro.html")
    if page.is_visible("#ja-conectado"):  # só há formulário para quem não está conectado
        page.click("#btn-sair-cadastro")
        page.wait_for_selector("#form-cadastro", state="visible")
    page.fill("#nome", nome)
    page.fill("#email", email)
    page.fill("#senha", "abc123")
    page.fill("#confirmar-senha", "abc123")
    page.select_option("#curso-interesse", "Psicologia")
    page.select_option("#tipo", tipo)
    page.check("#termos")
    page.click("button[type=submit]")
    page.wait_for_url("**/perfil.html")


def foto(page, nome, **kw):
    page.wait_for_timeout(350)
    page.screenshot(path=str(SAIDA / nome), **kw)
    print(nome)


def telas(browser, base):
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    erros = []
    page.on("pageerror", lambda e: erros.append(str(e)))
    page.on("console", lambda m: erros.append(m.text) if m.type == "error" else None)
    page.on("dialog", lambda d: d.accept())
    page.goto(base + "index.html")
    foto(page, "01_inicio.png")
    page.goto(base + "cursos.html")
    page.fill("#busca", "psico")
    foto(page, "02_cursos_busca.png")
    page.goto(base + "cadastro.html")
    page.click("button[type=submit]")
    page.evaluate("window.scrollTo(0, 0)")
    foto(page, "03_cadastro_erros.png", full_page=True)
    page.goto(base + "login.html")
    page.fill("#email", "ninguem@puccampinas.edu.br")
    page.fill("#senha", "abc123")
    page.click("button[type=submit]")
    foto(page, "04_login_sem_conta.png")
    cadastrar(page, base, "Maria da Silva", "maria@puccampinas.edu.br", "estudante")
    page.goto(base + "curso-detalhe.html?id=psicologia")
    page.click("#btn-salvar-interesse")
    foto(page, "05_detalhes_curso_salvo.png")
    page.goto(base + "perfil.html")
    foto(page, "06_perfil.png")
    page.goto(base + "avisos.html")
    foto(page, "07_avisos.png")
    page.goto(base + "avisos.html")
    page.select_option("#categoria", "Graduação")
    page.select_option("#situacao", "urgente")
    if page.is_visible("#proximo-prazo"):  # só quando não há aviso urgente nessa categoria no dia da captura
        page.locator("#avisos-vazio").scroll_into_view_if_needed()
        foto(page, "15_avisos_sem_urgente_proximo_prazo.png")
    page.goto(base + "sobre.html")
    page.locator(".acordeao__botao").first.click()
    page.locator(".acordeao__botao").first.scroll_into_view_if_needed()
    foto(page, "08_sobre_faq.png")
    page.goto(base + "contato.html")
    page.fill("#nome", "Maria da Silva")
    page.fill("#email", "maria@puccampinas.edu.br")
    page.select_option("#assunto", index=1)
    page.fill("#mensagem", "Gostaria de sugerir mais cursos de extensão na plataforma.")
    page.click("button[type=submit]")
    page.evaluate("window.scrollTo(0, 0)")
    foto(page, "09_contato_enviado_e_menu.png")
    cadastrar(page, base, "Rita Responsavel", "rita@puccampinas.edu.br", "responsavel")
    page.goto(base + "painel.html")
    foto(page, "10_painel.png")
    ctx.close()
    # celular (375 px)
    ctx = browser.new_context(viewport={"width": 375, "height": 760})
    page = ctx.new_page()
    page.on("pageerror", lambda e: erros.append(str(e)))
    page.goto(base + "index.html")
    page.click("#menu-toggle")
    foto(page, "11_celular_menu.png")
    page.goto(base + "avisos.html")
    page.locator("#avisos-corpo tr").first.scroll_into_view_if_needed()
    foto(page, "12_celular_avisos.png")
    page.goto(base + "cadastro.html")
    page.locator("#termos").scroll_into_view_if_needed()
    foto(page, "13_celular_cadastro_termos.png")
    page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
    foto(page, "14_celular_rodape.png")
    ctx.close()
    print("erros de JavaScript:", erros if erros else "nenhum")


def recorte(browser, base, nome, largura, altura, preparar):
    ctx = browser.new_context(viewport={"width": largura, "height": altura})
    page = ctx.new_page()
    page.goto(base + nome + ".html")
    preparar(page)
    page.wait_for_timeout(350)
    destino = SAIDA / "_tmp.png"
    page.screenshot(path=str(destino))
    im = Image.open(destino).convert("RGB").copy()
    destino.unlink()
    ctx.close()
    return im


def lado_a_lado(antes, depois, saida, rotulos):
    fonte = ImageFont.truetype("arial.ttf", 22)
    esp, topo = 16, 44
    folha = Image.new("RGB", (antes.width + depois.width + 3 * esp, max(antes.height, depois.height) + topo + esp), "white")
    d = ImageDraw.Draw(folha)
    x = esp
    for im, rot in ((antes, rotulos[0]), (depois, rotulos[1])):
        d.text((x, 10), rot, fill="black", font=fonte)
        folha.paste(im, (x, topo))
        d.rectangle([x - 1, topo - 1, x + im.width, topo + im.height], outline="#6b7280")
        x += im.width + esp
    folha.save(SAIDA / saida)
    print(saida)


srv = [servidor(RAIZ, 5596)]
if ANTES:
    srv.append(servidor(ANTES, 5595))
time.sleep(1.5)
BASE = "http://localhost:5596/src/pages/"
BASE_ANTES = "http://localhost:5595/src/pages/"
try:
    with sync_playwright() as pw:
        b = pw.chromium.launch()
        telas(b, BASE)
        if ANTES:
            fim = lambda p: p.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            termos = lambda p: p.evaluate("document.querySelector('#termos').scrollIntoView({block: 'center'})")
            casos = [
                ("antes_depois_menu_computador.png", "contato", 960, 420, lambda p: None),
                ("antes_depois_cores_inicio.png", "cursos", 960, 640, lambda p: None),
                ("antes_depois_menu_celular.png", "index", 375, 620, lambda p: p.click("#menu-toggle")),
                ("antes_depois_rodape_celular.png", "sobre", 375, 360, fim),
                ("antes_depois_termos_celular.png", "cadastro", 375, 420, termos),
            ]
            for saida, pagina, w, h, prep in casos:
                lado_a_lado(recorte(b, BASE_ANTES, pagina, w, h, prep), recorte(b, BASE, pagina, w, h, prep), saida,
                            ("Antes (4ª entrega)", "Depois (Entrega Final)"))
        b.close()
finally:
    for s in srv:
        s.terminate()
