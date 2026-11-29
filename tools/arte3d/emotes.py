"""Los emotes del mundo propio: los 12 del jugador (un globo con un simbolo, 2 cuadros), los de estado que salen
sobre la cabeza (aturdido, encantado, provocado...) y el '!' del monstruo que te vio.

    python3 tools/arte3d/emotes.py

Salida (las mismas casillas que usa el motor, ver game/server/emotes.py):
  arte/shp/emot/emNNN_k.png + .json   el dibujo sobre la cabeza (ancla abajo al centro)
  arte/ui/<4012 + T>.png              el icono de 24 x 24 de la barra de emotes
"""
import json
import math
import pathlib

from PIL import Image, ImageDraw, ImageFilter

RAIZ = pathlib.Path(__file__).resolve().parents[2]
ARTE = RAIZ / 'game' / 'mundo' / 'arte'
K = 6                                         # sobremuestreo
TINTA = (38, 34, 52, 255)
# e (0..11) -> T de la tabla del motor (icono 4012+T, dibujo em(12+T), nombre string 1512+T)
T = [0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 20, 22]
JUGADOR = ['feliz', 'risa', 'amor', 'triste', 'enojo', 'sorpresa', 'pregunta', 'gota', 'sueno', 'musica', 'idea', 'genial']
# los de estado (scene.js ESTADO_EMOTE) y el aviso de los monstruos
ESTADOS = {46: 'encanto', 47: 'alerta', 48: 'aturdido', 49: 'provocado', 51: 'silencio', 52: 'paralizado', 53: 'sellado',
           55: 'atado', 56: 'miedo'}


# ------------------------------------------------------------------ primitivas (en coordenadas de 0..1 del lienzo)
class Lienzo:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.im = Image.new('RGBA', (w * K, h * K), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)

    def p(self, x, y):
        return (x * K, y * K)

    def caja(self, x0, y0, x1, y1):
        return (x0 * K, y0 * K, x1 * K, y1 * K)

    def linea(self, pts, color, ancho):
        self.d.line([self.p(x, y) for x, y in pts], fill=color, width=max(1, int(ancho * K)), joint='curve')
        for x, y in (pts[0], pts[-1]):
            r = ancho / 2
            self.d.ellipse(self.caja(x - r, y - r, x + r, y + r), fill=color)

    def circulo(self, x, y, r, fill=None, outline=None, ancho=1.0):
        self.d.ellipse(self.caja(x - r, y - r, x + r, y + r), fill=fill, outline=outline, width=int(ancho * K))

    def poligono(self, pts, fill=None, outline=None, ancho=1.0):
        self.d.polygon([self.p(x, y) for x, y in pts], fill=fill)
        if outline:
            self.linea(list(pts) + [pts[0]], outline, ancho)

    def arco(self, x, y, r, a0, a1, color, ancho):
        pts = [(x + r * math.cos(math.radians(a)), y + r * math.sin(math.radians(a)))
               for a in range(int(a0), int(a1) + 1, 6)]
        self.linea(pts, color, ancho)

    def final(self):
        return self.im.resize((self.w, self.h), Image.LANCZOS)


def corazon(L, x, y, s, color, borde=TINTA, ancho=1.1):
    pts = []
    for k in range(64):
        t = 2 * math.pi * k / 64
        hx = 16 * math.sin(t) ** 3
        hy = -(13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t))
        pts.append((x + hx * s / 17, y + hy * s / 17))
    L.poligono(pts, fill=color, outline=borde, ancho=ancho)
    L.circulo(x - s * 0.42, y - s * 0.3, s * 0.18, fill=(255, 255, 255, 150))


def estrella(L, x, y, r, color, borde=TINTA, ancho=1.0, giro=-90):
    pts = []
    for k in range(10):
        rr = r if k % 2 == 0 else r * 0.45
        a = math.radians(giro + 36 * k)
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    L.poligono(pts, fill=color, outline=borde, ancho=ancho)


