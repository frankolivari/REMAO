"""Los monstruos, la mascota y los NPC del mundo propio, con sus animaciones (wait, run1, att, hurt, dead).

    python3 tools/arte3d/monstruos.py              # todos
    python3 tools/arte3d/monstruos.py 40001 41002  # algunos

Cada criatura es una funcion que arma la escena para (accion, cuadro): los cuadrupedos comparten el esqueleto de
cuadrupedo(), los humanoides usan el de personaje.py. Las coordenadas son las de personaje.py: mira a +z.
"""
import math
import sys
from multiprocessing import Pool

import numpy as np

import personaje as P
from hojas import YAW, PITCH, guardar_hoja, actualizar_indice
from motor import Escena, rot_x, rot_y, rot_z

DUR = {'wait': [260, 220, 260, 220], 'run1': [100] * 6, 'att': [110, 90, 140, 180], 'hurt': [120, 200],
       'dead': [110, 130, 160, 500]}
LETRA = {'wait': 'w', 'run1': 'r', 'att': 'a', 'hurt': 'h', 'dead': 'd'}


def _v(*a):
    return np.array(a, dtype=np.float64)


def transformar(e, desde, R, o, esc=1.0):
    """Mueve las primitivas agregadas desde el indice `desde`: p -> o + R (esc p). R es una rotacion."""
    for i in range(desde, len(e.prims)):
        p = e.prims[i]
        if p[0] == 'e':
            e.prims[i] = ('e', o + R @ (p[1] * esc), p[2] * esc, R @ p[3]) + p[4:]
        else:
            e.prims[i] = ('t', o + (p[1] * esc) @ R.T) + p[2:]


def ciclo(a, k):
    n = len(DUR[a])
    return k / n, math.sin(k / n * 2 * math.pi), math.cos(k / n * 2 * math.pi)


def caida(e, a, k, lado=1.0, alto=0.0):
    """El cuerpo que se cae de costado al morir (dead) o se echa atras (hurt)."""
    if a == 'dead':
        t = [0.3, 0.7, 0.95, 1.0][k]
        transformar(e, 0, rot_z(lado * 1.35 * t), _v(lado * -0.1 * t, -alto * 0.45 * t, 0))
    elif a == 'hurt':
        transformar(e, 0, rot_x(-0.18 - 0.06 * k), _v(0, 0, -0.06))


def ojos(e, c, R, sep, r, color='#1d1830', brillo='#ffffff', z=0.0):
    for sx in (-1, 1):
        p = c + R @ _v(sx * sep, 0, z)
        e.esfera(p, r, color, pieza=f'ojo{sx}', linea=False)
        e.esfera(p + R @ _v(-r * 0.35, r * 0.4, r * 0.6), r * 0.38, brillo, pieza=f'brillo{sx}', linea=False, brillo=2.0)


def ojos_luz(e, c, R, sep, r, color):
    for sx in (-1, 1):
        e.esfera(c + R @ _v(sx * sep, 0, 0), r, color, pieza=f'ojo{sx}', linea=False, brillo=2.0)


# ------------------------------------------------------------------ cuadrupedos
def cuadrupedo(e, a, k, cfg):
    """Cuerpo, cabeza, cuatro patas y cola. cfg: largo, alto, ancho, pata, cabeza (radio), colores, extras."""
    f, s, c = ciclo(a, k)
    L, Hc, A, pata = cfg['largo'], cfg['alto'], cfg['ancho'], cfg['pata']
    sube = 0.0
    lean = 0.0
    cab_ad = 0.0
    pasos = [0.0, 0.0, 0.0, 0.0]
    if a == 'wait':
        sube = 0.01 * s
    elif a == 'run1':
        sube = 0.04 * abs(s)
        pasos = [0.6 * s, -0.6 * s, -0.6 * s, 0.6 * s]
        lean = 0.05 * c
    elif a == 'att':
        lean = [-0.25, -0.1, 0.25, 0.05][k]
        cab_ad = [-0.1, 0.0, 0.25, 0.05][k]
        pasos = [[-0.4, -0.4, 0.3, 0.3], [0, 0, 0, 0], [0.6, 0.6, -0.4, -0.4], [0.2, 0.2, 0, 0]][k]
    y0 = pata + Hc * 0.5 + sube
    Rb = rot_x(lean)
    cen = _v(0, y0, 0)
    e.elipsoide(cen, (A, Hc * 0.55, L * 0.55), cfg['color'], R=Rb, pieza='cuerpo')
    if cfg.get('panza'):
        e.elipsoide(cen + Rb @ _v(0, -Hc * 0.18, 0.05), (A * 0.85, Hc * 0.4, L * 0.45), cfg['panza'], R=Rb, pieza='panza')
    # patas
    for i, (sx, sz) in enumerate(((-1, 1), (1, 1), (-1, -1), (1, -1))):
        base = cen + Rb @ _v(sx * A * 0.6, -Hc * 0.25, sz * L * 0.33)
        pie = base + rot_x(pasos[i]) @ _v(0, -(base[1]), 0)
        pie[1] = max(pie[1], 0.04)
        e.capsula(base, pie, cfg.get('grosor', 0.09), cfg.get('grosor', 0.09) * 0.75, cfg.get('pata_color', cfg['color']),
                  pieza=f'pata{i}')
        e.elipsoide(pie + _v(0, -0.005, 0.03), (0.08, 0.04, 0.09), cfg.get('pezuna', cfg.get('pata_color', cfg['color'])),
                    pieza=f'pie{i}')
    # cabeza
    Rc = Rb @ rot_x(cab_ad)
    cc = cen + Rb @ _v(0, Hc * 0.25, L * 0.55) + Rc @ _v(0, 0, cfg['cabeza'] * 0.6)
    cfg['fcabeza'](e, cc, Rc)
    # cola
    if cfg.get('cola'):
        b = cen + Rb @ _v(0, Hc * 0.15, -L * 0.52)
        cfg['cola'](e, b, Rb, f)
    if cfg.get('lomo'):
        cfg['lomo'](e, cen, Rb)


def jabali(e, a, k):
    def cabeza(e, c, R):
        e.elipsoide(c, (0.24, 0.22, 0.28), '#7a4a32', R=R, pieza='cabeza')
        e.elipsoide(c + R @ _v(0, -0.05, 0.25), (0.13, 0.10, 0.10), '#d89a8a', R=R, pieza='hocico')
        for sx in (-1, 1):
            e.capsula(c + R @ _v(sx * 0.10, -0.08, 0.26), c + R @ _v(sx * 0.17, 0.06, 0.34), 0.03, 0.012, '#f6efe0', pieza='colmillo')
            e.elipsoide(c + R @ _v(sx * 0.17, 0.20, -0.05), (0.06, 0.10, 0.04), '#5a3424', R=R @ rot_z(sx * 0.5), pieza='oreja')
        ojos(e, c + R @ _v(0, 0.06, 0.20), R, 0.11, 0.04, '#2a1418')

    def lomo(e, c, R):
        for i in range(7):
            z = -0.35 + i * 0.12
            e.capsula(c + R @ _v(0, 0.24, z), c + R @ _v(0, 0.42 + 0.04 * (i % 2), z - 0.08), 0.05, 0.01, '#5d8a3a', pieza='espina')

    def cola(e, b, R, f):
        e.capsula(b, b + R @ _v(0, 0.05, -0.15), 0.03, 0.02, '#5a3424', pieza='cola')
    cuadrupedo(e, a, k, dict(largo=1.05, alto=0.55, ancho=0.34, pata=0.20, cabeza=0.25, color='#8a5638', panza='#b07a58',
                             pata_color='#6a3e2a', pezuna='#3a2a24', fcabeza=cabeza, lomo=lomo, cola=cola))
    caida(e, a, k, alto=0.5)


