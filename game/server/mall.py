"""Item Mall (ventana 12400 de wnd05.xml, mall.lua, y lo que hace el exe con la lista que manda el servidor).

La lista llega del servidor (__SERVERMALL: FUN_005d4ed0 guarda por id de mall: item, marcas, 排序, categoria,
cantidad, precio, precio especial, minutos de validez, el 下架時間 'YYMMDDHHMM' y lo que queda de los limitados).
Las pestanas: MallChangeMainPage(appdata) y la subpagina dan un codigo = base de la pagina + subpagina
(FUN_005d3f20: 0, 10, 20, 30, 40, 60; 70 = favoritos, 100 = vidriera) y FUN_005d4580 junta:
  - codigo 0 (Recommended / New!!): las de la marca 1 (最新商品), del id 10000 para abajo, sin las de bonus
    (categoria 60) ni los ids 3901..3916
  - codigo 2 (Limited): las de las marcas 0x40 (限時特賣) o 0x80 (限時搶購), en orden de id
  - el resto: las de esa categoria (40 y 41 tambien la 49), ordenadas por 排序
  - 70: los favoritos en el orden en que se agregaron
Los titulos de las subpaginas son strings del cliente (FUN_005d3f20). Que 分類類別 de mall.xml es cada codigo
lo decide el servidor (no esta en el cliente): los ponemos en el orden de los titulos; (h) donde no es obvio.
La celda (CWndMallList, FUN_00697450): nombre (con "(cant)" si se apila), precio con "Bonus:" (3321) en la
categoria 60, "For display" (3070) en la 100, "Special:" (842) si hay precio especial, "Time:" (843) si vence,
y la etiqueta New!!! (873) / Hot seller! (874) / Limited time sale! (1949) / Limited buying! (1950).
"""
import time

import items as _items

# (codigo, string del titulo, 分類類別 de mall.xml)
SUBPAGINAS = {
    0: [(0, 857, None), (1, 858, None), (2, 860, None)],                # New!! / Hot Sale / Limited (marcas)
    1: [(10, 3239, '特殊強化'), (11, 2487, '特殊藥水'), (12, 2488, '特殊傳送'),     # Strengthen / Potion / Area
        (13, 3240, '特殊練功'), (14, 3241, '特殊擴充'), (15, 3242, '特殊其他')],    # (h) Equips = 特殊練功
    2: [(20, 2490, '福袋戰士'), (21, 2491, '福袋獵人'), (22, 2492, '福袋法師'), (23, 2493, '福袋牧師'),
        (24, 3626, '福袋魔劍士'), (25, 4010, '福袋武鬥家')],
    3: [(30, 3243, '寵物經驗'), (31, 3244, '寵物飼料'), (32, 3245, '寵物藥水'), (33, 3246, '寵物升階'),
        (34, 3247, '寵物其他'), (35, 2494, '福袋寵物坐騎')],
    4: [(40, 1945, '男裝'), (41, 1946, '女裝'), (42, 861, '機甲')],
    5: [(60, None, '紅利商品')],
    10: [(100, None, '展示商品')],
}
CATEGORIA = {cat: cod for subs in SUBPAGINAS.values() for cod, _, cat in subs if cat}
BONUS, VIDRIERA = 60, 100
NUEVO, HOT, OFERTA, LIMITADO = 1, 2, 0x40, 0x80
FUERA = range(3901, 3917)            # (0xf3d..0xf4c) los que Recommended no muestra


def _fecha(s):
    """'2207032359' (YYMMDDHHMM) -> epoch, o None."""
    try:
        return time.mktime(time.strptime(str(s), '%y%m%d%H%M'))
    except (TypeError, ValueError):
        return None


