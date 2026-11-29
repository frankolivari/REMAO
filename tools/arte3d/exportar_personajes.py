"""Pinta las capas del muneco de papel del mundo propio y escribe game/mundo/arte/chardef.xml.

    python3 tools/arte3d/exportar_personajes.py            # todo (unos minutos)
    python3 tools/arte3d/exportar_personajes.py 1000 31    # solo esos sprites

Cada capa se pinta en la misma escena que el cuerpo (y con la misma pose y camara) y se queda solo con lo que se
ve de ella: lo que el cuerpo tapa no se dibuja. Asi las capas se apilan bien en el navegador.
"""
import json
import math
import sys
from multiprocessing import Pool

import numpy as np

import personaje as P
import poses
from hojas import ARTE, YAW, LIENZO, ORIGEN, ESCALA, PITCH, guardar_hoja, actualizar_indice
from motor import Escena, rot_x, rot_y

CUERPOS = {1000: 'b', 1050: 'g'}
PELOS = {1001: ('b', 'corto'), 1002: ('b', 'puntas'), 1003: ('b', 'revuelto'), 1004: ('b', 'atado'), 1005: ('b', 'raya'),
         1051: ('g', 'largo'), 1052: ('g', 'coleta'), 1053: ('g', 'colitas'), 1054: ('g', 'rodete'), 1055: ('g', 'melena')}
SETS = {1: 'vanguardia', 2: 'guardabosque', 3: 'tejeestrellas', 4: 'guardaalba', 5: 'guardaprisma', 6: 'brasa', 7: 'viajero'}
ARMAS = {31: 'entrenamiento', 32: 'vanguardia', 33: 'caza', 34: 'viento', 35: 'aprendiz', 36: 'estrella',
         37: 'acolito', 38: 'alba', 39: 'cristal', 40: 'prisma', 41: 'nudillos', 42: 'garras'}
ESCUDOS = {51: 'roble', 52: 'cometa'}
# el sonido de cada arma (FUN_0043b510 de MAO: 1 punch, 2 dagger, 4 sword, 8 staff, 12 bow)
SONIDO = {31: 4, 32: 4, 33: 12, 34: 12, 35: 8, 36: 8, 37: 8, 38: 8, 39: 4, 40: 4, 41: 1, 42: 1}
COLOR_PELO = [(150, 100, 72), (78, 74, 104), (252, 214, 128), (222, 104, 72), (226, 230, 240), (250, 166, 196),
              (124, 176, 250), (126, 196, 134), (176, 134, 232), (250, 156, 76)]
PIEL = [(0, 0, 0), (248, 228, 214), (232, 198, 172), (198, 156, 124), (158, 112, 86)]


def sprites():
    """sprite -> (genero, capa, fn(e, s))"""
    out = {}
    for sid, g in CUERPOS.items():
        out[sid] = (g, 'cuerpo', None)
    for sid, (g, estilo) in PELOS.items():
        out[sid] = (g, 'pelo', lambda e, s, estilo=estilo: P.pelo(e, s, estilo))
        # + 100: la variante para debajo de un sombrero (propio.pelo_bajo_casco)
        out[sid + 100] = (g, 'pelo', lambda e, s, estilo=estilo: P.pelo(e, s, estilo, bajo_casco=True))
    for look, nombre in SETS.items():
        for g, base in (('g', 200000), ('b', 300000)):
            out[base + look] = (g, 'ropa', lambda e, s, nombre=nombre: (setattr(e, 'capa', 'ropa'), P.ROPAS[nombre](e, s)))
        out[200000 + 10 + look] = ('b', 'botas', lambda e, s, nombre=nombre: P.botas(e, s, nombre))
        if look <= 6:
            out[200000 + 20 + look] = ('b', 'casco', lambda e, s, nombre=nombre: P.casco(e, s, nombre))
    for look, nombre in ARMAS.items():
        out[200000 + look] = ('b', 'arma', lambda e, s, nombre=nombre: P.arma(e, s, nombre))
    for look, nombre in ESCUDOS.items():
        out[220000 + look] = ('b', 'escudo', lambda e, s, nombre=nombre: P.arma(e, s, nombre, -1))
    return out


