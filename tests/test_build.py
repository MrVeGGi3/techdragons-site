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
