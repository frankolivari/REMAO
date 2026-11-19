"""El puesto personal (擺攤, sale.l): preparar (3081), montar, que los demas lo vean (cartel 3648/3776/3779/3782) y le
compren o le vendan (13551). Ver docs/re/notas_tienda.md.

Lo del cliente (y aca igual):
- Dos listas: venta (objetos concretos de la mochila) y compra (pedidos por objeto). Ranuras por lista: 5 + la tarjeta
  de puesto (Puka +5, plata +15, oro +25); el precio va de 1 a 2.000.000.000 de plata, la cantidad de compra hasta 200.
  Los 武器精靈 (categoria 62) se venden enteros y su precio es el del lote.
- No se vende y compra el mismo objeto (2582 / 2583); lo 不可交易 no se pone; al montar hay que tener la plata de toda la
  lista de compra (396); el mensaje (Hawk) hasta 47 letras, 3 renglones con la tarjeta de oro; vacio = 335.
- Comprar: la plata (338), el tope de 2e9 (343); vender: 766 si pasa el tope de la plata.
- Con el puesto abierto lo puesto en venta no se usa ni se mueve (376) y no se comercia (895).
- Las tarjetas: el 紅包 (5408-5419, 6530-6541) da el objeto escondido 6542-6553; solo reemplaza a una de nivel menor
  (883). Cartel = nivel de la tarjeta + 1.
Lo que decidia el servidor original (h, marcado): no hace falta tarjeta ni nivel (el cliente tampoco lo pide); el que
monta no se mueve (regla puesto_inmovil); distancia minima entre puestos (2562, regla puesto_distancia, 0 = sin);
hace falta lugar en la mochila para lo que se compra (2689); el puesto se cierra al cambiar de mapa o desconectarse;
cuando no le queda nada que vender ni comprar se cierra solo (2690); no hay impuesto.
"""
import random
import time

import items as _items

BASE = 5
EXTRA = {0: 5, 1: 15, 2: 25}
TARJETAS = {**{i: 0 for i in range(6542, 6546)}, **{i: 1 for i in range(6546, 6550)}, **{i: 2 for i in range(6550, 6554)}}
TOPE = 2_000_000_000
MAX_COMPRA = 200
MSG = 47


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def estado(p):
    d = p.setdefault('puesto', {})
    d.setdefault('venta', [])
    d.setdefault('compra', [])
    d.setdefault('mensaje', '')
    return d


def abierto(s):
    return bool(getattr(s, 'puesto_abierto', False))


# ---------------------------------------------------------------- tarjeta
def tarjeta(p, ahora=None):
    t = p.get('tarjeta_puesto')
    if t and t.get('vence') and t['vence'] <= (ahora or time.time()):
        p.pop('tarjeta_puesto', None)
        return None
    return t


def nivel_tarjeta(p):
    t = tarjeta(p)
    return TARJETAS.get(int(t['item'])) if t else None


def ranuras(p):
    nv = nivel_tarjeta(p)
    return BASE + (EXTRA.get(nv, 0) if nv is not None else 0)


def usar_tarjeta(c, p, item, sesion=None):
    """El objeto escondido de la tarjeta (llega por el 紅包): queda en p['tarjeta_puesto'] (la casilla 0x125)."""
    nv = TARJETAS[int(item)]
    mins = _n(_items.datos(c.item(item) or {}).get('持續時間'))
    vence = time.time() + mins * 60 if mins else None
    t = tarjeta(p)
    if t:
        nv0 = TARJETAS.get(int(t['item']), -1)
        # (h) a igual nivel se queda la que dura mas; el cliente solo deja usar una de nivel mayor (883)
        if nv < nv0 or (nv == nv0 and (t.get('vence') is None or (vence is not None and vence <= t['vence']))):
            if sesion:
                sesion.aviso(c.s(883), 'malo')
            return
    p['tarjeta_puesto'] = {'item': int(item), 'vence': vence}
    if sesion:
        sesion.aviso(f"{(c.item(item) or {}).get('nombre', '')}: {ranuras(p)} slots", 'sistema')


