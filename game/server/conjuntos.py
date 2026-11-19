"""Los sets de equipo (itemset.xml / 套裝定義檔, ver docs/re/notas_boda_durabilidad.md §4).

Cada fila trae las piezas (頭部 身體 主手 副手 手部 腳部 背部 飾品1 飾品2 = ids de item.xml) y los bonos 兩樣..九樣: ids de
item.xml con prefijo "Set effect:" cuyas stats (y su 常駐法術 con 觸發方式 / 施展機率 / 最短觸發間隔) valen con 2..9 piezas
puestas. La cuenta de piezas es la del tooltip del cliente (FUN_0060b3a0 / FUN_0060b7d0):
  - casillas 1-9 cuya pieza es de ese set; una pieza rota (durabilidad base != 0 y actual 0) no cuenta;
  - los dos accesorios suman como maximo 1 entre los dos;
  - arma y mano izquierda: dos armas iguales cuentan una vez.
(h) El servidor original no se conoce: aca vale la misma regla que muestra el tooltip.
"""
import json

PIEZAS = ('頭部', '身體', '主手', '副手', '手部', '腳部', '背部', '飾品1', '飾品2')
BONOS = ('兩樣', '三樣', '四樣', '五樣', '六樣', '七樣', '八樣', '九樣')
ORDEN = ('cabeza', 'cuerpo', 'mano_der', 'mano_izq', 'manos', 'pies', 'espalda', 'accesorio1', 'accesorio2')


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def tabla(c):
    """{id: {'nombre', 'piezas': [ids], 'bonos': {n: id}}} y {item: id de set} (la ultima fila gana, como el cliente)."""
    def f():
        sets, de = {}, {}
        try:
            filas = c.q('select id, datos from conjuntos order by id')
        except Exception:
            filas = []
        for r in filas:
            d = json.loads(r['datos'])
            piezas = [_n(d.get(k)) for k in PIEZAS if _n(d.get(k))]
            bonos = {i + 2: _n(d.get(k)) for i, k in enumerate(BONOS) if _n(d.get(k))}
            sets[r['id']] = {'id': r['id'], 'nombre': d.get('名稱') or d.get('name') or '', 'piezas': piezas, 'bonos': bonos}
            for it in piezas:
                de[it] = r['id']
        return sets, de
    return c._c('conjuntos', f)


def de_item(c, iid):
    return tabla(c)[1].get(int(iid or 0))


def roto(c, e):
    """Pieza rota: tiene durabilidad (base != 0) y la actual llego a 0."""
    import durabilidad as _dur
    return _dur.maxima(c, e) > 0 and _dur.actual(c, e) <= 0


def puestas(c, p, sid):
    """Cuantas piezas del set cuentan (la regla del cliente)."""
    eq = p.get('equipo') or {}
    n, acc, armas = 0, False, set()
    for r in ORDEN:
        e = eq.get(r)
        if not e or not e.get('item') or de_item(c, e['item']) != sid or roto(c, e):
            continue
        if r in ('accesorio1', 'accesorio2'):
            if acc:
                continue
            acc = True
        if r in ('mano_der', 'mano_izq'):
            if e['item'] in armas:
                continue
            armas.add(e['item'])
        n += 1
    return n


def activos(c, p):
    """Los ids de item de los bonos que valen ahora (n piezas >= k)."""
    eq = p.get('equipo') or {}
    sids = {de_item(c, e['item']) for e in eq.values() if e and e.get('item')} - {None}
    out = []
    for sid in sorted(sids):
        st = tabla(c)[0].get(sid)
        if not st:
            continue
        n = puestas(c, p, sid)
        out += [b for k, b in sorted(st['bonos'].items()) if n >= k]
    return out


def stats(c, p):
    tot = {}
    for b in activos(c, p):
        for k, v in ((c.item(b) or {}).get('stats') or {}).items():
            if k not in ('durabilidad', 'carga'):
                tot[k] = tot.get(k, 0) + v
    return tot


def vista(c, p, sid):
    """El bloque del tooltip: 1600 "nombre ( puestas / total )", las piezas (amarillas si estan puestas, 1601) y los
    bonos (2444 "Pieces bonus:", naranja si valen, gris si no) con las stats y la descripcion del objeto bono."""
    import items as _items
    st = tabla(c)[0].get(int(sid or 0))
    if not st:
        return None
    eq = p.get('equipo') or {}
    ids_puestos = {e['item'] for e in eq.values() if e and e.get('item') and not roto(c, e)}
    n = puestas(c, p, st['id'])
    bonos = []
    for k, b in sorted(st['bonos'].items()):
        it = c.item(b) or {}
        h = c.hechizo(it.get('magia')) if it.get('magia') else None
        bonos.append({'n': k, 'activo': n >= k, 'stats': {a: v for a, v in (it.get('stats') or {}).items() if a not in ('durabilidad', 'carga')},
                      'desc': it.get('descripcion') or '', 'magia': (h or {}).get('nombre', '')})
    return {'t': 'conjunto', 'id': st['id'], 'nombre': st['nombre'], 'puestas': n, 'total': len(st['piezas']),
            'piezas': [{'nombre': (_items.info(c, i) or {}).get('nombre', 'Unknow Item'), 'puesta': i in ids_puestos} for i in st['piezas']],
            'bonos': bonos, 'titulo': c.s(2444, defecto='Pieces bonus:')}


# ------------------------------------------------------------------ disparadores y pasivas del equipo
def fuentes(c, p):
    """(datos del item, hechizo) de lo que tiene 常駐法術 + 觸發方式: las piezas puestas (no rotas) y los bonos que valen."""
    import items as _items
    out = []
    for e in (p.get('equipo') or {}).values():
        if e and e.get('item') and not roto(c, e):
            it = c.item(e['item'])
            if it and it.get('magia'):
                out.append((_items.datos(it), int(it['magia'])))
    for b in activos(c, p):
        it = c.item(b)
        if it and it.get('magia'):
            out.append((_items.datos(it), int(it['magia'])))
    return [(d, hz) for d, hz in out if d.get('觸發方式')]


def pasivas(c, p):
    """Los 使用裝備觸發 con hechizo de 持續時間 -1 (Hellfire): valen mientras se lleva puesto (h)."""
    out = []
    for d, hz in fuentes(c, p):
        if d.get('觸發方式') == '使用裝備觸發':
            hd = c.hechizo_datos(hz) or {}
            if _n(hd.get('持續時間')) < 0:
                out.append(hz)
    return out
