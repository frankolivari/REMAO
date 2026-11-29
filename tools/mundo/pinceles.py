"""Las texturas del suelo (pinceles) y las mascaras de las transiciones, pintadas con ruido periodico.

    python3 tools/mundo/pinceles.py

Cada pincel es una textura de 256 x 256 (8 x 8 casillas) que se repite sin costuras. Las mascaras (pinceles/
mascaras.png) son las formas con que un pincel de mas prioridad avanza sobre el vecino segun sus cuatro esquinas.
"""
import json
import math
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'arte3d'))
from png import png_bytes  # noqa: E402

ARTE = pathlib.Path(__file__).resolve().parents[2] / 'game' / 'mundo' / 'arte'
N = 256
RNG = np.random.default_rng(7)


def ruido(n=N, octavas=((4, 1.0), (8, 0.5), (16, 0.25), (32, 0.12)), semilla=0):
    """Ruido periodico (suma de cosenos con frecuencias enteras): empalma solo en los bordes."""
    r = np.random.default_rng(semilla)
    y, x = np.mgrid[0:n, 0:n] / n * 2 * math.pi
    out = np.zeros((n, n))
    for f, amp in octavas:
        for _ in range(6):
            fx, fy = r.integers(-f, f + 1, 2)
            if fx == 0 and fy == 0:
                continue
            out += amp * np.cos(fx * x + fy * y + r.uniform(0, 2 * math.pi))
    out -= out.min()
    return out / out.max()


