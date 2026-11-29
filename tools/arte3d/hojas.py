"""Armar las hojas de sprites (una tira por accion) en el formato que lee el juego (game/server/propio.py).

Cada cuadro se recorta a lo que tiene dibujado; su ancla es donde caen los pies (el origen del mundo). Las
direcciones dibujadas son 3..7 (espalda, espalda-izquierda, izquierda, frente-izquierda, frente); el cliente
espeja 0..2.
"""
import json
import math
import pathlib

import numpy as np

from png import png_bytes, a_u8

RAIZ = pathlib.Path(__file__).resolve().parents[2]
ARTE = RAIZ / 'game' / 'mundo' / 'arte'
# direccion -> giro del modelo (el modelo mira a +z; la camara desde el sur, arriba)
YAW = {3: math.pi, 4: -0.75 * math.pi, 5: -0.5 * math.pi, 6: -0.25 * math.pi, 7: 0.0}
LIENZO = (128, 128)
ORIGEN = (0.5, 0.80)
ESCALA = 47
PITCH = 0.38     # camara desde arriba (positivo: lo lejano sube)


def recortar(rgba):
    """(img uint8 recortada, x0, y0) o (None, 0, 0) si esta vacia."""
    a = rgba[..., 3]
    ys, xs = np.nonzero(a > 0)
    if not len(xs):
        return None, 0, 0
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    return rgba[y0:y1, x0:x1], int(x0), int(y0)


def guardar_hoja(sprite, accion, cuadros, duraciones, letra, carpeta=None, lienzo=None, origen=None):
    """cuadros: {(dir, k): rgba float}. Escribe sprites/<sprite>/<accion>.png y .json."""
    carpeta = carpeta or ARTE / 'sprites'
    W, H = lienzo or LIENZO
    origen = origen or ORIGEN
    ox, oy = origen[0] * W, origen[1] * H
    piezas, meta, x = [], [], 0
    for (d, k), rgba in sorted(cuadros.items()):
        u8 = a_u8(rgba)
        rec, x0, y0 = recortar(u8)
        if rec is None:
            rec, x0, y0 = np.zeros((1, 1, 4), np.uint8), int(ox), int(oy)
        h, w = rec.shape[:2]
        meta.append({'nombre': f'{letra}0{k + 1}{d}', 'x': x, 'ancho': w, 'alto': h,
                     'ancla_x': round(ox - x0), 'ancla_y': round(oy - y0), 'cuadro': k + 1, 'dir': d,
                     'clave': f'{letra}0{k + 1}'})
        piezas.append(rec)
        x += w
    alto = max(p.shape[0] for p in piezas)
    hoja = np.zeros((alto, x, 4), np.uint8)
    for p, m in zip(piezas, meta):
        hoja[:p.shape[0], m['x']:m['x'] + p.shape[1]] = p
    sec = [[f'{letra}0{k + 1}', ms] for k, ms in enumerate(duraciones)]
    dest = carpeta / str(sprite)
    dest.mkdir(parents=True, exist_ok=True)
    (dest / f'{accion}.png').write_bytes(png_bytes(hoja))
    (dest / f'{accion}.json').write_text(json.dumps({'sprite': sprite, 'accion': accion, 'ancho': x, 'alto': alto,
                                                     'cuadros': meta, 'secuencia': sec}, separators=(',', ':')))


def actualizar_indice(nuevos, carpeta=None):
    """sprites/indice.json: {sprite: [acciones]} (se le suman los nuevos)."""
    carpeta = carpeta or ARTE / 'sprites'
    f = carpeta / 'indice.json'
    d = json.loads(f.read_text()) if f.exists() else {}
    for s, acc in nuevos.items():
        d[str(s)] = sorted(set(d.get(str(s), [])) | set(acc))
    carpeta.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(dict(sorted(d.items(), key=lambda x: int(x[0]))), separators=(',', ':')))
