"""Descomponer equipo (ventana 57700 "Decomposition and fusion", pestana Break down 57750; "Item decomposition and fusion
[Alt+X]", 45001). Ver docs/re/notas_reforzar.md (seccion 3).

Casillas virtuales del cliente: 0x1fb el objeto (57754: 分解對應 != 0, si no 2459; color 黃 o 藍, si no 2458) y 0x1fc-0x200 los
resultados (57755..57759). Descomponer (confirmacion 57730, 3809) pide el objeto (2376) y los resultados vacios (2377):
el objeto se gasta y se tira su tabla 分解對應 (drop.xml, como cualquier botin); "Get them all" (57751) los pasa a la
mochila (1612 si no entran).
"""
RESULTADOS = 5


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def estado(p):
    d = p.setdefault('descomp', {})
    d.setdefault('obj', None)
    d.setdefault('res', [])
    return d


def vista(c, p):
    import items as _items
    d = estado(p)
    uno = lambda x: dict(_items.info(c, x['item']) or {'id': x['item'], 'nombre': '', 'icono': 0}, cant=x.get('cant', 1)) if x else None
    return {'t': 'descomp', 'obj': uno(d['obj']), 'res': [uno(x) for x in d['res']]}


def poner(s, k):
    import items as _items
    c, p = s.c, s.p
    bol = p['bolsa']
    k = _n(k, -1)
    if not 0 <= k < len(bol) or not bol[k]:
        return
    d = estado(p)
    x = bol[k]
    dx = _items.datos(c.item(x['item']) or {})
    if not _n(dx.get('分解對應')):
        return s.aviso(c.s(2459), 'malo')
    if dx.get('顏色') not in ('黃', '藍'):
        return s.aviso(c.s(2458), 'malo')
    import mascotas as _ms
    if _ms.en_uso(s, x):
        return
    if d['obj']:
        if not _items.colocar(c, p, d['obj']):
            return s.aviso(c.s(1612), 'malo')
    bol[k] = None
    d['obj'] = x
    s.mandar(_items.vista(c, p))
    s.mandar(vista(c, p))


def sacar(s):
    import items as _items
    c, p = s.c, s.p
    d = estado(p)
    if d['obj'] and _items.colocar(c, p, d['obj']):
        d['obj'] = None
        s.mandar(_items.vista(c, p))
    s.mandar(vista(c, p))


def romper(s):
    import items as _items
    c, p = s.c, s.p
    d = estado(p)
    if not d['obj']:
        return s.aviso(c.s(2376), 'malo')
    if d['res']:
        return s.aviso(c.s(2377), 'malo')
    x = d['obj']
    tabla = _n(_items.datos(c.item(x['item']) or {}).get('分解對應'))
    _oro, objs = _items.tirar_botin(c, {'botin': tabla})
    d['obj'] = None
    d['res'] = [{'item': i, 'cant': n} for i, n in objs[:RESULTADOS]]
    import pase as _pase
    _pase.evento(s, 'descomp')                     # 分解物品類 (el pase de AL2 TW)
    if not d['res']:
        s.aviso('Nothing was obtained.', 'malo')
    s.mandar(vista(c, p))


def tomar(s):
    import items as _items
    c, p = s.c, s.p
    d = estado(p)
    quedan = []
    for x in d['res']:
        sobra = _items.agregar(c, p, x['item'], x['cant'])
        if sobra:
            quedan.append(dict(x, cant=sobra))
    d['res'] = quedan
    if quedan:
        s.aviso(c.s(1612), 'malo')
    s.mandar(_items.vista(c, p))
    s.mandar(vista(c, p))


# ---------------------------------------------------------------- fusion (pestana 57703)
# Casillas 0x1f8 principal (57713) y 0x1f9 secundario (57714), equipo azul o amarillo (2458) de la misma categoria y
# color (2375); 0x1fa el producto (57715, 2372 si esta ocupado). "El secundario se destruye y su habilidad se funde en el
# principal" (57724): el principal se queda con los verdes del secundario que superan a los suyos y con los tipos nuevos
# si tiene menos de 5 (verdes.fundir). El catalizador (57712: 6839 / 7098 / 9972) no se usa aca: lo que hace no esta claro.
def estado_f(p):
    d = p.setdefault('fusion', {})
    for k in ('prin', 'sec', 'prod', 'cat'):
        d.setdefault(k, None)
    return d