def hexa(c):
    return np.array([int(c[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def mezcla(campo, colores):
    """Gradiente de colores segun el campo 0..1."""
    cols = [hexa(c) for c in colores]
    t = np.clip(campo, 0, 1) * (len(cols) - 1)
    i = np.minimum(t.astype(int), len(cols) - 2)
    f = (t - i)[..., None]
    a = np.array(cols)[i]
    b = np.array(cols)[i + 1]
    return a * (1 - f) + b * f


def motas(img, densidad, color, tam=(1, 2), semilla=1, forma='punto'):
    r = np.random.default_rng(semilla)
    c = hexa(color)
    n = int(N * N * densidad)
    for _ in range(n):
        x, y = r.integers(0, N, 2)
        t = r.integers(tam[0], tam[1] + 1)
        if forma == 'brizna':
            for k in range(t + 2):
                img[(y - k) % N, (x + (k // 3) * (1 if x % 2 else -1)) % N] = c * (0.85 + 0.03 * k)
        else:
            for dy in range(-t + 1, t):
                for dx in range(-t + 1, t):
                    if dx * dx + dy * dy < t * t:
                        img[(y + dy) % N, (x + dx) % N] = c
    return img


def pasto(base, sombra, luz, semilla):
    n = ruido(semilla=semilla) * 0.7 + ruido(octavas=((32, 1), (64, 0.6)), semilla=semilla + 9) * 0.3
    img = mezcla(n, [sombra, base, luz])
    img = motas(img, 0.012, luz, (3, 5), semilla, 'brizna')
    img = motas(img, 0.008, sombra, (3, 5), semilla + 1, 'brizna')
    return img


def adoquines(base, junta, luz, semilla, tam=32):
    n = ruido(octavas=((8, 1), (32, 0.4)), semilla=semilla)
    img = mezcla(n, [base, luz, base])
    y, x = np.mgrid[0:N, 0:N]
    fila = y // (tam // 2)
    xx = (x + (fila % 2) * tam // 2) % tam
    yy = y % (tam // 2)
    borde = (xx < 2) | (yy < 2)
    r = np.random.default_rng(semilla)
    tono = r.uniform(0.88, 1.08, (N // (tam // 2) + 2, N // tam + 2))
    img = img * tono[fila, ((x + (fila % 2) * tam // 2) % N) // tam][..., None]
    img[borde] = hexa(junta)
    luzb = (xx == 2) | (yy == 2)
    img[luzb & ~borde] = np.clip(img[luzb & ~borde] * 1.15, 0, 1)
    return img


def baldosas(base, junta, semilla, tam=64):
    n = ruido(octavas=((8, 1), (16, 0.5)), semilla=semilla)
    img = mezcla(n, [base, '#5a5a66', base])
    y, x = np.mgrid[0:N, 0:N]
    borde = (x % tam < 2) | (y % tam < 2)
    r = np.random.default_rng(semilla)
    tono = r.uniform(0.85, 1.1, (N // tam, N // tam))
    img = img * tono[(y // tam) % (N // tam), (x // tam) % (N // tam)][..., None]
    img[borde] = hexa(junta)
    # grietas
    g = ruido(octavas=((16, 1), (32, 0.6)), semilla=semilla + 3)
    img[(np.abs(g - 0.5) < 0.008)] *= 0.6
    return img


def agua():
    n = ruido(octavas=((4, 1), (8, 0.6), (16, 0.3)), semilla=21)
    img = mezcla(n, ['#2a6aa8', '#3a8ac8', '#5aaee0'])
    o = ruido(octavas=((16, 1), (32, 0.5)), semilla=22)
    img[np.abs(o - 0.55) < 0.02] = hexa('#a8e0f8')
    return img


def lava():
    n = ruido(octavas=((4, 1), (8, 0.7), (16, 0.4)), semilla=31)
    img = mezcla(n, ['#7a1a08', '#d84a10', '#ff9a2a', '#ffe07a'])
    c = ruido(octavas=((8, 1), (16, 0.5)), semilla=32)
    costra = np.abs(c - 0.5) > 0.22
    img[costra] = mezcla(n[costra] * 0.5, ['#2a1a18', '#4a2a20'])
    return img


def tierra(base, oscuro, claro, semilla, piedras=True):
    n = ruido(semilla=semilla)
    img = mezcla(n, [oscuro, base, claro])
    if piedras:
        img = motas(img, 0.0015, claro, (2, 3), semilla)
        img = motas(img, 0.0012, oscuro, (1, 2), semilla + 1)
    return img


def flores():
    img = pasto('#6ab84a', '#4e9a3e', '#8ad06a', 41)
    for c, s in (('#ffffff', 42), ('#ffd84a', 43), ('#ff8ab0', 44), ('#a8b8ff', 45)):
        img = motas(img, 0.0009, c, (2, 2), s)
    return img


def madera():
    y, x = np.mgrid[0:N, 0:N]
    n = ruido(octavas=((2, 1), (32, 0.3)), semilla=51)
    vetas = (np.sin(y / N * 2 * math.pi * 24 + n * 6) * 0.5 + 0.5)
    img = mezcla(vetas * 0.6 + 0.2, ['#6a4a30', '#8a6440', '#a87a50'])
    img[(y % 32) < 2] = hexa('#3a2a1e')
    return img


PINCELES = {
    1: lambda: pasto('#6ab84a', '#4e9a3e', '#8ad06a', 1),            # pasto del pueblo
    2: lambda: pasto('#4e8a3a', '#3a6a2e', '#6aa84a', 2),            # suelo del bosque
    3: lambda: tierra('#c8a070', '#a07a50', '#e0c090', 3),           # camino de tierra
    4: lambda: adoquines('#a8a49c', '#6a6660', '#c8c4b8', 4),         # adoquines
    5: lambda: pasto('#c8a050', '#a87a3a', '#e0c070', 5),            # pasto seco de la estepa
    6: lambda: tierra('#b0583a', '#7a3a2a', '#d07a4a', 6),           # tierra roja
    7: agua,
    8: lambda: baldosas('#7a7a86', '#3a3a44', 8),                    # baldosas de la cripta
    9: lambda: tierra('#2e2c36', '#1e1c24', '#3e3c48', 9, False),    # piedra oscura (vacio de la cripta)
    10: lava,
    11: flores,
    12: madera,
}
# prioridad: el de mas a la derecha avanza sobre los anteriores
ORDEN = [9, 7, 10, 6, 5, 2, 1, 11, 12, 3, 8, 4]


def mascaras():
    """15 casos de esquinas x 4 variantes, en una hoja de 16 columnas."""
    cols, var = 16, 4
    casos, tiles = {}, []
    y, x = np.mgrid[0:32, 0:32] + 0.5
    u, v = x / 32, y / 32
    for k in range(var):
        nz = ruido(n=32, octavas=((1, 1), (2, 0.6), (4, 0.3)), semilla=100 + k)
        for bits in range(1, 16):
            nw, ne, sw, se = (bits >> 3) & 1, (bits >> 2) & 1, (bits >> 1) & 1, bits & 1
            f = nw * (1 - u) * (1 - v) + ne * u * (1 - v) + sw * (1 - u) * v + se * u * v
            g = f + (nz - 0.5) * 0.35
            a = np.clip((g - 0.38) / 0.22, 0, 1)
            a = a * a * (3 - 2 * a)
            casos.setdefault(bits, []).append(len(tiles))
            tiles.append(a)
    filas = math.ceil(len(tiles) / cols)
    hoja = np.zeros((filas * 32, cols * 32, 4), np.uint8)
    for i, a in enumerate(tiles):
        r, c = divmod(i, cols)
        hoja[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32, :3] = 255
        hoja[r * 32:(r + 1) * 32, c * 32:(c + 1) * 32, 3] = (a * 255).astype(np.uint8)
    return hoja, {'columnas': cols, 'filas': filas, 'casos': casos, 'orden': ORDEN}


def main():
    d = ARTE / 'pinceles'
    d.mkdir(parents=True, exist_ok=True)
    for n, f in PINCELES.items():
        img = np.clip(f(), 0, 1)
        rgba = np.concatenate([(img * 255).astype(np.uint8), np.full((N, N, 1), 255, np.uint8)], 2)
        (d / f'{n}.png').write_bytes(png_bytes(rgba))
    hoja, meta = mascaras()
    (d / 'mascaras.png').write_bytes(png_bytes(hoja))
    (d / 'mascaras.json').write_text(json.dumps(meta))
    print('pinceles', len(PINCELES))


if __name__ == '__main__':
    main()
