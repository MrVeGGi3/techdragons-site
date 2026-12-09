"""Molde base: o site gerado respeita CSP, idiomas, acessibilidade e privacidade."""

from __future__ import annotations

import hashlib
import re
from html.parser import HTMLParser
from pathlib import Path

import pytest

from sitecreator.__main__ import main
from sitecreator.build import Builder, build, csp
from sitecreator.data import load

ROOT = Path(__file__).resolve().parents[1]

AUTORES_IMMUNITION = [
    "Matheus Veras Soares",
    "Lucas Camillo dos Reis",
    "Daniel Marto da Silva",
    "Pedro Jorge Veloso Ferreira Achetta",
]

# count.js do GoatCounter v2.7.0, copiado à mão (docs: Analytics, Supply Chain).
# Se mudar, foi de propósito: atualize o hash junto com a versão.
COUNT_JS_SHA256 = "030ad75a7c80a04107a9b91f79e4b1572da0a583a80a9b67e111b310da11cbe9"


class Coletor(HTMLParser):
    """Junta as tags e atributos de uma página para os testes."""

    def __init__(self) -> None:
        super().__init__()
        self.tags: list[tuple[str, dict[str, str | None]]] = []
        self.inline_script = False
        self.inline_style = False
        self._em: str | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.append((tag, a))
        self._em = tag
        if "style" in a or any(k.startswith("on") for k in a):
            self.inline_style = True  # atributo style= ou handler on*= (bloqueados pela CSP)

    def handle_endtag(self, tag):
        self._em = None

    def handle_data(self, data):
        if self._em == "script" and data.strip():
            self.inline_script = True
        if self._em == "style" and data.strip():
            self.inline_style = True

    def find(self, tag: str, **attrs: str) -> list[dict[str, str | None]]:
        return [
            a for t, a in self.tags if t == tag and all(a.get(k) == v for k, v in attrs.items())
        ]


@pytest.fixture(scope="module")
def site(tmp_path_factory) -> Path:
    out = tmp_path_factory.mktemp("site")
    build(ROOT, out)
    return out


def _parse(path: Path) -> Coletor:
    c = Coletor()
    c.feed(path.read_text(encoding="utf-8"))
    return c


def _paginas(site: Path) -> list[Path]:
    return sorted(site.rglob("*.html"))


def test_paginas_nos_dois_idiomas(site: Path):
    assert (site / "index.html").is_file()
    assert (site / "en/index.html").is_file()


def test_arquivos_estaticos(site: Path):
    for rel in [
        "CNAME", "favicon.svg", "favicon.ico", "robots.txt", "css/site.css", "js/count.js",
        "fonts/rubik-black.woff2", "fonts/OFL.txt", "assets/brand/techdragons-icone-escuro.svg",
    ]:  # fmt: skip
        assert (site / rel).is_file(), rel


def test_count_js_fixado(site: Path):
    assert hashlib.sha256((site / "js/count.js").read_bytes()).hexdigest() == COUNT_JS_SHA256


def test_csp_em_toda_pagina_e_sem_inline(site: Path):
    esperado = csp("techdragons")
    assert "'unsafe-inline'" not in esperado and "frame-src 'none'" in esperado
    for p in _paginas(site):
        c = _parse(p)
        metas = c.find("meta", **{"http-equiv": "Content-Security-Policy"})
        assert [m["content"] for m in metas] == [esperado], p
        assert not c.inline_script, f"{p}: <script> inline é bloqueado pela CSP"
        assert not c.inline_style, f"{p}: style/on* inline é bloqueado pela CSP"
        for s in c.find("script"):
            assert s.get("src", "").startswith("/"), f"{p}: script externo {s}"


def test_goatcounter(site: Path):
    c = _parse(site / "index.html")
    (tag,) = c.find("script", src="/js/count.js")
    assert tag["data-goatcounter"] == "https://techdragons.goatcounter.com/count"
    assert "async" in tag


@pytest.mark.parametrize(
    ("rel", "lang", "outro"),
    [("index.html", "pt-BR", "/en/"), ("en/index.html", "en", "/")],
)
def test_idioma(site: Path, rel: str, lang: str, outro: str):
    c = _parse(site / rel)
    assert c.find("html")[0]["lang"] == lang
    hreflangs = {a["hreflang"]: a["href"] for a in c.find("link", rel="alternate")}
    assert hreflangs == {
        "pt-BR": "https://techdragons.dev.br/",
        "en": "https://techdragons.dev.br/en/",
        "x-default": "https://techdragons.dev.br/",
    }
    (troca,) = [a for a in c.find("a") if a.get("class") == "idioma"]
    assert troca["href"] == outro


