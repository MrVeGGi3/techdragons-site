"""Modelos dos dados do site (data/*.yaml), validados com pydantic.

Regras em docs/03-Arquitetura/Modelo de Dados.md. Um erro de dado quebra o build, nunca o site.
"""

from __future__ import annotations

import re
from datetime import date
from pathlib import Path
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationInfo, model_validator

SLUG_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
EMAIL_RE = re.compile(r"^[a-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,}$")

# ids de plataforma do SEB (docs do SEB: Plataformas de Distribuicao) + `web`
Platform = Literal["pc", "portatil", "switch", "console", "retro-cartucho", "retro-disco", "web"]
# valores de `?midia=` (iguais aos `formats` do SEB)
Midia = Literal["dvd", "bluray", "cd", "label", "switch", "pendrive", "microsd"]


def _https(url: str) -> str:
    if not url.startswith("https://") or len(url) <= len("https://"):
        raise ValueError(f"URL externa precisa começar com https:// ({url!r})")
    if any(c.isspace() for c in url):
        raise ValueError(f"URL com espaço ({url!r})")
    return url


def _slug(value: str) -> str:
    if not SLUG_RE.fullmatch(value):
        raise ValueError(f"slug inválido {value!r}: use só [a-z0-9-], sem hífen no começo/fim")
    return value


def _asset(path: str, info: ValidationInfo) -> str:
    """Caminho relativo à raiz do repositório; precisa existir se a raiz foi informada."""
    if path.startswith("/") or ".." in Path(path).parts:
        raise ValueError(f"caminho de arquivo deve ser relativo à raiz, sem '..' ({path!r})")
    root = (info.context or {}).get("root")
    if root is not None and not (Path(root) / path).is_file():
        raise ValueError(f"arquivo não encontrado: {path}")
    return path


HttpsUrl = Annotated[str, AfterValidator(_https)]
Slug = Annotated[str, AfterValidator(_slug)]
AssetPath = Annotated[str, AfterValidator(_asset)]


class Model(BaseModel):
    """Base: campo desconhecido é erro (pega erro de digitação no YAML)."""

    model_config = ConfigDict(extra="forbid", frozen=True, str_strip_whitespace=True)


class Text(Model):
    """Texto bilíngue. `pt` é obrigatório; falta de `en` vira aviso (ver loader)."""

    pt: str = Field(min_length=1)
    en: str | None = Field(default=None, min_length=1)


class TextList(Model):
    pt: list[Annotated[str, Field(min_length=1)]] = Field(min_length=1)
    en: list[Annotated[str, Field(min_length=1)]] | None = None


# --- creator.yaml -------------------------------------------------------------


class Founder(Model):
    name: str
    handle: str | None = None
    link: HttpsUrl | None = None


class Support(Model):
    kofi: HttpsUrl | None = None


class StudioLinks(Model):
    itch: HttpsUrl | None = None
    steam: HttpsUrl | None = None
    support: Support | None = None


class Studio(Model):
    name: str
    tagline: Text
    description: Text
    description_long: Text
    logo: AssetPath
    logo_dark: AssetPath
    icon: AssetPath  # só o dragão (cabeçalho), fundo claro
    icon_dark: AssetPath
    founded: int = Field(ge=2000, le=2100)
    founders: list[Founder] = Field(min_length=1)
    logo_credit: str
    press_policy: Text  # política de uso para vídeos/streams (press kit + CREDITOS.txt)
    location: Text
    email: str
    links: StudioLinks

    @model_validator(mode="after")
    def _email(self) -> Studio:
        if not EMAIL_RE.fullmatch(self.email):
            raise ValueError(f"e-mail inválido: {self.email!r}")
        return self


class DeveloperLinks(Model):
    github: HttpsUrl | None = None
    linkedin: HttpsUrl | None = None
    itch: HttpsUrl | None = None
    portfolio: HttpsUrl | None = None  # só vCard/LinkedIn, não vira link nas páginas


class Developer(Model):
    name: str
    handle: str
    role: Text
    bio_short: Text
    bio: Text
    bio_third_person: Text
    avatar: AssetPath
    skills: list[str] = []  # tecnologias em destaque (/sobre/)
    links: DeveloperLinks


class SiteConfig(Model):
    base_url: HttpsUrl
    languages: list[Literal["pt-BR", "en"]] = Field(min_length=1)
    goatcounter: Annotated[str, Field(pattern=r"^[a-z0-9-]+$")]
    vcard: bool = True

    @property
    def domain(self) -> str:
        return self.base_url.removeprefix("https://").split("/")[0]


class Creator(Model):
    studio: Studio
    developer: Developer
    site: SiteConfig

    @model_validator(mode="after")
    def _email_do_dominio(self) -> Creator:
        # O e-mail público é sempre do domínio: o pessoal nunca vai para o site (Privacidade e LGPD)
        if not self.studio.email.endswith("@" + self.site.domain):
            dominio = self.site.domain
            raise ValueError(f"studio.email deve ser @{dominio} (e-mail pessoal nunca vai ao site)")
        if "pt-BR" not in self.site.languages:
            raise ValueError("site.languages precisa incluir pt-BR (idioma padrão)")
        return self


# --- games/<slug>.yaml --------------------------------------------------------


class GameLinks(Model):
    itch: HttpsUrl | None = None
    steam: HttpsUrl | None = None
    play_web: HttpsUrl | None = None
    source: HttpsUrl | None = None
    donate: HttpsUrl | None = None


class Version(Model):
    number: str
    year: int = Field(ge=2000, le=2100)


class Rating(Model):
    age: int = Field(ge=0, le=18)
    source: Literal["autoclassificacao", "oficial"]


class Credit(Model):
    name: str
    role: Text
    link: HttpsUrl | None = None


class Game(Model):
    slug: Slug
    title: str
    featured: bool = False
    order: int = 100
    status: Literal["em-desenvolvimento", "lancado"]
    release_date: date | None = None
    release_year: int | None = Field(default=None, ge=2000, le=2100)
    release_month: int | None = Field(default=None, ge=1, le=12)
    platforms: list[Platform] = Field(min_length=1)
    engine: str
    price: Literal["free", "paid", "pwyw"]
    tagline: Text
    description: Text
    cover: AssetPath
    logo: AssetPath | None = None
    screenshots: list[AssetPath] = []
    trailer: HttpsUrl | None = None
    links: GameLinks
    version: Version | None = None
    genres: TextList | None = None
    controls: Text | None = None
    rating: Rating | None = None
    features: TextList | None = None
    credits: list[Credit] = Field(min_length=1)  # obrigatório em todo jogo

    @model_validator(mode="after")
    def _datas(self) -> Game:
        if self.release_date and (self.release_year or self.release_month):
            raise ValueError("use release_date OU release_year/release_month, não os dois")
        if self.release_month and not self.release_year:
            raise ValueError("release_month exige release_year")
        if self.status == "lancado" and not (self.release_date or self.release_year):
            raise ValueError("jogo lançado precisa de release_date ou release_year")
        if len(set(self.platforms)) != len(self.platforms):
            raise ValueError("plataforma repetida em platforms")
        return self

    @property
    def year(self) -> int | None:
        return self.release_date.year if self.release_date else self.release_year


# --- impressos.yaml -----------------------------------------------------------


class Impresso(Model):
    """Slug com QR já impresso pelo SEB: nunca pode sumir do site (ADR-0005)."""

    slug: Slug
    desde: date
    midias: list[Midia] = Field(min_length=1)