def texto_tarjeta(c, p):
    t = tarjeta(p)
    n = ranuras(p)
    if not t:
        return f'Slots: {n:02d}'
    if not t.get('vence'):
        return c.s(924, n)
    resta = int(t['vence'] - time.time())
    for div, sid in ((86400, 885), (3600, 886), (60, 887), (1, 888)):
        if resta >= div or div == 1:
            return c.s(sid, n, max(0, resta // div))


# ---------------------------------------------------------------- listas
def _uid(x):
    if not x.get('uid'):
        x['uid'] = random.getrandbits(48)
    return x['uid']


def _por_uid(p, uid):
    for k, x in enumerate(p['bolsa']):
        if x and x.get('uid') == uid:
            return k, x
    return None, None


def bloqueado(s, x):
    """Lo puesto en venta no se usa ni se mueve con el puesto abierto (376)."""
    if not abierto(s) or not x or not x.get('uid'):
        return False
    if any(v['uid'] == x['uid'] for v in estado(s.p)['venta']):
        s.aviso(s.c.s(376), 'malo')
        return True
    return False


def _es_lote(it):
    return (it.get('categoria') or '') == '武器精靈'


def _no_comerciable(c, it):
    return _items.datos(it).get('不可交易') == '是' or it.get('intransferible')


def vista(s):
    c, p = s.c, s.p
    d = estado(p)
    venta = []
    for v in d['venta']:
        _, x = _por_uid(p, v['uid'])
        if not x:
            continue
        uno = _items.vista(c, {'bolsa': [x], 'oro': 0, 'equipo': {}})['bolsa'][0]
        venta.append(dict(uno, uid=v['uid'], cant=v['cant'], precio=v['precio']))
    compra = [dict(_items.info(c, v['item']) or {'id': v['item'], 'nombre': '', 'icono': 0}, cant=v['cant'], precio=v['precio'])
              for v in d['compra']]
    t = tarjeta(p)
    return {'t': 'puesto', 'abierto': abierto(s), 'venta': venta, 'compra': compra, 'mensaje': d['mensaje'],
            'ranuras': ranuras(p), 'tarjeta': nivel_tarjeta(p), 'tarjeta_texto': texto_tarjeta(c, p),
            'renglones': 3 if nivel_tarjeta(p) == 2 else 2, 'oro': _n(p.get('oro'))}


def _limpiar(p):
    """Saca de la lista de venta lo que ya no esta y recorta la cantidad (lo que hace el cliente al cargarla)."""
    d = estado(p)
    out = []
    for v in d['venta']:
        _, x = _por_uid(p, v['uid'])
        if x:
            v['cant'] = min(v['cant'], x['cant'])
            if v['cant'] > 0:
                out.append(v)
    d['venta'] = out


def poner_venta(s, k, cant, precio):
    c, p = s.c, s.p
    d = estado(p)
    if abierto(s):
        return
    bol = p['bolsa']
    k = _n(k, -1)
    x = bol[k] if 0 <= k < len(bol) else None
    if not x:
        return
    it = c.item(x['item']) or {}
    if _no_comerciable(c, it):
        return
    import mascotas as _ms
    if _ms.en_uso(s, x):
        return s.aviso(c.s(619), 'malo')
    if any(v['uid'] == x.get('uid') for v in d['venta']):
        return
    if len(d['venta']) >= ranuras(p):
        return s.aviso(c.s(625), 'malo')
    if any(v['item'] == x['item'] for v in d['compra']):
        return s.aviso(c.s(2582), 'malo')
    cant, precio = _n(cant), _n(precio)
    if _es_lote(it) or (it.get('apilable') or 1) <= 1:
        cant = x['cant']
    if cant <= 0:
        return s.aviso(c.s(421), 'malo')
    if not 1 <= precio <= TOPE:
        return s.aviso(c.s(422), 'malo')
    d['venta'].append({'uid': _uid(x), 'cant': min(cant, x['cant']), 'precio': precio})
    s.mandar(vista(s))


def poner_compra(s, k, cant, precio):
    c, p = s.c, s.p
    d = estado(p)
    if abierto(s):
        return
    bol = p['bolsa']
    k = _n(k, -1)
    x = bol[k] if 0 <= k < len(bol) else None
    if not x:
        return
    it = c.item(x['item']) or {}
    if any(v['item'] == x['item'] for v in d['compra']):
        return
    if len(d['compra']) >= ranuras(p):
        return s.aviso(c.s(625), 'malo')
    if any((_por_uid(p, v['uid'])[1] or {}).get('item') == x['item'] for v in d['venta']):
        return s.aviso(c.s(2583), 'malo')
    cant, precio = _n(cant), _n(precio)
    if _es_lote(it) or (it.get('apilable') or 1) <= 1:
        cant = 1
    if not 1 <= cant <= MAX_COMPRA:
        return s.aviso(c.s(421), 'malo')
    if not 1 <= precio <= TOPE:
        return s.aviso(c.s(422), 'malo')
    d['compra'].append({'item': int(x['item']), 'cant': cant, 'precio': precio})
    s.mandar(vista(s))


def quitar(s, lista, i):
    d = estado(s.p)
    if abierto(s) or lista not in ('venta', 'compra'):
        return s.mandar(vista(s))
    i = _n(i, -1)
    if 0 <= i < len(d[lista]):
        d[lista].pop(i)
    s.mandar(vista(s))


def mensaje(s, texto):
    if abierto(s):
        return
    lineas = 3 if nivel_tarjeta(s.p) == 2 else 2
    t = '\n'.join(str(texto or '').replace('\r', '').split('\n')[:lineas])
    estado(s.p)['mensaje'] = t[:MSG]
    s.mandar(vista(s))


def _total(lista):
    return sum(v['precio'] if v.get('lote') else v['precio'] * v['cant'] for v in lista)


def cartel(s):
    """Lo que ven los demas: el tipo (0 sin tarjeta, 1 Puka, 2 plata, 3 oro) y el texto."""
    if not abierto(s):
        return None
    nv = nivel_tarjeta(s.p)
    d = estado(s.p)
    return {'tipo': 0 if nv is None else nv + 1, 'texto': d['mensaje'] or s.c.s(335, s.p['nombre'])}


def _difundir(s):
    s.j.mapa.difundir({'t': 'puesto_cartel', 'id': s.j.id, 'cartel': cartel(s)})


def abrir(s):
    c, p = s.c, s.p
    d = estado(p)
    if abierto(s) or not s.j:
        return
    _limpiar(p)
    if not d['venta'] and not d['compra']:
        return
    if getattr(s, 'puesto_viendo', None):
        return s.aviso(c.s(896), 'malo')
    if getattr(s, 'comercio', None):
        return s.aviso(c.s(895), 'malo')
    for v in d['compra']:
        v['lote'] = _es_lote(c.item(v['item']) or {})
    if _total(d['compra']) > _n(p.get('oro')):
        return s.aviso(c.s(396), 'malo')
    import copy
    q = copy.deepcopy(p)                         # (h) 2689: tiene que entrar todo lo que se quiere comprar
    if any(_items.agregar(c, q, v['item'], v['cant']) for v in d['compra']):
        return s.aviso(c.s(2689), 'malo')
    dist = _n(c.regla('puesto_distancia'))
    if dist:
        for j in s.j.mapa.jugadores():
            o = j.sesion
            if o is not s and abierto(o) and abs(j.x - s.j.x) <= dist and abs(j.y - s.j.y) <= dist:
                return s.aviso(c.s(2562), 'malo')
    if getattr(s, 'reclutando', None):
        import equipo as _equipo
        _equipo.sacar_cartel(s)
    s.puesto_abierto = True
    s.j.parar() if hasattr(s.j, 'parar') else None
    s.aviso(c.s(340), 'sistema')
    s.mandar(vista(s))
    _difundir(s)


def cerrar(s, avisar=True, texto=None):
    if not abierto(s):
        return
    s.puesto_abierto = False
    if avisar:
        s.aviso(texto or s.c.s(341), 'sistema')
        s.mandar(vista(s))
    if s.j and s.j.mapa:
        _difundir(s)


def _vendedor(s, eid):
    if not s.j:
        return None
    o = s.j.mapa.ents.get(_n(eid)) if hasattr(s.j.mapa, 'ents') else None
    o = getattr(o, 'sesion', None)
    return o if o is not None and o is not s and abierto(o) else None


def ver(s, eid):
    c = s.c
    if abierto(s):
        return
    o = _vendedor(s, eid)
    if not o:
        return s.mandar({'t': 'puesto_ver', 'id': _n(eid), 'cerrado': True})
    v = vista(o)
    mios = {}
    for x in s.p['bolsa']:
        if x and not _no_comerciable(c, c.item(x['item']) or {}):
            mios[x['item']] = mios.get(x['item'], 0) + x['cant']
    compra = [dict(f, tengo=mios.get(f['id'], 0)) for f in v['compra']]
    if not v['venta'] and not compra:
        return s.mandar({'t': 'puesto_ver', 'id': _n(eid), 'cerrado': True})
    if not getattr(s, 'puesto_viendo', None):
        s.aviso(c.s(342), 'sistema')
    s.puesto_viendo = o.j.id
    s.mandar({'t': 'puesto_ver', 'id': o.j.id, 'nombre': o.p['nombre'], 'x': round(o.j.x), 'y': round(o.j.y),
              'venta': v['venta'], 'compra': compra, 'oro': _n(s.p.get('oro'))})


def dejar_de_ver(s):
    s.puesto_viendo = None


def _fin_venta(o):
    """Si no le queda nada, el puesto se cierra solo (2690, h)."""
    _limpiar(o.p)
    d = estado(o.p)
    if not d['venta'] and not d['compra']:
        cerrar(o, texto=o.c.s(341))
    else:
        o.mandar(vista(o))


def comprar(s, eid, filas):
    """C->S 0x25: [{uid, cant, precio}] de lo que vende el otro."""
    c, p = s.c, s.p
    s.puesto_viendo = None
    o = _vendedor(s, eid)
    if not o or not isinstance(filas, list):
        return s.aviso(c.s(337), 'malo')
    d = estado(o.p)
    pedido = []
    for f in filas:
        uid, cant, precio = _n(f.get('uid')), _n(f.get('cant')), _n(f.get('precio'))
        v = next((v for v in d['venta'] if v['uid'] == uid), None)
        k, x = _por_uid(o.p, uid)
        if not v or not x or cant <= 0 or precio != v['precio']:
            return s.aviso(c.s(378), 'malo')
        lote = _es_lote(c.item(x['item']) or {})
        if lote:
            cant = v['cant']
        if cant > v['cant'] or cant > x['cant']:
            return s.aviso(c.s(378), 'malo')
        pedido.append((v, k, x, cant, precio if lote else precio * cant))
    if not pedido:
        return s.aviso(c.s(421), 'malo')
    total = sum(t for *_, t in pedido)
    if total > TOPE:
        return s.aviso(c.s(343), 'malo')
    if total > _n(p.get('oro')):
        return s.aviso(c.s(338), 'malo')
    if _n(o.p.get('oro')) + total > TOPE:
        return s.aviso(c.s(1997), 'malo')
    import copy
    q = copy.deepcopy(p)
    for v, k, x, cant, t in pedido:
        y = dict(x, cant=cant)
        y.pop('uid', None)
        if not _items.colocar(c, q, y):
            return s.aviso(c.s(380), 'malo')
    for v, k, x, cant, t in pedido:
        y = dict(x, cant=cant)
        y.pop('uid', None)
        x['cant'] -= cant
        if x['cant'] <= 0:
            o.p['bolsa'][k] = None
        v['cant'] -= cant
        _items.colocar(c, p, y)
        o.aviso(f"{(c.item(x['item']) or {}).get('nombre', '')} x{cant}: +{t:,}", 'sistema')
    p['oro'] = _n(p.get('oro')) - total
    o.p['oro'] = _n(o.p.get('oro')) + total
    d['venta'] = [v for v in d['venta'] if v['cant'] > 0]
    s.mandar(_items.vista(c, p))
    o.mandar(_items.vista(c, o.p))
    _fin_venta(o)


def vender(s, eid, filas):
    """C->S 0x26: [{item, cant, precio}] contra la lista de compra del otro."""
    c, p = s.c, s.p
    s.puesto_viendo = None
    o = _vendedor(s, eid)
    if not o or not isinstance(filas, list):
        return s.aviso(c.s(337), 'malo')
    d = estado(o.p)
    pedido = []
    for f in filas:
        item, cant, precio = _n(f.get('item')), _n(f.get('cant')), _n(f.get('precio'))
        v = next((v for v in d['compra'] if v['item'] == item), None)
        if not v or cant <= 0 or precio != v['precio'] or cant > v['cant']:
            return s.aviso(c.s(378), 'malo')
        it = c.item(item) or {}
        if _no_comerciable(c, it):
            return s.aviso(c.s(378), 'malo')
        libres = sum(x['cant'] for x in p['bolsa'] if x and x['item'] == item and not bloqueado(s, x))
        lote = _es_lote(it)
        if libres < cant:
            return s.aviso(c.s(378), 'malo')
        pedido.append((v, item, cant, precio if lote else precio * cant))
    if not pedido:
        return s.aviso(c.s(421), 'malo')
    total = sum(t for *_, t in pedido)
    if total > TOPE or _n(p.get('oro')) + total > TOPE:
        return s.aviso(c.s(766), 'malo')
    if _n(o.p.get('oro')) < total:
        s.aviso(c.s(379), 'malo')
        return cerrar(o, texto=o.c.s(2690))
    import copy
    q = copy.deepcopy(o.p)
    if any(_items.agregar(c, q, item, cant) for _, item, cant, _ in pedido):
        s.aviso(c.s(380), 'malo')
        return cerrar(o, texto=o.c.s(2690))
    for v, item, cant, t in pedido:
        _items.quitar(c, p, item, cant)
        _items.agregar(c, o.p, item, cant)
        v['cant'] -= cant
        o.aviso(f"{(c.item(item) or {}).get('nombre', '')} x{cant}: -{t:,}", 'sistema')
    p['oro'] = _n(p.get('oro')) + total
    o.p['oro'] = _n(o.p.get('oro')) - total
    d['compra'] = [v for v in d['compra'] if v['cant'] > 0]
    s.mandar(_items.vista(c, p))
    o.mandar(_items.vista(c, o.p))
    _fin_venta(o)


import content as _contenido
for _k, _v in {'puesto_distancia': 0, 'puesto_inmovil': 1}.items():
    _contenido.REGLAS.setdefault(_k, _v)
