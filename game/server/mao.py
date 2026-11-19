"""El cliente de MAO como fuente de datos.

Todo lo que se lee del cliente (paks, xml, .mpc, graficos) pasa por el modulo
`assets` de la preservacion de AO, cargado por `server/sources.py` en su modo
'mao' (setting/big5/, stage.xml de MAO, sprites de shape/chNN/, mbao01/02).
Este modulo lo deja listo y lo registra como `assets` para que server/web.py
(rutas de graficos) y lo demas lo usen sin saber que es MAO.

Donde esta el cliente: MAO_CLIENTE, si no ~/Downloads/MAO, ~/mnt/MAO, ../MAO o ../_MAO_Original_Client
(la shell remota de la Mac). La cache de graficos va a REMAO/web_cache/.
"""
import os
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
for _p in (RAIZ / 'server', RAIZ / 'tools'):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))


def ruta_cliente() -> pathlib.Path:
    for c in (os.environ.get('MAO_CLIENTE'), os.environ.get('AO_CLIENTE_MAO'),
              '~/Downloads/MAO', '~/mnt/MAO', str(RAIZ.parent / 'MAO'), str(RAIZ.parent / '_MAO_Original_Client')):
        if c and (pathlib.Path(c).expanduser() / 'data1.pak').exists():
            return pathlib.Path(c).expanduser()
    return pathlib.Path(os.environ.get('MAO_CLIENTE') or '~/Downloads/MAO').expanduser()


def ruta_almacen():
    """El almacen propio (tools/export_resources.py: los paks copiados UNA vez a resources/). Con el, el juego no
    necesita el cliente. REMAO_RECURSOS / AO_RECURSOS lo eligen; si no, <repo>/resources si ya tiene la fuente mao."""
    v = os.environ.get('REMAO_RECURSOS') or os.environ.get('AO_RECURSOS')
    if v is not None and v.strip().lower() in ('0', 'no', 'off', 'paks'):
        return None
    p = pathlib.Path(v).expanduser() if v else RAIZ / 'resources'
    if not (p / 'index.sqlite').exists():
        return None
    try:
        import sqlite3
        con = sqlite3.connect(f'file:{p / "index.sqlite"}?mode=ro', uri=True)
        n = con.execute("select count(*) from entrada where fuente='mao'").fetchone()[0]
        con.close()
        return p if n > 1000 else None
    except Exception:
        return None


ALMACEN = ruta_almacen()
os.environ.setdefault('AO_CLIENTE_MAO', str(ruta_cliente()))
os.environ.setdefault('AO_CACHE_FUENTES', str(RAIZ / 'web_cache' / 'sources'))
os.environ['AO_RECURSOS'] = str(ALMACEN) if ALMACEN else '0'     # sin almacen: los paks del cliente

import sources  # noqa: E402

A = sources.modulo('mao')
sys.modules['assets'] = A          # server/web.py y fx.py importan `assets`


def xml(nombre: str) -> str:
    return sources.xml('mao', nombre)


# Sin el cliente (una copia con la cache sola, para probar en otra maquina): lo
# que assets.py lee del .pak ANTES de mirar su cache se sirve de la cache.
if not ALMACEN and not (ruta_cliente() / 'data1.pak').exists():
    import json as _json

    def _icono_cache(n):
        for suf in ('', '_t6'):
            f = A.CACHE / 'icon' / f'{int(n)}{suf}'
            if f.with_suffix('.png').exists():
                return f.with_suffix('.png').read_bytes(), _json.loads(f.with_suffix('.json').read_text())
        raise KeyError(f'icono {n}')
    A.icono_png = _icono_cache
    A.objetos_obd = lambda: {}
