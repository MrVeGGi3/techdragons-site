"""/c: contrato com as mídias impressas, vCard, imagens e o comportamento do c.js."""

from __future__ import annotations

import functools
import glob
import http.server
import os
import re
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest
import yaml

from sitecreator.build import build
from sitecreator.models import Midia
from sitecreator.vcard import _dobra

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from contrato_c import verificar  # noqa: E402


@pytest.fixture(scope="module")
def site(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("site")
    build(ROOT, out)
    return out


# --- contrato (ADR-0005) ---------------------------------------------------------


def test_contrato_ok(site: Path):
    assert verificar(site, ROOT / "data/impressos.yaml") == []


def test_contrato_pega_jogo_impresso_que_sumiu(site: Path, tmp_path: Path):
    imp = tmp_path / "impressos.yaml"
    imp.write_text("- {slug: jogo-sumido, desde: 2027-01-15, midias: [dvd]}\n", encoding="utf-8")
    erros = verificar(site, imp)
    assert "c/index.html: jogo impresso 'jogo-sumido' sumiu da página (QR quebrado)" in erros
    assert "en/c/index.html: jogo impresso 'jogo-sumido' sumiu da página (QR quebrado)" in erros


def test_contrato_pega_arquivo_faltando(site: Path, tmp_path: Path):
    copia = tmp_path / "s"
    shutil.copytree(site, copia)
    (copia / "contato.vcf").unlink()
    assert verificar(copia, ROOT / "data/impressos.yaml") == ["falta contato.vcf"]


# --- HTML da /c --------------------------------------------------------------------


@pytest.mark.parametrize("rel", ["c/index.html", "en/c/index.html"])
def test_pagina_c(site: Path, rel: str):
    html = (site / rel).read_text(encoding="utf-8")
    assert '<meta name="robots" content="noindex, follow">' in html
    assert 'src="/js/c.js"' in html
    # count.js é carregado pelo c.js (com jogo/midia), nunca direto pela página
    assert 'src="/js/count.js"' not in html
    assert f'data-midias="{" ".join(Midia.__args__)}"' in html
    assert 'data-slug="immunition"' in html
    # e-mail em entidades HTML (atrapalha robôs); o texto puro não aparece
    assert "contato@techdragons.dev.br" not in html
    assert "&#99;&#111;&#110;&#116;&#97;&#116;&#111;&#64;" in html
    assert 'href="/contato.vcf"' in html


def test_home_nao_e_noindex(site: Path):
    assert "noindex" not in (site / "index.html").read_text(encoding="utf-8")


def test_imagens_webp_existem_e_nao_vaza_original(site: Path):
    html = (site / "c/index.html").read_text(encoding="utf-8")
    urls = set(re.findall(r'(/img/[^\s",]+)', html))
    assert urls, "nenhuma imagem /img/ na /c"
    for url in urls:
        assert url.endswith(".webp"), url
        assert (site / url.lstrip("/")).is_file(), url
    icones = {"apple-touch-icon.png", "icon-192.png", "icon-512.png", "icon-maskable-512.png"}
    for png in site.rglob("*.png"):
        rel = png.relative_to(site).as_posix()
        # originais em alta só como download explícito do press kit
        assert png.name in icones or rel.startswith("press/arquivos/"), rel


def test_peso_da_c(site: Path):
    """Alvo: < 120 KB sem as imagens de jogo (docs: Performance e Acessibilidade)."""
    arquivos = [
        "c/index.html", "css/site.css", "js/c.js", "js/count.js", "fonts/rubik-black.woff2",
        "assets/brand/techdragons-logo-escuro.svg", "assets/brand/techdragons-icone-escuro.svg",
    ]  # fmt: skip
    total = sum((site / a).stat().st_size for a in arquivos)
    assert total < 120_000, f"/c pesa {total} bytes"


# --- vCard -------------------------------------------------------------------------


def test_vcard(site: Path):
    raw = (site / "contato.vcf").read_bytes()
    assert raw.startswith(b"BEGIN:VCARD\r\nVERSION:3.0\r\n")
    assert raw.endswith(b"END:VCARD\r\n")
    texto = raw.decode()
    assert "FN:Matheus Veras (veggi3)" in texto
    assert "ORG:TechDragons" in texto
    assert "EMAIL;TYPE=INTERNET,WORK:contato@techdragons.dev.br" in texto
    assert "gmail" not in texto.lower() and "TEL" not in texto and "ADR" not in texto


def test_vcard_dobra_linhas_longas():
    linha = "NOTE:" + "ação " * 40
    dobrada = _dobra(linha)
    assert all(len(p.encode()) <= 75 for p in dobrada.split("\r\n"))
    assert dobrada.replace("\r\n ", "") == linha


# --- comportamento do c.js (navegador headless) -----------------------------------


def _chrome() -> str | None:
    for nome in ("chromium", "chromium-browser", "google-chrome", "google-chrome-stable"):
        if caminho := shutil.which(nome):
            return caminho
    achados = sorted(
        glob.glob(os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux*/chrome"))
    )
    return achados[-1] if achados else None


@pytest.fixture(scope="module")
def servidor(tmp_path_factory):
    """Site com um segundo jogo (ordem 0), para ver o destaque reordenar."""
    chrome = _chrome()
    if not chrome:
        pytest.skip("sem Chromium para testar o c.js")
    repo = tmp_path_factory.mktemp("repo")
    for d in ("data", "assets", "templates", "static"):
        shutil.copytree(ROOT / d, repo / d)
    outro = yaml.safe_load((repo / "data/games/immunition.yaml").read_text(encoding="utf-8"))
    outro.update(slug="outro-jogo", title="Outro Jogo", order=0)
    (repo / "data/games/outro-jogo.yaml").write_text(yaml.safe_dump(outro), encoding="utf-8")
    out = repo / "_site"
    build(repo, out)

    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
    handler.log_message = lambda *a: None
    httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield chrome, f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()


def _dom(servidor, caminho: str) -> str:
    chrome, base = servidor
    r = subprocess.run(
        [chrome, "--headless=new", "--no-sandbox", "--disable-gpu", "--virtual-time-budget=3000",
         "--dump-dom", base + caminho],
        capture_output=True, text=True, timeout=60, check=True,
    )  # fmt: skip
    return r.stdout


def _ordem(dom: str) -> list[str]:
    return re.findall(r'<li class="c-jogo[^"]*" data-slug="([a-z0-9-]+)"', dom)


def test_js_sem_parametros(servidor):
    dom = _dom(servidor, "/c/")
    assert _ordem(dom) == ["outro-jogo", "immunition", "higeki-no-fainaru", "linxpand"]
    assert "c-jogo-destaque" not in dom
    assert 'data-contado="/c/"' in dom


def test_js_destaca_o_jogo_do_qr(servidor):
    dom = _dom(servidor, "/c/?jogo=immunition&midia=dvd")
    assert _ordem(dom) == ["immunition", "outro-jogo", "higeki-no-fainaru", "linxpand"]
    assert '<li class="c-jogo c-jogo-destaque" data-slug="immunition">' in dom
    assert re.search(r'<p class="c-selo">Você veio por este jogo</p>', dom)
    assert 'data-contado="/c/?jogo=immunition&amp;midia=dvd"' in dom
    assert 'class="idioma" href="/en/c/?jogo=immunition&amp;midia=dvd"' in dom
    assert 'src="/js/count.js"' in dom  # carregado pelo c.js


def test_js_em_ingles(servidor):
    dom = _dom(servidor, "/en/c/?jogo=immunition&midia=label")
    assert re.search(r'<p class="c-selo">You came for this one</p>', dom)
    assert 'data-contado="/en/c/?jogo=immunition&amp;midia=label"' in dom
    assert 'class="idioma" href="/c/?jogo=immunition&amp;midia=label"' in dom


@pytest.mark.parametrize(
    "query",
    [
        "?jogo=%3Cimg%20src%3Dx%20onerror%3Dalert(1)%3E&midia=%22%3E%3Cscript%3E",
        "?jogo=IMMUNITION&midia=DVD",
        "?jogo=jogo-que-nao-existe&midia=vhs",
    ],
)
def test_js_ignora_valores_invalidos(servidor, query: str):
    dom = _dom(servidor, "/c/" + query)
    assert _ordem(dom) == ["outro-jogo", "immunition", "higeki-no-fainaru", "linxpand"]
    assert "c-jogo-destaque" not in dom
    assert 'data-contado="/c/"' in dom
    assert "onerror" not in dom and "<script>" not in dom
    assert 'class="idioma" href="/en/c/"' in dom


def test_js_midia_sozinha_vai_pro_analytics(servidor):
    dom = _dom(servidor, "/c/?midia=pendrive")
    assert "c-jogo-destaque" not in dom
    assert 'data-contado="/c/?midia=pendrive"' in dom


# --- verificador de links internos (tools/links_internos.py) ------------------------


def test_links_internos(tmp_path: Path):
    from links_internos import verificar as links

    (tmp_path / "en").mkdir()
    (tmp_path / "css").mkdir()
    (tmp_path / "css/a.css").write_text("", encoding="utf-8")
    (tmp_path / "en/index.html").write_text("", encoding="utf-8")
    (tmp_path / "index.html").write_text(
        '<a href="/en/">ok</a><a href="#x">ok</a><a href="https://x.dev/nada">externo</a>'
        '<a href="&#109;ailto:a@b.c">ok</a><link href="/css/a.css?v=1">'
        '<img src="/img/falta.webp" srcset="/css/a.css 1w, /img/falta2.webp 2w">'
        '<a href="/sobre/">quebrado</a>',
        encoding="utf-8",
    )
    assert links(tmp_path) == [
        "/img/falta.webp  (em index.html)",
        "/img/falta2.webp  (em index.html)",
        "/sobre/  (em index.html)",
    ]
