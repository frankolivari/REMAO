"""El libro de BOSS (Monster Manual, bosskill.l, ventanas 44000 / 47000). Ver docs/re/notas_bosskill.md.

El cliente arma la lista con los 王 de monster.xml / npc.xml (flag & 0x10000) en orden de id y el servidor solo manda
las muertes: S->C 322 [n][n x {id, Normal, Advanced, Excellent}] (string 2443; las tres columnas son las dificultades
de la corrida, las mismas que la ventana 47000 llama Easy / Medium / Hard). Premio (string 2455, iconos 42040 / 42041):
matado 9 / 99 / 999 veces, 5 / 10 / 15 % menos dano de ese jefe y 5 / 10 / 15 % mas dano contra el.
"""
import json

UMBRALES = [(999, 15), (99, 10), (9, 5)]


def muertes(p):
    return p.setdefault('jefes', {})


def total(p, mid):
    return sum(muertes(p).get(str(int(mid))) or [0, 0, 0])


def bono(p, mid):
    t = total(p, mid)
    return next((pct for n, pct in UMBRALES if t >= n), 0)


def contar(s, mid, dif):
    """Una muerte del jefe mid en la dificultad dif (0 fuera de las etapas)."""
    if not s or not s.p:
        return
    v = list(muertes(s.p).get(str(int(mid))) or [0, 0, 0])
    v[max(0, min(2, int(dif or 0)))] = min(65535, v[max(0, min(2, int(dif or 0)))] + 1)   # u16 en el paquete
    muertes(s.p)[str(int(mid))] = v
    s.mandar({'t': 'jefes', 'muertes': {str(int(mid)): v}})


def vista(p):
    """S->C 322 con todas las muertes."""
    return {'t': 'jefes', 'muertes': dict(muertes(p)), 'todo': True}


def catalogo(c):
    """Lo que el cliente lee de monster.xml / npc.xml / drop.xml: los jefes con nivel, nombre, dibujo, donde viven
    (出沒地點1) y sus tres tablas de botin (47000: Easy 20 / Medium 15 / Hard 10 casillas)."""
    import items as _items

    def f():
        out = []
        for r in c.q('select id, nombre, nivel, sprite, datos from monstruos order by id'):
            if c.oculto('monstruos', r['id']):
                continue
            d = json.loads(r['datos'] or '{}')
            if d.get('王') != '是':
                continue
            mapa = c.mapa(int(d.get('出沒地點1') or 0)) if str(d.get('出沒地點1') or '').isdigit() else None
            tablas = []
            for col, n in (('一般掉寶', 20), ('特殊掉寶1', 15), ('特殊掉寶2', 10)):
                t = c.botin(int(d.get(col) or 0)) if str(d.get(col) or '').isdigit() else None
                lista = []
                for x in (t or {}).get('items') or []:
                    if x.get('item') and x.get('prob'):
                        i = _items.info(c, x['item']) or {}
                        lista.append({'id': x['item'], 'nombre': i.get('nombre', ''), 'icono': i.get('icono', 0), 'cant': x.get('cant', 1)})
                tablas.append(lista[:n])
            out.append({'id': r['id'], 'nombre': r['nombre'], 'nivel': r['nivel'], 'sprite': r['sprite'],
                        'mapa': (mapa or {}).get('nombre', ''), 'botin': tablas})
        return out
    return c._c(('jefes_catalogo', c.al2()), f)