def lobo(e, a, k, color='#8a8fa0', panza='#c8ccd8', ojo='#7af0ff', melena=None):
    def cabeza(e, c, R):
        e.elipsoide(c, (0.19, 0.18, 0.22), color, R=R, pieza='cabeza')
        e.elipsoide(c + R @ _v(0, -0.05, 0.22), (0.09, 0.08, 0.14), panza, R=R, pieza='hocico')
        e.esfera(c + R @ _v(0, -0.01, 0.35), 0.035, '#1d1418', pieza='nariz')
        for sx in (-1, 1):
            e.capsula(c + R @ _v(sx * 0.11, 0.12, -0.04), c + R @ _v(sx * 0.15, 0.32, -0.08), 0.06, 0.01, color, pieza='oreja')
        ojos_luz(e, c + R @ _v(0, 0.05, 0.16), R, 0.09, 0.035, ojo)
        if melena:
            e.elipsoide(c + R @ _v(0, 0.0, -0.18), (0.26, 0.24, 0.16), melena, R=R, pieza='melena', brillo=2.0)

    def cola(e, b, R, f):
        ang = 0.4 + 0.2 * math.sin(f * 2 * math.pi)
        e.capsula(b, b + R @ _v(0, 0.12, -0.10), 0.07, 0.06, melena or color, pieza='cola', brillo=2.0 if melena else 0)
        e.capsula(b + R @ _v(0, 0.12, -0.10), b + R @ rot_x(ang) @ _v(0, 0.05, -0.40), 0.06, 0.02, melena or panza,
                  pieza='cola', brillo=2.0 if melena else 0)
    cuadrupedo(e, a, k, dict(largo=1.0, alto=0.40, ancho=0.24, pata=0.30, cabeza=0.2, color=color, panza=panza,
                             grosor=0.07, fcabeza=cabeza, cola=cola))
    caida(e, a, k, alto=0.5)


def lagarto(e, a, k):
    def cabeza(e, c, R):
        e.elipsoide(c + R @ _v(0, 0, 0.05), (0.17, 0.11, 0.26), '#d0582e', R=R, pieza='cabeza')
        ojos(e, c + R @ _v(0, 0.08, 0.06), R, 0.12, 0.04, '#ffcc33')
        e.elipsoide(c + R @ _v(0, -0.06, 0.15), (0.13, 0.03, 0.14), '#f0c078', R=R, pieza='boca')

    def lomo(e, c, R):
        for i in range(6):
            e.elipsoide(c + R @ _v(0, 0.15, -0.30 + i * 0.12), (0.10, 0.04, 0.06), '#ffb040', R=R, pieza='escama', brillo=2.0)

    def cola(e, b, R, f):
        o = 0.3 * math.sin(f * 2 * math.pi)
        p1 = b + R @ _v(o * 0.3, -0.05, -0.35)
        p2 = b + R @ _v(o, -0.12, -0.75)
        e.capsula(b, p1, 0.11, 0.08, '#d0582e', pieza='cola')
        e.capsula(p1, p2, 0.08, 0.02, '#d0582e', pieza='cola')
    cuadrupedo(e, a, k, dict(largo=1.0, alto=0.28, ancho=0.26, pata=0.10, cabeza=0.18, color='#d0582e', panza='#f0c078',
                             grosor=0.07, fcabeza=cabeza, lomo=lomo, cola=cola))
    caida(e, a, k, alto=0.3)


def rata_hueso(e, a, k):
    hueso = '#e8e0cc'

    def cabeza(e, c, R):
        e.elipsoide(c, (0.13, 0.12, 0.20), hueso, R=R, pieza='craneo')
        for sx in (-1, 1):
            e.elipsoide(c + R @ _v(sx * 0.09, 0.12, -0.05), (0.07, 0.08, 0.02), '#c8bca0', R=R, pieza='oreja')
        ojos_luz(e, c + R @ _v(0, 0.04, 0.10), R, 0.06, 0.03, '#8af07a')

    def lomo(e, c, R):
        for i in range(5):
            e.elipsoide(c + R @ _v(0, 0.02, -0.24 + i * 0.12), (0.20, 0.02, 0.03), '#bcae90', R=R, pieza='costilla')

    def cola(e, b, R, f):
        o = 0.25 * math.sin(f * 2 * math.pi)
        e.capsula(b, b + R @ _v(o, 0.05, -0.6), 0.03, 0.01, '#c8bca0', pieza='cola')
    cuadrupedo(e, a, k, dict(largo=0.75, alto=0.30, ancho=0.20, pata=0.12, cabeza=0.14, color='#6a6458', panza=hueso,
                             grosor=0.05, pata_color=hueso, fcabeza=cabeza, lomo=lomo, cola=cola))
    caida(e, a, k, alto=0.3)