def gota(L, x, y, s, color=(120, 196, 255, 255)):
    pts = [(x, y - s)]
    for k in range(0, 181, 10):
        a = math.radians(k)
        pts.append((x + s * 0.62 * math.cos(a), y + s * 0.35 + s * 0.62 * math.sin(a)))
    pts = [(x, y - s)] + [(x + s * 0.62 * math.cos(math.radians(a)), y + s * 0.38 + s * 0.62 * math.sin(math.radians(a)))
                          for a in range(-20, 201, 10)]
    L.poligono(pts, fill=color, outline=TINTA, ancho=1.0)
    L.circulo(x - s * 0.2, y + s * 0.2, s * 0.14, fill=(255, 255, 255, 200))


def cara(L, x, y, r, color=(255, 214, 90, 255)):
    L.circulo(x, y, r, fill=color, outline=TINTA, ancho=1.1)
    L.circulo(x - r * 0.35, y - r * 0.45, r * 0.25, fill=(255, 255, 255, 110))


def globo(L, cx, arriba, ancho, alto, cola=True):
    """El globo blanco con la cola hacia abajo (la punta en el borde de abajo del lienzo)."""
    x0, x1 = cx - ancho / 2, cx + ancho / 2
    y0, y1 = arriba, arriba + alto
    r = 7
    sombra = Image.new('RGBA', L.im.size, (0, 0, 0, 0))
    ds = ImageDraw.Draw(sombra)
    ds.rounded_rectangle(L.caja(x0 + 0.6, y0 + 1.2, x1 + 0.6, y1 + 1.2), radius=r * K, fill=(0, 0, 0, 90))
    L.im.alpha_composite(sombra.filter(ImageFilter.GaussianBlur(K)))
    L.d.rounded_rectangle(L.caja(x0, y0, x1, y1), radius=r * K, fill=(255, 255, 255, 255), outline=TINTA, width=int(1.1 * K))
    if cola:
        punta = (cx - 3, L.h - 0.6)
        L.poligono([(cx - 5, y1 - 1.2), (cx + 3, y1 - 1.2), punta], fill=(255, 255, 255, 255))
        L.linea([(cx - 5.2, y1 - 0.3), punta, (cx + 3.2, y1 - 0.3)], TINTA, 1.1)


# ------------------------------------------------------------------ los simbolos (centrados en x, y; escala s)
def s_feliz(L, x, y, f):
    cara(L, x, y + (0.6 if f else 0), 9)
    yy = y + (0.6 if f else 0)
    L.arco(x - 3.5, yy - 1.5, 2.2, 200, 340, TINTA, 1.2)
    L.arco(x + 3.5, yy - 1.5, 2.2, 200, 340, TINTA, 1.2)
    L.arco(x, yy + 1.0, 4.2, 20, 160, TINTA, 1.3)
    L.circulo(x - 6, yy + 2.5, 1.6, fill=(255, 130, 130, 160))
    L.circulo(x + 6, yy + 2.5, 1.6, fill=(255, 130, 130, 160))


def s_risa(L, x, y, f):
    yy = y + (-1 if f else 0.5)
    cara(L, x, yy, 9)
    L.linea([(x - 6, yy - 3), (x - 3, yy - 1.5), (x - 6, yy)], TINTA, 1.2)
    L.linea([(x + 6, yy - 3), (x + 3, yy - 1.5), (x + 6, yy)], TINTA, 1.2)
    boca = [(x - 5, yy + 1.5), (x + 5, yy + 1.5)] + [(x + 5 * math.cos(math.radians(a)), yy + 1.5 + 5 * math.sin(math.radians(a)))
                                                      for a in range(0, 181, 15)]
    L.poligono(boca, fill=(170, 50, 60, 255), outline=TINTA, ancho=1.1)
    L.circulo(x, yy + 5.0, 2.2, fill=(255, 120, 130, 255))


