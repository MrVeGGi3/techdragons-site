"""CLI: `uv run sitecreator check` valida data/ sem gerar o site."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .data import DataError, load


def _check(root: Path) -> int:
    try:
        site = load(root)
    except DataError as e:
        print(f"✗ {len(e.errors)} erro(s) em data/:", file=sys.stderr)
        for msg in e.errors:
            print(f"  - {msg}", file=sys.stderr)
        return 1
    for w in site.warnings:
        print(f"! aviso: {w}")
    print(f"✓ data/ ok: {len(site.games)} jogo(s), {len(site.impressos)} slug(s) impresso(s)")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sitecreator", description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    check = sub.add_parser("check", help="valida os arquivos de data/")
    check.add_argument("--root", type=Path, default=Path.cwd(), help="raiz do repositório")
    args = parser.parse_args(argv)
    if args.cmd == "check":
        return _check(args.root)
    return 2  # pragma: no cover


if __name__ == "__main__":
    sys.exit(main())