def cangrejo(e, a, k):
    f, s, c = ciclo(a, k)
    sube = 0.02 * s if a == 'wait' else 0.03 * abs(s) if a == 'run1' else 0
    cen = _v(0, 0.32 + sube, 0)
    e.elipsoide(cen, (0.45, 0.20, 0.36), '#8a7a6a', pieza='caparazon')
    for i, (x, z, r) in enumerate(((0.15, 0.1, 0.12), (-0.2, -0.05, 0.14), (0.05, -0.15, 0.1), (-0.05, 0.12, 0.09))):
        e.elipsoide(cen + _v(x, 0.15, z), (r, r * 0.8, r), '#a89a84', pieza=f'roca{i}')
    e.elipsoide(cen + _v(0, -0.08, 0), (0.40, 0.10, 0.32), '#d86a3a', pieza='panza')
    for sx in (-1, 1):
        for i in range(3):
            z = -0.2 + i * 0.16
            ph = (s if (i % 2) else -s) * (0.4 if a == 'run1' else 0.05)
            b = cen + _v(sx * 0.38, -0.05, z)
            m = b + _v(sx * 0.22, 0.05, z * 0.2 + ph * 0.2)
            e.capsula(b, m, 0.04, 0.035, '#d86a3a', pieza=f'pata{sx}{i}')
            e.capsula(m, m + _v(sx * 0.08, -m[1] + 0.03, 0), 0.035, 0.015, '#d86a3a', pieza=f'pata{sx}{i}')
        abre = [0.3, 0.6, -0.2, 0.1][k] if a == 'att' else 0.15 + 0.1 * s
        hombro = cen + _v(sx * 0.30, 0.02, 0.30)
        pinza = hombro + _v(sx * 0.20, 0.15 + (0.25 if a == 'att' and k in (0, 1) else 0), 0.30 + (0.2 if a == 'att' and k == 2 else 0))
        e.capsula(hombro, pinza, 0.06, 0.07, '#d86a3a', pieza=f'brazo{sx}')
        Rp = rot_y(sx * 0.3)
        e.elipsoide(pinza + Rp @ _v(0, 0.05, 0.12), (0.10, 0.07, 0.16), '#e07a46', R=Rp @ rot_x(-abre), pieza=f'pinza{sx}')
        e.elipsoide(pinza + Rp @ _v(0, -0.05, 0.10), (0.07, 0.05, 0.13), '#e07a46', R=Rp @ rot_x(abre), pieza=f'pinza{sx}b')
    for sx in (-1, 1):
        o = cen + _v(sx * 0.10, 0.25, 0.28)
        e.capsula(cen + _v(sx * 0.08, 0.1, 0.28), o, 0.025, 0.025, '#d86a3a', pieza=f'tallo{sx}')
        e.esfera(o, 0.05, '#1d1418', pieza=f'ojo{sx}')
        e.esfera(o + _v(-0.015, 0.02, 0.03), 0.018, '#ffffff', pieza=f'brillo{sx}', brillo=2.0, linea=False)
    if a == 'dead':
        transformar(e, 0, rot_z(math.pi * [0.3, 0.7, 0.95, 1.0][k]), _v(0, 0.55 * [0.3, 0.7, 0.95, 1.0][k], 0))
    elif a == 'hurt':
        transformar(e, 0, rot_x(-0.2), _v(0, 0, -0.05))


# ------------------------------------------------------------------ blandos y voladores
def babosa(e, a, k):
    """Moss Slime: una gota de gelatina verde con musgo arriba."""
    f, s, c = ciclo(a, k)
    sx_, sy_ = 1.0, 1.0
    adelante = 0.0
    if a == 'wait':
        sy_ = 1 + 0.06 * s
        sx_ = 1 - 0.04 * s
    elif a == 'run1':
        sy_ = 1 + 0.18 * s
        sx_ = 1 - 0.12 * s
        adelante = 0.05 * c
    elif a == 'att':
        sy_, sx_, adelante = [(0.75, 1.2, -0.1), (1.3, 0.85, 0.0), (0.9, 1.1, 0.3), (1.0, 1.0, 0.1)][k]
    elif a == 'hurt':
        sy_, sx_ = 0.8, 1.15
    elif a == 'dead':
        t = [0.3, 0.6, 0.85, 1.0][k]
        sy_, sx_ = 1 - 0.75 * t, 1 + 0.5 * t
    h = 0.34 * sy_
    cen = _v(0, h, adelante)
    e.elipsoide(cen, (0.38 * sx_, h, 0.34 * sx_), '#7ed04a', pieza='gelatina', brillo=1.0)
    e.elipsoide(cen + _v(0, -h * 0.55, 0), (0.42 * sx_, h * 0.45, 0.38 * sx_), '#68b83c', pieza='base')
    e.esfera(cen + _v(-0.12 * sx_, h * 0.55, 0.12), 0.06, '#e8ffd0', pieza='luz', linea=False, brillo=2.0)
    for i in range(5):
        a_ = i / 5 * 2 * math.pi
        e.elipsoide(cen + _v(0.12 * math.sin(a_) * sx_, h * 0.88, 0.10 * math.cos(a_)), (0.10, 0.05, 0.09), '#3e7a2a',
                    pieza='musgo')
    if a != 'dead' or k < 2:
        ojos(e, cen + _v(0, 0.02 * sy_, 0.30 * sx_), np.eye(3), 0.11, 0.055)
        e.elipsoide(cen + _v(0, -0.10 * sy_, 0.31 * sx_), (0.05, 0.02, 0.02), '#2a4a1a', pieza='boca', linea=False)


def hongo(e, a, k):
    """Puffcap: un hongo de sombrero naranja con patitas."""
    f, s, c = ciclo(a, k)
    salto = 0.0
    sq = 1.0
    if a == 'wait':
        sq = 1 + 0.04 * s
    elif a == 'run1':
        salto = 0.12 * abs(s)
        sq = 1 - 0.08 * c
    elif a == 'att':
        salto, sq = [(0.0, 0.8), (0.2, 1.15), (0.05, 0.9), (0.0, 1.0)][k]
    base = _v(0, salto, 0)
    e.capsula(base + _v(0, 0.08, 0), base + _v(0, 0.40 * sq, 0), 0.20, 0.17, '#f4ead6', pieza='tallo')
    for sx in (-1, 1):
        ph = (s * sx * 0.3 if a == 'run1' else 0)
        e.elipsoide(base + _v(sx * 0.10, 0.06, ph * 0.3), (0.09, 0.07, 0.11), '#e0d4b8', pieza=f'pie{sx}')
    cap = base + _v(0, 0.52 * sq, 0)
    e.elipsoide(cap, (0.42, 0.24, 0.42), '#e86a3a', pieza='sombrero', brillo=0.6)
    e.elipsoide(cap + _v(0, -0.08, 0), (0.40, 0.06, 0.40), '#f8e0c0', pieza='laminas')
    for i, (x, z, r) in enumerate(((0.15, 0.18, 0.07), (-0.2, 0.08, 0.06), (0.0, -0.22, 0.08), (0.25, -0.1, 0.05), (-0.1, 0.3, 0.05))):
        e.elipsoide(cap + _v(x, 0.17 - (x * x + z * z) * 0.6, z), (r, r * 0.5, r), '#fff6e8', pieza=f'punto{i}', linea=False)
    ojos(e, base + _v(0, 0.30 * sq, 0.17), np.eye(3), 0.07, 0.045)
    e.elipsoide(base + _v(0, 0.22 * sq, 0.19), (0.03, 0.015, 0.02), '#a0503a', pieza='boca', linea=False)
    caida(e, a, k, alto=0.4)


