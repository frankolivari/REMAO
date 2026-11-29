"""Los iconos de objetos (arte/iconos/<id>.png) y de habilidades (arte/skills/<id>.png), de 36 x 36.

    python3 tools/arte3d/iconos.py

Los de equipo salen de las mismas piezas 3D que se ven puestas (personaje.py); los demas (pociones, materiales,
libros) son modelitos propios. Los de habilidades son simbolos pintados sobre un fondo del color de la clase.
"""
import json
import math
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import personaje as P
from motor import Escena, rot_x, rot_y, rot_z
from png import png_bytes, a_u8

RAIZ = pathlib.Path(__file__).resolve().parents[2]
ARTE = RAIZ / 'game' / 'mundo' / 'arte'
DATOS = RAIZ / 'game' / 'mundo' / 'datos'
T = 36
SETS = {1: 'vanguardia', 2: 'guardabosque', 3: 'tejeestrellas', 4: 'guardaalba', 5: 'guardaprisma', 6: 'brasa', 7: 'viajero'}
ARMAS = {31: 'entrenamiento', 32: 'vanguardia', 33: 'caza', 34: 'viento', 35: 'aprendiz', 36: 'estrella', 37: 'acolito',
         38: 'alba', 39: 'cristal', 40: 'prisma', 41: 'nudillos', 42: 'garras', 51: 'roble', 52: 'cometa'}


def _v(*a):
    return np.array(a, dtype=np.float64)


def diagonal(rgba):
    """Gira lo dibujado para que su eje largo quede en la diagonal (las armas largas llenan el icono)."""
    u8 = a_u8(rgba)
    ys, xs = np.nonzero(u8[..., 3] > 8)
    if len(xs) < 3:
        return rgba
    c = np.cov(np.stack([xs, ys]).astype(float))
    w, v = np.linalg.eigh(c)
    ang = math.degrees(math.atan2(v[1, 1], v[0, 1]))       # el eje largo (y hacia abajo)
    im = Image.fromarray(u8, 'RGBA').rotate(ang - 135, resample=Image.BICUBIC, expand=True)
    return np.asarray(im).astype(np.float32) / 255


