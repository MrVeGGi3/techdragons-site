"""Gera _site/ a partir de data/, templates/, static/ e assets/.

Cada página existe em PT-BR (raiz) e EN (/en/), com o mesmo caminho depois do prefixo.
A exceção é /404.html: o GitHub Pages serve um arquivo só, então ele é bilíngue.
"""

from __future__ import annotations

import hashlib
import io
import shutil
import zipfile
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, get_args

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

from .data import SiteData, load
from .i18n import EN, LANGS, PLATAFORMAS, PRECOS, PT, UI, Lang, data_lancamento, rotulo, tr
from .icones import icone, icone_url
from .images import ImagePipeline
from .models import Game, Midia
from .vcard import vcard

# Extensões que o molde pode servir direto de assets/. Imagens raster passam pelo
# pipeline de WebP: os originais em alta só saem como download explícito do press kit.
ASSET_DIRETO = {".svg"}
DOWNLOAD_PREFIXO = "press/arquivos"
LOGO_MONO = "assets/brand/techdragons-logo-mono.svg"
# Data fixa dentro dos zips: o mesmo conteúdo gera sempre os mesmos bytes
ZIP_DATA = (1980, 1, 1, 0, 0, 0)


def csp(goatcounter: str) -> str:
    """CSP decidida em docs/04-Seguranca/Cabecalhos e CSP.md (vai em <meta>)."""
    gc = f"https://{goatcounter}.goatcounter.com"
    return "; ".join(
        [
            "default-src 'self'",
            "script-src 'self'",
            f"connect-src 'self' {gc}",
            f"img-src 'self' data: {gc}",
            "style-src 'self'",
            "font-src 'self'",
            "frame-src 'none'",
            "base-uri 'self'",
            "form-action 'none'",
            "object-src 'none'",
            "upgrade-insecure-requests",
        ]
    )


def entidades(texto: str) -> Markup:
    """Escreve cada caractere como entidade HTML: atrapalha robôs que coletam e-mails."""
    # Seguro: a saída só tem entidades numéricas (&#NNN;), nunca texto cru
    return Markup("".join(f"&#{ord(c)};" for c in texto))  # noqa: S704