def retono(e, a, k, grande=False):
    """Thornling (chico) y Ancient Stump (grande): un arbolito con brazos de rama."""
    f, s, c = ciclo(a, k)
    esc = 1.75 if grande else 1.0
    corteza, hoja = ('#6a4a32', '#4e9a3e') if not grande else ('#5a4434', '#6a8a3a')
    sube = 0.015 * s if a == 'wait' else 0.05 * abs(s) if a == 'run1' else 0
    lean = {'att': [-0.25, -0.1, 0.3, 0.1][k] if a == 'att' else 0}.get(a, 0)
    R = rot_x(lean)
    c0 = _v(0, 0.30 + sube, 0)
    e.elipsoide(c0 + R @ _v(0, 0.20, 0), (0.28, 0.38, 0.24) if not grande else (0.42, 0.42, 0.38), corteza, R=R, pieza='tronco')
    if grande:
        e.elipsoide(c0 + R @ _v(0, 0.62, 0), (0.44, 0.06, 0.40), '#c9a878', R=R, pieza='corte')
        for i in range(6):
            a_ = i / 6 * 2 * math.pi
            e.elipsoide(c0 + R @ _v(0.32 * math.sin(a_), 0.62, 0.30 * math.cos(a_)), (0.12, 0.08, 0.12), '#5e8a34', pieza=f'musgo{i}')
        ojos_luz(e, c0 + R @ _v(0, 0.30, 0.36), R, 0.14, 0.06, '#ffd84a')
        e.elipsoide(c0 + R @ _v(0, 0.12, 0.37), (0.14, 0.05, 0.03), '#2a1a14', R=R, pieza='boca', linea=False)
    else:
        for i in range(7):
            a_ = i / 7 * 2 * math.pi
            e.elipsoide(c0 + R @ _v(0.18 * math.sin(a_), 0.62 + 0.06 * (i % 2), 0.16 * math.cos(a_)), (0.17, 0.12, 0.16), hoja,
                        R=R @ rot_y(a_), pieza='copa')
        e.elipsoide(c0 + R @ _v(0, 0.78, 0), (0.15, 0.12, 0.14), '#6aba4e', R=R, pieza='copa')
        ojos(e, c0 + R @ _v(0, 0.28, 0.22), R, 0.09, 0.045, '#1d1418', '#fff6a0')
    # piernas de raiz
    for sx in (-1, 1):
        ph = s * sx * 0.5 if a == 'run1' else 0
        b = c0 + _v(sx * 0.14, -0.05, 0)
        e.capsula(b, _v(sx * 0.18, 0.04, ph * 0.25), 0.09, 0.06, corteza, pieza=f'raiz{sx}')
        e.elipsoide(_v(sx * 0.2, 0.03, ph * 0.25 + 0.06), (0.10, 0.04, 0.14), corteza, pieza=f'pie{sx}')
    # brazos de rama
    for sx in (-1, 1):
        golpe = [1.8, 1.2, 0.2, 0.6][k] if a == 'att' else 0.4 + 0.1 * s
        b = c0 + R @ _v(sx * 0.26, 0.30, 0)
        m = b + R @ rot_x(-golpe) @ _v(sx * 0.18, -0.30, 0.05)
        e.capsula(b, m, 0.06, 0.04, corteza, pieza=f'rama{sx}')
        for j in (-1, 1):
            e.capsula(m, m + R @ rot_x(-golpe) @ _v(sx * 0.05 + j * 0.06, -0.12, 0.04), 0.03, 0.01, corteza, pieza=f'dedo{sx}{j}')
        if not grande:
            e.elipsoide(m, (0.07, 0.04, 0.07), hoja, pieza=f'hojita{sx}')
    transformar(e, 0, np.eye(3), _v(0, 0, 0), esc)
    caida(e, a, k, alto=0.9 * esc)


def polilla(e, a, k):
    f, s, c = ciclo(a, k)
    alas = 0.6 * math.sin(f * 2 * math.pi * (2 if a == 'run1' else 1)) + (0.2 if a == 'att' else 0)
    vuelo = 0.95 + 0.08 * s if a != 'dead' else 0.95 * (1 - [0.3, 0.6, 0.9, 1.0][k]) + 0.12
    cen = _v(0, vuelo, 0.05 * c)
    e.elipsoide(cen, (0.15, 0.17, 0.22), '#f0e2b0', pieza='cuerpo')
    e.elipsoide(cen + _v(0, -0.06, -0.24), (0.12, 0.10, 0.22), '#e8cf90', pieza='cola')
    e.elipsoide(cen + _v(0, 0.08, 0.10), (0.20, 0.10, 0.12), '#fff6e0', pieza='cuello')
    cab = cen + _v(0, 0.06, 0.22)
    e.esfera(cab, 0.13, '#f0e2b0', pieza='cabeza')
    ojos(e, cab + _v(0, 0.02, 0.09), np.eye(3), 0.07, 0.05, '#2a3a6a')
    for sx in (-1, 1):
        e.capsula(cab + _v(sx * 0.05, 0.1, 0), cab + _v(sx * 0.2, 0.32, 0.1), 0.012, 0.012, '#7a6a4a', pieza='antena')
        e.esfera(cab + _v(sx * 0.2, 0.32, 0.1), 0.03, '#fff6a0', pieza='antena_p', brillo=2.0)
        Ra = rot_z(sx * alas)
        r0 = cen + _v(sx * 0.10, 0.05, 0)
        for j, (ancho, z, col) in enumerate(((0.55, 0.12, '#7ae0e8'), (0.40, -0.22, '#e8c84a'))):
            pts = [r0, r0 + Ra @ _v(sx * ancho, 0.05, z + 0.18), r0 + Ra @ _v(sx * ancho * 1.05, 0.02, z - 0.08), r0 + Ra @ _v(sx * 0.1, 0, z - 0.18)]
            e.poligono(pts, col, pieza=f'ala{sx}{j}', brillo=2.0)
            e.esfera(r0 + Ra @ _v(sx * ancho * 0.6, 0.06, z), 0.05, '#ffffff', pieza=f'ojo_ala{sx}{j}', brillo=2.0, linea=False)
    if a == 'hurt':
        transformar(e, 0, rot_x(-0.25), _v(0, 0, -0.06))
    elif a == 'dead':
        transformar(e, 0, rot_z(0.9 * [0.3, 0.6, 0.9, 1.0][k]), _v(0, 0, 0))


def fuego_fatuo(e, a, k):
    f, s, c = ciclo(a, k)
    t = [0.3, 0.6, 0.9, 1.0][k] if a == 'dead' else 0
    cen = _v(0, 0.95 + 0.07 * s - 0.6 * t, 0.06 * (1 if a == 'att' and k == 2 else 0))
    r = 0.30 * (1 - 0.7 * t)
    e.esfera(cen, r, '#7ac8ff', pieza='nucleo', brillo=2.0)
    e.esfera(cen + _v(0, 0.03, 0.03), r * 0.7, '#d8f4ff', pieza='centro', brillo=2.0, linea=False)
    for i in range(5):
        a_ = i / 5 * 2 * math.pi + f * 2
        e.capsula(cen + _v(0.12 * math.sin(a_), 0.1, 0.12 * math.cos(a_)),
                  cen + _v(0.18 * math.sin(a_), 0.32 + 0.08 * math.sin(a_ * 3 + f * 6), 0.18 * math.cos(a_) - 0.08),
                  r * 0.4, 0.01, '#5aa8f0', pieza='llama', brillo=2.0)
    e.capsula(cen + _v(0, -0.05, -0.1), cen + _v(0.1 * s, -0.40, -0.35), r * 0.6, 0.01, '#5aa8f0', pieza='estela', brillo=2.0)
    if t < 0.8:
        ojos(e, cen + _v(0, 0.02, r * 0.92), np.eye(3), 0.09, 0.05, '#1d2a4a', '#ffffff')