def ajustar(rgba, borde=2):
    """Recorta lo dibujado y lo centra en 36 x 36 (con un margen)."""
    u8 = a_u8(rgba)
    ys, xs = np.nonzero(u8[..., 3] > 8)
    if not len(xs):
        return Image.new('RGBA', (T, T))
    im = Image.fromarray(u8[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 'RGBA')
    lado = T - 2 * borde
    k = lado / max(im.width, im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    out = Image.new('RGBA', (T, T))
    out.alpha_composite(im, ((T - im.width) // 2, (T - im.height) // 2))
    return out


def fondo(color=(58, 52, 74)):
    """El marco del icono: un cuadrado oscuro con degrade y borde."""
    im = Image.new('RGBA', (T * 4, T * 4))
    d = ImageDraw.Draw(im)
    c0 = np.array(color)
    for y in range(T * 4):
        c = tuple(int(v) for v in np.clip(c0 * (1.25 - 0.5 * y / (T * 4)), 0, 255)) + (255,)
        d.line([(0, y), (T * 4, y)], fill=c)
    mascara = Image.new('L', (T * 4, T * 4))
    ImageDraw.Draw(mascara).rounded_rectangle([0, 0, T * 4 - 1, T * 4 - 1], radius=16, fill=255)
    im.putalpha(mascara)
    ImageDraw.Draw(im).rounded_rectangle([2, 2, T * 4 - 3, T * 4 - 3], radius=14, outline=(226, 196, 120, 200), width=4)
    return im.resize((T, T), Image.LANCZOS)


def pieza(capa, fn, yaw=-0.5, pitch=0.3, pose=None):
    s = P.esqueleto(pose or P.Pose(brazo_d=(0.0, 0.25, 0.0), brazo_i=(0.0, 0.25, 0.0)), 'b')
    e = Escena()
    P.cuerpo(e, s)
    fn(e, s)
    return e.render(yaw, pitch, escala=120, ancho=320, alto=320, origen=(0.5, 0.95), capas=[capa], emision=True)[capa]


def modelo(fn, yaw=-0.4, pitch=0.4):
    e = Escena()
    fn(e)
    return e.render(yaw, pitch, escala=150, ancho=256, alto=256, origen=(0.5, 0.75), emision=True)


def frasco(color):
    def f(e):
        e.esfera(_v(0, 0.28, 0), 0.26, color, pieza='vidrio', brillo=1.2)
        e.capsula(_v(0, 0.45, 0), _v(0, 0.66, 0), 0.08, 0.07, '#d8e8f0', pieza='cuello', brillo=1.0)
        e.capsula(_v(0, 0.66, 0), _v(0, 0.74, 0), 0.09, 0.09, '#9a6a3e', pieza='corcho')
        e.esfera(_v(-0.1, 0.38, 0.17), 0.06, '#ffffff', pieza='brillo', brillo=2.0, linea=False)
    return f


def frasco_grande(color):
    def f(e):
        e.elipsoide(_v(0, 0.32, 0), (0.26, 0.32, 0.26), color, pieza='vidrio', brillo=1.2)
        e.capsula(_v(0, 0.6, 0), _v(0, 0.8, 0), 0.09, 0.08, '#d8e8f0', pieza='cuello', brillo=1.0)
        e.capsula(_v(0, 0.8, 0), _v(0, 0.88, 0), 0.1, 0.1, '#9a6a3e', pieza='corcho')
        e.elipsoide(_v(0, 0.3, 0.02), (0.27, 0.06, 0.27), '#f0c75a', pieza='cinta', brillo=1.0)
        e.esfera(_v(-0.1, 0.45, 0.2), 0.06, '#ffffff', pieza='brillo', brillo=2.0, linea=False)
    return f


def pan(e):
    e.elipsoide(_v(0, 0.2, 0), (0.45, 0.22, 0.3), '#d89a4a', pieza='pan')
    for i in range(3):
        e.elipsoide(_v(-0.2 + i * 0.2, 0.36, 0.05), (0.06, 0.02, 0.2), '#f6d8a0', R=rot_y(0.4), pieza=f'corte{i}', linea=False)


def libro(color):
    def f(e):
        e.caja(_v(0, 0.08, 0), (0.42, 0.08, 0.32), '#f6efe0', pieza='hojas')
        e.caja(_v(0, 0.02, 0), (0.45, 0.03, 0.34), color, pieza='tapa')
        e.caja(_v(0, 0.17, 0), (0.45, 0.03, 0.34), color, pieza='tapa2')
        e.esfera(_v(0, 0.21, 0.0), 0.09, '#f0c75a', pieza='sello', brillo=1.5)
    return f


def anillo(color, gema):
    def f(e):
        for i in range(16):
            a = i / 16 * 2 * math.pi
            e.esfera(_v(0.3 * math.cos(a), 0.3 + 0.3 * math.sin(a), 0), 0.07, color, pieza='aro', brillo=1.2)
        e.esfera(_v(0, 0.64, 0.02), 0.12, gema, pieza='gema', brillo=2.0)
    return f


def colgante(color, gema):
    def f(e):
        for i in range(10):
            a = math.pi + i / 9 * math.pi
            e.esfera(_v(0.35 * math.cos(a), 0.9 + 0.35 * math.sin(a) * 0.6, 0), 0.025, '#8a6440', pieza='cuerda')
        e.elipsoide(_v(0, 0.35, 0), (0.12, 0.22, 0.05), color, pieza='colgante', brillo=1.0)
        e.esfera(_v(0, 0.35, 0.05), 0.07, gema, pieza='gema', brillo=2.0)
    return f


def carta(e):
    e.caja(_v(0, 0.1, 0), (0.45, 0.02, 0.32), '#f2e6cc', pieza='papel')
    e.poligono([_v(-0.45, 0.13, -0.32), _v(0.45, 0.13, -0.32), _v(0, 0.13, 0.05)], '#e0d0b0', pieza='solapa')
    e.esfera(_v(0, 0.14, 0.02), 0.09, '#c83a3a', pieza='lacre', brillo=1.0)


def huevo(e):
    e.elipsoide(_v(0, 0.35, 0), (0.3, 0.38, 0.3), '#c8e0a0', pieza='huevo', brillo=0.6)
    for i, (x, y, z) in enumerate(((0.1, 0.5, 0.25), (-0.18, 0.3, 0.22), (0.05, 0.15, 0.28), (0.2, 0.25, 0.15))):
        e.elipsoide(_v(x, y, z), (0.1, 0.06, 0.04), '#5e8a34', pieza=f'musgo{i}')


MATERIALES = {
    2001: lambda e: (e.elipsoide(_v(0, 0.2, 0), (0.35, 0.22, 0.3), '#7ed04a', pieza='gel', brillo=1.5)),
    2002: lambda e: [e.esfera(_v(0.18 * math.cos(i * 2.1), 0.15 + 0.12 * (i % 2), 0.18 * math.sin(i * 2.1)), 0.1, '#f0d8a0', pieza=f's{i}')
                     for i in range(5)],
    2003: lambda e: (e.capsula(_v(-0.4, 0.1, 0), _v(0.4, 0.3, 0), 0.05, 0.03, '#6a4a32', pieza='rama'),
                     [e.capsula(_v(-0.2 + i * 0.2, 0.15 + i * 0.05, 0), _v(-0.15 + i * 0.2, 0.35 + i * 0.05, 0.05), 0.03, 0.005,
                                '#8a6a3a', pieza=f'p{i}') for i in range(4)]),
    2004: lambda e: e.capsula(_v(-0.3, 0.1, 0), _v(0.3, 0.55, 0.1), 0.1, 0.02, '#f6efe0', pieza='colmillo'),
    2005: lambda e: [e.esfera(_v(0.2 * math.cos(i), 0.2 + 0.1 * math.sin(i * 3), 0.2 * math.sin(i)), 0.06, '#fff6a0', pieza=f'p{i}',
                              brillo=2.0) for i in range(8)],
    2006: lambda e: e.elipsoide(_v(0, 0.12, 0), (0.45, 0.1, 0.35), '#8a8fa0', pieza='piel'),
    2007: lambda e: e.caja(_v(0, 0.15, 0), (0.35, 0.12, 0.25), '#6a4a32', R=rot_y(0.4), pieza='corteza'),
    2008: lambda e: e.elipsoide(_v(0, 0.2, 0), (0.3, 0.06, 0.25), '#ff8a2a', R=rot_x(0.4), pieza='escama', brillo=2.0),
    2009: lambda e: e.capsula(_v(-0.2, 0.05, 0), _v(0.2, 0.55, 0), 0.12, 0.02, '#3a2a24', pieza='cuerno'),
    2010: lambda e: e.elipsoide(_v(0, 0.2, 0), (0.4, 0.2, 0.32), '#a89a84', pieza='caparazon'),
    2011: lambda e: e.capsula(_v(0, 0.05, 0), _v(0.1, 0.6, 0), 0.1, 0.02, '#f0e0c0', pieza='colmillo'),
    2012: lambda e: e.poligono([_v(0, 0.0, 0), _v(0.12, 0.4, 0), _v(0, 0.8, 0.02), _v(-0.12, 0.4, 0)], '#b8864a', pieza='pluma'),
    2013: lambda e: (e.esfera(_v(0, 0.3, 0), 0.3, '#ff8a2a', pieza='nucleo', brillo=2.0),
                     e.esfera(_v(0, 0.3, 0.1), 0.18, '#ffe07a', pieza='centro', brillo=2.0)),
    2014: lambda e: e.capsula(_v(-0.35, 0.1, 0), _v(0.35, 0.2, 0), 0.08, 0.08, '#e8e0cc', pieza='hueso'),
    2015: lambda e: (frasco('#7ac8ff')(e)),
    2016: lambda e: e.caja(_v(0, 0.12, 0), (0.35, 0.1, 0.2), '#6a5a4a', R=rot_y(0.3), pieza='hierro', brillo=0.6),
    2951: carta,
    2952: lambda e: frasco('#ffcc4a')(e),
}


def item(it):
    look = it.get('look')
    cat = it['categoria']
    if cat == '衣服':
        return ajustar(pieza('ropa', lambda e, s: (setattr(e, 'capa', 'ropa'), P.ROPAS[SETS[look]](e, s)), yaw=-0.35))
    if cat == '鞋子':
        return ajustar(pieza('botas', lambda e, s: P.botas(e, s, SETS[look - 10]), yaw=-0.7))
    if cat == '頭飾':
        return ajustar(pieza('casco', lambda e, s: P.casco(e, s, SETS[look - 20]), yaw=-0.4))
    if look in (41, 42):
        def puno(e, garras=look == 42):
            metal = '#b0b8c4' if not garras else '#d84a2a'
            e.elipsoide(_v(0, 0.3, 0), (0.42, 0.24, 0.3), '#8a6440', pieza='guante')
            for k in range(4):
                e.esfera(_v(-0.27 + k * 0.18, 0.45, 0.22), 0.11, metal, pieza=f'nudo{k}', brillo=1.2)
                if garras:
                    e.capsula(_v(-0.27 + k * 0.18, 0.5, 0.25), _v(-0.3 + k * 0.2, 0.95, 0.35), 0.05, 0.01, '#ffcc66',
                              pieza=f'garra{k}', brillo=1.5)
        return ajustar(modelo(puno, yaw=-0.3, pitch=0.5))
    if look in ARMAS:
        lado = -1 if look >= 50 else 1
        pose = P.Pose(brazo_d=(0.9, 0.3, 0.6), brazo_i=(0.9, 0.3, 0.6), mano_d=0.3, mano_i=0.3)
        img = pieza('arma' if lado == 1 else 'escudo', lambda e, s: P.arma(e, s, ARMAS[look], lado), yaw=-0.25, pose=pose)
        return ajustar(diagonal(img) if lado == 1 and look not in (41, 42) else img, borde=1)
    if cat == '卷軸':
        colores = {1: '#2e5aa8', 2: '#4e8a4a', 3: '#3a3f8a', 4: '#e6b84a', 13: '#6a4ab0', 16: '#c8383a'}
        return ajustar(modelo(libro(colores[it['clases'][0]])))
    i = it['id']
    fn = {1101: frasco('#e8384a'), 1102: frasco_grande('#e8384a'), 1111: frasco('#3a7ae8'), 1112: frasco_grande('#3a7ae8'),
          1121: pan, 1601: anillo('#d8904a', '#e8384a'), 1602: colgante('#f0e0c0', '#8af0ff'),
          1603: colgante('#ff8a2a', '#ffe07a'), 1604: colgante('#e6c04a', '#c84aff'), 3101: huevo}.get(i) or MATERIALES.get(i)
    if fn:
        return ajustar(modelo(fn))
    return None


# ------------------------------------------------------------------ habilidades
CLASE_COLOR = {0: (90, 110, 140), 1: (60, 90, 170), 2: (60, 130, 70), 3: (70, 60, 150), 4: (190, 150, 60), 13: (110, 70, 170),
               16: (180, 60, 60)}


def simbolo(nombre, color, tam=T * 4):
    """Un simbolo blanco con brillo, pintado a 4x."""
    im = Image.new('RGBA', (tam, tam))
    d = ImageDraw.Draw(im)
    c, w = (255, 250, 235, 255), 9
    m = tam / 2

    def arco(r, a0, a1, ancho=w):
        d.arc([m - r, m - r, m + r, m + r], a0, a1, fill=c, width=ancho)
    if nombre == 'tajo':
        arco(48, 200, 340, 12)
        arco(36, 210, 330, 6)
    elif nombre == 'escudo':
        d.polygon([(m - 34, m - 36), (m + 34, m - 36), (m + 30, m + 6), (m, m + 40), (m - 30, m + 6)], outline=c, width=w)
        d.line([(m - 20, m - 10), (m + 24, m + 2)], fill=c, width=w)
    elif nombre == 'grito':
        for r in (20, 34, 48):
            arco(r, 300, 60, 7)
        d.ellipse([m - 40, m - 10, m - 20, m + 10], fill=c)
    elif nombre == 'flecha':
        d.line([(m - 40, m + 40), (m + 34, m - 34)], fill=c, width=w)
        d.polygon([(m + 42, m - 42), (m + 14, m - 32), (m + 32, m - 14)], fill=c)
        d.line([(m - 40, m + 40), (m - 50, m + 26)], fill=c, width=6)
        d.line([(m - 40, m + 40), (m - 26, m + 50)], fill=c, width=6)
    elif nombre == 'lluvia':
        for i in range(4):
            x = m - 36 + i * 24
            d.line([(x, m - 40 + (i % 2) * 10), (x - 8, m + 30 + (i % 2) * 10)], fill=c, width=6)
            d.polygon([(x - 8, m + 44 + (i % 2) * 10), (x - 16, m + 26 + (i % 2) * 10), (x + 2, m + 28 + (i % 2) * 10)], fill=c)
    elif nombre == 'ojo':
        d.ellipse([m - 44, m - 24, m + 44, m + 24], outline=c, width=w)
        d.ellipse([m - 14, m - 14, m + 14, m + 14], fill=c)
    elif nombre == 'orbe':
        d.ellipse([m - 26, m - 26, m + 26, m + 26], fill=c)
        for i in range(8):
            a = i / 8 * 2 * math.pi
            d.line([(m + 34 * math.cos(a), m + 34 * math.sin(a)), (m + 48 * math.cos(a), m + 48 * math.sin(a))], fill=c, width=6)
    elif nombre == 'llama':
        d.polygon([(m, m - 48), (m + 30, m), (m + 22, m + 34), (m, m + 44), (m - 22, m + 34), (m - 30, m), (m - 8, m - 14)], fill=c)
        d.polygon([(m, m - 6), (m + 12, m + 20), (m, m + 32), (m - 12, m + 20)], fill=color + (255,))
    elif nombre == 'hielo':
        for i in range(3):
            a = i / 3 * math.pi
            d.line([(m + 44 * math.cos(a), m + 44 * math.sin(a)), (m - 44 * math.cos(a), m - 44 * math.sin(a))], fill=c, width=w)
        d.polygon([(m, m - 20), (m + 10, m), (m, m + 20), (m - 10, m)], fill=c)
    elif nombre == 'sol':
        d.ellipse([m - 20, m - 20, m + 20, m + 20], fill=c)
        for i in range(12):
            a = i / 12 * 2 * math.pi
            d.line([(m + 28 * math.cos(a), m + 28 * math.sin(a)), (m + (46 if i % 2 else 38) * math.cos(a), m + (46 if i % 2 else 38) * math.sin(a))],
                   fill=c, width=6)
    elif nombre == 'cruz':
        d.rectangle([m - 10, m - 42, m + 10, m + 42], fill=c)
        d.rectangle([m - 42, m - 10, m + 42, m + 10], fill=c)
    elif nombre == 'ala':
        for i in range(4):
            d.line([(m - 30 + i * 6, m + 36), (m + 40 - i * 4, m - 40 + i * 18)], fill=c, width=7)
        d.ellipse([m - 40, m + 26, m - 20, m + 46], fill=c)
    elif nombre == 'cristal':
        d.polygon([(m, m - 48), (m + 22, m - 10), (m, m + 48), (m - 22, m - 10)], outline=c, width=w)
        d.line([(m, m - 48), (m, m + 48)], fill=c, width=4)
    elif nombre == 'arco_prisma':
        arco(44, 0, 360, 8)
        for i in range(6):
            a = i / 6 * 2 * math.pi
            d.polygon([(m + 30 * math.cos(a), m + 30 * math.sin(a)), (m + 52 * math.cos(a + 0.2), m + 52 * math.sin(a + 0.2)),
                       (m + 44 * math.cos(a - 0.2), m + 44 * math.sin(a - 0.2))], fill=c)
    elif nombre == 'puno':
        d.rounded_rectangle([m - 30, m - 26, m + 30, m + 22], radius=12, fill=c)
        for i in range(4):
            d.line([(m - 30 + i * 15, m - 26), (m - 30 + i * 15, m - 4)], fill=color + (255,), width=4)
        d.rounded_rectangle([m - 22, m + 18, m + 18, m + 40], radius=6, fill=c)
    elif nombre == 'giro':
        arco(40, 0, 300, 10)
        d.polygon([(m + 40, m - 4), (m + 52, m - 26), (m + 26, m - 22)], fill=c)
        d.ellipse([m - 12, m - 12, m + 12, m + 12], fill=c)
    elif nombre == 'corazon':
        d.ellipse([m - 40, m - 34, m, m + 6], fill=c)
        d.ellipse([m, m - 34, m + 40, m + 6], fill=c)
        d.polygon([(m - 39, m - 8), (m + 39, m - 8), (m, m + 42)], fill=c)
    elif nombre == 'gota':
        d.polygon([(m, m - 44), (m + 28, m + 6), (m - 28, m + 6)], fill=c)
        d.ellipse([m - 30, m - 18, m + 30, m + 42], fill=c)
    elif nombre == 'botas':
        d.polygon([(m - 16, m - 40), (m + 8, m - 40), (m + 8, m + 16), (m + 38, m + 22), (m + 38, m + 40), (m - 16, m + 40)], fill=c)
        for i in range(3):
            d.line([(m - 48, m - 20 + i * 18), (m - 24, m - 20 + i * 18)], fill=c, width=5)
    elif nombre == 'flecha_arriba':
        d.polygon([(m, m - 44), (m + 30, m - 8), (m + 12, m - 8), (m + 12, m + 42), (m - 12, m + 42), (m - 12, m - 8), (m - 30, m - 8)], fill=c)
    g = im.filter(ImageFilter.GaussianBlur(6))
    brillo = Image.new('RGBA', im.size, (255, 230, 160, 0))
    brillo.putalpha(g.getchannel('A').point(lambda v: v * 0.7))
    out = Image.alpha_composite(brillo, im)
    return out


SIMBOLOS = {101: 'botas', 1001: 'tajo', 1021: 'escudo', 1041: 'grito', 1301: 'flecha_arriba', 1381: 'corazon',
            1501: 'flecha', 1521: 'lluvia', 1541: 'ojo', 1801: 'ojo', 1881: 'ala', 2001: 'orbe', 2021: 'llama', 2041: 'hielo',
            2301: 'flecha_arriba', 2381: 'gota', 2501: 'sol', 2521: 'cruz', 2541: 'escudo', 2801: 'sol', 2881: 'corazon',
            9781: 'tajo', 9801: 'arco_prisma', 9821: 'cristal', 10021: 'cristal', 10101: 'giro', 30001: 'puno', 30021: 'giro',
            30041: 'escudo', 30171: 'puno', 30181: 'flecha_arriba'}


def icono_skill(hid, clase, pasiva):
    color = CLASE_COLOR[clase]
    base = fondo(tuple(int(c * (0.7 if pasiva else 1.0)) for c in color)).resize((T * 4, T * 4), Image.LANCZOS)
    s = simbolo(SIMBOLOS.get(hid, 'orbe'), color)
    base.alpha_composite(s)
    return base.resize((T, T), Image.LANCZOS)


def main():
    (ARTE / 'iconos').mkdir(parents=True, exist_ok=True)
    (ARTE / 'skills').mkdir(parents=True, exist_ok=True)
    items = json.loads((DATOS / 'items.json').read_text())['items']
    hechos = 0
    for it in items:
        if it['categoria'] == '隱藏':
            continue
        icono = it.get('icono', it['id'])
        f = ARTE / 'iconos' / f'{icono}.png'
        if f.exists() and icono != it['id']:
            continue
        im = item(it)
        if im is None:
            print('sin icono', it['id'], it['nombre'])
            continue
        out = fondo()
        out.alpha_composite(im)
        f.write_bytes(png_bytes(np.array(out)))
        hechos += 1
    hab = json.loads((DATOS / 'habilidades.json').read_text())['habilidades']
    for h in hab:
        im = icono_skill(h['id'], h['clase'], h['columna'] != 'activa')
        (ARTE / 'skills' / f"{h.get('icono', h['id'])}.png").write_bytes(png_bytes(np.array(im)))
    print('iconos', hechos, 'habilidades', len(hab))


if __name__ == '__main__':
    main()
