"""Los efectos de los hechizos (arte/efectos/<n>), los cursores, las cifras de dano y los avisos (arte/shp/...).

    python3 tools/arte3d/efectos.py

Los efectos son tiras de cuadros con el ancla en los pies del blanco; el navegador las suma con 'lighter', asi
que se pintan como luz sobre negro transparente.
"""
import json
import math
import pathlib

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from png import png_bytes

RAIZ = pathlib.Path(__file__).resolve().parents[2]
ARTE = RAIZ / 'game' / 'mundo' / 'arte'
W, H = 160, 176
AX, AY = 80, 136
RNG = np.random.default_rng(5)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


class Lienzo:
    def __init__(self):
        self.c = np.zeros((H, W, 3), np.float32)

    def brillo(self, x, y, r, color, fuerza=1.0, ry=None):
        ry = ry or r
        d2 = ((XX - x) / r) ** 2 + ((YY - y) / ry) ** 2
        self.c += np.exp(-d2 * 2.2)[..., None] * np.array(color, np.float32) / 255 * fuerza

    def aro(self, x, y, r, grosor, color, fuerza=1.0, ry_k=0.45):
        d = np.sqrt((XX - x) ** 2 + ((YY - y) / ry_k) ** 2)
        self.c += np.exp(-((d - r) / grosor) ** 2)[..., None] * np.array(color, np.float32) / 255 * fuerza

    def trazo(self, puntos, grosor, color, fuerza=1.0):
        for (x0, y0), (x1, y1) in zip(puntos[:-1], puntos[1:]):
            dx, dy = x1 - x0, y1 - y0
            L = max(1e-6, dx * dx + dy * dy)
            t = np.clip(((XX - x0) * dx + (YY - y0) * dy) / L, 0, 1)
            d2 = (XX - (x0 + t * dx)) ** 2 + (YY - (y0 + t * dy)) ** 2
            self.c = np.maximum(self.c, np.exp(-d2 / (grosor * grosor))[..., None] * np.array(color, np.float32) / 255 * fuerza)

    def rgba(self):
        c = np.clip(self.c, 0, 1)
        a = c.max(-1, keepdims=True)
        rgb = np.where(a > 0, c / np.maximum(a, 1e-6), 0)
        return (np.concatenate([rgb, a], -1) * 255).astype(np.uint8)


def chispas(L, n, x, y, r, color, t, sube=0.0, tam=3.0, semilla=0):
    rng = np.random.default_rng(semilla)
    for i in range(n):
        a = rng.uniform(0, 2 * math.pi)
        v = rng.uniform(0.4, 1.0)
        px = x + math.cos(a) * r * v * t
        py = y + math.sin(a) * r * v * t * 0.5 - sube * t * rng.uniform(0.5, 1.0)
        L.brillo(px, py, tam * (1 - t * 0.6), color, 1.2 * (1 - t))


def ef_tajo(L, t, color=(170, 220, 255)):
    a0, a1 = -2.6 + t * 1.2, -2.6 + t * 3.4
    pts = [(AX + 46 * math.cos(a), AY - 40 + 26 * math.sin(a)) for a in np.linspace(a0, a1, 14)]
    L.trazo(pts, 5 * (1 - t * 0.5), color, 1.2 * (1 - t ** 2))
    L.trazo(pts, 2, (255, 255, 255), 1.0 * (1 - t))
    if t > 0.3:
        chispas(L, 6, AX, AY - 40, 40, color, t, semilla=1)


def ef_impacto(L, t, color=(255, 210, 140)):
    L.brillo(AX, AY - 36, 26 * (1 - t) + 6, color, 1.4 * (1 - t))
    L.aro(AX, AY - 4, 14 + 50 * t, 3, color, 1.0 * (1 - t))
    chispas(L, 10, AX, AY - 36, 60, (255, 240, 200), t, semilla=2)
    for i in range(5):
        a = i / 5 * 2 * math.pi + 0.3
        L.trazo([(AX + 10 * math.cos(a), AY - 36 + 10 * math.sin(a)), (AX + (16 + 40 * t) * math.cos(a), AY - 36 + (16 + 40 * t) * math.sin(a))],
                2.5, (255, 255, 230), 1 - t)