def test_acessibilidade_basica(site: Path):
    for p in _paginas(site):
        c = _parse(p)
        assert c.find("a", href="#conteudo"), f"{p}: falta 'pular para o conteúdo'"
        assert c.find("main", id="conteudo"), p
        assert len(c.find("h1")) == 1, f"{p}: precisa de exatamente um <h1>"
        for img in c.find("img"):
            assert "alt" in img, f"{p}: <img> sem alt: {img}"
            assert img.get("width") and img.get("height"), f"{p}: <img> sem width/height"


def test_links_externos_sao_https(site: Path):
    for p in _paginas(site):
        for a in _parse(p).find("a"):
            href = a.get("href") or ""
            assert not href.startswith("http://"), f"{p}: {href}"


def test_sem_dados_pessoais(site: Path):
    proibido = re.compile(r"@gmail\.com|\+55\s?\d|\(\d{2}\)\s?\d{4,5}-\d{4}")
    for p in _paginas(site):
        assert not proibido.search(p.read_text(encoding="utf-8")), p


def test_nao_copia_raster_original():
    b = Builder(root=ROOT, out=ROOT / "_nao_usado", site=load(ROOT))
    with pytest.raises(ValueError, match="só"):
        b.asset("assets/games/immunition/cover.png")


def test_cli_build(tmp_path: Path, capsys):
    assert main(["--root", str(ROOT), "build", "--out", str(tmp_path / "s")]) == 0
    assert "página(s)" in capsys.readouterr().out
    assert (tmp_path / "s/index.html").is_file()


# --- páginas do site -------------------------------------------------------------------

PAGINAS = [
    "",
    "jogos/",
    "jogos/immunition/",
    "sobre/",
    "contato/",
    "press/",
    "privacidade/",
    "termos/",
    "c/",
]


def _html(site: Path, rel: str) -> str:
    return (site / rel).read_text(encoding="utf-8")


@pytest.mark.parametrize("pagina", PAGINAS)
def test_toda_pagina_nos_dois_idiomas(site: Path, pagina: str):
    assert (site / pagina / "index.html").is_file()
    assert (site / "en" / pagina / "index.html").is_file()


def test_links_internos_sem_404(site: Path):
    import sys

    sys.path.insert(0, str(ROOT / "tools"))
    from links_internos import verificar

    assert verificar(site) == []


def test_404(site: Path):
    html = _html(site, "404.html")
    c = _parse(site / "404.html")
    assert not c.find("link", rel="canonical"), "404 não tem canonical"
    assert not [a for a in c.find("a") if a.get("class") == "idioma"]
    assert '<meta name="robots" content="noindex, follow">' in html
    assert "This page flew back to the lair." in html
    for a in c.find("a"):
        href = a.get("href") or ""
        assert href.startswith(("/", "#", "https://", "&")) or href.startswith("mailto"), href


def test_pagina_do_jogo(site: Path):
    pt = _html(site, "jogos/immunition/index.html")
    en = _html(site, "en/jogos/immunition/index.html")
    assert "<title>Immunition · TechDragons</title>" in pt
    assert '<meta name="description" content="Aprenda, Preserve, Proteja!">' in pt
    assert "abril de 2024" in pt and "April 2024" in en
    assert "3.0 (2026)" in pt
    assert "PC (Windows/Linux)" in pt and "Navegador" in pt and "Web browser" in en
    assert "6 anos (autoclassificação)" in pt and "6 years (self-rated)" in en
    for nome in ["Matheus Veras Soares", "Lucas Camillo dos Reis", "Daniel Marto da Silva",
                 "Pedro Jorge Veloso Ferreira Achetta"]:  # fmt: skip
        assert nome in pt, nome
    assert 'href="https://veggi3.itch.io/immunition-final">Jogar agora' in pt
    assert "<iframe" not in pt  # sem embed (docs: Pagina de Jogo)
    c = _parse(site / "jogos/immunition/index.html")
    assert c.find("a", href="/jogos/", **{"aria-current": "true"})


def test_menu_marca_a_pagina_atual(site: Path):
    c = _parse(site / "sobre/index.html")
    assert c.find("a", href="/sobre/", **{"aria-current": "page"})


def test_sobre(site: Path):
    html = _html(site, "sobre/index.html")
    assert "Godot (GDScript)" in html and "Unity (C#)" in html
    assert "Programação e som" in html  # papel dele no Immunition, tirado dos créditos
    assert 'href="/contato.vcf"' in html


