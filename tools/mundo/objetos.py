"""Los objetos de los mapas (arboles, rocas, casas, la fuente, cercas, faroles, la cripta), pintados con el mismo
motor que los personajes y con la misma camara.

    python3 tools/mundo/objetos.py          # todos
    python3 tools/mundo/objetos.py 20 26    # algunos

Cada objeto: arte/objetos/<seq>.png y .json (ancho, alto, ancla en la base; los animados traen cuadros). PIE dice
que casillas tapa (para el mapa de paso), relativas a la casilla del ancla.
"""
import json
import math
import pathlib
import sys
from multiprocessing import Pool

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'arte3d'))
from motor import Escena, rot_x, rot_y, rot_z  # noqa: E402
from png import png_bytes, a_u8  # noqa: E402
from hojas import recortar, PITCH, ESCALA  # noqa: E402

ARTE = pathlib.Path(__file__).resolve().parents[2] / 'game' / 'mundo' / 'arte'
U = 32 / ESCALA          # una casilla en unidades del mundo (32 px)


def _v(*a):
    return np.array(a, dtype=np.float64)


def casa(e, ancho, fondo, alto, pared, techo, madera='#6a4a30', puerta='#7a4a2a', chimenea=False, ventanas=2, piso2=False,
         letrero=None):
    """Una casa: caja de paredes, techo a dos aguas, puerta y ventanas en el frente (+z)."""
    a, f, h = ancho / 2, fondo / 2, alto
    e.caja(_v(0, h / 2, 0), (a, h / 2, f), pared, pieza='pared')
    # vigas de madera en las esquinas y arriba
    for sx in (-1, 1):
        for sz in (-1, 1):
            e.caja(_v(sx * a, h / 2, sz * f), (0.08, h / 2, 0.08), madera, pieza='viga')
    e.caja(_v(0, h - 0.06, f), (a, 0.07, 0.06), madera, pieza='viga')
    e.caja(_v(0, 0.08, f + 0.01), (a + 0.05, 0.08, 0.05), '#8a8478', pieza='zocalo')
    if piso2:
        e.caja(_v(0, h * 0.52, f + 0.02), (a, 0.06, 0.05), madera, pieza='viga')
    # techo
    alto_t = ancho * 0.45
    for sz in (-1, 1):
        pts = [_v(-a - 0.25, h, sz * (f + 0.3)), _v(a + 0.25, h, sz * (f + 0.3)), _v(a + 0.25, h + alto_t, 0),
               _v(-a - 0.25, h + alto_t, 0)]
        e.poligono(pts, techo, pieza=f'techo{sz}')
    for sx in (-1, 1):
        e.poligono([_v(sx * a, h, -f), _v(sx * a, h, f), _v(sx * a, h + alto_t - 0.1, 0)], pared, pieza=f'hastial{sx}')
    for k in range(int(ancho / 0.5)):
        x = -a - 0.2 + k * 0.5
        e.capsula(_v(x, h + 0.05, f + 0.32), _v(x, h + alto_t, 0.05), 0.02, 0.02, _oscuro(techo), pieza='tejas', linea=False)
    if chimenea:
        e.caja(_v(a * 0.5, h + alto_t * 0.7, -f * 0.3), (0.22, alto_t * 0.6, 0.22), '#8a7a6a', pieza='chimenea')
    # puerta y ventanas
    e.caja(_v(0, 0.55, f + 0.03), (0.35, 0.55, 0.03), puerta, pieza='puerta')
    e.esfera(_v(0.2, 0.55, f + 0.07), 0.04, '#f0c75a', pieza='pomo', brillo=1.2)
    for k in range(ventanas):
        x = (-1 if k % 2 == 0 else 1) * a * 0.6
        y = h * (0.45 if not piso2 or k < 2 else 0.78)
        e.caja(_v(x, y, f + 0.03), (0.28, 0.25, 0.03), madera, pieza=f'marco{k}')
        e.caja(_v(x, y, f + 0.05), (0.22, 0.19, 0.03), '#ffe9a8', pieza=f'vidrio{k}', brillo=2.0)
        e.caja(_v(x, y, f + 0.07), (0.02, 0.19, 0.02), madera, pieza=f'cruz{k}')
    if letrero:
        e.caja(_v(-a * 0.55, h * 0.75, f + 0.25), (0.3, 0.18, 0.03), madera, pieza='letrero')
        e.esfera(_v(-a * 0.55, h * 0.75, f + 0.29), 0.09, letrero, pieza='simbolo', brillo=1.0)