def s_amor(L, x, y, f):
    corazon(L, x, y + 0.5, 9.5 if f else 8, (240, 70, 110, 255))


def s_triste(L, x, y, f):
    cara(L, x, y, 9, (150, 196, 255, 255))
    L.arco(x - 3.5, y - 0.5, 2.2, 20, 160, TINTA, 1.2)
    L.arco(x + 3.5, y - 0.5, 2.2, 20, 160, TINTA, 1.2)
    L.arco(x, y + 6.5, 3.5, 210, 330, TINTA, 1.3)
    gota(L, x - 5.5, y + (3 if f else 1.5), 2.6)


def s_enojo(L, x, y, f):
    """La marca de enojo: cuatro esquinas curvas con la punta hacia el centro y un hueco en cada eje."""
    s = 1.12 if f else 1.0
    col = (232, 60, 60, 255)
    for sx, sy in ((1, 1), (-1, 1), (-1, -1), (1, -1)):
        a, b, c = (2.2, 8.5), (2.6, 2.6), (8.5, 2.2)          # de un eje al otro, pasando cerca del centro
        pts = []
        for k in range(13):
            t = k / 12
            px = (1 - t) ** 2 * a[0] + 2 * (1 - t) * t * b[0] + t * t * c[0]
            py = (1 - t) ** 2 * a[1] + 2 * (1 - t) * t * b[1] + t * t * c[1]
            pts.append((x + sx * px * s, y + sy * py * s))
        L.linea(pts, TINTA, 4.0)
        L.linea(pts, col, 2.3)


def s_sorpresa(L, x, y, f):
    yy = y - (1 if f else 0)
    L.poligono([(x - 3.2, yy - 10), (x + 3.2, yy - 10), (x + 1.6, yy + 3.5), (x - 1.6, yy + 3.5)],
               fill=(255, 196, 40, 255), outline=TINTA, ancho=1.1)
    L.circulo(x, yy + 7.5, 2.4, fill=(255, 196, 40, 255), outline=TINTA, ancho=1.1)


def s_pregunta(L, x, y, f):
    yy = y + (0 if f else 0.8)
    for col, an in ((TINTA, 4.6), ((90, 150, 255, 255), 2.8)):
        L.arco(x, yy - 4, 4.6, 180, 380, col, an)
        L.linea([(x + 4.6 * math.cos(math.radians(20)), yy - 4 + 4.6 * math.sin(math.radians(20))), (x, yy + 2.5), (x, yy + 3.5)], col, an)
    L.circulo(x, yy + 8, 2.2, fill=(90, 150, 255, 255), outline=TINTA, ancho=1.0)


def s_gota(L, x, y, f):
    cara(L, x - 1, y + 1, 8.5)
    L.linea([(x - 5, y - 0.5), (x - 2, y - 0.5)], TINTA, 1.2)
    L.linea([(x + 1.5, y - 0.5), (x + 4.5, y - 0.5)], TINTA, 1.2)
    L.linea([(x - 3.5, y + 4.5), (x + 2.5, y + 4.5)], TINTA, 1.2)
    gota(L, x + 7.5, y - 5 + (1.6 if f else 0), 4.2)


def s_sueno(L, x, y, f):
    col = (110, 140, 230, 255)
    for k, (dx, dy, s) in enumerate(((-5, 4, 5.5), (2, -2, 4.2), (7, -8, 3.2))):
        if f == 0 and k == 2:
            continue
        sy = -1.5 if f else 0
        pts = [(x + dx - s / 2, y + dy - s / 2 + sy), (x + dx + s / 2, y + dy - s / 2 + sy),
               (x + dx - s / 2, y + dy + s / 2 + sy), (x + dx + s / 2, y + dy + s / 2 + sy)]
        L.linea(pts, TINTA, 2.9)
        L.linea(pts, col, 1.5)


