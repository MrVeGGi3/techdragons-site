"""Teste de contrato da /c com as mídias impressas (ADR-0005; docs: Deploy).

Independente do gerador: só lê _site/ e data/impressos.yaml, então continua valendo
se o gerador for trocado. Sai com código 1 se o contrato quebrar.

    uv run python tools/contrato_c.py [_site] [data/impressos.yaml]
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

OBRIGATORIOS = ["c/index.html", "en/c/index.html", "contato.vcf", "CNAME", "js/c.js"]


def verificar(site: Path, impressos: Path) -> list[str]:
    erros = [f"falta {rel}" for rel in OBRIGATORIOS if not (site / rel).is_file()]
    if erros:
        return erros

    cname = (site / "CNAME").read_text(encoding="utf-8").strip()
    if cname != "techdragons.dev.br":
        erros.append(f"CNAME é {cname!r}, esperado 'techdragons.dev.br' (o domínio está impresso)")

    vcf = (site / "contato.vcf").read_text(encoding="utf-8")
    if not vcf.startswith("BEGIN:VCARD") or "EMAIL" not in vcf:
        erros.append("contato.vcf inválido")

    slugs = [i["slug"] for i in (yaml.safe_load(impressos.read_text(encoding="utf-8")) or [])]
    for rel in ("c/index.html", "en/c/index.html"):
        html = (site / rel).read_text(encoding="utf-8")
        if 'src="/js/c.js"' not in html:
            erros.append(f"{rel}: não carrega /js/c.js")
        publicados = set(re.findall(r'data-slug="([a-z0-9-]+)"', html))
        for slug in slugs:
            if slug not in publicados:
                erros.append(f"{rel}: jogo impresso {slug!r} sumiu da página (QR quebrado)")
    return erros


def main(argv: list[str]) -> int:
    site = Path(argv[0]) if argv else Path("_site")
    impressos = Path(argv[1]) if len(argv) > 1 else Path("data/impressos.yaml")
    erros = verificar(site, impressos)
    for e in erros:
        print(f"✗ contrato da /c: {e}", file=sys.stderr)
    if not erros:
        print("✓ contrato da /c ok")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