def _oscuro(c):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(int(x * 0.75) for x in v)


def arbol(e, copa='#4e9a3e', tronco='#6a4a32', alto=1.0, tipo='redondo', semilla=0):
    r = np.random.default_rng(semilla)
    h = 1.4 * alto
    e.capsula(_v(0, 0, 0), _v(0, h, 0), 0.22 * alto, 0.16 * alto, tronco, pieza='tronco')
    for k in range(3):
        a = k / 3 * 2 * math.pi
        e.capsula(_v(0, 0.15, 0), _v(0.35 * math.cos(a), 0.02, 0.35 * math.sin(a)), 0.12, 0.06, tronco, pieza='raiz')
    if tipo == 'redondo':
        for k in range(9):
            a = r.uniform(0, 2 * math.pi)
            d = r.uniform(0.2, 0.75) * alto
            y = h + r.uniform(-0.2, 0.9) * alto
            rr = r.uniform(0.45, 0.7) * alto
            e.esfera(_v(d * math.cos(a), y, d * math.sin(a)), rr, copa, pieza='copa')
        e.esfera(_v(0, h + 0.6 * alto, 0), 0.75 * alto, copa, pieza='copa')
        for k in range(7):
            a = r.uniform(0, 2 * math.pi)
            e.esfera(_v(0.6 * alto * math.cos(a), h + r.uniform(0.3, 1.3) * alto, 0.6 * alto * math.sin(a) + 0.2), 0.18 * alto,
                     _claro(copa), pieza='brillo_copa', linea=False)
    elif tipo == 'pino':
        for k in range(4):
            y = h * 0.6 + k * 0.55 * alto
            rr = (1.0 - k * 0.22) * alto
            n = 10
            for i in range(n):
                a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
                e.poligono([_v(rr * math.cos(a0), y, rr * math.sin(a0)), _v(rr * math.cos(a1), y, rr * math.sin(a1)),
                            _v(0, y + 0.9 * alto, 0)], copa if i % 2 else _oscuro(copa), pieza=f'nivel{k}')
    elif tipo == 'seco':
        for k in range(5):
            a = k / 5 * 2 * math.pi + 0.3
            b = _v(0, h * (0.6 + 0.1 * k), 0)
            p = b + _v(0.7 * math.cos(a) * alto, 0.6 * alto, 0.7 * math.sin(a) * alto)
            e.capsula(b, p, 0.09 * alto, 0.02, tronco, pieza='rama')
            e.capsula(p, p + _v(0.25 * math.cos(a + 1), 0.3, 0.25 * math.sin(a + 1)) * alto, 0.03, 0.01, tronco, pieza='ramita')