def s_musica(L, x, y, f):
    col = (130, 90, 220, 255)
    dy = -1 if f else 1
    for bx, by in ((x - 4, y + 5 + dy), (x + 5, y + 3 - dy)):
        L.circulo(bx, by, 2.6, fill=col, outline=TINTA, ancho=1.0)
        L.linea([(bx + 2.2, by - 0.5), (bx + 2.2, by - 10)], TINTA, 1.3)
    L.linea([(x - 1.8, y - 5.5 + dy), (x + 7.2, y - 7.5 - dy)], TINTA, 2.6)
    L.linea([(x - 1.8, y - 5.5 + dy), (x + 7.2, y - 7.5 - dy)], col, 1.2)


def s_idea(L, x, y, f):
    if f:
        for ang in range(-150, -20, 32):
            a = math.radians(ang)
            L.linea([(x + 9 * math.cos(a), y - 2 + 9 * math.sin(a)), (x + 12 * math.cos(a), y - 2 + 12 * math.sin(a))],
                    (255, 196, 40, 255), 1.5)
    L.circulo(x, y - 2, 6.5, fill=(255, 236, 120, 255) if f else (255, 246, 196, 255), outline=TINTA, ancho=1.1)
    L.poligono([(x - 3, y + 3.5), (x + 3, y + 3.5), (x + 2.6, y + 7.5), (x - 2.6, y + 7.5)], fill=(160, 166, 180, 255),
               outline=TINTA, ancho=1.0)
    L.circulo(x - 2, y - 4, 1.6, fill=(255, 255, 255, 220))


def s_genial(L, x, y, f):
    estrella(L, x, y, 9.5 if f else 8.5, (255, 206, 50, 255), ancho=1.1, giro=-90 + (6 if f else 0))
    L.circulo(x - 2, y - 2.5, 1.6, fill=(255, 255, 255, 220))
    if f:
        estrella(L, x + 9, y - 7, 2.6, (255, 255, 255, 255), ancho=0.8)


SIMBOLO = {'feliz': s_feliz, 'risa': s_risa, 'amor': s_amor, 'triste': s_triste, 'enojo': s_enojo, 'sorpresa': s_sorpresa,
           'pregunta': s_pregunta, 'gota': s_gota, 'sueno': s_sueno, 'musica': s_musica, 'idea': s_idea, 'genial': s_genial}


# ------------------------------------------------------------------ los de estado (sin globo)
def e_encanto(L, f):
    for k, (dx, dy, s) in enumerate(((-9, 4, 4.5), (0, -2, 6), (9, 4, 4.5))):
        corazon(L, L.w / 2 + dx, L.h / 2 + dy + (-1.5 if (k + f) % 2 else 0.5), s, (255, 120, 190, 255), ancho=0.9)


def e_alerta(L, f):
    x, y = L.w / 2, L.h / 2
    L.poligono([(x - 3.6, y - 12), (x + 3.6, y - 12), (x + 1.8, y + 3), (x - 1.8, y + 3)], fill=(240, 50, 50, 255),
               outline=TINTA, ancho=1.2)
    L.circulo(x, y + 7.5, 2.8, fill=(240, 50, 50, 255), outline=TINTA, ancho=1.2)


def e_aturdido(L, f):
    cx, cy = L.w / 2, L.h / 2 + 2
    L.arco(cx, cy, 13, 0, 360, (255, 255, 255, 90), 1.0)
    for k in range(3):
        a = math.radians(120 * k + (60 if f else 0))
        estrella(L, cx + 13 * math.cos(a), cy + 4.5 * math.sin(a), 4.2, (255, 220, 60, 255), ancho=0.9)


def e_provocado(L, f):
    s_enojo(L, L.w / 2, L.h / 2, f)


def e_silencio(L, f):
    x, y = L.w / 2, L.h / 2
    L.d.rounded_rectangle(L.caja(x - 9, y - 4, x + 9, y + 4), radius=3 * K, fill=(250, 240, 220, 255), outline=TINTA, width=int(1.1 * K))
    L.linea([(x - 4, y - 7), (x + 4, y + 7)], (220, 60, 60, 255), 2.2)
    L.linea([(x + 4, y - 7), (x - 4, y + 7)], (220, 60, 60, 255), 2.2)