def test_privacidade_cita_os_servicos(site: Path):
    for rel in ("privacidade/index.html", "en/privacidade/index.html"):
        html = _html(site, rel)
        for servico in ("GoatCounter", "GitHub Pages", "ImprovMX"):
            assert servico in html, (rel, servico)


def test_retorno_do_tiktok_sem_contagem(site: Path):
    html = _html(site, "tiktok/retorno/index.html")
    assert '<meta name="robots" content="noindex, follow">' in html
    assert "count.js" not in html, "o código do login não pode ir para o GoatCounter"
    assert "seb-publish --login tiktok" in html


def test_press_kit_downloads(site: Path):
    html = _html(site, "press/index.html")
    c = _parse(site / "press/index.html")
    baixaveis = [a["href"] for a in c.find("a") if "download" in a]
    assert any(h.endswith("techdragons-logo.svg") for h in baixaveis)
    assert any(h.endswith("immunition/cover.png") for h in baixaveis)
    assert sum("immunition/screenshots/" in h for h in baixaveis) == 5
    for h in baixaveis:
        assert (site / h.lstrip("/")).is_file(), h
    assert "Logo por Daniel Marto da Silva" in html
    assert 'id="jogo-immunition"' in html  # âncora usada pela página do jogo


def test_estudio_tem_um_fundador(site: Path):
    """Lucas e Daniel aparecem só nos créditos do Immunition e (Daniel) no do logo."""
    for rel in ("index.html", "en/index.html", "sobre/index.html", "en/sobre/index.html"):
        html = _html(site, rel)
        for termo in ("Lucas Camillo dos Reis", "cofund", "co-found"):
            assert termo not in html, (rel, termo)
    rotulos = {"press/index.html": "<dt>Fundador</dt>", "en/press/index.html": "<dt>Founder</dt>"}
    for rel, rotulo in rotulos.items():
        html = _html(site, rel)
        estudio = html.split('id="titulo-estudio"')[1].split('id="titulo-logos"')[0]
        assert rotulo in estudio, rel
        for termo in ("Lucas", "Daniel", "cofund", "co-found"):
            assert termo not in estudio, (rel, termo)


def test_icones_nos_links_externos(site: Path):
    from sitecreator.icones import ICONES

    for nome, caminho in ICONES.items():  # só comandos de desenho, nada que vire HTML
        assert re.fullmatch(r"[MmLlHhVvCcSsQqTtAaZz0-9.,\- ]+", caminho), nome
    for p in _paginas(site):
        c = _parse(p)
        svgs = c.find("svg", **{"class": "icone"})
        assert svgs, p  # rodapé: e-mail, itch.io e Ko-fi
        assert all(s.get("aria-hidden") == "true" for s in svgs), p
    contato = _html(site, "contato/index.html")
    for destino in ("github.com", "linkedin.com", "itch.io", "ko-fi.com"):
        trecho = contato.split(destino, 1)[1][:200]
        assert '<svg class="icone"' in trecho, destino


def test_press_kit_politica_e_zips(site: Path):
    import zipfile

    pt = _html(site, "press/index.html")
    en = _html(site, "en/press/index.html")
    assert "Política de uso" in pt and "monetizar" in pt
    assert "Usage policy" in en and "monetize" in en
    zips = {
        "techdragons-logos.zip": ["CREDITOS.txt", "techdragons-logo.svg", "techdragons-logo.png"],
        "immunition-press.zip": ["CREDITOS.txt", "cover.png", "logo.svg", "logo.png"],
    }
    for nome, esperados in zips.items():
        assert f'href="/press/arquivos/{nome}" download' in pt, nome
        with zipfile.ZipFile(site / "press/arquivos" / nome) as z:
            pasta = nome.removesuffix(".zip")
            nomes = z.namelist()
            for e in esperados:
                assert f"{pasta}/{e}" in nomes, (nome, e)
            assert all(i.date_time == (1980, 1, 1, 0, 0, 0) for i in z.infolist())
            creditos = z.read(f"{pasta}/CREDITOS.txt").decode()
            assert "Política de uso" in creditos and "Usage policy" in creditos
            if pasta == "techdragons-logos":
                assert "Logo por Daniel Marto da Silva" in creditos
            else:
                assert sum(n.startswith(f"{pasta}/screenshots/") for n in nomes) == 5
                for autor in AUTORES_IMMUNITION:
                    assert autor in creditos, autor


def test_css_com_versao(site: Path):
    """O ?v= muda junto com o site.css: sem isso o navegador usa o CSS antigo do cache."""
    h = hashlib.sha256((site / "css/site.css").read_bytes()).hexdigest()[:10]
    for p in _paginas(site):
        assert f'href="/css/site.css?v={h}"' in p.read_text(encoding="utf-8"), p