def _claro(c):
    v = [int(c[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(min(255, int(x * 1.25 + 20)) for x in v)


def roca(e, color='#8a8478', tam=1.0, semilla=0, n=4):
    r = np.random.default_rng(semilla)
    for k in range(n):
        a = r.uniform(0, 2 * math.pi)
        d = r.uniform(0, 0.3) * tam
        rr = r.uniform(0.25, 0.45) * tam
        e.elipsoide(_v(d * math.cos(a), rr * 0.6, d * math.sin(a)), (rr, rr * 0.8, rr * 0.9), color if k else _claro(color),
                    R=rot_y(r.uniform(0, 3)), pieza=f'roca{k}')


def arbusto(e, color='#4e9a3e', semilla=0, flores=None):
    r = np.random.default_rng(semilla)
    for k in range(6):
        a = r.uniform(0, 2 * math.pi)
        e.esfera(_v(0.28 * math.cos(a), 0.30 + r.uniform(0, 0.15), 0.25 * math.sin(a)), r.uniform(0.22, 0.32), color, pieza='mata')
    if flores:
        for k in range(8):
            a = r.uniform(0, 2 * math.pi)
            e.esfera(_v(0.3 * math.cos(a), 0.5 + r.uniform(0, 0.1), 0.3 * math.sin(a) + 0.1), 0.06, flores, pieza='flor',
                     linea=False, brillo=0.5)


def fuente(e, k=0):
    for i in range(12):
        a0, a1 = i / 12 * 2 * math.pi, (i + 1) / 12 * 2 * math.pi
        e.caja(_v(1.3 * math.cos((a0 + a1) / 2), 0.3, 1.3 * math.sin((a0 + a1) / 2)), (0.36, 0.3, 0.12), '#c8c4b8',
               R=rot_y(-(a0 + a1) / 2 + math.pi / 2), pieza='borde')
    e.elipsoide(_v(0, 0.35, 0), (1.25, 0.05, 1.25), '#5aaee0', pieza='agua', brillo=1.0)
    e.capsula(_v(0, 0.3, 0), _v(0, 1.2, 0), 0.18, 0.12, '#c8c4b8', pieza='columna')
    e.elipsoide(_v(0, 1.2, 0), (0.55, 0.1, 0.55), '#c8c4b8', pieza='plato')
    e.elipsoide(_v(0, 1.25, 0), (0.48, 0.05, 0.48), '#7ac8f0', pieza='agua2', brillo=1.0)
    e.esfera(_v(0, 1.55, 0), 0.16, '#e6dcc8', pieza='remate')
    for i in range(6):
        a = i / 6 * 2 * math.pi + k * 0.4
        e.capsula(_v(0.2 * math.cos(a), 1.6, 0.2 * math.sin(a)), _v(0.55 * math.cos(a), 1.25 + 0.05 * math.sin(k + i), 0.55 * math.sin(a)),
                  0.035, 0.03, '#d8f4ff', pieza='chorro', brillo=2.0, linea=False)


def farol(e):
    e.capsula(_v(0, 0, 0), _v(0, 2.2, 0), 0.07, 0.05, '#3a3a44', pieza='poste')
    e.capsula(_v(0, 2.1, 0), _v(0.35, 2.2, 0), 0.03, 0.03, '#3a3a44', pieza='brazo')
    e.caja(_v(0.35, 1.95, 0), (0.13, 0.17, 0.13), '#3a3a44', pieza='caja')
    e.caja(_v(0.35, 1.95, 0), (0.10, 0.13, 0.135), '#ffe9a8', pieza='luz', brillo=2.0)


def cerca(e, largo=2.0, vertical=False):
    R = rot_y(math.pi / 2) if vertical else np.eye(3)
    for i in range(3):
        x = -largo / 2 + i * largo / 2
        e.caja(R @ _v(x, 0.4, 0), (0.06, 0.4, 0.06), '#8a6440', R=R, pieza='poste')
    for y in (0.3, 0.6):
        e.caja(R @ _v(0, y, 0), (largo / 2, 0.04, 0.03), '#a87a50', R=R, pieza='tabla')


def puesto(e):
    for sx in (-1, 1):
        for sz in (-1, 1):
            e.capsula(_v(sx * 0.9, 0, sz * 0.5), _v(sx * 0.9, 1.6, sz * 0.5), 0.05, 0.05, '#7a5236', pieza='palo')
    e.caja(_v(0, 0.55, 0.3), (1.0, 0.08, 0.35), '#a87a50', pieza='mesa')
    e.caja(_v(0, 0.3, 0.55), (1.0, 0.3, 0.05), '#8a6440', pieza='frente')
    for i in range(6):
        x0, x1 = -1.05 + i * 0.35, -0.7 + i * 0.35
        e.poligono([_v(x0, 1.6, -0.6), _v(x1, 1.6, -0.6), _v(x1, 1.35, 0.85), _v(x0, 1.35, 0.85)],
                   '#e84a4a' if i % 2 else '#f6efe0', pieza='toldo')
    for i, c in enumerate(('#e84a4a', '#5aaee0', '#7ed04a', '#f0c84a')):
        e.esfera(_v(-0.6 + i * 0.4, 0.7, 0.35), 0.1, c, pieza=f'frasco{i}', brillo=1.2)


def pozo(e):
    for i in range(10):
        a = i / 10 * 2 * math.pi
        e.caja(_v(0.6 * math.cos(a), 0.3, 0.6 * math.sin(a)), (0.2, 0.3, 0.1), '#8a8478', R=rot_y(-a + math.pi / 2), pieza='piedra')
    e.elipsoide(_v(0, 0.55, 0), (0.5, 0.02, 0.5), '#1a2a3a', pieza='agua')
    for sx in (-1, 1):
        e.capsula(_v(sx * 0.6, 0.5, 0), _v(sx * 0.6, 1.5, 0), 0.05, 0.05, '#7a5236', pieza='palo')
    e.capsula(_v(-0.65, 1.45, 0), _v(0.65, 1.45, 0), 0.04, 0.04, '#7a5236', pieza='eje')
    for sz in (-1, 1):
        e.poligono([_v(-0.8, 1.5, sz * 0.5), _v(0.8, 1.5, sz * 0.5), _v(0.8, 1.85, 0), _v(-0.8, 1.85, 0)], '#a8584a', pieza='techito')


def barril(e):
    e.capsula(_v(0, 0.05, 0), _v(0, 0.75, 0), 0.32, 0.32, '#8a6440', pieza='barril')
    for y in (0.15, 0.65):
        e.elipsoide(_v(0, y, 0), (0.34, 0.03, 0.34), '#4a4a54', pieza='aro')


def cajas(e):
    e.caja(_v(0, 0.3, 0), (0.35, 0.3, 0.35), '#a87a50', pieza='caja1')
    e.caja(_v(0.5, 0.25, 0.2), (0.25, 0.25, 0.25), '#9a6a40', R=rot_y(0.3), pieza='caja2')
    e.caja(_v(0.1, 0.8, 0), (0.25, 0.2, 0.25), '#b88a60', R=rot_y(-0.2), pieza='caja3')


def cartel(e):
    e.capsula(_v(0, 0, 0), _v(0, 1.4, 0), 0.06, 0.06, '#7a5236', pieza='poste')
    e.caja(_v(0.25, 1.15, 0), (0.4, 0.13, 0.03), '#a87a50', R=rot_y(0.2), pieza='flecha1')
    e.caja(_v(-0.2, 0.85, 0), (0.35, 0.12, 0.03), '#a87a50', R=rot_y(-0.3), pieza='flecha2')


def arco_puerta(e):
    for sx in (-1, 1):
        e.caja(_v(sx * 1.4, 1.2, 0), (0.35, 1.2, 0.35), '#a8a49c', pieza=f'torre{sx}')
        e.caja(_v(sx * 1.4, 2.5, 0), (0.42, 0.1, 0.42), '#8a8478', pieza=f'remate{sx}')
        e.poligono([_v(sx * 1.4 - 0.45, 2.6, 0.45), _v(sx * 1.4 + 0.45, 2.6, 0.45), _v(sx * 1.4, 3.3, 0)], '#2e5aa8', pieza='techo1')
        e.poligono([_v(sx * 1.4 - 0.45, 2.6, -0.45), _v(sx * 1.4 - 0.45, 2.6, 0.45), _v(sx * 1.4, 3.3, 0)], '#24488a', pieza='techo2')
    e.caja(_v(0, 2.3, 0), (1.1, 0.2, 0.25), '#a8a49c', pieza='dintel')
    e.caja(_v(0, 2.0, 0.27), (0.5, 0.25, 0.03), '#2e5aa8', pieza='estandarte')
    e.esfera(_v(0, 2.0, 0.31), 0.12, '#f0c75a', pieza='sol', brillo=1.2)


def carpa(e, color='#e8843a'):
    n = 8
    for i in range(n):
        a0, a1 = i / n * 2 * math.pi, (i + 1) / n * 2 * math.pi
        e.poligono([_v(1.3 * math.cos(a0), 0, 1.3 * math.sin(a0)), _v(1.3 * math.cos(a1), 0, 1.3 * math.sin(a1)), _v(0, 2.0, 0)],
                   color if i % 2 else _oscuro(color), pieza='lona')
    e.poligono([_v(-0.35, 0, 1.31), _v(0.35, 0, 1.31), _v(0, 1.1, 1.0)], '#3a2a1e', pieza='entrada')
    e.capsula(_v(0, 1.9, 0), _v(0, 2.4, 0), 0.03, 0.03, '#7a5236', pieza='palo')
    e.poligono([_v(0, 2.4, 0), _v(0, 2.2, 0), _v(0.4, 2.3, 0)], '#f0c84a', pieza='banderin')


def fogata(e, k=0):
    for i in range(7):
        a = i / 7 * 2 * math.pi
        e.esfera(_v(0.4 * math.cos(a), 0.08, 0.4 * math.sin(a)), 0.12, '#7a7470', pieza='piedra')
    for i in range(3):
        a = i / 3 * math.pi
        e.capsula(_v(0.3 * math.cos(a), 0.08, 0.3 * math.sin(a)), _v(-0.3 * math.cos(a), 0.08, -0.3 * math.sin(a)), 0.06, 0.06,
                  '#6a4a30', pieza='lena')
    for i in range(5):
        a = i / 5 * 2 * math.pi + k
        h = 0.5 + 0.15 * math.sin(k * 2 + i * 1.7)
        e.capsula(_v(0.1 * math.cos(a), 0.15, 0.1 * math.sin(a)), _v(0.05 * math.cos(a + k), 0.15 + h, 0.05 * math.sin(a + k)), 0.12, 0.01,
                  '#ff9a2a' if i % 2 else '#ffd84a', pieza='fuego', brillo=2.0, linea=False)


def brasero(e, k=0):
    e.capsula(_v(0, 0, 0), _v(0, 0.9, 0), 0.08, 0.06, '#4a4a54', pieza='pie')
    e.elipsoide(_v(0, 0.95, 0), (0.3, 0.12, 0.3), '#4a4a54', pieza='cuenco')
    for i in range(4):
        a = i / 4 * 2 * math.pi + k
        h = 0.45 + 0.12 * math.sin(k * 2 + i)
        e.capsula(_v(0.08 * math.cos(a), 1.0, 0.08 * math.sin(a)), _v(0.03 * math.cos(a), 1.0 + h, 0.03 * math.sin(a)), 0.13, 0.01,
                  '#7ac8ff' if i % 2 else '#d8f4ff', pieza='llama', brillo=2.0, linea=False)


def pilar(e, roto=False):
    h = 1.6 if roto else 3.0
    e.caja(_v(0, 0.15, 0), (0.45, 0.15, 0.45), '#6a6a76', pieza='base')
    e.capsula(_v(0, 0.2, 0), _v(0, h, 0), 0.3, 0.28, '#8a8a96', pieza='fuste')
    if not roto:
        e.caja(_v(0, h + 0.1, 0), (0.42, 0.12, 0.42), '#6a6a76', pieza='capitel')
    else:
        for i in range(3):
            e.elipsoide(_v(0.5 + i * 0.25, 0.15, 0.3 - i * 0.2), (0.2, 0.15, 0.18), '#8a8a96', pieza=f'escombro{i}')


def lapida(e, semilla=0):
    r = np.random.default_rng(semilla)
    inc = r.uniform(-0.2, 0.2)
    e.caja(_v(0, 0.45, 0), (0.3, 0.45, 0.08), '#8a8a96', R=rot_z(inc), pieza='lapida')
    e.elipsoide(_v(0, 0.9, 0), (0.3, 0.15, 0.08), '#8a8a96', R=rot_z(inc), pieza='lapida')
    e.caja(_v(0, 0.55, 0.09), (0.12, 0.03, 0.01), '#4a4a54', R=rot_z(inc), pieza='cruz')
    e.caja(_v(0, 0.55, 0.09), (0.03, 0.15, 0.01), '#4a4a54', R=rot_z(inc), pieza='cruz')
    e.elipsoide(_v(0, 0.02, 0.35), (0.35, 0.04, 0.3), '#5a4a3a', pieza='tierra')


def muro(e, ancho=2.0, alto=2.4):
    e.caja(_v(0, alto / 2, 0), (ancho / 2, alto / 2, 0.5), '#5a5a66', pieza='muro')
    for i in range(int(alto / 0.4)):
        e.caja(_v(0, 0.2 + i * 0.4, 0.51), (ancho / 2, 0.01, 0.01), '#3a3a44', pieza=f'junta{i}', linea=False)
    e.caja(_v(0, alto + 0.08, 0), (ancho / 2 + 0.05, 0.08, 0.55), '#6a6a76', pieza='remate')


def trono(e):
    e.caja(_v(0, 0.15, 0), (1.2, 0.15, 0.9), '#5a5a66', pieza='escalon')
    e.caja(_v(0, 0.6, -0.2), (0.6, 0.3, 0.5), '#3a3048', pieza='asiento')
    e.caja(_v(0, 1.6, -0.6), (0.65, 1.1, 0.12), '#3a3048', pieza='respaldo')
    for sx in (-1, 1):
        e.esfera(_v(sx * 0.6, 2.75, -0.6), 0.14, '#e6c04a', pieza='remate', brillo=1.2)
    e.esfera(_v(0, 2.5, -0.5), 0.16, '#c84aff', pieza='gema', brillo=2.0)


def entrada_cripta(e):
    for sx in (-1, 1):
        e.caja(_v(sx * 1.3, 1.1, 0), (0.4, 1.1, 0.6), '#6a6a76', pieza=f'pilar{sx}')
    e.caja(_v(0, 2.4, 0), (1.8, 0.25, 0.7), '#5a5a66', pieza='dintel')
    e.poligono([_v(-1.9, 2.65, 0.7), _v(1.9, 2.65, 0.7), _v(0, 3.4, 0.2)], '#5a5a66', pieza='fronton')
    e.esfera(_v(0, 2.9, 0.6), 0.18, '#c84aff', pieza='gema', brillo=2.0)
    e.caja(_v(0, 1.0, -0.2), (0.9, 1.0, 0.3), '#141218', pieza='oscuro', linea=False)
    for i in range(4):
        e.caja(_v(0, 0.06 + i * 0.12, 0.5 - i * 0.25), (0.9, 0.06, 0.13), '#7a7a86', pieza=f'escalon{i}')


def piedras_portal(e, k=0, color='#7af0ff'):
    for i in range(6):
        a = i / 6 * 2 * math.pi
        e.caja(_v(1.0 * math.cos(a), 0.45, 0.6 * math.sin(a)), (0.15, 0.45 + 0.1 * (i % 2), 0.15), '#8a8a96', R=rot_y(-a), pieza=f'piedra{i}')
        e.esfera(_v(1.0 * math.cos(a), 1.0 + 0.1 * (i % 2), 0.6 * math.sin(a)), 0.08, color, pieza=f'runa{i}', brillo=2.0)
    e.elipsoide(_v(0, 0.03, 0), (0.85, 0.02, 0.5), color, pieza='circulo', brillo=2.0, linea=False)
    for i in range(5):
        a = i / 5 * 2 * math.pi + k * 0.8
        e.esfera(_v(0.5 * math.cos(a), 0.3 + 0.5 * ((i + k) % 5) / 5, 0.3 * math.sin(a)), 0.05, '#ffffff', pieza=f'chispa{i}',
                 brillo=2.0, linea=False)


def hongos(e):
    for i, (x, z, h, c) in enumerate(((0, 0, 0.5, '#e86a3a'), (0.3, 0.2, 0.3, '#f0c84a'), (-0.25, 0.25, 0.35, '#e86a3a'))):
        e.capsula(_v(x, 0, z), _v(x, h, z), 0.06, 0.05, '#f4ead6', pieza=f'tallo{i}')
        e.elipsoide(_v(x, h, z), (0.18 * h * 2, 0.1 * h * 2, 0.18 * h * 2), c, pieza=f'sombrero{i}')


def tronco_caido(e):
    e.capsula(_v(-0.9, 0.25, 0), _v(0.9, 0.25, 0.1), 0.25, 0.22, '#6a4a32', pieza='tronco')
    e.elipsoide(_v(0.92, 0.25, 0.1), (0.02, 0.2, 0.2), '#c9a878', R=rot_y(0.05), pieza='corte')
    e.elipsoide(_v(-0.3, 0.45, 0), (0.3, 0.08, 0.2), '#5e8a34', pieza='musgo')


def pinchos(e, semilla=0):
    r = np.random.default_rng(semilla)
    for i in range(7):
        a = r.uniform(0, 2 * math.pi)
        e.capsula(_v(0, 0.05, 0), _v(0.5 * math.cos(a), r.uniform(0.6, 1.1), 0.5 * math.sin(a)), 0.07, 0.01, '#8a9a3a', pieza='hoja')


def aguja_lava(e):
    e.capsula(_v(0, 0, 0), _v(0.1, 2.2, 0.05), 0.55, 0.08, '#3a2a28', pieza='aguja')
    for i in range(4):
        e.capsula(_v(0.2 * math.cos(i * 1.6), 0.3 + i * 0.4, 0.45 - i * 0.08), _v(0.1 * math.cos(i), 0.6 + i * 0.4, 0.38 - i * 0.07),
                  0.04, 0.02, '#ff8a2a', pieza=f'grieta{i}', brillo=2.0, linea=False)


def huesos(e):
    e.esfera(_v(0, 0.15, 0), 0.16, '#e8e0cc', pieza='craneo')
    for i in range(3):
        a = i * 1.1
        e.capsula(_v(0.2 * math.cos(a), 0.05, 0.2 * math.sin(a) + 0.2), _v(0.5 * math.cos(a + 0.4), 0.05, 0.5 * math.sin(a + 0.4) + 0.2),
                  0.04, 0.04, '#e8e0cc', pieza=f'hueso{i}')


def banco(e):
    e.caja(_v(0, 0.45, 0), (0.8, 0.05, 0.22), '#a87a50', pieza='asiento')
    e.caja(_v(0, 0.8, -0.2), (0.8, 0.12, 0.03), '#a87a50', pieza='respaldo')
    for sx in (-1, 1):
        e.caja(_v(sx * 0.7, 0.22, 0), (0.05, 0.22, 0.2), '#3a3a44', pieza='pata')


def carro(e):
    e.caja(_v(0, 0.7, 0), (0.9, 0.25, 0.55), '#a87a50', pieza='caja')
    for sx in (-1, 1):
        e.elipsoide(_v(sx * 0.5, 0.4, 0.6), (0.38, 0.38, 0.05), '#6a4a30', pieza=f'rueda{sx}')
        e.esfera(_v(sx * 0.5, 0.4, 0.66), 0.07, '#4a4a54', pieza=f'eje{sx}')
    e.capsula(_v(0.9, 0.6, 0), _v(1.7, 0.3, 0), 0.04, 0.04, '#6a4a30', pieza='lanza')
    for i in range(3):
        e.esfera(_v(-0.4 + i * 0.4, 1.05, 0), 0.22, ['#8a8a96', '#c88a3a', '#8a8a96'][i], pieza=f'carga{i}')


# seq -> (funcion, pie [(dx, dy)...] o radio, plano, frames, flags)
def _r(n):
    return [(dx, dy) for dx in range(-n, n + 1) for dy in range(-n, n + 1) if dx * dx + dy * dy <= n * n + n]


OBJETOS = {
    1: (lambda e: arbol(e, semilla=1), _r(1), 1),
    2: (lambda e: arbol(e, '#3e7a3a', tipo='pino', alto=1.1), _r(0), 1),
    3: (lambda e: arbol(e, '#5a8a3a', alto=1.5, semilla=3), _r(1), 1),
    4: (lambda e: arbusto(e, semilla=4), [(0, 0)], 1),
    5: (lambda e: arbusto(e, '#5aa84a', semilla=5, flores='#ff8ab0'), [(0, 0)], 1),
    6: (lambda e: roca(e, tam=0.8, semilla=6, n=3), [(0, 0)], 1),
    7: (lambda e: roca(e, tam=1.6, semilla=7), _r(1), 1),
    8: (tronco_caido, [(-1, 0), (0, 0), (1, 0)], 1),
    9: (hongos, [], 1),
    10: (lambda e: arbol(e, '#6aaa4a', alto=0.85, semilla=10), _r(0), 1),
    20: (lambda e: casa(e, 4.2, 3.0, 2.2, '#f2e6cc', '#c8483a', chimenea=True), 'casa', 1),
    21: (lambda e: casa(e, 4.6, 3.2, 2.4, '#d8d4cc', '#3a6ab0', ventanas=2), 'casa', 1),
    22: (lambda e: casa(e, 6.4, 3.8, 3.4, '#f2ead8', '#8a3a5a', ventanas=4, piso2=True, letrero='#f0c75a'), 'casa', 1),
    23: (lambda e: casa(e, 4.4, 3.0, 2.2, '#c8a88a', '#5a5a66', chimenea=True, letrero='#8a8f9a'), 'casa', 1),
    24: (lambda e: casa(e, 4.2, 3.2, 3.2, '#e6e0f2', '#5a3a8a', ventanas=4, piso2=True, letrero='#8a5ad0'), 'casa', 1),
    25: (puesto, [(-1, 0), (0, 0), (1, 0)], 1),
    26: ((lambda e, k=0: fuente(e, k)), _r(2), 1, 4),
    27: (pozo, _r(1), 1),
    28: (farol, [(0, 0)], 1),
    29: (lambda e: cerca(e), [(-1, 0), (0, 0), (1, 0)], 1),
    30: (lambda e: cerca(e, vertical=True), [(0, -1), (0, 0), (0, 1)], 1),
    31: (barril, [(0, 0)], 1),
    32: (cajas, [(0, 0), (1, 0)], 1),
    33: (cartel, [(0, 0)], 1),
    34: (arco_puerta, [(-2, 0), (2, 0)], 1),
    35: (banco, [(0, 0)], 1),
    36: (carpa, _r(1), 1),
    37: ((lambda e, k=0: fogata(e, k)), [(0, 0)], 1, 4),
    38: (carro, [(-1, 0), (0, 0), (1, 0)], 1),
    40: (lambda e: arbol(e, '#000000', '#6a5a4a', tipo='seco', alto=1.2), _r(0), 1),
    41: (lambda e: roca(e, '#a8583a', tam=1.7, semilla=41, n=5), _r(1), 1),
    42: (lambda e: pinchos(e, 42), [(0, 0)], 1),
    43: (aguja_lava, _r(1), 1),
    44: (huesos, [], 0),
    45: (lambda e: roca(e, '#b0683a', tam=0.9, semilla=45, n=3), [(0, 0)], 1),
    50: (lambda e: pilar(e), _r(0), 1),
    51: (lambda e: lapida(e, 51), [(0, 0)], 1),
    52: (lambda e: muro(e), [(-1, 0), (0, 0)], 1),
    53: ((lambda e, k=0: brasero(e, k)), [(0, 0)], 1, 4),
    54: (trono, _r(1), 1),
    55: (lambda e: pilar(e, roto=True), [(0, 0)], 1),
    56: (entrada_cripta, [(-2, 0), (-1, 0), (1, 0), (2, 0), (-2, -1), (-1, -1), (0, -1), (1, -1), (2, -1)], 1),
    57: ((lambda e, k=0: piedras_portal(e, k)), [], 0, 4),
    58: (lambda e: lapida(e, 58), [(0, 0)], 1),
}


OBJETOS[39] = (arco_puerta, [(0, -2), (0, 2)], 1)
# los que se ven de tres cuartos (girados) para que se note el volumen
GIRO = {20: -0.45, 21: 0.45, 22: -0.35, 23: 0.45, 24: -0.45, 25: -0.3, 27: 0.5, 36: 0.4, 38: -0.5, 54: 0.0, 39: math.pi / 2,
        52: 0.0, 56: 0.0}
CASAS = {20: (4.2, 3.0), 21: (4.6, 3.2), 22: (6.4, 3.8), 23: (4.4, 3.0), 24: (4.2, 3.2)}


def pie(seq):
    """Las casillas que tapa el objeto, relativas a la del ancla."""
    p = OBJETOS[seq][1]
    if p == 'casa':
        a, f = CASAS[seq]
        hx, hy = int(a / U / 2 + 0.5), int(f / U / 2 + 0.5)
        return [(dx, dy) for dx in range(-hx, hx + 1) for dy in range(-hy, 1)]
    return p


def pintar(seq):
    d = OBJETOS[seq]
    fn, frames = d[0], (d[3] if len(d) > 3 else 1)
    W = H = 448
    org = (0.5, 0.72)
    cuadros, piezas, x = [], [], 0
    for k in range(frames):
        e = Escena()
        fn(e, k) if frames > 1 else fn(e)
        rgba = a_u8(e.render(GIRO.get(seq, 0.0), PITCH, escala=ESCALA, ancho=W, alto=H, origen=org, emision=True, rim=0.25))
        rec, x0, y0 = recortar(rgba)
        if rec is None:
            rec, x0, y0 = np.zeros((1, 1, 4), np.uint8), W // 2, int(H * org[1])
        h, w = rec.shape[:2]
        cuadros.append({'x': x, 'ancho': w, 'alto': h, 'ancla_x': round(W * org[0] - x0), 'ancla_y': round(H * org[1] - y0),
                        'ms': 150})
        piezas.append(rec)
        x += w
    alto = max(p.shape[0] for p in piezas)
    hoja = np.zeros((alto, x, 4), np.uint8)
    for p, c in zip(piezas, cuadros):
        hoja[:p.shape[0], c['x']:c['x'] + p.shape[1]] = p
    c0 = cuadros[0]
    meta = {'ancho': c0['ancho'], 'alto': c0['alto'], 'ancla_x': c0['ancla_x'], 'ancla_y': c0['ancla_y']}
    if frames > 1:
        meta['cuadros'] = cuadros
        meta['total'] = sum(c['ms'] for c in cuadros)
    dest = ARTE / 'objetos'
    dest.mkdir(parents=True, exist_ok=True)
    (dest / f'{seq}.png').write_bytes(png_bytes(hoja))
    (dest / f'{seq}.json').write_text(json.dumps(meta))
    return seq


if __name__ == '__main__':
    pedidos = [int(x) for x in sys.argv[1:]] or sorted(OBJETOS)
    with Pool(2) as pool:
        for s in pool.imap_unordered(pintar, pedidos):
            print('listo', s, flush=True)
    idx = {str(s): {'archivo': 'mapobj', 'flags': ''} for s in sorted(OBJETOS)}
    (ARTE / 'objetos' / 'indice.json').write_text(json.dumps(idx))
