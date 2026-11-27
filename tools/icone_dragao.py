"""Gera o ícone só do dragão a partir do logo TechDragons.

O texto "TECH DRAGONS" atravessa o anel do dragão. Este script apaga o texto
(e o contorno preto dele) e reconstrói os dois trechos do corpo escondidos,
interpolando as bordas interna e externa (curva de Hermite) entre a linha logo
acima e a linha logo abaixo do texto. Depois vetoriza com potrace.

Uso: python tools/icone_dragao.py assets/brand/techdragons-logo.png <pasta_saida>
Dependências (só para esta ferramenta): pillow numpy scipy potracer
Gera: techdragons-icone.svg (dragão preto), techdragons-icone-escuro.svg
(dragão branco) e favicon.svg (troca sozinho com o tema do sistema).
"""
import sys
from pathlib import Path

import numpy as np
import potrace
from PIL import Image
from scipy import ndimage

SRC, OUT = Path(sys.argv[1]), Path(sys.argv[2])
SCALE, BLUR = 6, 1.2
OUTLINE = 7        # espessura (px) do contorno preto do texto
FIT_ROWS = 6       # linhas usadas para estimar a inclinação das bordas
TANGENT = 0.5      # <1 suaviza a curva reconstruída (evita "pescoço" fino)
PAD_RATIO = 0.06   # margem em volta do dragão no quadrado do ícone
SNOUT_ROWS = 30    # comprimento (px do original) da ponta do focinho
TAIL_ROWS = 32     # comprimento da ponta da cauda

BLACK, WHITE = "#1A1A1A", "#FFFFFF"
PALETTE = np.array([[255, 255, 255], [26, 26, 26], [255, 87, 87], [92, 225, 230]])

img = np.array(Image.open(SRC).convert("RGB")).astype(int)
cls = (((img[:, :, None, :] - PALETTE[None, None]) ** 2).sum(-1)).argmin(-1)
gray = (img.max(-1) - img.min(-1)) < 40
cls = np.where(gray, np.where(img.mean(-1) > 140, 0, 1), cls)

# Olho = região branca pequena fechada dentro da cabeça.
lab, n = ndimage.label(cls == 0)
eye = np.zeros_like(cls, bool)
for i in range(1, n + 1):
    ys, xs = np.nonzero(lab == i)
    if xs.max() < 240 and ys.max() < 200 and 200 < len(ys) < 5000:
        eye |= lab == i

text = (cls == 2) | (cls == 3)
band = ndimage.binary_dilation(text, iterations=OUTLINE)
dragon = ((cls == 1) | eye) & ~band          # corpo + olho, sem o texto


def edge_run(row, xa, xb):
    """Primeira sequência contínua de dragão dentro de [xa, xb)."""
    xs = np.nonzero(row[xa:xb])[0]
    if len(xs) == 0:
        return None
    start = xs[0]
    end = start
    while end + 1 < len(row[xa:xb]) and row[xa + end + 1]:
        end += 1
    return xa + start, xa + end


def rebuild(xa, xb):
    """Reconstrói o trecho do corpo escondido pelo texto nas colunas [xa, xb)."""
    rows = np.nonzero(band[:, xa:xb].any(1))[0]
    ya, yb = rows.min(), rows.max()
    above = [edge_run(dragon[y], xa, xb) for y in range(ya - FIT_ROWS, ya)]
    below = [edge_run(dragon[y], xa, xb) for y in range(yb + 1, yb + 1 + FIT_ROWS)]
    span = yb - ya + 2
    for y in range(ya, yb + 1):
        dragon[y, xa:xb] = False
    for k in (0, 1):                          # 0 = borda esquerda, 1 = direita
        pa = np.polyfit(range(FIT_ROWS), [r[k] for r in above], 1)
        pb = np.polyfit(range(FIT_ROWS), [r[k] for r in below], 1)
        x0, m0 = above[-1][k], pa[0] * span * TANGENT
        x1, m1 = below[0][k], pb[0] * span * TANGENT
        for y in range(ya, yb + 1):
            t = (y - ya + 1) / span
            h = (2*t**3 - 3*t**2 + 1, t**3 - 2*t**2 + t, -2*t**3 + 3*t**2, t**3 - t**2)
            x = h[0]*x0 + h[1]*m0 + h[2]*x1 + h[3]*m1
            if k == 0:
                left = x
            else:
                dragon[y, int(round(left)):int(round(x)) + 1] = True
    print(f"  colunas {xa}-{xb}: linhas {ya}-{yb} reconstruídas (anel fechado)")