def ef_flecha(L, t):
    ef_impacto(L, t, (230, 240, 200))


def ef_arcano(L, t, color=(150, 130, 255)):
    L.brillo(AX, AY - 40, 18 + 30 * t, color, 1.5 * (1 - t))
    L.brillo(AX, AY - 40, 10 + 10 * t, (240, 230, 255), 1.5 * (1 - t))
    L.aro(AX, AY - 40, 10 + 40 * t, 3, color, 1 - t, ry_k=1.0)
    chispas(L, 12, AX, AY - 40, 70, (200, 190, 255), t, semilla=3)


def ef_fuego(L, t):
    rng = np.random.default_rng(4)
    for i in range(22):
        x = AX + rng.uniform(-40, 40)
        fase = rng.uniform(0, 0.4)
        tt = np.clip((t - fase) / 0.6, 0, 1)
        if tt <= 0 or tt >= 1:
            continue
        y = AY - 4 - tt * rng.uniform(40, 90)
        L.brillo(x, y, 14 * (1 - tt) + 4, (255, 120 + int(100 * (1 - tt)), 30), 1.3 * (1 - tt))
    L.brillo(AX, AY - 10, 44, (255, 110, 30), 0.9 * (1 - t), ry=20)
    L.aro(AX, AY - 4, 10 + 46 * t, 4, (255, 160, 60), 1 - t)


def ef_hielo(L, t):
    rng = np.random.default_rng(6)
    for i in range(7):
        a = i / 7 * 2 * math.pi + 0.2
        largo = 40 * min(1, t * 2.5) * rng.uniform(0.6, 1)
        x0, y0 = AX + 8 * math.cos(a), AY - 20 + 4 * math.sin(a)
        x1, y1 = x0 + largo * math.cos(a) * 0.7, y0 - largo * (0.6 + 0.4 * abs(math.sin(a)))
        L.trazo([(x0, y0), (x1, y1)], 4, (160, 220, 255), 1.3 * (1 - max(0, t - 0.6) * 2.5))
    L.brillo(AX, AY - 24, 30, (180, 230, 255), 1.2 * (1 - t))
    chispas(L, 14, AX, AY - 30, 60, (230, 250, 255), t, semilla=7)


def ef_cura(L, t, color=(120, 255, 140)):
    L.aro(AX, AY - 2, 26 + 8 * t, 3, color, 1.2 * (1 - t))
    L.brillo(AX, AY - 40, 26, color, 0.6 * math.sin(t * math.pi))
    rng = np.random.default_rng(8)
    for i in range(14):
        x = AX + rng.uniform(-28, 28)
        y = AY - 4 - (t + rng.uniform(0, 0.5)) % 1 * 90
        L.brillo(x, y, 4, (220, 255, 220), 1.4 * math.sin(t * math.pi))
        L.trazo([(x - 4, y), (x + 4, y)], 1.2, (255, 255, 255), 0.8 * math.sin(t * math.pi))
        L.trazo([(x, y - 4), (x, y + 4)], 1.2, (255, 255, 255), 0.8 * math.sin(t * math.pi))


def ef_luz_divina(L, t):
    f = math.sin(t * math.pi)
    L.c += (np.exp(-((XX - AX) / (14 + 6 * f)) ** 2) * (YY < AY))[..., None] * np.array([1.0, 0.95, 0.6], np.float32) * f * 1.2
    L.brillo(AX, AY - 6, 34, (255, 230, 140), 1.2 * f, ry=14)
    chispas(L, 10, AX, AY - 30, 50, (255, 250, 200), t, sube=30, semilla=9)


