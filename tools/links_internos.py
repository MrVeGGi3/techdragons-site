"""Confere se todo link interno de _site/ (href, src, srcset) aponta para um arquivo que existe.

Links externos (https:, mailto:) ficam de fora. Independente do gerador: só lê _site/.

    uv run python tools/links_internos.py [_site] [--avisar]

Com --avisar, links quebrados só geram aviso (código 0). Usado enquanto o site novo não está no ar.
"""

from __future__ import annotations

import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlsplit

ATRIBUTOS = {"href", "src", "srcset"}


class _Links(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.urls: list[str] = []

    def handle_starttag(self, tag, attrs):
        for nome, valor in attrs:
            if nome not in ATRIBUTOS or not valor:
                continue
            if nome == "srcset":
                self.urls += [parte.strip().split(" ")[0] for parte in valor.split(",")]
            else:
                self.urls.append(valor)


def _alvo(site: Path, pagina: Path, url: str) -> Path | None:
    """Arquivo que o GitHub Pages serviria para `url`, ou None se for externo."""
    partes = urlsplit(url)
    if partes.scheme or partes.netloc or url.startswith("#"):
        return None
    caminho = unquote(partes.path)
    if not caminho:
        return None
    alvo = site / caminho.lstrip("/") if caminho.startswith("/") else pagina.parent / caminho
    if caminho.endswith("/") or alvo.is_dir():
        alvo = alvo / "index.html"
    return alvo


def verificar(site: Path) -> list[str]:
    quebrados: dict[str, set[str]] = {}
    for pagina in sorted(site.rglob("*.html")):
        p = _Links()
        p.feed(pagina.read_text(encoding="utf-8"))
        for url in p.urls:
            alvo = _alvo(site, pagina, url)
            if alvo is not None and not alvo.is_file():
                quebrados.setdefault(url, set()).add(str(pagina.relative_to(site)))
    return [f"{url}  (em {', '.join(sorted(onde))})" for url, onde in sorted(quebrados.items())]


def main(argv: list[str]) -> int:
    avisar = "--avisar" in argv
    args = [a for a in argv if a != "--avisar"]
    site = Path(args[0]) if args else Path("_site")
    erros = verificar(site)
    prefixo = "! aviso" if avisar else "✗"
    for e in erros:
        print(f"{prefixo}: link interno quebrado: {e}", file=sys.stderr)
    if not erros:
        print("✓ links internos ok")
    return 1 if erros and not avisar else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
