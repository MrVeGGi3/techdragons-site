"""Vetoriza o logo TechDragons: classifica cada pixel numa das 4 cores,
separa fundo de branco interno (olho), suaviza as máscaras e traça com potrace.
Uso: python tools/vetorizar_logo.py assets/brand/techdragons-logo.png <pasta_saida>
Dependências (só para esta ferramenta): pillow numpy scipy potracer
Gera: techdragons-logo.svg, techdragons-logo-escuro.svg, techdragons-logo-mono.svg
"""
import sys
from pathlib import Path

import numpy as np
import potrace
from PIL import Image
from scipy import ndimage

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SCALE = 6          # supersampling antes do traço
PAD = 8            # margem (px do original) em volta do desenho
BLUR = 1.2         # desfoque em px do original

BLACK, RED, CYAN, WHITE = "#1A1A1A", "#FF5757", "#5CE1E6", "#FFFFFF"
PALETTE = np.array([[255, 255, 255], [26, 26, 26], [255, 87, 87], [92, 225, 230]])

img = np.array(Image.open(SRC).convert("RGB")).astype(int)
dist = ((img[:, :, None, :] - PALETTE[None, None]) ** 2).sum(-1)
cls = dist.argmin(-1)                       # 0 branco, 1 preto, 2 vermelho, 3 ciano
# Bordas antialiasing preto↔branco são cinzas e "caem" no ciano/vermelho:
# pixel sem saturação só pode ser preto ou branco.
gray = (img.max(-1) - img.min(-1)) < 40
cls = np.where(gray, np.where(img.mean(-1) > 140, 0, 1), cls)

# Branco: fundo = tudo que não for o olho (maior região branca fechada pelo dragão
# na parte de cima). O olho é a componente branca interna em x<240, y<200.
lab, n = ndimage.label(cls == 0)
eye_ids = []
for i in range(1, n + 1):
    ys, xs = np.nonzero(lab == i)
    if xs.max() < 240 and ys.max() < 200 and 200 < len(ys) < 5000:
        eye_ids.append(i)
eye = np.isin(lab, eye_ids)
background = (cls == 0) & ~eye
shape = ~background                         # silhueta completa

ys, xs = np.nonzero(shape)
x0, y0 = xs.min() - PAD, ys.min() - PAD
x1, y1 = xs.max() + PAD + 1, ys.max() + PAD + 1
W, H = x1 - x0, y1 - y0


def smooth(mask):
    m = Image.fromarray((mask[y0:y1, x0:x1] * 255).astype(np.uint8))
    m = m.resize((W * SCALE, H * SCALE), Image.BILINEAR)
    # Desfoque ~1 px do original remove a "escada" dos pixels antes do traço.
    m = ndimage.gaussian_filter(np.array(m).astype(float), sigma=SCALE * BLUR)
    return m > 127


def trace(mask):
    bm = potrace.Bitmap(~smooth(mask))   # potracer traça os pixels "escuros" (False)
    plist = bm.trace(turdsize=SCALE * SCALE * 2, alphamax=1.0, opticurve=True, opttolerance=0.2)
    f = lambda p: f"{p.x / SCALE:.2f} {p.y / SCALE:.2f}"
    parts = []
    for curve in plist:
        parts.append(f"M{f(curve.start_point)}")
        for seg in curve.segments:
            if seg.is_corner:
                parts.append(f"L{f(seg.c)}L{f(seg.end_point)}")
            else:
                parts.append(f"C{f(seg.c1)} {f(seg.c2)} {f(seg.end_point)}")
        parts.append("Z")
    return "".join(parts)


layers = {
    "shape": trace(shape),
    "red": trace(cls == 2),
    "cyan": trace(cls == 3),
    "eye": trace(eye),
}


def svg(body, title):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'role="img" aria-label="{title}">\n<title>{title}</title>\n{body}\n</svg>\n')


def colored(base, eye_color):
    return svg(
        f'<path fill="{base}" d="{layers["shape"]}"/>\n'
        f'<path fill="{RED}" fill-rule="evenodd" d="{layers["red"]}"/>\n'
        f'<path fill="{CYAN}" fill-rule="evenodd" d="{layers["cyan"]}"/>\n'
        f'<path fill="{eye_color}" fill-rule="evenodd" d="{layers["eye"]}"/>',
        "TechDragons")


OUT.mkdir(parents=True, exist_ok=True)
(OUT / "techdragons-logo.svg").write_text(colored(BLACK, WHITE))
(OUT / "techdragons-logo-escuro.svg").write_text(colored(WHITE, BLACK))
# Monocromático: silhueta com letras e olho vazados (evenodd faz os furos).
mono = layers["shape"] + layers["red"] + layers["cyan"] + layers["eye"]
(OUT / "techdragons-logo-mono.svg").write_text(
    svg(f'<path fill="currentColor" fill-rule="evenodd" d="{mono}"/>', "TechDragons"))

# Referência para conferência: PNG original recortado e a máscara de classes.
Image.fromarray(img[y0:y1, x0:x1].astype(np.uint8)).save(OUT / "_ref-crop.png")
np.save(OUT / "_cls.npy", np.where(background, -1, cls)[y0:y1, x0:x1])
print(f"viewBox {W}x{H}, crop origin ({x0},{y0}); eye comps {len(eye_ids)}")
for k, v in layers.items():
    print(k, v.count("M"), "subpaths", len(v), "chars")