def pintar(sid):
    g, capa, fn = sprites()[sid]
    for accion in poses.ACCIONES:
        cuadros = {}
        for k in range(len(poses.DURACION[accion])):
            s = P.esqueleto(poses.pose(accion, k), g)
            for d, yaw in YAW.items():
                e = Escena()
                P.cuerpo(e, s)
                if fn:
                    fn(e, s)
                kw = dict(escala=ESCALA, ancho=LIENZO[0], alto=LIENZO[1], origen=ORIGEN, emision=True)
                if capa == 'cuerpo':
                    cuadros[(d, k)] = e.render(yaw, PITCH, **kw)
                else:
                    cuadros[(d, k)] = e.render(yaw, PITCH, capas=[capa], **kw)[capa]
        guardar_hoja(sid, accion, cuadros, poses.DURACION[accion], poses.LETRA[accion])
    return sid


def orden_capas():
    """El orden de las 14 capas por accion y direccion: el arma va antes del cuerpo si queda detras del pecho."""
    filas = {}
    for act, accion in (('act_wait', 'wait'), ('act_run1', 'run1'), ('act_att1', 'att'), ('act_cast', 'rage'),
                        ('act_hurt', 'hurt'), ('act_dead', 'dead'), ('act_sit', 'sit')):
        filas[act] = []
        for d, yaw in YAW.items():
            V = rot_x(PITCH) @ rot_y(yaw)
            z = {1: 0.0, -1: 0.0}
            n = len(poses.DURACION[accion])
            for k in range(n):
                s = P.esqueleto(poses.pose(accion, k), 'b')
                pecho = (V @ s.W(s.pecho))[2]
                for lado in (1, -1):
                    z[lado] += ((V @ s.brazos[lado][2])[2] - pecho) / n
            atras = [c for lado, c in ((1, '右手'), (-1, '左手')) if z[lado] < -0.02]
            adelante = [c for lado, c in ((1, '右手'), (-1, '左手')) if z[lado] >= -0.02]
            fila = ['騎乘', '披風'] + atras + ['右反', '左反', '裸體', '衣褲', '腳部', '袍裙', '背包', '頭部', '飾品1', '飾品2'] + adelante
            filas[act].append(fila)
    return filas


def chardef():
    nums = ('一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二', '十三', '十四')
    dirs = ('背面', '背左', '正左', '側左', '正面')
    out = ['<?xml version="1.0" encoding="UTF-8" ?>', '<chardef>', '<男生 號碼="1000"/>', '<女生 號碼="1050"/>']
    for tag, g in (('男生髮型', 'b'), ('女生髮型', 'g')):
        out.append(f'<{tag}>' + ''.join(f'<號碼>{s}</號碼>' for s, (gg, _) in PELOS.items() if gg == g) + f'</{tag}>')
    for c in COLOR_PELO:
        out.append(f'<髮色 參數1="{c[0]}" 參數2="{c[1]}" 參數3="{c[2]}"/>')
    for c in PIEL:
        out.append(f'<膚色 參數1="{c[0]}" 參數2="{c[1]}" 參數3="{c[2]}"/>')
    for act, filas in orden_capas().items():
        for d, fila in zip(dirs, filas):
            capas = ' '.join(f'第{nums[i]}層="{c}"' for i, c in enumerate(fila))
            out.append(f'<站立{d}_1 動作="{act}" {capas}/>')
    for look, snd in SONIDO.items():
        out.append(f'<右手 號碼="{look}" 攻擊音效1="{snd}" 擊中音效1="{snd}"/>')
    out.append('<右手 號碼="0" 攻擊音效1="1" 擊中音效1="1"/>')
    out.append('</chardef>')
    (ARTE / 'chardef.xml').write_text('\n'.join(out) + '\n', encoding='utf-8')


if __name__ == '__main__':
    pedidos = [int(x) for x in sys.argv[1:]] or sorted(sprites())
    chardef()
    with Pool(2) as pool:
        for sid in pool.imap_unordered(pintar, pedidos):
            print('listo', sid, flush=True)
    actualizar_indice({sid: poses.ACCIONES for sid in pedidos})