def vista_f(c, p):
    import items as _items
    d = estado_f(p)
    uno = lambda x: _items.vista(c, {'bolsa': [x], 'oro': 0, 'equipo': {}})['bolsa'][0] if x else None
    return {'t': 'fusion', 'prin': uno(d['prin']), 'sec': uno(d['sec']), 'prod': uno(d['prod']), 'cat': uno(d['cat'])}


def poner_f(s, k, casilla):
    import items as _items
    c, p = s.c, s.p
    bol = p['bolsa']
    k = _n(k, -1)
    if casilla not in ('prin', 'sec', 'cat') or not 0 <= k < len(bol) or not bol[k]:
        return
    x = bol[k]
    import mascotas as _ms
    if casilla == 'cat':                    # 57712 (0x1f7): solo 6839 / 7098 / 9972
        if int(x['item']) not in _ms.CATALIZADORES:
            return s.aviso(c.s(2457), 'malo')
    elif _ms.es_mascota(c, x):              # una mascota: guardada (2788); la secundaria con 融合HP != -1 (3784)
        if _ms.en_uso(s, x):
            return s.aviso(c.s(2788), 'malo')
        if casilla == 'sec' and not _ms.puede_secundaria(c, x):
            return s.aviso(c.s(3784), 'malo')
    elif _items.datos(c.item(x['item']) or {}).get('顏色') not in ('黃', '藍'):
        return s.aviso(c.s(2458), 'malo')
    import verdes as _ver
    if casilla != 'cat' and not _ms.es_mascota(c, x) and not _ver.puede(c, x['item']):
        return s.aviso(c.s(2457), 'malo')
    d = estado_f(p)
    if d[casilla] and not _items.colocar(c, p, d[casilla]):
        return s.aviso(c.s(1612), 'malo')
    bol[k] = None
    d[casilla] = x
    s.mandar(_items.vista(c, p))
    s.mandar(vista_f(c, p))


def sacar_f(s, casilla):
    import items as _items
    c, p = s.c, s.p
    d = estado_f(p)
    if casilla in ('prin', 'sec', 'prod', 'cat') and d[casilla] and _items.colocar(c, p, d[casilla]):
        d[casilla] = None
        s.mandar(_items.vista(c, p))
    s.mandar(vista_f(c, p))


def fundir(s):
    import verdes as _ver
    c, p = s.c, s.p
    d = estado_f(p)
    if d['prod']:
        return s.aviso(c.s(2372), 'malo')
    if not d['prin']:
        return s.aviso(c.s(2373), 'malo')
    if not d['sec']:
        return s.aviso(c.s(2374), 'malo')
    a, b = c.item(d['prin']['item']) or {}, c.item(d['sec']['item']) or {}
    import items as _items
    if a.get('categoria') != b.get('categoria') or _items.datos(a).get('顏色') != _items.datos(b).get('顏色'):
        return s.aviso(c.s(2375), 'malo')
    import mascotas as _ms
    if _ms.es_mascota(c, d['prin']):        # dos mascotas (2792): la secundaria se va, la principal queda en el producto
        err = _ms.fundir(s, d['prin'], d['sec'], d['cat'])
        if err:
            return s.aviso(err, 'malo')
        d['prod'], d['prin'], d['sec'] = d['prin'], None, None
        if d['cat']:
            d['cat']['cant'] -= 1
            if d['cat']['cant'] <= 0:
                d['cat'] = None
        s.aviso('The pets have been fused.', 'sistema')
        return s.mandar(vista_f(c, p))
    prin = dict(d['prin'])
    prin['verdes'] = _ver.fundir(d['prin'], d['sec'])
    d['prod'], d['prin'], d['sec'] = prin, None, None
    s.mandar(vista_f(c, p))
