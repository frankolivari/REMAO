"""Una vista del mapa entero (suelo y objetos, sin transiciones), para revisar el armado.

    python3 tools/mundo/vista_mapa.py 1 salida.png [escala]
"""
import json
import pathlib
import sys

import numpy as np
from PIL import Image

ARTE = pathlib.Path(__file__).resolve().parents[2] / 'game' / 'mundo' / 'arte'


def vista(mid, escala=0.5):
    d = ARTE / 'mapas' / str(mid)
    info = json.loads((d / 'info.json').read_text())
    W, H = info['ancho'], info['alto']
    suelo = np.frombuffer((d / 'suelo.bin').read_bytes(), '<u2').reshape(H, W)
    paso = np.frombuffer((d / 'paso.bin').read_bytes(), np.uint8).reshape(H, W)
    img = Image.new('RGBA', (W * 32, H * 32))
    pin = {n: Image.open(ARTE / 'pinceles' / f'{n}.png').convert('RGBA') for n in set(suelo.flat)}
    for y in range(H):
        for x in range(W):
            p = pin[suelo[y, x]]
            img.paste(p.crop(((x % 8) * 32, (y % 8) * 32, (x % 8) * 32 + 32, (y % 8) * 32 + 32)), (x * 32, y * 32))
    obs = json.loads((d / 'objetos.json').read_text())['objetos']
    cache = {}
    for o in sorted(obs, key=lambda o: (o[3], o[2])):
        if o[0] not in cache:
            m = json.loads((ARTE / 'objetos' / f'{o[0]}.json').read_text())
            im = Image.open(ARTE / 'objetos' / f'{o[0]}.png').convert('RGBA').crop((0, 0, m['ancho'], m['alto']))
            cache[o[0]] = (im, m)
        im, m = cache[o[0]]
        if o[4]:
            im = im.transpose(Image.FLIP_LEFT_RIGHT)
            ax = m['ancho'] - m['ancla_x']
        else:
            ax = m['ancla_x']
        img.alpha_composite(im, (max(0, o[1] - ax), max(0, o[2] - m['ancla_y'])))
    return img.resize((int(W * 32 * escala), int(H * 32 * escala)), Image.LANCZOS)


if __name__ == '__main__':
    vista(int(sys.argv[1]), float(sys.argv[3]) if len(sys.argv) > 3 else 0.5).save(sys.argv[2])