def ef_cristal(L, t):
    ef_tajo(L, t, (210, 150, 255))
    rng = np.random.default_rng(10)
    for i in range(6):
        a = rng.uniform(0, 2 * math.pi)
        d = 50 * t
        x, y = AX + d * math.cos(a), AY - 40 + d * math.sin(a) * 0.6
        L.trazo([(x, y - 6), (x + 3, y), (x, y + 6), (x - 3, y), (x, y - 6)], 1.5, (230, 200, 255), 1 - t)


def ef_golpe_palma(L, t):
    L.brillo(AX, AY - 40, 20 * (1 - t) + 8, (255, 170, 80), 1.5 * (1 - t))
    for k in range(3):
        tt = np.clip(t * 1.5 - k * 0.2, 0, 1)
        L.aro(AX, AY - 40, 8 + 50 * tt, 2.5, (255, 200, 120), 1 - tt, ry_k=1.0)


def ef_aura(L, t, color=(255, 210, 90)):
    f = math.sin(t * math.pi)
    for k in range(3):
        y = AY - 6 - ((t + k / 3) % 1) * 80
        L.aro(AX, y, 26, 2.5, color, f * (1 - ((t + k / 3) % 1)))
    L.brillo(AX, AY - 40, 30, color, 0.5 * f, ry=50)


def ef_polvo(L, t):
    rng = np.random.default_rng(12)
    for i in range(10):
        x = AX + rng.uniform(-30, 30) - t * 30
        y = AY - rng.uniform(0, 14)
        L.brillo(x, y, 10 + 10 * t, (200, 190, 170), 0.6 * (1 - t))


def ef_lluvia(L, t):
    rng = np.random.default_rng(13)
    for i in range(9):
        x = AX + rng.uniform(-44, 44)
        fase = rng.uniform(0, 0.5)
        tt = np.clip((t - fase) / 0.4, 0, 1)
        if 0 < tt < 1:
            y = AY - 120 + tt * 116
            L.trazo([(x + 8, y - 20), (x, y)], 1.6, (240, 240, 220), 1.2)
        elif tt >= 1:
            L.brillo(x, AY - 4, 8 * (1 - (t - fase - 0.4) * 2), (255, 240, 200), 1.0)


def ef_oscuro(L, t):
    rng = np.random.default_rng(14)
    for i in range(14):
        a = rng.uniform(0, 2 * math.pi)
        d = rng.uniform(10, 40) * t
        L.brillo(AX + d * math.cos(a), AY - 30 + d * math.sin(a) * 0.6 - 20 * t, 14 * (1 - t) + 5, (170, 80, 220), 1.0 * (1 - t))
    L.brillo(AX, AY - 30, 18, (220, 160, 255), 1.0 * (1 - t))


def ef_terremoto(L, t):
    L.aro(AX, AY - 2, 12 + 80 * t, 6, (255, 170, 90), 1.2 * (1 - t))
    rng = np.random.default_rng(15)
    for i in range(12):
        a = rng.uniform(0, 2 * math.pi)
        d = 70 * t * rng.uniform(0.5, 1)
        L.brillo(AX + d * math.cos(a), AY - 2 + d * math.sin(a) * 0.4 - 30 * math.sin(t * math.pi), 4, (220, 180, 140), 1 - t)


def ef_muerte(L, t):
    rng = np.random.default_rng(16)
    for i in range(10):
        x = AX + rng.uniform(-24, 24)
        y = AY - 10 - t * rng.uniform(20, 50)
        L.brillo(x, y, 10 + 12 * t, (190, 190, 200), 0.7 * (1 - t))


def ef_mana(L, t):
    ef_cura(L, t, (110, 170, 255))


EFECTOS = {1: ef_tajo, 2: ef_impacto, 3: ef_flecha, 4: ef_arcano, 5: ef_fuego, 6: ef_hielo, 7: ef_cura, 8: ef_luz_divina,
           9: ef_cristal, 10: ef_golpe_palma, 11: ef_aura, 12: ef_polvo, 13: ef_lluvia, 15: ef_cura, 16: ef_mana,
           17: ef_oscuro, 18: ef_terremoto, 19: ef_muerte}
CUADROS = {11: 10, 7: 10, 15: 9, 16: 9, 8: 9, 13: 10}


