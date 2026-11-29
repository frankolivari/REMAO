"""Arma una lamina de prueba apilando las capas como el navegador (orden de chardef.xml, ancla de cada cuadro).

    python3 tools/arte3d/vista_previa.py salida.png 1000 1002:150,100,72 300001 200011 200031 220052
"""
import json
import re
import sys

from PIL import Image

from hojas import ARTE

DIRS_CAPA = {}


def orden():
    t = (ARTE / 'chardef.xml').read_text(encoding='utf-8')
    out = {}
    nums = ('一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二', '十三', '十四')
    for m in re.finditer(r'<站立(背面|背左|正左|側左|正面)_1\s+([^>]*)/>', t):
        at = dict(re.findall(r'([^\s=]+)="([^"]*)"', m.group(2)))
        fila = [at[f'第{n}層'] for n in nums if f'第{n}層' in at]
        out.setdefault(at['動作'], {})[('背面', '背左', '正左', '側左', '正面').index(m.group(1)) + 3] = fila
    return out


def capa_de(sid):
    if sid in (1000, 1050):
        return '裸體'
    if 1000 < sid < 1200:
        return '頭部'
    look = sid % 1000
    if sid >= 220000 and sid < 300000:
        return '左手'
    if look <= 9:
        return '衣褲'
    if look <= 19:
        return '腳部'
    if look <= 29:
        return '頭部'
    return '右手'


def hoja(sid, accion):
    d = ARTE / 'sprites' / str(sid)
    if not (d / f'{accion}.png').exists():
        accion = 'wait'
    return Image.open(d / f'{accion}.png').convert('RGBA'), json.loads((d / f'{accion}.json').read_text())


def componer(capas, accion, d, k):
    """Una imagen 128x128 con los pies en (64, 108)."""
    ACT = {'wait': 'act_wait', 'run1': 'act_run1', 'att': 'act_att1', 'sht1': 'act_wait', 'rage': 'act_cast',
           'hurt': 'act_hurt', 'dead': 'act_dead', 'sit': 'act_sit'}
    o = orden()[ACT[accion]]
    espejo = d <= 2
    dd = 6 - d if espejo else d
    lienzo = Image.new('RGBA', (128, 128), (0, 0, 0, 0))
    for sid, tinte in sorted(capas, key=lambda c: o[dd].index(capa_de(c[0]))):
        img, meta = hoja(sid, accion)
        c = next((c for c in meta['cuadros'] if c['dir'] == dd and c['cuadro'] == k + 1), None)
        if not c:
            continue
        pieza = img.crop((c['x'], 0, c['x'] + c['ancho'], c['alto']))
        if tinte:
            r, g, b, a = pieza.split()
            r = r.point(lambda v: v * tinte[0] // 255)
            g = g.point(lambda v: v * tinte[1] // 255)
            b = b.point(lambda v: v * tinte[2] // 255)
            pieza = Image.merge('RGBA', (r, g, b, a))
        x, y = 64 - c['ancla_x'], 102 - c['ancla_y']
        if espejo:
            pieza = pieza.transpose(Image.FLIP_LEFT_RIGHT)
            x = 64 - (c['ancho'] - c['ancla_x'])
        lienzo.alpha_composite(pieza, (x, y))
    return lienzo


def lamina(capas, acciones=('wait', 'run1', 'att', 'rage', 'hurt', 'dead', 'sit'), dirs=(3, 4, 5, 6, 7, 1), fondo=(116, 160, 110, 255)):
    from poses import DURACION
    filas = [(a, k) for a in acciones for k in range(len(DURACION[a]))]
    out = Image.new('RGBA', (110 * len(dirs), 118 * len(filas)), fondo)
    for i, (a, k) in enumerate(filas):
        for j, d in enumerate(dirs):
            out.alpha_composite(componer(capas, a, d, k).crop((9, 0, 119, 118)), (110 * j, 118 * i))
    return out


if __name__ == '__main__':
    salida = sys.argv[1]
    capas = []
    for x in sys.argv[2:]:
        sid, _, t = x.partition(':')
        capas.append((int(sid), tuple(int(v) for v in t.split(',')) if t else None))
    lamina(capas).save(salida)