def e_paralizado(L, f):
    x, y = L.w / 2 + (1 if f else -1), L.h / 2
    L.poligono([(x + 2, y - 12), (x - 6, y + 1), (x - 0.5, y + 1), (x - 3, y + 12), (x + 6, y - 2), (x + 0.5, y - 2)],
               fill=(255, 230, 70, 255), outline=TINTA, ancho=1.1)


def e_sellado(L, f):
    x, y = L.w / 2, L.h / 2
    L.circulo(x, y, 9, outline=(150, 90, 230, 255), ancho=2.0)
    L.linea([(x - 5, y - 5), (x + 5, y + 5)], (150, 90, 230, 255), 2.4)
    L.linea([(x + 5, y - 5), (x - 5, y + 5)], (150, 90, 230, 255), 2.4)


def e_atado(L, f):
    x, y = L.w / 2, L.h / 2 + 3
    for k in range(3):
        L.arco(x + (k - 1) * 6, y + (1 if (k + f) % 2 else -1), 5, 0, 360, (190, 150, 90, 255), 1.8)


def e_miedo(L, f):
    x, y = L.w / 2, L.h / 2 - 2
    for dx, r in ((-6, 5.5), (0, 7), (6.5, 5)):
        L.circulo(x + dx, y, r, fill=(110, 110, 140, 230))
    for k in range(3):
        bx = x - 6 + 6 * k + (1 if f else 0)
        L.linea([(bx, y + 7), (bx - 1.5, y + 10), (bx + 1, y + 13)], (140, 150, 210, 255), 1.2)


ESTADO_FN = {'encanto': e_encanto, 'alerta': e_alerta, 'aturdido': e_aturdido, 'provocado': e_provocado, 'silencio': e_silencio,
             'paralizado': e_paralizado, 'sellado': e_sellado, 'atado': e_atado, 'miedo': e_miedo}


def guardar(im, base, ancla):
    base.parent.mkdir(parents=True, exist_ok=True)
    im.save(base.with_suffix('.png'), optimize=True)
    base.with_suffix('.json').write_text(json.dumps({'ancho': im.width, 'alto': im.height, 'ancla_x': ancla[0], 'ancla_y': ancla[1]}))


def main():
    emot = ARTE / 'shp' / 'emot'
    for e, nombre in enumerate(JUGADOR):
        n = 12 + T[e]
        for f in range(2):
            L = Lienzo(38, 40)
            globo(L, 19, 1, 34, 30)
            SIMBOLO[nombre](L, 19, 16, f)
            guardar(L.final(), emot / f'em{n:03d}_{f + 1}', (19, 41))
        # el icono de la barra: el simbolo sobre una ficha redonda
        L = Lienzo(24, 24)
        L.circulo(12, 12, 11.2, fill=(250, 246, 236, 255), outline=TINTA, ancho=1.0)
        I = Lienzo(32, 32)
        SIMBOLO[nombre](I, 16, 16, 1)
        icono = Image.new('RGBA', (24, 24))
        icono.alpha_composite(L.final())
        icono.alpha_composite(I.final().resize((22, 22), Image.LANCZOS), (1, 1))
        (ARTE / 'ui').mkdir(parents=True, exist_ok=True)
        icono.save(ARTE / 'ui' / f'{4012 + T[e]}.png', optimize=True)
    for n, nombre in ESTADOS.items():
        cuadros = 1 if nombre == 'alerta' else 2
        for f in range(cuadros):
            L = Lienzo(36, 32)
            ESTADO_FN[nombre](L, f)
            guardar(L.final(), emot / f'em{n:03d}_{f + 1}', (18, 34))
    print(f'emotes: {emot}')


if __name__ == '__main__':
    main()