def _n(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def _filas(c):
    def f():
        try:
            return [dict(r) for r in c.q('select id, item, orden, categoria, cant, precio, nuevo, hot, datos from mall')
                    if not c.oculto('mall', r['id'])]
        except Exception:
            return []
    def g():
        filas = f()
        ya = {r['id'] for r in filas}
        for x in c.regla('mall_extra') or []:        # REMAO: lo agregado (REGLAS['mall_extra'], editable en el CMS)
            try:
                mid = int(x['id'])
            except (KeyError, TypeError, ValueError):
                continue
            if mid in ya:
                continue
            filas.append({'id': mid, 'item': int(x.get('item', 0)), 'orden': int(x.get('orden', mid)),
                          'categoria': x.get('categoria', '特殊其他'), 'cant': int(x.get('cant', 1)),
                          'precio': int(x.get('precio', 0)), 'nuevo': int(bool(x.get('nuevo'))),
                          'hot': int(bool(x.get('hot'))), 'datos': x.get('datos') or {}})
        return filas
    return c._c(('mall_filas', c.al2()), g)


def entradas(c, ahora=None):
    """{mall_id: entrada} con lo que se vende ahora (las marcas y el precio especial segun la hora)."""
    import json
    ahora = ahora or time.time()
    out = {}
    for r in _filas(c):
        d = json.loads(r['datos']) if isinstance(r['datos'], str) else (r['datos'] or {})
        cod = CATEGORIA.get(r['categoria'])
        if cod is None or not c.item(r['item']):
            continue
        desde, hasta = _fecha(d.get('上架時間')), _fecha(d.get('下架時間'))
        if desde and ahora < desde:
            continue                                  # todavia no salio
        vencido = bool(hasta and ahora > hasta)
        if vencido and not c.regla('mall_vencidos'):
            continue                                  # 下架: se saco del estante
        marcas = (NUEVO if r['nuevo'] else 0) | (HOT if r['hot'] else 0)
        especial = 0
        if not vencido:
            if d.get('限時特賣') == '是':
                marcas |= OFERTA
                especial = _n(d.get('特價'))
            if d.get('限時搶購') == '是':
                marcas |= LIMITADO
        out[r['id']] = {'id': r['id'], 'item': r['item'], 'orden': r['orden'], 'cod': cod, 'cant': max(1, r['cant']),
                        'precio': r['precio'], 'especial': especial if 0 < especial < r['precio'] else 0,
                        'minutos': _n(d.get('有效期限')), 'ya': d.get('立即計時') == '是', 'marcas': marcas,
                        'hasta': d.get('下架時間') if hasta and not vencido else ''}
    return out


def lista(c, cod, favoritos=()):
    """Los ids de mall de la subpagina `cod` en el orden del cliente (FUN_005d4580)."""
    es = entradas(c)
    if cod == 70:
        return [i for i in favoritos if i in es]
    if cod == 0:
        return [i for i in sorted(es, reverse=True)
                if es[i]['marcas'] & NUEVO and es[i]['cod'] != BONUS and i not in FUERA]
    if cod == 1:                                      # (h) Hot Sale: el exe busca la categoria 1, que no hay;
        return [i for i in sorted(es, reverse=True)   # mostramos las de la marca 熱賣商品
                if es[i]['marcas'] & HOT and es[i]['cod'] != BONUS and i not in FUERA]
    if cod == 2:
        return [i for i in sorted(es) if es[i]['marcas'] & (OFERTA | LIMITADO) and es[i]['cod'] != BONUS
                and i not in FUERA]
    sel = [i for i in sorted(es) if es[i]['cod'] == cod or (cod in (40, 41) and es[i]['cod'] == 49)]
    return sorted(sel, key=lambda i: es[i]['orden'])  # el bubble sort por 排序 (estable)


def precio(e):
    return e['especial'] or e['precio']


def vista(c, e):
    """La entrada como la dibuja la celda + el tooltip del objeto."""
    it = _items.info(c, e['item']) or {}
    return dict(e, info=dict(it, cant=e['cant']))


def catalogo(c):
    """Todo lo que la ventana necesita de una vez: las paginas con sus subpaginas y las entradas."""
    def f():
        es = entradas(c)
        paginas = {}
        for pag, subs in SUBPAGINAS.items():
            paginas[pag] = [{'cod': cod, 'nombre': c.s(sid) if sid else '', 'ids': lista(c, cod)} for cod, sid, _ in subs]
        # los textos que el cliente arma en codigo (la celda, el tooltip, los tiempos)
        textos = {k: c.s(k) for k in (841, 842, 843, 873, 874, 1943, 1949, 1950, 3321, 3070, 629, 630, 631, 633, 928,
                                      3040)}
        return {'paginas': paginas, 'entradas': {i: vista(c, e) for i, e in es.items()}, 'textos': textos}
    # la hora cambia lo que esta de oferta: el cache dura un minuto
    return c._c(('mall', int(time.time() // 60), c.al2()), f)


def entrada(c, mid):
    return entradas(c).get(int(mid))


# ---------------------------------------------------------------- el "Mall Inventory" (12541)
def bolsa_mall(p):
    return p.setdefault('mall_bolsa', [])


def a_bolsa_mall(c, p, e, n, de=None):
    """Mete lo comprado (n veces la entrada e) en el Mall Inventory del personaje p."""
    ahora = time.time()
    b = bolsa_mall(p)
    for _ in range(n):
        x = {'item': e['item'], 'cant': e['cant']}
        if e.get('minutos'):
            x['minutos'] = e['minutos']
            if e.get('ya'):                           # 立即計時: corre desde la compra
                x['vence'] = int(ahora + e['minutos'] * 60)
        if de:
            x['de'] = de
        b.append(x)


def vista_bolsa(c, p):
    out = []
    for x in bolsa_mall(p):
        i = dict(_items.info(c, x['item']) or {'id': x['item'], 'nombre': f"Item {x['item']}", 'icono': 0}, cant=x['cant'])
        for k in ('vence', 'minutos', 'de'):
            if x.get(k):
                i[k] = x[k]
        out.append(i)
    return out


# ---------------------------------------------------------------- lo que trae una caja (el panel del mall moderno)
def drop_de(c, it):
    """La tabla de drop que abre el objeto al usarlo (usar.py: 紅包 / 禮物 / 扭蛋 / 使用公式 26 -> 動態資料1;
    計時道具 con 動態資料1 < 0 -> la caja -動態資料1), o 0."""
    d = _items.datos(it)
    cat, f, d1 = it.get('categoria') or '', d.get('使用公式') or '', _items._n(d.get('動態資料1'))
    if cat in ('紅包', '禮物', '扭蛋') or f == '26':
        return d1
    if cat == '計時道具' and d1 < 0:
        return -d1
    return 0


def contenido(c, item):
    """{'todo', 'tiradas', 'items': [{info, cant, pct}]} de lo que trae el objeto, o None si no es una caja."""
    it = c.item(int(item))
    caja = _items.contenido_caja(c, drop_de(c, it)) if it else None
    if not caja:
        return None
    out = []
    for i, n, p in caja['items']:
        info = _items.info(c, i)
        if not info:
            continue
        pct = 100.0 if caja['todo'] else round(100.0 * p / caja['factor'], 2)
        out.append({'info': dict(info, cant=n), 'cant': n, 'pct': pct})
    return {'todo': caja['todo'], 'tiradas': list(caja['tiradas']), 'items': out}