# ------------------------------------------------------------------ humanoides
def humano(e, a, k, genero='b', ropa=None, botas=None, casco=None, arma=None, escudo=None, pelo=('corto', '#7a5236'),
           piel=P.PIEL, ojos_c='#3a6ad0', escala=1.0, pose_extra=None, extra=None, ropa_int=('#e9e4f2', '#4a4766')):
    import poses
    acc = {'run1': 'run1', 'att': 'att', 'hurt': 'hurt', 'dead': 'dead'}.get(a, 'wait')
    pz = poses.pose(acc, min(k, len(poses.DURACION[acc]) - 1))
    if pose_extra:
        pose_extra(pz, a, k)
    s = P.esqueleto(pz, genero)
    P.cuerpo(e, s, piel=piel, ojos=ojos_c, ropa_int=ropa_int)
    if pelo:
        P.pelo(e, s, pelo[0], pelo[1], bajo_casco=bool(casco))
    if ropa:
        e.capa = 'ropa'
        (ropa if callable(ropa) else P.ROPAS[ropa])(e, s)
    if botas:
        P.botas(e, s, botas)
    if casco:
        (casco(e, s) if callable(casco) else P.casco(e, s, casco))
    if arma:
        (arma(e, s) if callable(arma) else P.arma(e, s, arma))
    if escudo:
        P.arma(e, s, escudo, -1)
    if extra:
        extra(e, s)
    e.capa = 'cuerpo'
    if escala != 1.0:
        transformar(e, 0, np.eye(3), _v(0, 0, 0), escala)
    return s


def caballero_tumba(e, a, k):
    def ropa(e, s):
        hierro, oxido = '#5a5f6a', '#8a5a3a'
        P._pantalon(e, s, '#3a3a44', 1.0)
        P._tronco(e, s, hierro, grosor=0.03, brillo=0.7)
        P._falda(e, s, '#4a2a3a', largo=0.26, ancho=0.32, borde=oxido)
        P._mangas(e, s, hierro, largo=1.0, grosor=0.02, brillo=0.7)
        P._hombreras(e, s, hierro, tam=1.35, borde=oxido)
        P._guantes(e, s, '#4a4f5a', brillo=0.7)
        P._capa(e, s, '#4a2a3a', largo=0.6, ancho=0.26)

    def casco(e, s):
        H, R = s.H, s.Rh
        e.elipsoide(H((0, 0.04, 0.0)), (0.38, 0.36, 0.37), '#5a5f6a', R=R, pieza='yelmo', brillo=0.8)
        e.elipsoide(H((0, -0.02, 0.30)), (0.26, 0.05, 0.08), '#1d1418', R=R, pieza='visor', linea=False)
        ojos_luz(e, H((0, -0.02, 0.36)), R, 0.10, 0.035, '#8af07a')
        e.capsula(H((0, 0.36, 0.0)), H((0, 0.55, -0.25)), 0.05, 0.02, '#6a3a4a', pieza='cresta')
    humano(e, a, k, ropa=ropa, botas='vanguardia', casco=casco, arma='vanguardia', escudo='roble', pelo=None,
           piel='#c8c4b8', escala=1.12)


def ghoul(e, a, k):
    def pose_extra(p, a, k):
        p.torso += 0.35
        p.cabeza -= 0.25
        p.brazo_i = (1.1, 0.25, 0.8)

    def ropa(e, s):
        P._pantalon(e, s, '#4a4a3a', 0.8)
        P._tronco(e, s, '#5a6a4a')
        P._falda(e, s, '#4a4a3a', largo=0.30, ancho=0.33, abierta=True)
        P._capa(e, s, '#3a3a34', largo=0.65, ancho=0.28)

    def farol(e, s):
        h, codo, mano, R, R2, Rm = s.brazos[-1]
        e.capa = 'cuerpo'
        e.capsula(mano, mano + _v(0, -0.12, 0.05), 0.012, 0.012, '#3a3a34', pieza='asa')
        c = mano + _v(0, -0.22, 0.06)
        e.caja(c, (0.07, 0.09, 0.07), '#4a3a2a', pieza='farol')
        e.esfera(c, 0.07, '#ffcc4a', pieza='llama', brillo=2.0)
    humano(e, a, k, ropa=ropa, pelo=('largo', '#8a9a8a'), piel='#a8b49a', ojos_c='#ffcc4a', pose_extra=pose_extra,
           extra=farol, escala=1.05)


def diablillo(e, a, k):
    def extra(e, s):
        e.capa = 'cuerpo'
        H, R = s.H, s.Rh
        for sx in (-1, 1):
            e.capsula(H((sx * 0.18, 0.22, 0.05)), H((sx * 0.30, 0.48, -0.05)), 0.06, 0.01, '#3a2a24', pieza=f'cuerno{sx}')
            b = s.W(s.pecho + _v(sx * 0.12, 0.0, -0.15))
            aleteo = 0.3 * math.sin(k * 1.7)
            pts = [b, b + rot_z(sx * aleteo) @ _v(sx * 0.45, 0.30, -0.15), b + rot_z(sx * aleteo) @ _v(sx * 0.50, -0.05, -0.2),
                   b + _v(sx * 0.15, -0.20, -0.05)]
            e.poligono(pts, '#8a4a3a', pieza=f'ala{sx}')
        cola = s.W(s.cad + _v(0, 0.02, -0.15))
        e.capsula(cola, cola + _v(0, 0.1, -0.35), 0.035, 0.02, '#c8925a', pieza='cola')
        e.elipsoide(cola + _v(0, 0.12, -0.38), (0.05, 0.08, 0.03), '#8a4a3a', pieza='punta_cola')

    def ropa(e, s):
        P._pantalon(e, s, '#6a4a3a', 0.4)
        P._cinto(e, s, '#3a2a24', '#ffcc4a')
    humano(e, a, k, ropa=ropa, pelo=('revuelto', '#8a5a3a'), piel='#d8a870', ojos_c='#ff5a3a', escala=0.72, extra=extra,
           ropa_int=('#d8a870', '#6a4a3a'))


def arpia(e, a, k):
    def extra(e, s):
        e.capa = 'cuerpo'
        for lado in (1, -1):
            h, codo, mano, R, R2, Rm = s.brazos[lado]
            for j in range(5):
                t = j / 4
                p = h + (mano - h) * t
                e.poligono([p, p + _v(-lado * 0.1, -0.35 - 0.1 * t, -0.15), p + _v(-lado * 0.05, -0.40 - 0.1 * t, -0.05)],
                           '#b8864a' if j % 2 else '#8a5a2a', pieza=f'pluma{lado}')
        for lado, (cx, kk, p, R, R2) in s.piernas.items():
            for j in (-1, 0, 1):
                e.capsula(p, p + _v(j * 0.06, -0.02, 0.10), 0.02, 0.01, '#3a2a24', pieza=f'garra{lado}')

    def pose_extra(p, a, k):
        f = k / 4
        alas = 1.2 + 0.6 * math.sin(f * 2 * math.pi)
        p.brazo_d = (0.2, alas, 0.2)
        p.brazo_i = (0.2, alas, 0.2)
        p.alto += 0.35

    def ropa(e, s):
        P._tronco(e, s, '#c89a5a')
        P._falda(e, s, '#a8763a', largo=0.3, ancho=0.30)
    humano(e, a, k, genero='g', ropa=ropa, pelo=('largo', '#e8d0a0'), piel='#f0d0b0', ojos_c='#e8a020', pose_extra=pose_extra,
           extra=extra, ropa_int=('#c89a5a', '#a8763a'))


