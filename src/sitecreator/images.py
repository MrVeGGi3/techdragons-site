"""Imagens: originais em assets/ → WebP redimensionado em _site/img/.

Docs: Performance e Acessibilidade.

Os originais em alta nunca vão para o site. As conversões ficam em cache em .cache/img/
(chave = conteúdo do original + parâmetros), então um build repetido é rápido.
"""

from __future__ import annotations

import hashlib
import shutil
from dataclasses import dataclass
from pathlib import Path

from PIL import Image, ImageOps

QUALIDADE = 80


@dataclass(frozen=True)
class Picture:
    src: str  # maior largura: fallback do <img>
    srcset: str
    width: int  # dimensões intrínsecas da menor variante (para o <img>, evita "pulos")
    height: int


class ImagePipeline:
    def __init__(self, root: Path, out: Path):
        self.root = root
        self.out = out
        self.cache = root / ".cache" / "img"

    def picture(
        self, rel: str, widths: list[int], aspect: tuple[int, int] | None = None
    ) -> Picture:
        """Gera as variantes WebP de `rel` (relativo à raiz) e devolve os atributos do <img>.

        `aspect` (ex.: (16, 9)) recorta pelo centro antes de redimensionar.
        Larguras maiores que o original são descartadas (nunca amplia).
        """
        src_path = self.root / rel
        dados = src_path.read_bytes()
        with Image.open(src_path) as im:
            im.load()
            img = ImageOps.exif_transpose(im)
        if aspect:
            img = _recorta(img, aspect)
        larguras = sorted({w for w in widths if w <= img.width}) or [img.width]

        base = Path(rel).with_suffix("")
        if base.parts[0] == "assets":
            base = Path(*base.parts[1:])
        variantes = []
        for w in larguras:
            h = round(img.height * w / img.width)
            nome = f"{base}-{w}w.webp"
            chave = hashlib.sha256(dados + f"|{w}|{aspect}|{QUALIDADE}".encode()).hexdigest()[:16]
            em_cache = self.cache / f"{chave}.webp"
            if not em_cache.exists():
                em_cache.parent.mkdir(parents=True, exist_ok=True)
                redim = img.resize((w, h), Image.Resampling.LANCZOS)
                tmp = em_cache.with_suffix(".tmp")
                redim.save(tmp, "WEBP", quality=QUALIDADE, method=6)
                tmp.replace(em_cache)
            dest = self.out / "img" / nome
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(em_cache, dest)
            variantes.append((f"/img/{nome}", w, h))

        menor = variantes[0]
        return Picture(
            src=variantes[-1][0],
            srcset=", ".join(f"{url} {w}w" for url, w, _ in variantes),
            width=menor[1],
            height=menor[2],
        )


def _recorta(img: Image.Image, aspect: tuple[int, int]) -> Image.Image:
    aw, ah = aspect
    if img.width * ah > img.height * aw:  # largo demais
        w = round(img.height * aw / ah)
        x = (img.width - w) // 2
        return img.crop((x, 0, x + w, img.height))
    h = round(img.width * ah / aw)
    y = (img.height - h) // 2
    return img.crop((0, y, img.width, y + h))