def taper(xa, xb, length, from_above):
    """Prolonga o corpo para dentro da faixa do texto afinando até uma ponta.

    from_above=True: focinho (desce a partir da cabeça);
    False: cauda (sobe a partir do corpo de baixo).
    """
    rows = np.nonzero(band[:, xa:xb].any(1))[0]
    ya, yb = rows.min(), rows.max()
    if from_above:
        ref = [edge_run(dragon[y], xa, xb) for y in range(ya - FIT_ROWS, ya)]
        start, step = ya - 1, 1
    else:
        ref = [edge_run(dragon[y], xa, xb) for y in range(yb + FIT_ROWS, yb, -1)]
        start, step = yb + 1, -1
    for y in range(ya, yb + 1):
        if (y - ya) * 2 < (yb - ya) if from_above else (y - ya) * 2 >= (yb - ya):
            dragon[y, xa:xb] = False          # cada ponta só limpa a sua metade
    fits = [np.polyfit(range(FIT_ROWS), [r[k] for r in ref], 1) for k in (0, 1)]
    x_l, x_r = ref[-1]
    for s in range(1, length + 1):
        y = start + step * s
        left = x_l + fits[0][0] * s
        right = x_r + fits[1][0] * s
        if right <= left:
            break
        mid, half = (left + right) / 2, (right - left) / 2 * (1 - s / length) ** 0.7
        dragon[y, int(round(mid - half)):int(round(mid + half)) + 1] = True
    print(f"  ponta {'do focinho' if from_above else 'da cauda'}: {length} linhas")


# Lado esquerdo: focinho e cauda escondidos pelo texto viram pontas (anel aberto).
# Lado direito: o corpo passa por trás do texto e é reconstruído (anel contínuo).
W0 = img.shape[1]
cx = int(np.nonzero(text)[1].mean())
taper(0, cx - 40, SNOUT_ROWS, from_above=True)
taper(0, cx - 40, TAIL_ROWS, from_above=False)
rebuild(cx + 60, W0)
dragon = ndimage.binary_opening(dragon, iterations=1)

# Recorte quadrado centrado no dragão.
ys, xs = np.nonzero(dragon)
w, h = xs.max() - xs.min() + 1, ys.max() - ys.min() + 1
side = int(max(w, h) * (1 + 2 * PAD_RATIO))
x0 = (xs.min() + xs.max()) // 2 - side // 2
y0 = (ys.min() + ys.max()) // 2 - side // 2


def crop(mask):
    out = np.zeros((side, side), bool)
    sy, sx = max(0, -y0), max(0, -x0)
    src = mask[max(0, y0):y0 + side, max(0, x0):x0 + side]
    out[sy:sy + src.shape[0], sx:sx + src.shape[1]] = src
    return out


def trace(mask):
    m = Image.fromarray((crop(mask) * 255).astype(np.uint8))
    m = m.resize((side * SCALE, side * SCALE), Image.BILINEAR)
    m = ndimage.gaussian_filter(np.array(m).astype(float), sigma=SCALE * BLUR) > 127
    plist = potrace.Bitmap(~m).trace(turdsize=SCALE * SCALE * 2, alphamax=1.0,
                                     opticurve=True, opttolerance=0.2)
    f = lambda p: f"{p.x / SCALE:.2f} {p.y / SCALE:.2f}"
    d = []
    for c in plist:
        d.append(f"M{f(c.start_point)}")
        for s in c.segments:
            d.append(f"L{f(s.c)}L{f(s.end_point)}" if s.is_corner
                     else f"C{f(s.c1)} {f(s.c2)} {f(s.end_point)}")
        d.append("Z")
    return "".join(d)


body, eye_d = trace(dragon), trace(eye)


def svg(inner, extra=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {side} {side}" '
            f'width="{side}" height="{side}" role="img" aria-label="TechDragons">\n'
            f'<title>TechDragons</title>\n{extra}{inner}\n</svg>\n')


def pair(body_color, eye_color):
    return (f'<path fill="{body_color}" d="{body}"/>\n'
            f'<path fill="{eye_color}" d="{eye_d}"/>')


OUT.mkdir(parents=True, exist_ok=True)
(OUT / "techdragons-icone.svg").write_text(svg(pair(BLACK, WHITE)))
(OUT / "techdragons-icone-escuro.svg").write_text(svg(pair(WHITE, BLACK)))
style = ('<style>.b{fill:#1A1A1A}.e{fill:#FFFFFF}'
         '@media (prefers-color-scheme:dark){.b{fill:#FFFFFF}.e{fill:#1A1A1A}}</style>\n')
(OUT / "favicon.svg").write_text(svg(
    f'<path class="b" d="{body}"/>\n<path class="e" d="{eye_d}"/>', style))
print(f"ícone {side}x{side}")