def golem(e, a, k, rey=False):
    """Magma Golem (grande, de piedra con lava) y The Hollow King (rey hueco con corona y capa)."""
    def ropa(e, s):
        if rey:
            P._tronco(e, s, '#3a3048', grosor=0.03, brillo=0.6)
            P._falda(e, s, '#5a2a6a', largo=0.45, ancho=0.40, borde='#e6c04a')
            P._mangas(e, s, '#3a3048', largo=1.0, grosor=0.03, puno='#e6c04a')
            P._hombreras(e, s, '#e6c04a', tam=1.4, brillo=1.2)
            P._capa(e, s, '#5a2a6a', largo=0.75, ancho=0.32, forro='#2a1a30')
            e.esfera(s.W(s.cad) + s.Rt @ _v(0, 0.30, 0.18), 0.06, '#c84aff', pieza='gema', brillo=2.0)
        else:
            for i, (x, y, z, r) in enumerate(((0.0, 0.25, 0.0, 0.30), (0.12, 0.38, 0.10, 0.18), (-0.14, 0.14, 0.12, 0.16),
                                               (0.0, 0.05, -0.1, 0.22))):
                e.elipsoide(s.W(s.cad) + s.Rt @ _v(x, y, z), (r, r * 0.9, r * 0.85), '#5a4a44', R=s.Rt, pieza=f'roca{i}')
            for i, (x, y) in enumerate(((0.05, 0.3), (-0.08, 0.18), (0.1, 0.1))):
                e.capsula(s.W(s.cad) + s.Rt @ _v(x, y, 0.27), s.W(s.cad) + s.Rt @ _v(x + 0.06, y - 0.12, 0.25), 0.025, 0.02,
                          '#ff8a2a', pieza=f'lava{i}', brillo=2.0, linea=False)
            e.esfera(s.W(s.cad) + s.Rt @ _v(0, 0.28, 0.24), 0.09, '#ffb03a', pieza='nucleo', brillo=2.0)
            for lado, (h, codo, mano, R, R2, Rm) in s.brazos.items():
                for j in range(3):
                    e.capsula(h + s.Rt @ _v(-lado * 0.05 * j, 0.08, -0.05 * j), h + s.Rt @ _v(-lado * (0.12 + 0.05 * j), 0.30, -0.08 * j),
                              0.07, 0.01, '#3a302c', pieza=f'pua{lado}{j}')
                e.capsula(codo + s.Rt @ _v(0, 0, 0.12), codo + (mano - codo) * 0.6 + s.Rt @ _v(0, 0, 0.13), 0.025, 0.02, '#ff8a2a', pieza=f'grieta{lado}', brillo=2.0, linea=False)
                e.esfera(h, 0.16, '#5a4a44', pieza=f'hombro{lado}')
                e.capsula(h, codo, 0.13, 0.12, '#5a4a44', pieza=f'brazo{lado}')
                e.capsula(codo, mano, 0.12, 0.14, '#6a5a4a', pieza=f'ante{lado}')
                e.esfera(mano, 0.17, '#5a4a44', pieza=f'puno{lado}')
            for lado, (cx, kk, p, R, R2) in s.piernas.items():
                e.capsula(cx, kk, 0.15, 0.14, '#5a4a44', pieza=f'pierna{lado}')
                e.capsula(kk, p, 0.14, 0.16, '#5a4a44', pieza=f'pierna{lado}')

    def casco(e, s):
        H, R = s.H, s.Rh
        if rey:
            for i in range(7):
                a_ = i / 7 * 2 * math.pi
                e.capsula(H((0.28 * math.sin(a_), 0.22, 0.28 * math.cos(a_))), H((0.30 * math.sin(a_), 0.48, 0.30 * math.cos(a_))),
                          0.05, 0.015, '#e6c04a', pieza='corona', brillo=1.3)
            e.elipsoide(H((0, 0.22, 0)), (0.33, 0.06, 0.33), '#e6c04a', R=R, pieza='aro', brillo=1.3)
            ojos_luz(e, H((0, -0.04, 0.29)), R, 0.12, 0.05, '#c84aff')
        else:
            e.elipsoide(H((0, 0.02, 0.0)), (0.36, 0.33, 0.35), '#5a4a44', R=R, pieza='cabeza_roca')
            ojos_luz(e, H((0, -0.02, 0.31)), R, 0.12, 0.05, '#ffaa2a')
            e.elipsoide(H((0, -0.18, 0.30)), (0.13, 0.03, 0.03), '#ff6a1a', R=R, pieza='boca', brillo=2.0, linea=False)

    def arma(e, s):
        if rey:
            e.capa = 'arma'
            h, codo, mano, R, R2, Rm = s.brazos[1]
            ar = Rm @ _v(-0.2, 0.2, 0.95)
            ar = ar / np.linalg.norm(ar)
            cs = Rm @ _v(1, 0, 0)
            e.capsula(mano - ar * 0.14, mano + ar * 0.06, 0.035, 0.035, '#2a1a30', pieza='puno')
            e.capsula(mano + ar * 0.08 - cs * 0.16, mano + ar * 0.08 + cs * 0.16, 0.04, 0.04, '#e6c04a', pieza='guarda', brillo=1.2)
            P._hoja(e, mano + ar * 0.09, mano + ar * 1.0, 0.09, '#8a7aa8', filo='#d8c8ff', brillo=1.2, Rlado=cs)
    piel = '#d8d0c0' if rey else '#5a4a44'
    humano(e, a, k, ropa=ropa, casco=casco, arma=arma, pelo=None, piel=piel, ojos_c='#c84aff', escala=1.6 if rey else 1.45,
           ropa_int=(piel, '#2a1a30' if rey else piel))