def efectos():
    d = ARTE / 'efectos'
    d.mkdir(parents=True, exist_ok=True)
    for n, f in EFECTOS.items():
        k = CUADROS.get(n, 8)
        tira = np.zeros((H, W * k, 4), np.uint8)
        meta = []
        for i in range(k):
            L = Lienzo()
            f(L, i / (k - 1) if k > 1 else 0)
            tira[:, i * W:(i + 1) * W] = L.rgba()
            meta.append({'x': i * W, 'ancho': W, 'alto': H, 'ancla_x': AX, 'ancla_y': AY})
        (d / f'{n}.png').write_bytes(png_bytes(tira))
        (d / f'{n}.json').write_text(json.dumps({'cuadros': meta, 'ms': 60}))


# ------------------------------------------------------------------ cursores, cifras y avisos
FUENTE = '/usr/share/fonts/truetype/google-fonts/ofl/dmsans/DMSans[opsz,wght].ttf'


def _fuente(tam):
    import glob
    for f in (glob.glob('/usr/share/fonts/**/Inter*Bold*.otf', recursive=True) + glob.glob('/usr/share/fonts/**/*Black*.ttf', recursive=True)
              + [FUENTE]):
        try:
            return ImageFont.truetype(f, tam)
        except OSError:
            continue
    return ImageFont.load_default()


