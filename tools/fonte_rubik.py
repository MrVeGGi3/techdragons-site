"""Gera static/fonts/rubik-black.woff2: Rubik fixada no peso 900 (Black), só com o subset latino.

Fonte original: google/fonts, ofl/rubik/Rubik[wght].ttf (licença OFL, ver static/fonts/OFL.txt).
Uso (o .ttf baixado fica fora do repositório):

    uv run --no-project --with fonttools --with brotli python tools/fonte_rubik.py \
        <Rubik[wght].ttf> static/fonts/rubik-black.woff2
"""

import sys

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

# Mesmo intervalo "latin" da Google Fonts: cobre PT-BR e EN
LATIN = (
    "U+0000-00FF,U+0131,U+0152-0153,U+02BB-02BC,U+02C6,U+02DA,U+02DC,U+0304,U+0308,U+0329,"
    "U+2000-206F,U+20AC,U+2122,U+2191,U+2193,U+2212,U+2215,U+FEFF,U+FFFD"
)


def main(src: str, dst: str) -> None:
    font = instantiateVariableFont(TTFont(src), {"wght": 900})
    opts = subset.Options()
    opts.flavor = "woff2"
    opts.layout_features = ["kern", "liga", "calt", "locl"]
    opts.name_IDs = ["*"]  # mantém copyright/licença (OFL)
    sub = subset.Subsetter(opts)
    sub.populate(unicodes=subset.parse_unicodes(LATIN))
    sub.subset(font)
    font.flavor = "woff2"
    font.save(dst)
    print(f"{dst} gerado")


if __name__ == "__main__":
    main(*sys.argv[1:3])
