"""Canjes de fichas y medallas (word.l, ventanas 2484 / 2495, setting/word.xml; lo que hace el exe en
docs/SISTEMAS.md).

EVENT_ACT_OPEN_WORD [grupo] (183 usos: "Guild Pay Slip", "Good Boy Medal", "Welfare Coupons", honores de los
campos de batalla...) abre la lista de premios del grupo (el servidor manda op 326 con el grupo). Cuantas veces se
puede canjear cada premio (FUN_00562aa0), segun el 集字方式:
  0 指定        word1..word[集字數量], uno de cada (un id repetido pide tantos como veces aparece)
  1 任意不重複  `集字數量` fichas distintas del grupo (字卡 con 動態資料1 = 字卡類別 y 動態資料2 = grupo), una de cada
  2 任意可重複  `集字數量` fichas cualesquiera del grupo
  3 指定數量    `集字數量` de word1
  4 功勳兌換    `集字數量` creditos de guerra (los "Credits" de los campos de batalla, que todavia no hay)
El tooltip: 0 -> "Required:" (2532) y cada ficha 「%s」 en blanco (2533) si se tiene o en rojo (2541) si no,
separadas por 、 (2534); 1 y 2 -> el 說明 (en rojo si no alcanza); 3 -> "Requires [%s]%d" (2702); 4 -> "Requires %d
credits" (2703). Confirmar manda op 308 (id del canje, cantidad) por cada premio elegido.
(h) Lo que se gasta lo decide el servidor (el cliente solo calcula el maximo): lo mismo que pide, por cantidad.
"""
import items as _items


def _tiene(p, item):
    return _items.cuantos(p, item)


def _fichas(c, p, fila):
    """[(item, cuantas)] de las fichas del grupo que tiene, de la pila mas grande a la mas chica."""
    out = [(i, _tiene(p, i)) for i in c.fichas(fila['tipo'], fila['grupo'])]
    return sorted([x for x in out if x[1] > 0], key=lambda x: -x[1])


def maximo(c, p, fila):
    m, n = fila['modo'], max(1, int(fila['cant'] or 1))
    if m == 0:
        pal = fila['palabras'][:n] or fila['palabras']
        if not pal:
            return 0
        veces = {}
        for i in pal:
            veces[i] = veces.get(i, 0) + 1
        return min(_tiene(p, i) // k for i, k in veces.items())
    if m == 1:
        tipos = [k for _, k in _fichas(c, p, fila)]
        sets = 0
        while len([k for k in tipos if k > 0]) >= n:           # una de cada una de las n pilas mas grandes
            tipos = sorted(tipos, reverse=True)
            for j in range(n):
                tipos[j] -= 1
            sets += 1
        return sets
    if m == 2:
        return sum(k for _, k in _fichas(c, p, fila)) // n
    if m == 3:
        return _tiene(p, fila['palabras'][0]) // n if fila['palabras'] else 0
    if m == 4:
        return int(p.get('creditos') or 0) // n
    return 0


def _pide(c, p, fila):
    """Lo que dice el tooltip de lo que pide."""
    m, n = fila['modo'], max(1, int(fila['cant'] or 1))
    nom = lambda i: (_items.info(c, i) or {}).get('nombre', f'Item {i}')
    if m == 0:
        return {'titulo': c.s(2532, defecto='Required:'),
                'fichas': [{'nombre': nom(i), 'tiene': _tiene(p, i) > 0} for i in (fila['palabras'][:n] or fila['palabras'])]}
    if m in (1, 2):
        return {'texto': fila['descripcion'] or '', 'alcanza': maximo(c, p, fila) > 0}
    if m == 3 and fila['palabras']:
        return {'texto': c.s(2702, nom(fila['palabras'][0]), n, defecto='Requires [%s]%d'), 'alcanza': maximo(c, p, fila) > 0}
    return {'texto': c.s(2703, n, defecto='Requires %d credits'), 'alcanza': maximo(c, p, fila) > 0}


def vista(c, p, grupo):
    filas = []
    for f in c.canjes(grupo):
        it = _items.info(c, f['premio'])
        if not it:
            continue
        filas.append({'id': f['id'], 'premio': dict(it, cant=f['premio_cant']), 'cant': f['premio_cant'], 'modo': f['modo'],
                      'max': maximo(c, p, f), 'pide': _pide(c, p, f)})
    return {'t': 'canje', 'grupo': int(grupo), 'filas': filas, 'oro': p.get('oro', 0),
            'textos': {k: c.s(k) for k in (712, 421)}}


def _gastar(c, p, fila, veces):
    m, n = fila['modo'], max(1, int(fila['cant'] or 1))
    if m == 0:
        for i in (fila['palabras'][:n] or fila['palabras']):
            _items.quitar(c, p, i, veces)
    elif m == 1:
        for _ in range(veces):
            for i, _k in _fichas(c, p, fila)[:n]:
                _items.quitar(c, p, i, 1)
    elif m == 2:
        falta = n * veces
        for i, k in _fichas(c, p, fila):
            sac = _items.quitar(c, p, i, min(k, falta))
            falta -= sac
            if falta <= 0:
                break
    elif m == 3:
        _items.quitar(c, p, fila['palabras'][0], n * veces)
    elif m == 4:
        p['creditos'] = int(p.get('creditos') or 0) - n * veces


def hacer(s, cid, veces):
    """op 308: canjear `veces` el canje `cid` del grupo abierto. (ok, mensaje)."""
    c, p = s.c, s.p
    fila = c.canje(cid)
    if not fila or fila['grupo'] != getattr(s, 'canje_grupo', None):
        return False, ''
    if veces < 1:
        return False, c.s(421, defecto='Please enter the item quantity.')
    if maximo(c, p, fila) < veces:
        return False, 'You do not have enough to exchange for that.'        # (h) el texto
    total = fila['premio_cant'] * veces
    if not _items.cabe(c, p, fila['premio'], total):
        return False, c.s(377, defecto='The transaction item exceeds the load.')
    _gastar(c, p, fila, veces)
    _items.agregar(c, p, fila['premio'], total)
    return True, total


# ---------------------------------------------------------------- ordenes de entrega (order.xml)
def ordenes(c, tipo):
    def f():
        try:
            return [dict(r) for r in c.q('select * from ordenes where tipo=? order by id', (int(tipo),))]
        except Exception:
            return []
    return c._c(('ordenes', int(tipo)), f)


def entregar(s, tipo):
    """EVENT_ACT_CHECK_ORDER [tipo, ...]: entrega lo que pide cada orden de ese tipo (免訂單 6: los minerales y
    materiales en bruto) y da 功勳值 (los creditos del canje 功勳兌換), 經驗值, 金錢 y el 額外獎賞 (獎賞機率 %).
    (h) Se entregan todas las ordenes que se puedan, una vez cada una; los otros parametros no se sabe que son."""
    import random
    c, p = s.c, s.p
    hechas = []
    for o in ordenes(c, tipo):
        if _items.cuantos(p, o['item']) < o['cant']:
            continue
        _items.quitar(c, p, o['item'], o['cant'])
        p['creditos'] = int(p.get('creditos') or 0) + o['creditos']
        if o['oro']:
            p['oro'] = int(p.get('oro') or 0) + o['oro']
        if o['premio'] and random.randrange(100) < (o['premio_pct'] or 0):
            _items.agregar(c, p, o['premio'], o['premio_cant'])
            s._avisar_item(o['premio'], o['premio_cant'])
        hechas.append(o)
    return hechas