def guardar_shp(carpeta, nombre, im, ancla=None):
    d = ARTE / 'shp' / carpeta
    d.mkdir(parents=True, exist_ok=True)
    (d / f'{nombre}.png').write_bytes(png_bytes(np.array(im.convert('RGBA'))))
    ax, ay = ancla or (im.width // 2, im.height // 2)
    (d / f'{nombre}.json').write_text(json.dumps({'ancho': im.width, 'alto': im.height, 'ancla_x': ax, 'ancla_y': ay}))


def cursor(forma, color=(250, 236, 200), k=0):
    S = 4
    im = Image.new('RGBA', (32 * S, 32 * S))
    d = ImageDraw.Draw(im)
    borde = (60, 40, 30, 255)
    if forma == 'flecha':
        pts = [(2, 2), (2, 24), (8, 18), (13, 28), (17, 26), (12, 16), (21, 16)]
        d.polygon([(x * S, y * S) for x, y in pts], fill=color + (255,), outline=borde, width=S * 2)
    elif forma == 'espada':
        d.line([(3 * S, 3 * S), (22 * S, 22 * S)], fill=borde, width=S * 6)
        d.line([(3 * S, 3 * S), (22 * S, 22 * S)], fill=(230, 236, 246, 255), width=S * 3)
        d.line([(17 * S, 25 * S), (25 * S, 17 * S)], fill=(200, 150, 60, 255), width=S * 4)
        d.line([(22 * S, 22 * S), (28 * S, 28 * S)], fill=(120, 70, 40, 255), width=S * 4)
    elif forma == 'globo':
        d.rounded_rectangle([3 * S, 3 * S, 27 * S, 20 * S], radius=6 * S, fill=color + (255,), outline=borde, width=S * 2)
        d.polygon([(8 * S, 19 * S), (6 * S, 27 * S), (14 * S, 19 * S)], fill=color + (255,), outline=borde)
        for i in range(3):
            if i <= k:
                d.ellipse([(9 + i * 6) * S, 10 * S, (12 + i * 6) * S, 13 * S], fill=borde)
    elif forma == 'mano':
        d.rounded_rectangle([8 * S, 12 * S, 24 * S, 28 * S], radius=5 * S, fill=color + (255,), outline=borde, width=S * 2)
        for i in range(4):
            d.rounded_rectangle([(8 + i * 4) * S, (4 + (i % 2) * 2) * S, (11 + i * 4) * S, 16 * S], radius=S * 2, fill=color + (255,),
                                outline=borde, width=S)
    elif forma == 'mira':
        r = 10 + k * 2
        d.ellipse([(16 - r) * S, (16 - r) * S, (16 + r) * S, (16 + r) * S], outline=(120, 220, 255, 255), width=S * 2)
        d.line([(16 * S, 2 * S), (16 * S, 10 * S)], fill=(120, 220, 255, 255), width=S * 2)
        d.line([(16 * S, 22 * S), (16 * S, 30 * S)], fill=(120, 220, 255, 255), width=S * 2)
    elif forma == 'marca':
        r = 6 + k * 4
        d.ellipse([(16 - r) * S, (16 - r * 0.5) * S, (16 + r) * S, (16 + r * 0.5) * S], outline=(255, 230, 140, 255), width=S * 2)
    elif forma == 'portal':
        d.ellipse([4 * S, 4 * S, 28 * S, 28 * S], outline=(120, 240, 255, 255), width=S * 3)
        d.ellipse([11 * S, 11 * S, 21 * S, 21 * S], fill=(200, 250, 255, 255))
    return im.resize((32, 32), Image.LANCZOS)


def cifras():
    """Las cifras de dano: a<serie><d> (0 naranja, 1 verde, 2 blanca, 3 azul, 4 violeta, 8 roja), MISS y el estallido."""
    colores = {0: (255, 170, 50), 1: (110, 240, 120), 2: (255, 255, 255), 3: (110, 180, 255), 4: (200, 130, 255), 8: (255, 80, 70)}
    f = _fuente(44)
    for serie, c in colores.items():
        for dgt in '0123456789':
            im = Image.new('RGBA', (40, 56))
            d = ImageDraw.Draw(im)
            d.text((20, 30), dgt, font=f, fill=c + (255,), anchor='mm', stroke_width=4, stroke_fill=(40, 20, 20, 255))
            bb = im.getbbox()
            guardar_shp('font', f'a{serie}{dgt}', im.crop((bb[0] - 1, bb[1] - 1, bb[2] + 1, bb[3] + 1)).resize(
                ((bb[2] - bb[0] + 2) // 2, (bb[3] - bb[1] + 2) // 2), Image.LANCZOS))
    im = Image.new('RGBA', (140, 56))
    ImageDraw.Draw(im).text((70, 30), 'MISS', font=_fuente(40), fill=(230, 230, 240, 255), anchor='mm', stroke_width=4,
                            stroke_fill=(40, 30, 50, 255))
    bb = im.getbbox()
    guardar_shp('font', 'w016_21', im.crop(bb).resize(((bb[2] - bb[0]) // 2, (bb[3] - bb[1]) // 2), Image.LANCZOS))
    L = Lienzo()
    for i in range(10):
        a = i / 10 * 2 * math.pi
        L.trazo([(AX, AY - 60), (AX + 50 * math.cos(a), AY - 60 + 30 * math.sin(a))], 5, (255, 200, 80), 1.0)
    L.brillo(AX, AY - 60, 26, (255, 240, 180), 1.2)
    im = Image.fromarray(L.rgba(), 'RGBA')
    bb = im.getbbox()
    guardar_shp('font', 'w043_01', im.crop(bb))


def main():
    efectos()
    for nombre, forma, k in (('c01_1', 'flecha', 0), ('c14_1', 'espada', 0), ('c12_1', 'globo', 0), ('c12_2', 'globo', 1),
                             ('c12_3', 'globo', 2), ('c13_1', 'mano', 0), ('c13_2', 'mano', 0), ('c16_1', 'mano', 0),
                             ('c30_1', 'mira', 0), ('c30_2', 'mira', 1), ('c30_3', 'mira', 2), ('c06_1', 'marca', 0),
                             ('c06_2', 'marca', 1), ('c03_1', 'portal', 0), ('c03_2', 'portal', 0), ('c05_1', 'mano', 0),
                             ('c19_1', 'flecha', 0), ('c07_1', 'mira', 0)):
        guardar_shp('cursor', nombre, cursor(forma, k=k), ancla=(16, 16) if forma in ('mira', 'marca', 'portal') else (2, 2))
    cifras()
    print('efectos', len(EFECTOS))


if __name__ == '__main__':
    main()
