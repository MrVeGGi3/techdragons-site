"""Idiomas e textos de interface (docs/02-Conteudo/Textos.md §7 e Idiomas.md).

PT-BR na raiz, EN em /en/. Textos de conteúdo vêm do data/ ({pt, en}); aqui só os de interface.
"""

from __future__ import annotations

from dataclasses import dataclass

from .models import Text, TextList


@dataclass(frozen=True)
class Lang:
    code: str  # chave nos textos: "pt" | "en"
    html: str  # atributo lang / hreflang
    prefix: str  # prefixo da URL: "" | "/en"
    locale: str  # og:locale


PT = Lang("pt", "pt-BR", "", "pt_BR")
EN = Lang("en", "en", "/en", "en_US")
LANGS = (PT, EN)

UI: dict[str, dict[str, str]] = {
    "pt": {
        "pular": "Pular para o conteúdo",
        "menu": "Menu principal",
        "inicio": "Início",
        "jogos": "Jogos",
        "sobre": "Sobre",
        "press": "Press kit",
        "contato": "Contato",
        "privacidade": "Privacidade",
        "trocar_idioma": "English",
        "trocar_idioma_aria": "Read this page in English",
        "rodape_feito": "Feito no Brasil",
        "logo_por": "Logo por",
        "jogar": "Jogar agora",
        "ver_itch": "Ver no itch.io",
        "salvar_contato": "Salvar contato",
        "mandar_email": "Mandar e-mail",
        "apoie": "Curtiu? Apoie o estúdio",
        "feito_por": "Feito por",
        "nao_encontrada": "Essa página fugiu pro covil.",
        "voltar_inicio": "Voltar ao início",
        "c_titulo": "Valeu por escanear!",
        "c_boas_vindas": "Valeu por escanear! Aqui estão nossos jogos.",
        "c_destaque": "Você veio por este jogo",
        "c_dev": "Quem faz",
        "c_imprensa": "Imprensa",
        "c_imprensa_texto": "Logos, imagens e informações para matérias e vídeos.",
        "c_apoiar_kofi": "Apoiar no Ko-fi",
        "c_ver_jogo": "Detalhes do jogo",
    },
    "en": {
        "pular": "Skip to content",
        "menu": "Main menu",
        "inicio": "Home",
        "jogos": "Games",
        "sobre": "About",
        "press": "Press kit",
        "contato": "Contact",
        "privacidade": "Privacy",
        "trocar_idioma": "Português",
        "trocar_idioma_aria": "Ler esta página em português",
        "rodape_feito": "Made in Brazil",
        "logo_por": "Logo by",
        "jogar": "Play now",
        "ver_itch": "View on itch.io",
        "salvar_contato": "Save contact",
        "mandar_email": "Send an email",
        "apoie": "Enjoyed it? Support the studio",
        "feito_por": "Made by",
        "nao_encontrada": "This page flew back to the lair.",
        "voltar_inicio": "Back to home",
        "c_titulo": "Thanks for scanning!",
        "c_boas_vindas": "Thanks for scanning! Here are our games.",
        "c_destaque": "You came for this one",
        "c_dev": "Who makes them",
        "c_imprensa": "Press",
        "c_imprensa_texto": "Logos, images and info for articles and videos.",
        "c_apoiar_kofi": "Support on Ko-fi",
        "c_ver_jogo": "Game details",
    },
}

if UI["pt"].keys() != UI["en"].keys():
    raise RuntimeError("textos de interface pt/en desalinhados")


def tr(value: Text | TextList | None, lang: Lang) -> str | list[str]:
    """Texto do idioma pedido; sem `en`, cai no `pt` (o build já avisou)."""
    if value is None:
        return ""
    if lang.code == "en" and value.en is not None:
        return value.en
    return value.pt