def zip_deterministico(arquivos: dict[str, bytes]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for nome, conteudo in arquivos.items():
            info = zipfile.ZipInfo(nome, date_time=ZIP_DATA)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o644 << 16
            z.writestr(info, conteudo, compresslevel=9)
    return buf.getvalue()


def tamanho(n: int) -> str:
    return f"{n / 1_000_000:.1f} MB" if n >= 1_000_000 else f"{max(1, round(n / 1000))} KB"


@dataclass
class Page:
    path: str  # caminho sem prefixo de idioma, terminando em "/" (ou "/404.html")
    template: str
    section: str | None = None  # item do menu marcado com aria-current
    title: str | None = None  # chave em UI, ou título literal (ex.: nome do jogo)
    title_literal: bool = False
    description: Any = None  # Text do data/ para o <meta description>; None = do estúdio
    noindex: bool = False  # /c e 404 (docs: SEO)
    langs: tuple[Lang, ...] = LANGS
    ctx: dict[str, Any] = field(default_factory=dict)


@dataclass
class Builder:
    root: Path
    out: Path
    site: SiteData
    _assets: set[str] = field(default_factory=set)
    _downloads: set[str] = field(default_factory=set)
    _zips: dict[str, bytes] = field(default_factory=dict)  # URL -> bytes

    def __post_init__(self) -> None:
        self.env = Environment(
            loader=FileSystemLoader(self.root / "templates"),
            autoescape=select_autoescape(["html"]),
            undefined=StrictUndefined,
            trim_blocks=True,
            lstrip_blocks=True,
            keep_trailing_newline=True,
        )
        self.env.filters["entidades"] = entidades
        self.images = ImagePipeline(self.root, self.out)

    def estatico(self, rel: str) -> str:
        """URL de static/ com ?v=<hash>: mudou o arquivo, o navegador baixa de novo."""
        h = hashlib.sha256((self.root / "static" / rel).read_bytes()).hexdigest()[:10]
        return f"/{rel}?v={h}"

    def asset(self, rel: str) -> str:
        """URL pública de um arquivo de assets/ (registrado para cópia)."""
        p = Path(rel)
        if p.suffix not in ASSET_DIRETO:
            raise ValueError(f"{rel}: só {ASSET_DIRETO} podem ser copiados direto")
        if not (self.root / p).is_file():
            raise FileNotFoundError(rel)
        self._assets.add(rel)
        return "/" + rel

    def download(self, rel: str) -> dict[str, str]:
        """Original em alta para o press kit: copiado como está, em /press/arquivos/."""
        p = self.root / rel
        if not p.is_file():
            raise FileNotFoundError(rel)
        self._downloads.add(rel)
        nome = Path(rel).relative_to("assets") if rel.startswith("assets/") else Path(rel)
        return {
            "url": f"/{DOWNLOAD_PREFIXO}/{nome.as_posix()}",
            "formato": p.suffix.lstrip(".").upper(),
            "tamanho": tamanho(p.stat().st_size),
        }

    def _com_png(self, rels: list[str]) -> list[str]:
        """Cada arquivo e, se houver, o PNG irmão de um SVG (ex.: logo.svg + logo.png)."""
        saida = []
        for rel in rels:
            saida.append(rel)
            png = Path(rel).with_suffix(".png")
            if Path(rel).suffix == ".svg" and (self.root / png).is_file():
                saida.append(png.as_posix())
        return saida

    def _pacote(self, nome: str, pasta: str, rels: list[str], creditos: str) -> dict[str, str]:
        url = f"/{DOWNLOAD_PREFIXO}/{nome}"
        if url not in self._zips:
            arquivos = {f"{pasta}/CREDITOS.txt": creditos.encode()}
            base = Path(rels[0]).parent
            for rel in rels:
                p = Path(rel)
                dentro = p.relative_to(base) if p.is_relative_to(base) else Path(p.name)
                arquivos[f"{pasta}/{dentro.as_posix()}"] = (self.root / rel).read_bytes()
            self._zips[url] = zip_deterministico(arquivos)
        return {"url": url, "formato": "ZIP", "tamanho": tamanho(len(self._zips[url]))}

    def _rodape_creditos(self) -> list[str]:
        studio = self.site.creator.studio
        press = self.site.creator.site.base_url + "/press/"
        linhas = []
        for lang in (PT, EN):
            linhas += ["", f"{UI[lang.code]['politica_uso']}:", tr(studio.press_policy, lang)]
        linhas += ["", f"Press kit: {press}", f"Contato / Contact: {studio.email}", ""]
        return linhas

    def pacote_logos(self) -> dict[str, str]:
        studio = self.site.creator.studio
        rels = self._com_png(
            [studio.logo, studio.logo_dark, LOGO_MONO, studio.icon, studio.icon_dark]
        )
        ano = date.today().year
        texto = [
            f"{studio.name} — logos",
            "",
            f"{UI[PT.code]['logo_por']} {studio.logo_credit}.",
            f"{UI[EN.code]['logo_por']} {studio.logo_credit}.",
            f"© {studio.founded}\u2013{ano} {studio.name}. Todos os direitos reservados. "
            "All rights reserved.",
            *self._rodape_creditos(),
        ]
        return self._pacote("techdragons-logos.zip", "techdragons-logos", rels, "\n".join(texto))

    def pacote_jogo(self, game: Game) -> dict[str, str]:
        rels = [game.cover, *self._com_png([game.logo] if game.logo else []), *game.screenshots]
        texto = [f"{game.title} — press kit", "", "Créditos / Credits:"]
        for c in game.credits:
            texto.append(f"- {c.name} — {tr(c.role, PT)} / {tr(c.role, EN)}")
        texto += self._rodape_creditos()
        return self._pacote(f"{game.slug}-press.zip", f"{game.slug}-press", rels, "\n".join(texto))

    def pages(self) -> list[Page]:
        pages = [
            Page("/", "home.html", section="inicio"),
            Page("/c/", "c.html", noindex=True, title="c_titulo"),
            Page("/jogos/", "jogos.html", section="jogos", title="jogos_titulo"),
            Page("/sobre/", "sobre.html", section="sobre", title="sobre"),
            Page("/contato/", "contato.html", section="contato", title="contato"),
            Page("/press/", "press.html", section="press", title="press"),
            Page("/privacidade/", "privacidade.html", title="privacidade_titulo"),
            Page("/termos/", "termos.html", title="termos_titulo"),
            Page(
                "/tiktok/retorno/",
                "tiktok_retorno.html",
                noindex=True,
                title="tiktok_retorno_titulo",
                langs=(PT,),
            ),
            Page("/404.html", "404.html", noindex=True, title="nao_encontrada", langs=(PT,)),
        ]
        for g in self.site.games:
            pages.append(
                Page(
                    f"/jogos/{g.slug}/",
                    "jogo.html",
                    section="jogos",
                    title=g.title,
                    title_literal=True,
                    description=g.tagline,
                    ctx={"game": g},
                )
            )
        return pages

    def render(self, page: Page, lang: Lang) -> str:
        cfg = self.site.creator.site
        outro = next(lg for lg in LANGS if lg != lang)

        def url(path: str, lg: Lang = lang) -> str:
            return lg.prefix + path

        if page.title is None:
            page_title = None
        elif page.title_literal:
            page_title = page.title
        else:
            page_title = UI[lang.code][page.title]

        ctx = {
            "lang": lang,
            "ui": UI[lang.code],
            "t": lambda v: tr(v, lang),
            "url": url,
            "asset": self.asset,
            "estatico": self.estatico,
            "download": self.download,
            "pacote_logos": self.pacote_logos,
            "pacote_jogo": self.pacote_jogo,
            "icone": icone,
            "icone_url": icone_url,
            "picture": self.images.picture,
            "plataforma": lambda p: rotulo(PLATAFORMAS, p, lang),
            "preco": lambda p: rotulo(PRECOS, p, lang),
            "lancamento": lambda g: data_lancamento(g, lang),
            "creator": self.site.creator,
            "studio": self.site.creator.studio,
            "developer": self.site.creator.developer,
            "games": self.site.games,
            "midias": get_args(Midia),
            "page": page,
            "page_title": page_title,
            "page_description": tr(page.description or self.site.creator.studio.description, lang),
            "canonical": cfg.base_url + url(page.path),
            "alternates": [(lg.html, cfg.base_url + url(page.path, lg)) for lg in page.langs],
            "outro_idioma": outro,
            "outro_url": url(page.path, outro),
            "csp": csp(cfg.goatcounter),
            "goatcounter": f"https://{cfg.goatcounter}.goatcounter.com/count",
            "ano": date.today().year,
            **page.ctx,
        }
        return self.env.get_template(page.template).render(ctx)

    def _destino(self, page: Page, lang: Lang) -> Path:
        caminho = (lang.prefix + page.path).lstrip("/")
        if caminho.endswith(".html"):
            return self.out / caminho
        return self.out / caminho / "index.html"

    def build(self) -> list[Path]:
        if self.out.exists():
            shutil.rmtree(self.out)
        shutil.copytree(self.root / "static", self.out)
        escritos = []
        for page in self.pages():
            for lang in page.langs:
                dest = self._destino(page, lang)
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(self.render(page, lang), encoding="utf-8")
                escritos.append(dest)
        if self.site.creator.site.vcard:
            vcf = self.out / "contato.vcf"
            vcf.write_bytes(vcard(self.site.creator).encode())
            escritos.append(vcf)
        for rel in sorted(self._assets):
            dest = self.out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.root / rel, dest)
        for url, conteudo in sorted(self._zips.items()):
            dest = self.out / url.lstrip("/")
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(conteudo)
        for rel in sorted(self._downloads):
            dest = self.out / self.download(rel)["url"].lstrip("/")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.root / rel, dest)
        return escritos


def build(root: Path, out: Path | None = None) -> tuple[SiteData, list[Path]]:
    site = load(root)
    builder = Builder(root=root, out=out or root / "_site", site=site)
    return site, builder.build()
