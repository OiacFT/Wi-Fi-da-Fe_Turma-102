"""Verifica os quatro ajustes de usabilidade do SCRUM-59 e a correção da opção de cadastro para quem está conectado.
Uso: python testes/test_ajustes_finais.py [chromium|firefox|webkit]"""
import subprocess, sys, time
from datetime import datetime
from pathlib import Path
from playwright.sync_api import sync_playwright

NAVEGADOR = sys.argv[1] if len(sys.argv) > 1 else "chromium"
RAIZ = Path(__file__).resolve().parents[1]
PORT = 5593
# Com a variável de ambiente SITE_URL os testes rodam no site publicado (ex.: https://usuario.github.io/projeto/).
BASE = __import__("os").environ.get("SITE_URL", f"http://localhost:{PORT}/") + "src/pages/"
HOJE = datetime(2026, 10, 21, 10, 0, 0)
PAGINAS = ["index", "login", "cadastro", "cursos", "curso-detalhe", "avisos", "perfil", "painel", "sobre", "contato"]
resultados = []


def check(nome, cond, extra=""):
    resultados.append(bool(cond))
    print(("PASS " if cond else "FAIL ") + nome + (f"  [{extra}]" if extra else ""))


server = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT), "--directory", str(RAIZ)],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
time.sleep(1.2)
try:
    with sync_playwright() as pw:
        b = getattr(pw, NAVEGADOR).launch()
        ctx = b.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.clock.set_fixed_time(HOJE)
        erros = []
        page.on("pageerror", lambda e: erros.append(str(e)))
        faltando = []
        for p in PAGINAS:
            page.goto(BASE + p + ".html")
            if page.locator("#navbar-menu a[href='contato.html']").count() != 1:
                faltando.append(p)
        check("Contato no menu principal nas 10 páginas", not faltando, str(faltando))
        page.goto(BASE + "avisos.html")
        page.select_option("#categoria", "Extensão")
        page.select_option("#situacao", "urgente")
        texto = page.inner_text("#proximo-prazo") if page.is_visible("#proximo-prazo") else ""
        check("Avisos: filtro Urgente vazio mostra o próximo prazo da categoria", "Próximo prazo: 30/10/2026" in texto and "vence em 9 dias" in texto, texto)
        page.select_option("#categoria", "")
        check("Avisos: com aviso urgente na lista, o próximo prazo fica oculto", page.is_hidden("#proximo-prazo") and page.locator("#avisos-corpo tr").count() == 1)
        ctx.close()
        ctx = b.new_context(viewport={"width": 375, "height": 800})
        page = ctx.new_page()
        page.on("pageerror", lambda e: erros.append(str(e)))
        page.goto(BASE + "cadastro.html")
        alturas = page.evaluate("[...document.querySelectorAll('.footer a')].map(a => Math.round(a.getBoundingClientRect().height))")
        check("Celular: links do rodapé com pelo menos 40 px de altura", len(alturas) == 3 and min(alturas) >= 40, str(alturas))
        rotulo = page.evaluate("Math.round(document.querySelector('.rotulo-checkbox').getBoundingClientRect().height)")
        caixa = page.evaluate("Math.round(document.querySelector('.rotulo-checkbox input').getBoundingClientRect().height)")
        check("Celular: rótulo da caixa de seleção com 44 px e caixa com 24 px", rotulo >= 44 and caixa >= 24, f"{rotulo} / {caixa}")
        check("Sem erros de JavaScript", not erros, str(erros))
        ctx.close()
        # ---------- com a conta conectada, nenhuma opção de cadastro aparece ----------
        visiveis = """() => [...document.querySelectorAll('a[href*="cadastro.html"]')]
            .filter(a => a.offsetWidth && a.offsetHeight).map(a => a.textContent.trim())"""
        sobras = []
        for largura in (1280, 375):
            ctx = b.new_context(viewport={"width": largura, "height": 800})
            page = ctx.new_page()
            page.on("pageerror", lambda e: erros.append(str(e)))
            page.goto(BASE + "cadastro.html")
            page.fill("#nome", "Maria da Silva"); page.fill("#email", "maria@puccampinas.edu.br")
            page.fill("#senha", "abc123"); page.fill("#confirmar-senha", "abc123"); page.check("#termos")
            page.click("button[type=submit]"); page.wait_for_url("**/perfil.html")
            for p in PAGINAS:
                page.goto(BASE + p + ".html")
                if largura < 720:
                    page.click("#menu-toggle")
                achados = page.evaluate(visiveis)
                if achados:
                    sobras.append((largura, p, achados))
        check("Conectado: nenhuma das 10 páginas oferece cadastro (computador e celular com o menu aberto)", not sobras, str(sobras))
        page.goto(BASE + "index.html")
        check("Conectado: o botão do destaque no Início leva ao perfil", page.inner_text("#hero-conta") == "Ver meu perfil" and page.get_attribute("#hero-conta", "href") == "perfil.html")
        page.goto(BASE + "cadastro.html")
        check("Conectado: o cadastro mostra o aviso no lugar do formulário", page.is_visible("#ja-conectado") and page.is_hidden("#form-cadastro") and "maria@puccampinas.edu.br" in page.inner_text("#ja-conectado-texto"))
        page.click("#btn-sair-cadastro"); page.wait_for_selector("#form-cadastro", state="visible")
        barra = page.inner_text(".navbar__actions")
        page.goto(BASE + "index.html")
        check("Depois de sair: formulário e opções de cadastro voltam a aparecer", "Criar conta" in barra and page.inner_text("#hero-conta") == "Criar minha conta")
        # página desenhada antes do login e reexibida pelo Voltar (evento pageshow com persisted)
        page.goto(BASE + "cursos.html")
        page.evaluate("iniciarSessao('maria@puccampinas.edu.br', false)")
        with page.expect_navigation():
            page.evaluate("() => { window.dispatchEvent(new PageTransitionEvent('pageshow', { persisted: true })) }")
        page.wait_for_load_state("load")
        check("Voltar: página reexibida da memória é atualizada quando a sessão mudou", "Olá, Maria" in page.inner_text(".navbar__actions"))
        check("Sem erros de JavaScript com a conta conectada", not erros, str(erros))
        ctx.close()
        b.close()
finally:
    server.terminate()
print()
print(f"{sum(resultados)}/{len(resultados)} verificações passaram")
sys.exit(0 if all(resultados) else 1)
