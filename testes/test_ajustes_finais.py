"""Verifica os quatro ajustes de usabilidade do SCRUM-59 (Entrega Final).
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
        b.close()
finally:
    server.terminate()
print()
print(f"{sum(resultados)}/{len(resultados)} verificações passaram")
sys.exit(0 if all(resultados) else 1)