# ------------------------------------------------------------------ mascota y NPC
def mosskit(e, a, k):
    def cabeza(e, c, R):
        e.elipsoide(c, (0.20, 0.18, 0.18), '#8ac06a', R=R, pieza='cabeza')
        e.elipsoide(c + R @ _v(0, -0.05, 0.15), (0.09, 0.07, 0.08), '#f4f0d8', R=R, pieza='hocico')
        e.esfera(c + R @ _v(0, -0.02, 0.23), 0.025, '#2a1a14', pieza='nariz')
        for sx in (-1, 1):
            e.capsula(c + R @ _v(sx * 0.10, 0.12, -0.02), c + R @ _v(sx * 0.18, 0.34, -0.04), 0.07, 0.015, '#8ac06a', pieza='oreja')
            e.elipsoide(c + R @ _v(sx * 0.15, 0.24, 0.02), (0.035, 0.07, 0.02), '#f4c0c8', R=R, pieza='oreja_in', linea=False)
        ojos(e, c + R @ _v(0, 0.03, 0.15), R, 0.09, 0.05, '#2a3a2a')

    def cola(e, b, R, f):
        ang = 0.5 + 0.3 * math.sin(f * 2 * math.pi)
        p1 = b + R @ rot_x(ang) @ _v(0, 0.25, -0.15)
        e.capsula(b, p1, 0.07, 0.10, '#8ac06a', pieza='cola')
        for i in range(3):
            e.elipsoide(p1 + R @ _v((i - 1) * 0.08, 0.06, -0.02), (0.07, 0.13, 0.03), '#4e9a3e', R=R @ rot_z((i - 1) * 0.6),
                        pieza=f'hoja{i}')
    cuadrupedo(e, a, k, dict(largo=0.55, alto=0.30, ancho=0.17, pata=0.12, cabeza=0.2, color='#8ac06a', panza='#f4f0d8',
                             grosor=0.05, fcabeza=cabeza, cola=cola))
    caida(e, a, k, alto=0.3)


def npc(**kw):
    def f(e, a, k):
        humano(e, a, k, **kw)
    return f


def _maren_ropa(e, s):
    P._tronco(e, s, '#5a7a5a')
    P._falda(e, s, '#4a6a4a', largo=0.46, ancho=0.40, borde='#c8b878')
    P._mangas(e, s, '#5a7a5a', largo=1.0, grosor=0.03)
    e.elipsoide(s.W(s.pecho + _v(0, -0.02, 0)), (0.27, 0.10, 0.20), '#c86a4a', R=s.Rt, pieza='chal')


def _baston(e, s):
    e.capa = 'arma'
    h, codo, mano, R, R2, Rm = s.brazos[1]
    e.capsula(mano + _v(0, 0.12, 0), _v(mano[0], 0.02, mano[2] + 0.05), 0.025, 0.025, '#7a5236', pieza='baston')


def _tilda_ropa(e, s):
    P._tronco(e, s, '#e8a05a')
    P._falda(e, s, '#c8583a', largo=0.30, ancho=0.34)
    P._mangas(e, s, '#f6efe0', largo=0.6)
    e.elipsoide(s.W(s.cad) + s.Rt @ _v(0, 0.05, 0.16), (0.18, 0.28, 0.05), '#f6efe0', R=s.Rt, pieza='delantal')


def _borin_ropa(e, s):
    P._pantalon(e, s, '#4a3a2e', 1.0)
    P._tronco(e, s, '#8a6a4a', grosor=0.04)
    e.elipsoide(s.W(s.cad) + s.Rt @ _v(0, 0.12, 0.16), (0.22, 0.34, 0.06), '#5a3a24', R=s.Rt, pieza='delantal')
    P._mangas(e, s, '#8a6a4a', largo=0.5, grosor=0.03)
    P._guantes(e, s, '#5a3a24')


def _borin_extra(e, s):
    e.capa = 'cuerpo'
    H, R = s.H, s.Rh
    e.elipsoide(H((0, -0.22, 0.18)), (0.24, 0.16, 0.12), '#a8582a', R=R, pieza='barba')
    h, codo, mano, R2, _, Rm = s.brazos[1]
    e.capsula(mano + _v(0, 0.05, 0), mano + Rm @ _v(0, 0.05, 0.40), 0.025, 0.025, '#7a5236', pieza='mango')
    e.caja(mano + Rm @ _v(0, 0.05, 0.42), (0.10, 0.06, 0.06), '#8a8f9a', R=Rm, pieza='martillo', brillo=0.8)


def _ilsa_ropa(e, s):
    P._tronco(e, s, '#6a4a8a')
    P._falda(e, s, '#5a3a7a', largo=0.46, ancho=0.40, borde='#e6c04a')
    P._mangas(e, s, '#6a4a8a', largo=1.0, grosor=0.04, puno='#e6c04a')
    P._capa(e, s, '#3a2a5a', largo=0.55, ancho=0.24)


def _libro(e, s):
    e.capa = 'arma'
    h, codo, mano, R, R2, Rm = s.brazos[-1]
    e.caja(mano + _v(0, 0.05, 0.08), (0.12, 0.15, 0.04), '#8a2a3a', R=Rm, pieza='libro')
    e.caja(mano + _v(0, 0.05, 0.08), (0.11, 0.14, 0.045), '#f6efe0', R=Rm, pieza='hojas')


def _pip_ropa(e, s):
    P._pantalon(e, s, '#4a6a9a', 0.7)
    P._tronco(e, s, '#f0c84a')
    P._mangas(e, s, '#f0c84a', largo=0.5)


def _gorra(e, s):
    H, R = s.H, s.Rh
    e.capa = 'casco'
    e.elipsoide(H((0, 0.14, -0.02)), (0.35, 0.22, 0.34), '#c84a3a', R=R, pieza='gorra')
    e.elipsoide(H((0, 0.08, 0.28)), (0.20, 0.03, 0.14), '#c84a3a', R=R @ rot_x(-0.2), pieza='visera')


def _minero_ropa(e, s):
    P._pantalon(e, s, '#5a5a6a', 1.0)
    P._tronco(e, s, '#d8902a')
    P._mangas(e, s, '#8a8f9a', largo=0.9)
    P._guantes(e, s, '#6a4a2e')
    P._cinto(e, s, '#4a3a2e', '#c8c8c8')


def _casco_minero(e, s):
    H, R = s.H, s.Rh
    e.capa = 'casco'
    e.elipsoide(H((0, 0.12, -0.02)), (0.37, 0.24, 0.36), '#f0c84a', R=R, pieza='casco', brillo=0.8)
    e.elipsoide(H((0, 0.06, 0.0)), (0.42, 0.03, 0.42), '#e0b03a', R=R, pieza='ala')
    e.esfera(H((0, 0.20, 0.33)), 0.06, '#fff6c0', pieza='lampara', brillo=2.0)


def _pico(e, s):
    e.capa = 'arma'
    h, codo, mano, R, R2, Rm = s.brazos[1]
    top = mano + Rm @ _v(0, 0.0, 0.6)
    e.capsula(mano - Rm @ _v(0, 0, 0.1), top, 0.025, 0.025, '#7a5236', pieza='mango')
    e.capsula(top + Rm @ _v(0.25, -0.05, 0), top + Rm @ _v(-0.25, -0.05, 0), 0.035, 0.01, '#8a8f9a', pieza='pico', brillo=0.8)


