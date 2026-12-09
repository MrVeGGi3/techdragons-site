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
        "termos": "Termos",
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
        "termos": "Terms",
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

# Páginas (jogo, sobre, contato, press, privacidade, termos, 404)
_PAGINAS: dict[str, tuple[str, str]] = {
    "jogos_titulo": ("Nossos jogos", "Our games"),
    "sobre_estudio": ("Sobre o estúdio", "About the studio"),
    "conheca_dev": ("Conheça o desenvolvedor", "Meet the developer"),
    "ver_todos_jogos": ("Ver todos os jogos", "See all games"),
    "fatos": ("Ficha", "Fact sheet"),
    "plataformas": ("Plataformas", "Platforms"),
    "engine": ("Engine", "Engine"),
    "lancamento": ("Lançamento", "Release"),
    "versao": ("Versão atual", "Current version"),
    "preco": ("Preço", "Price"),
    "generos": ("Gêneros", "Genres"),
    "classificacao": ("Classificação", "Age rating"),
    "anos": ("anos", "years"),
    "autoclassificacao": ("autoclassificação", "self-rated"),
    "destaques": ("Destaques", "Features"),
    "controles": ("Controles", "Controls"),
    "screenshots": ("Imagens", "Screenshots"),
    "screenshot": ("Imagem", "Screenshot"),
    "trailer": ("Ver o trailer no YouTube", "Watch the trailer on YouTube"),
    "codigo_fonte": ("Código-fonte", "Source code"),
    "doar": ("Doar pelo itch.io", "Donate on itch.io"),
    "press_jogo": ("Press kit do jogo", "Game press kit"),
    "em_desenvolvimento": ("Em desenvolvimento", "In development"),
    "tecnologias": ("Tecnologias", "Technologies"),
    "projetos": ("Projetos", "Projects"),
    "links": ("Links", "Links"),
    "contato_texto": (
        "Vagas, freelas, colaborações, imprensa ou só um oi: escreva para o e-mail abaixo.",
        "Jobs, freelance work, collaborations, press or just saying hi: write to the email below.",
    ),
    "salvar_contato_texto": (
        "Ou salve o contato direto no celular.",
        "Or save the contact straight to your phone.",
    ),
    "press_intro": (
        "Tudo para matérias, vídeos e streams sobre o TechDragons e seus jogos.",
        "Everything for articles, videos and streams about TechDragons and its games.",
    ),
    "press_estudio": ("Estúdio", "Studio"),
    "nome": ("Nome", "Name"),
    "fundacao": ("Fundação", "Founded"),
    "fundador": ("Fundador", "Founder"),
    "fundadores": ("Fundadores", "Founders"),
    "local": ("Local", "Based in"),
    "site": ("Site", "Website"),
    "contato_imprensa": ("Contato de imprensa", "Press contact"),
    "descricao": ("Descrição", "Description"),
    "logos": ("Logos", "Logos"),
    "logo_principal": ("Logo (fundo claro)", "Logo (light background)"),
    "logo_escuro": ("Logo (fundo escuro)", "Logo (dark background)"),
    "logo_mono": ("Logo de uma cor", "One-color logo"),
    "icone": ("Ícone (fundo claro)", "Icon (light background)"),
    "icone_escuro": ("Ícone (fundo escuro)", "Icon (dark background)"),
    "foto_dev": ("Foto", "Photo"),
    "key_art": ("Key art", "Key art"),
    "logo_jogo": ("Logo do jogo", "Game logo"),
    "baixar": ("Baixar", "Download"),
    "baixar_tudo": ("Baixar tudo", "Download all"),
    "zip_logos": ("Todos os logos + créditos", "All logos + credits"),
    "zip_jogo": ("Key art, logo, screenshots e créditos", "Key art, logo, screenshots & credits"),
    "politica_uso": ("Política de uso", "Usage policy"),
    "creditos": ("Créditos", "Credits"),
    "privacidade_titulo": ("Aviso de privacidade", "Privacy notice"),
    "termos_titulo": ("Termos de uso", "Terms of use"),
    "tiktok_retorno_titulo": ("Login do TikTok concluído", "TikTok login done"),
    "atualizado_em": ("Atualizado em", "Updated on"),
}
for _k, (_pt, _en) in _PAGINAS.items():
    UI["pt"][_k], UI["en"][_k] = _pt, _en

PLATAFORMAS = {
    "pc": ("PC (Windows/Linux)", "PC (Windows/Linux)"),
    "portatil": ("Portátil (Steam Deck/Android)", "Handheld (Steam Deck/Android)"),
    "switch": ("Nintendo Switch", "Nintendo Switch"),
    "console": ("Console", "Console"),
    "retro-cartucho": ("Retrô (cartucho)", "Retro (cartridge)"),
    "retro-disco": ("Retrô (disco)", "Retro (disc)"),
    "web": ("Navegador", "Web browser"),
}
PRECOS = {
    "free": ("Gratuito", "Free"),
    "paid": ("Pago", "Paid"),
    "pwyw": ("Pague quanto quiser", "Pay what you want"),
}
MESES = {
    "pt": (
        "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro"
    ),
    "en": "January February March April May June July August September October November December",
}

if UI["pt"].keys() != UI["en"].keys():
    raise RuntimeError("textos de interface pt/en desalinhados")


def rotulo(tabela: dict[str, tuple[str, str]], chave: str, lang: Lang) -> str:
    pt, en = tabela[chave]
    return en if lang.code == "en" else pt


def data_lancamento(game, lang: Lang) -> str:
    """'abril de 2024' / 'April 2024' / '15 de abril de 2024' / 'April 15, 2024'."""
    meses = MESES[lang.code].split()
    if game.release_date:
        d = game.release_date
        mes = meses[d.month - 1]
        return f"{mes} {d.day}, {d.year}" if lang.code == "en" else f"{d.day} de {mes} de {d.year}"
    if game.release_year and game.release_month:
        mes = meses[game.release_month - 1]
        return (
            f"{mes} {game.release_year}" if lang.code == "en" else f"{mes} de {game.release_year}"
        )
    return str(game.release_year or "")


def tr(value: Text | TextList | None, lang: Lang) -> str | list[str]:
    """Texto do idioma pedido; sem `en`, cai no `pt` (o build já avisou)."""
    if value is None:
        return ""
    if lang.code == "en" and value.en is not None:
        return value.en
    return value.pt
