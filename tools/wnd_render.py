"""Herramienta: compone una ventana del cliente (wndNN.xml) en un PNG con sus graficos, como la
dibuja el cliente (para comparar con las capturas y ajustar el cliente web).

    python3 tools/wnd_render.py 33000 salida.png [--cache DIR]
Lee ui_v5.json y los PNG de la cache (web_cache/sources/mao/v1/shp/v4).
"""
import json
import pathlib
import re
import sys

from PIL import Image, ImageDraw, ImageFont

CACHE = pathlib.Path(sys.argv[sys.argv.index('--cache') + 1]) if '--cache' in sys.argv else \
    pathlib.Path(__file__).resolve().parents[1] / 'web_cache' / 'sources' / 'mao' / 'v1'
U = json.loads((CACHE / 'ui_v5.json').read_text())
V, I, C, T = U['ventanas'], U['iconos'], U['colores'], U['textos']
FUENTE = ImageFont.load_default()


def ventana(i):
    """La definicion con su 'derive' resuelto (la plantilla y encima lo propio)."""
    v = dict(V.get(str(i)) or {})
    if v.get('derive') and str(v['derive']) != str(i):
        base = ventana(v['derive'])
        base.update({k: x for k, x in v.items() if x not in ('', None) or k not in base})
        base['hijos'] = v.get('hijos') or base.get('hijos', [])
        v = base
    return v


def icono(n, estado='normal'):
    i = I.get(str(n))
    if not i:
        return None
    nombre = (i.get(estado) or 'normal').split(',')[0].strip()
    if nombre in ('normal', ''):
        nombre = i.get('normal', '').split(',')[0].strip()
    ruta = f"shape/{i.get('dir', '').replace(chr(92), '/').strip('/')}/{nombre}.shp".lower()
    f = CACHE / 'shp' / 'v4' / (re.sub(r'[^a-z0-9_.-]', '_', ruta) + '.png')
    return Image.open(f).convert('RGBA') if f.exists() else None


def rango(v):
    try:
        x, y, w, h = [int(float(t)) for t in v.get('range', '0,0,0,0').split(',')]
    except ValueError:
        x = y = w = h = 0
    return x, y, w, h


def color(cid, estado='normal'):
    c = C.get(str(cid))
    if not c:
        return (255, 255, 255, 255)
    t = [int(x) for x in re.findall(r'\d+', c.get(estado) or c.get('normal') or '255,255,255')][:4]
    return tuple(t + [255] * (4 - len(t))) if len(t) >= 3 else (255, 255, 255, 255)


def puzzle(img, x, y, w, h, ids):
    """9 piezas: 1 arriba-izq, 2 arriba, 3 arriba-der, 4 izq, 5 der, 6 abajo-izq, 7 abajo, 8 abajo-der, 9 fondo."""
    p = [icono(k) for k in ids]
    if not all(p[:8]):
        return
    tl, t, tr, l, r, bl, b, br, fondo = p
    if fondo:
        for yy in range(y + tl.height // 2, y + h - bl.height // 2, fondo.height):
            for xx in range(x + 8, x + w - 8, fondo.width):
                img.alpha_composite(fondo.crop((0, 0, min(fondo.width, x + w - 8 - xx), min(fondo.height, y + h - bl.height // 2 - yy))), (xx, yy))
    for xx in range(x + tl.width, x + w - tr.width, t.width):
        img.alpha_composite(t.crop((0, 0, min(t.width, x + w - tr.width - xx), t.height)), (xx, y))
        img.alpha_composite(b.crop((0, 0, min(b.width, x + w - br.width - xx), b.height)), (xx, y + h - b.height))
    for yy in range(y + tl.height, y + h - bl.height, l.height):
        img.alpha_composite(l.crop((0, 0, l.width, min(l.height, y + h - bl.height - yy))), (x, yy))
        img.alpha_composite(r.crop((0, 0, r.width, min(r.height, y + h - br.height - yy))), (x + w - r.width, yy))
    img.alpha_composite(tl, (x, y)); img.alpha_composite(tr, (x + w - tr.width, y))
    img.alpha_composite(bl, (x, y + h - bl.height)); img.alpha_composite(br, (x + w - br.width, y + h - br.height))


DLG1 = [30011, 30012, 30013, 30014, 30015, 30016, 30017, 30018, 30019]


def dibujar(img, i, ox, oy, prof=0):
    v = ventana(i)
    if not v or prof > 12:
        return
    x, y, w, h = rango(v)
    x, y = ox + x, oy + y
    cl = v.get('class', '')
    est = v.get('estilo', [])
    d = ImageDraw.Draw(img)
    if cl == 'WND_CLASS_DLG_1':
        puzzle(img, x, y, w, h, DLG1)
        tt = (T.get(str(i)) or {}).get('title') or v.get('title', '')
        d.text((x + w // 2, y + 6), tt, fill=(255, 240, 200, 255), font=FUENTE, anchor='mt')
        cx, cy = x + 4, y + 20                 # (h) el area de los hijos
    else:
        if v.get('puzzle1'):
            puzzle(img, x, y, w, h, [v.get(f'puzzle{k}') for k in range(1, 10)])
        ic = v.get('icon')
        if ic:
            im = icono(ic)
            if im:
                img.alpha_composite(im, (x, y))
        if cl == 'WND_CLASS_PROGRESS' and v.get('picon'):
            im = icono(v['picon'])
            if im:
                img.alpha_composite(im, (x, y))
        if cl in ('WND_CLASS_STATIC', 'WND_CLASS_MSTATIC', 'WND_CLASS_BUTTON'):
            tt = (T.get(str(i)) or {}).get('title') or v.get('title', '')
            if tt and not tt.startswith('-'):
                d.text((x + (w // 2 if 'ssHCenter' in est or cl == 'WND_CLASS_BUTTON' else 2), y + h // 2),
                       tt.replace('\\n', ' '), fill=color(v.get('fcolor', 101)), font=FUENTE,
                       anchor='mm' if 'ssHCenter' in est or cl == 'WND_CLASS_BUTTON' else 'lm')
        cx, cy = x, y
    for hj in v.get('hijos', []):
        hv = ventana(hj)
        if 'wsVisible' not in hv.get('estilo', ['wsVisible']) and '--todo' not in sys.argv:
            continue
        dibujar(img, hj, cx, cy, prof + 1)


if __name__ == '__main__':
    wid, salida = sys.argv[1], sys.argv[2]
    v = ventana(wid)
    x, y, w, h = rango(v)
    W, H = max(w, 64) + 200, max(h, 64) + 200
    img = Image.new('RGBA', (W, H), (40, 60, 40, 255))
    dibujar(img, wid, 100 - x, 100 - y)
    img.save(salida)
    print(salida, W, H)
