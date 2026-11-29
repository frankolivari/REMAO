"""Las medallas de los logros (arte/ui/<n>.png, 34 x 34): las mismas casillas que usa la ventana de logros del
cliente (60030 + 5 * dificultad + progreso / 25), dibujadas para el mundo propio.

    python3 tools/arte3d/medallas.py

Dificultad 0..3: azul, bronce, plata, oro. Progreso 0..4: la medalla gris con una cuña del color que crece
de a cuartos; con 4 queda entera, con su estrella y el brillo.
"""
import math
import pathlib

from PIL import Image, ImageDraw, ImageFilter

RAIZ = pathlib.Path(__file__).resolve().parents[2]
SALIDA = RAIZ / 'game' / 'mundo' / 'arte' / 'ui'
T = 34
K = 8                                    # sobremuestreo
# (borde, cara clara, cara oscura) por dificultad
COLORES = [((40, 92, 168), (126, 190, 255), (52, 112, 200)),
           ((120, 64, 26), (236, 160, 96), (164, 92, 44)),
           ((96, 104, 118), (236, 242, 250), (150, 160, 176)),
           ((150, 100, 10), (255, 228, 120), (214, 158, 30))]
GRIS = ((70, 74, 82), (132, 138, 148), (92, 96, 106))


def estrella(cx, cy, r1, r2, n=5, giro=-math.pi / 2):
    pts = []
    for k in range(2 * n):
        r = r1 if k % 2 == 0 else r2
        a = giro + k * math.pi / n
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def cara(d, c, r, col, alfa=255):
    borde, claro, oscuro = col
    d.ellipse((c - r, c - r, c + r, c + r), fill=borde + (alfa,))
    r2 = r * 0.84
    # degrade de la cara: circulos concentricos de lo oscuro (abajo) a lo claro (arriba a la izquierda)
    pasos = 24
    for k in range(pasos):
        t = k / (pasos - 1)
        rr = r2 * (1 - 0.75 * t)
        dx = -r2 * 0.18 * t
        dy = -r2 * 0.22 * t
        mez = tuple(int(oscuro[i] + (claro[i] - oscuro[i]) * t) for i in range(3))
        d.ellipse((c + dx - rr, c + dy - rr, c + dx + rr, c + dy + rr), fill=mez + (alfa,))


def medalla(dif, prog):
    S = T * K
    c = S / 2
    r = S * 0.44
    im = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cara(d, c, r, GRIS)
    if prog:
        color = Image.new('RGBA', (S, S), (0, 0, 0, 0))
        cara(ImageDraw.Draw(color), c, r, COLORES[dif])
        mascara = Image.new('L', (S, S), 0)
        dm = ImageDraw.Draw(mascara)
        if prog >= 4:
            dm.ellipse((c - r - 2, c - r - 2, c + r + 2, c + r + 2), fill=255)
        else:
            dm.pieslice((c - r - 2, c - r - 2, c + r + 2, c + r + 2), -90, -90 + 90 * prog, fill=255)
        im.paste(color, (0, 0), mascara)
    # la estrella: hundida si falta, en relieve si esta completa
    borde = (COLORES[dif] if prog >= 4 else GRIS)[0]
    sombra = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(sombra).polygon(estrella(c, c + K * 0.8, r * 0.52, r * 0.22), fill=(0, 0, 0, 110))
    im.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(K * 0.7)))
    d = ImageDraw.Draw(im)
    if prog >= 4:
        d.polygon(estrella(c, c, r * 0.52, r * 0.22), fill=(255, 250, 230, 255), outline=borde + (255,))
        d.polygon(estrella(c - r * 0.03, c - r * 0.05, r * 0.32, r * 0.13), fill=(255, 255, 255, 255))
    else:
        d.polygon(estrella(c, c, r * 0.52, r * 0.22), fill=(60, 64, 72, 200), outline=(40, 42, 48, 255))
    # brillo arriba a la izquierda
    brillo = Image.new('RGBA', (S, S), (0, 0, 0, 0))
    ImageDraw.Draw(brillo).ellipse((c - r * 0.7, c - r * 0.85, c + r * 0.1, c - r * 0.35), fill=(255, 255, 255, 70))
    im.alpha_composite(brillo.filter(ImageFilter.GaussianBlur(K * 1.5)))
    # el contorno oscuro de afuera
    ImageDraw.Draw(im).ellipse((c - r, c - r, c + r, c + r), outline=(20, 22, 30, 255), width=int(K * 1.2))
    return im.resize((T, T), Image.LANCZOS)


def main():
    SALIDA.mkdir(parents=True, exist_ok=True)
    for dif in range(4):
        for prog in range(5):
            medalla(dif, prog).save(SALIDA / f'{60030 + 5 * dif + prog}.png', optimize=True)
    print(f'medallas: {SALIDA}')


if __name__ == '__main__':
    main()
