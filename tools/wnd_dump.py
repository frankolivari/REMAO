"""Herramienta: lista una ventana de wndNN.xml con sus hijos (ui_v5.json).
    python3 tools/wnd_dump.py 33500 [prof] [--cache DIR]"""
import json, pathlib, sys
CACHE = pathlib.Path(sys.argv[sys.argv.index('--cache') + 1]) if '--cache' in sys.argv else \
    pathlib.Path(__file__).resolve().parents[1] / 'web_cache' / 'sources' / 'mao' / 'v1'
U = json.loads((CACHE / 'ui_v5.json').read_text())
V, T = U['ventanas'], U['textos']
def dump(i, d=0, maxd=2):
    v = V.get(str(i))
    if not v:
        print('  ' * d + str(i), '??'); return
    ex = {k: x for k, x in v.items() if k not in ('hijos', 'estilo') and x not in ('', None)}
    t = T.get(str(i), {})
    print('  ' * d + f"{i} {t.get('title', '')!r} " + ' '.join(f'{k}={x}' for k, x in ex.items() if k not in ('title',)) +
          (' [' + ','.join(v['estilo']) + ']' if v.get('estilo') else ''))
    if d < maxd:
        for h in v['hijos']:
            dump(h, d + 1, maxd)
args = [a for a in sys.argv[1:] if not a.startswith('--') and a != sys.argv[sys.argv.index('--cache') + 1 if '--cache' in sys.argv else 0]]
dump(args[0], 0, int(args[1]) if len(args) > 1 else 2)
