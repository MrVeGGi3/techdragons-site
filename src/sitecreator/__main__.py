"""CLI do gerador.

uv run sitecreator check            valida data/
uv run sitecreator build            gera _site/
uv run sitecreator serve            gera _site/ e serve em http://localhost:8000
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import http.server
import sys
from pathlib import Path

from .build import build
from .data import DataError, load


def _erros(e: DataError) -> int:
    print(f"✗ {len(e.errors)} erro(s) em data/:", file=sys.stderr)
    for msg in e.errors:
        print(f"  - {msg}", file=sys.stderr)
    return 1


def _check(root: Path) -> int:
    try:
        site = load(root)
    except DataError as e:
        return _erros(e)
    for w in site.warnings:
        print(f"! aviso: {w}")
    print(f"✓ data/ ok: {len(site.games)} jogo(s), {len(site.impressos)} slug(s) impresso(s)")
    return 0


def _build(root: Path, out: Path) -> int:
    try:
        site, pages = build(root, out)
    except DataError as e:
        return _erros(e)
    for w in site.warnings:
        print(f"! aviso: {w}")
    print(f"✓ {len(pages)} página(s) em {out}")
    return 0


def _serve(root: Path, out: Path, port: int) -> int:
    if code := _build(root, out):
        return code
    handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(out))
    with http.server.ThreadingHTTPServer(("127.0.0.1", port), handler) as httpd:
        print(f"→ http://localhost:{port}/  (Ctrl+C para parar; rode de novo após mudanças)")
        with contextlib.suppress(KeyboardInterrupt):
            httpd.serve_forever()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sitecreator", description="Gerador do site TechDragons")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="raiz do repositório")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check", help="valida os arquivos de data/")
    for nome, ajuda in [("build", "gera o site"), ("serve", "gera e serve localmente")]:
        p = sub.add_parser(nome, help=ajuda)
        p.add_argument("--out", type=Path, default=None, help="pasta de saída (padrão: _site/)")
        if nome == "serve":
            p.add_argument("--port", type=int, default=8000)
    args = parser.parse_args(argv)
    out = args.out if getattr(args, "out", None) else args.root / "_site"
    if args.cmd == "check":
        return _check(args.root)
    if args.cmd == "build":
        return _build(args.root, out)
    return _serve(args.root, out, args.port)


if __name__ == "__main__":
    sys.exit(main())
