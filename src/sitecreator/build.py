"""Gera _site/ a partir de data/, templates/, static/ e assets/.

Cada página existe em PT-BR (raiz) e EN (/en/), com o mesmo caminho depois do prefixo.
"""

from __future__ import annotations

import shutil
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any, get_args

from jinja2 import Environment, FileSystemLoader, StrictUndefined, select_autoescape
from markupsafe import Markup

from .data import SiteData, load
from .i18n import LANGS, UI, Lang, tr
from .images import ImagePipeline
from .models import Midia
from .vcard import vcard

# Extensões que o molde pode servir direto de assets/. Imagens raster passam pelo
# pipeline de WebP (ainda não implementado): nunca copiar os originais em alta.
ASSET_DIRETO = {".svg"}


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


@dataclass
class Page:
    path: str  # caminho sem prefixo de idioma, sempre terminando em "/" (ex.: "/", "/jogos/")
    template: str
    section: str | None = None  # item do menu marcado com aria-current
    title: dict[str, str] | None = None  # por idioma; None = só o nome do estúdio
    noindex: bool = False  # /c: a página de busca é a home (docs: SEO)
    ctx: dict[str, Any] = field(default_factory=dict)


@dataclass
class Builder:
    root: Path
    out: Path
    site: SiteData
    _assets: set[str] = field(default_factory=set)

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

    def asset(self, rel: str) -> str:
        """URL pública de um arquivo de assets/ (registrado para cópia)."""
        p = Path(rel)
        if p.suffix not in ASSET_DIRETO:
            raise ValueError(f"{rel}: só {ASSET_DIRETO} podem ser copiados direto")
        if not (self.root / p).is_file():
            raise FileNotFoundError(rel)
        self._assets.add(rel)
        return "/" + rel

    def pages(self) -> list[Page]:
        return [
            Page("/", "home.html", section="inicio"),
            Page("/c/", "c.html", noindex=True),
        ]

    def render(self, page: Page, lang: Lang) -> str:
        cfg = self.site.creator.site
        outro = next(lg for lg in LANGS if lg != lang)

        def url(path: str, lg: Lang = lang) -> str:
            return lg.prefix + path

        ctx = {
            "lang": lang,
            "ui": UI[lang.code],
            "t": lambda v: tr(v, lang),
            "url": url,
            "asset": self.asset,
            "picture": self.images.picture,
            "creator": self.site.creator,
            "studio": self.site.creator.studio,
            "developer": self.site.creator.developer,
            "games": self.site.games,
            "midias": get_args(Midia),
            "page": page,
            "page_title": (page.title or {}).get(lang.code),
            "canonical": cfg.base_url + url(page.path),
            "alternates": [(lg.html, cfg.base_url + url(page.path, lg)) for lg in LANGS],
            "outro_idioma": outro,
            "outro_url": url(page.path, outro),
            "csp": csp(cfg.goatcounter),
            "goatcounter": f"https://{cfg.goatcounter}.goatcounter.com/count",
            "ano": date.today().year,
            **page.ctx,
        }
        return self.env.get_template(page.template).render(ctx)

    def build(self) -> list[Path]:
        if self.out.exists():
            shutil.rmtree(self.out)
        shutil.copytree(self.root / "static", self.out)
        escritos = []
        for page in self.pages():
            for lang in LANGS:
                dest = self.out / (lang.prefix + page.path).lstrip("/") / "index.html"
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
        return escritos


def build(root: Path, out: Path | None = None) -> tuple[SiteData, list[Path]]:
    site = load(root)
    builder = Builder(root=root, out=out or root / "_site", site=site)
    return site, builder.build()
