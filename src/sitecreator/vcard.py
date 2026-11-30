"""Gera /contato.vcf (vCard 3.0: o formato que iPhone e Android importam sem reclamar).

Só dados públicos do creator.yaml: nome, estúdio, cargo, e-mail do domínio e links.
"""

from __future__ import annotations

from .models import Creator


def _esc(v: str) -> str:
    return v.replace("\\", "\\\\").replace("\n", "\\n").replace(",", "\\,").replace(";", "\\;")


def _dobra(linha: str) -> str:
    """Quebra linhas com mais de 75 octetos (RFC 2425), sem partir caracteres UTF-8."""
    partes, atual = [], ""
    for ch in linha:
        limite = 75 if not partes else 74  # continuação começa com um espaço
        if len((atual + ch).encode()) > limite:
            partes.append(atual)
            atual = ""
        atual += ch
    partes.append(atual)
    return "\r\n ".join(partes)


def vcard(creator: Creator) -> str:
    dev, studio, site = creator.developer, creator.studio, creator.site
    nome, _, sobrenome = dev.name.rpartition(" ")
    linhas = [
        "BEGIN:VCARD",
        "VERSION:3.0",
        f"N:{_esc(sobrenome)};{_esc(nome)};;;",
        f"FN:{_esc(dev.name)} ({_esc(dev.handle)})",
        f"NICKNAME:{_esc(dev.handle)}",
        f"ORG:{_esc(studio.name)}",
        f"TITLE:{_esc(dev.role.pt)}",
        f"EMAIL;TYPE=INTERNET,WORK:{studio.email}",
        f"URL:{site.base_url}",
    ]
    for url in (dev.links.linkedin, dev.links.github, dev.links.itch):
        if url:
            linhas.append(f"URL:{url}")
    linhas.append("END:VCARD")
    return "".join(_dobra(linha) + "\r\n" for linha in linhas)