def _guardian_ropa(e, s):
    P._tronco(e, s, '#4a4a54')
    P._falda(e, s, '#3a3a44', largo=0.48, ancho=0.40)
    P._mangas(e, s, '#4a4a54', largo=1.0, grosor=0.04)
    e.elipsoide(s.W(s.pecho + _v(0, 0.05, -0.12)), (0.30, 0.22, 0.20), '#3a3a44', R=s.Rt, pieza='capucha_espalda')


def _capucha(e, s):
    H, R = s.H, s.Rh
    e.capa = 'casco'
    e.elipsoide(H((0, 0.06, -0.06)), (0.40, 0.38, 0.38), '#3a3a44', R=R, pieza='capucha')
    e.elipsoide(H((0, -0.02, 0.10)), (0.30, 0.30, 0.25), '#2a2a30', R=R, pieza='sombra', linea=False)
    ojos_luz(e, H((0, -0.04, 0.36)), R, 0.10, 0.035, '#8ad0ff')


def _farol_mano(e, s):
    e.capa = 'arma'
    h, codo, mano, R, R2, Rm = s.brazos[1]
    c = mano + _v(0, -0.16, 0.04)
    e.capsula(mano, c, 0.01, 0.01, '#3a3a34', pieza='asa')
    e.caja(c, (0.07, 0.09, 0.07), '#4a4a54', pieza='farol')
    e.esfera(c, 0.065, '#8ad0ff', pieza='llama', brillo=2.0)


def _lanza(e, s):
    e.capa = 'arma'
    h, codo, mano, R, R2, Rm = s.brazos[1]
    e.capsula(_v(mano[0], 0.03, mano[2]), _v(mano[0], 1.9, mano[2] + 0.05), 0.022, 0.022, '#7a5236', pieza='asta')
    P._hoja(e, _v(mano[0], 1.88, mano[2] + 0.05), _v(mano[0], 2.15, mano[2] + 0.06), 0.05, '#e4ecf6', brillo=1.0,
            Rlado=_v(1, 0, 0))


def _pose_npc_quieto(p, a, k):
    p.brazo_d = (0.10, 0.14, 0.4 + 0.02 * (k % 2))


def _pose_lanza(p, a, k):
    p.brazo_d = (0.35, 0.15, 1.2)
    p.mano_d = 0.0


CRIATURAS = {
    40001: (babosa, None), 40002: (hongo, None), 40003: (lambda e, a, k: retono(e, a, k), None), 40004: (jabali, None),
    40005: (polilla, None), 40006: (lambda e, a, k: lobo(e, a, k), None), 40007: (lambda e, a, k: retono(e, a, k, True), 'grande'),
    40008: (lagarto, None), 40009: (diablillo, None), 40010: (cangrejo, None),
    40011: (lambda e, a, k: lobo(e, a, k, '#4a3a3a', '#8a6a5a', '#ffcc4a', '#ff7a2a'), None), 40012: (arpia, None),
    40013: (lambda e, a, k: golem(e, a, k), 'grande'), 40014: (rata_hueso, None), 40015: (fuego_fatuo, None),
    40016: (caballero_tumba, None), 40017: (ghoul, None), 40018: (lambda e, a, k: golem(e, a, k, rey=True), 'grande'),
    42001: (mosskit, None),
    41001: (npc(genero='g', ropa=_maren_ropa, pelo=('rodete', '#e0e0e8'), arma=_baston, pose_extra=_pose_npc_quieto), 'npc'),
    41002: (npc(ropa='vanguardia', botas='vanguardia', casco='vanguardia', arma='vanguardia', pelo=('corto', '#3a2a24'),
                extra=lambda e, s: (setattr(e, 'capa', 'cuerpo'), e.elipsoide(s.H((0, -0.24, 0.20)), (0.20, 0.10, 0.10), '#3a2a24',
                                                                            R=s.Rh, pieza='barba'))), 'npc'),
    41003: (npc(genero='g', ropa=_tilda_ropa, botas='viajero', pelo=('colitas', '#e8843a'), pose_extra=_pose_npc_quieto), 'npc'),
    41004: (npc(ropa=_borin_ropa, botas='viajero', pelo=('corto', '#a8582a'), piel='#e8b898', extra=_borin_extra,
                escala=1.1), 'npc'),
    41005: (npc(genero='g', ropa=_ilsa_ropa, botas='tejeestrellas', pelo=('largo', '#d8dce8'), ojos_c='#8a5ad0',
                arma=_libro), 'npc'),
    41006: (npc(ropa=_pip_ropa, botas='viajero', casco=_gorra, pelo=('corto', '#c86a3a'), escala=0.82,
                pose_extra=_pose_npc_quieto), 'npc'),
    41007: (npc(genero='g', ropa='guardabosque', botas='guardabosque', casco='guardabosque', arma='viento',
                pelo=('coleta', '#5a3a2a')), 'npc'),
    41008: (npc(ropa=_minero_ropa, botas='viajero', casco=_casco_minero, arma=_pico, pelo=('corto', '#5a3a2a'),
                extra=lambda e, s: (setattr(e, 'capa', 'cuerpo'), e.elipsoide(s.H((0, -0.22, 0.19)), (0.22, 0.14, 0.11), '#7a7a7a',
                                                                            R=s.Rh, pieza='barba'))), 'npc'),
    41009: (npc(ropa=_guardian_ropa, casco=_capucha, arma=_farol_mano, pelo=None, piel='#e0d0c0', ojos_c='#8ad0ff'), 'npc'),
    41010: (npc(ropa='vanguardia', botas='vanguardia', casco='vanguardia', arma=_lanza, escudo='roble', pelo=('corto', '#5a3a2a'),
                pose_extra=_pose_lanza), 'npc'),
    41011: (npc(ropa=_minero_ropa, botas='viajero', casco=_casco_minero, pelo=('revuelto', '#3a3a3a'),
                pose_extra=_pose_npc_quieto), 'npc'),
}
LIENZOS = {None: ((128, 128), (0.5, 0.80), 47), 'npc': ((128, 140), (0.5, 0.82), 47),
           'grande': ((200, 200), (0.5, 0.84), 47)}


def pintar(sid):
    fn, tam = CRIATURAS[sid]
    lienzo, origen, escala = LIENZOS[tam]
    acciones = ['wait'] if tam == 'npc' else list(DUR)
    for a in acciones:
        cuadros = {}
        for k in range(len(DUR[a])):
            for d, yaw in YAW.items():
                e = Escena()
                fn(e, a, k)
                cuadros[(d, k)] = e.render(yaw, PITCH, escala=escala, ancho=lienzo[0], alto=lienzo[1], origen=origen,
                                           emision=True)
        guardar_hoja(sid, a, cuadros, DUR[a], LETRA[a], lienzo=lienzo, origen=origen)
    return sid, acciones


if __name__ == '__main__':
    pedidos = [int(x) for x in sys.argv[1:]] or sorted(CRIATURAS)
    hechos = {}
    with Pool(2) as pool:
        for sid, acc in pool.imap_unordered(pintar, pedidos):
            hechos[sid] = acc
            print('listo', sid, flush=True)
    actualizar_indice(hechos)
