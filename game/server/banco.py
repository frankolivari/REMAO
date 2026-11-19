"""El depósito (Storehouse, bank.l / ventana 52000; lo que hace el exe, docs/SISTEMAS.md).

- se abre con EVENT_ACT_OPEN_BANK 22 (los NPC "Warehouse keeper": 126 usos); el servidor manda el contenido
  (op 79) y el cliente abre 52000 con la mochila. Titulo string 684 "Private warehouse".
- 150 casillas (52101..52150 de a 50, la barra 52004 baja de a fila: 0..20). Las primeras 25 siempre; las otras
  son 5 tramos de 25, cada uno con cuantas tiene abiertas (player+0x5c70, del paquete del personaje: el deposito
  es del personaje). Se abren con las llaves 道具格鑰匙 de 動態資料1 = 1 (Bank Expansion / Warehouse Expander:
  動態資料2 = el tramo, 0 hasta 50 ... 4 de 126 a 150). Las cerradas se dibujan con el icono 50070 + tramo.
- la plata del deposito (52002) es la casilla 0: guardar desde la mochila (50021 "Store in warehouse" -> op 56
  (0, 0, n)) y sacar (52003 "Take out warehouse" -> op 57 (0, 0, n)), los dos con la ventana 2880.
- mochila -> deposito: op 56 (casilla de la mochila, casilla del deposito o 0xFFFF = la primera libre, 0 = toda la
  pila); deposito -> mochila: op 57; dentro del deposito: op 47 sub 14 (o 15 partiendo n); clic derecho en la
  mochila con el deposito abierto: op 47 sub 17 (guardar rapido); clic derecho en el deposito: sub 16 (sacar);
  tirar (52001): sub 19; cerrar: op 22 sub 18. "Items cannot be stacked across containers." (549) si se
  quiere partir una pila entre la mochila y el deposito.
(h) Soltar sobre una casilla ocupada por otro objeto los intercambia; sobre el mismo objeto los apila.
"""
import items as _items

CASILLAS, BASE, TRAMO = 150, 25, 25
TRAMOS = 5


def de(p):
    b = p.setdefault('banco', {})
    b.setdefault('items', [None] * CASILLAS)
    if len(b['items']) < CASILLAS:
        b['items'] += [None] * (CASILLAS - len(b['items']))
    b.setdefault('oro', 0)
    b.setdefault('tramos', [0] * TRAMOS)
    return b


def abiertas(p):
    """Los indices de casilla que se pueden usar (el deposito del gremio trae los suyos: almacen_gremio.proxy)."""
    if '_abiertas' in p:
        return p['_abiertas']
    b = de(p)
    out = list(range(BASE))
    for t in range(TRAMOS):
        ini = BASE + t * TRAMO
        out += list(range(ini, ini + max(0, min(TRAMO, int(b['tramos'][t])))))
    return set(out)


def total(p):
    return len(abiertas(p))


def vista(c, p):
    b = de(p)
    ab = abiertas(p)

    def uno(k, x):
        if k not in ab:
            return {'cerrada': 1 + (k - BASE) // TRAMO}          # el icono 50070 + tramo
        if not x:
            return None
        i = dict(_items.info(c, x['item']) or {'id': x['item'], 'nombre': f"Item {x['item']}", 'icono': 0}, cant=x['cant'])
        for kk in ('vence', 'cargas'):
            if x.get(kk) is not None:
                i[kk] = x[kk]
        return i
    return {'t': 'banco', 'titulo': c.s(684, defecto='Private warehouse'), 'items': [uno(k, x) for k, x in enumerate(b['items'])], 'oro': b['oro'], 'abiertas': len(ab)}


def llave(p, tramo):
    """Una llave 道具格鑰匙 de 動態資料1 = 1 del tramo dado. (ok, mensaje)."""
    b = de(p)
    if not 0 <= tramo < TRAMOS:
        return False, 'That key does not fit this storehouse.'
    n = total(p)
    desde, hasta = BASE + tramo * TRAMO, BASE + (tramo + 1) * TRAMO
    if n >= hasta:
        return False, f'Your storehouse already has {n} slots: this key goes up to {hasta}.'
    if n < desde:
        return False, f'This key works from {desde + 1} slots on (you have {n}).'
    b['tramos'][tramo] = int(b['tramos'][tramo]) + 1
    return True, f'Your storehouse now has {n + 1} slots.'


def _tope(c, x):
    if any(x.get(a) is not None for a in ('vence', 'cargas')):
        return 1
    return max(1, (c.item(x['item']) or {}).get('apilable') or 1)


def _soltar(c, origen, i, destino, j):
    """Mueve origen[i] a destino[j]: apila si es el mismo objeto, si no intercambia."""
    x, y = origen[i], destino[j]
    if not x:
        return
    if y and y['item'] == x['item'] and not y.get('vence') and not x.get('vence') and y.get('cargas') is None:
        pasa = min(x['cant'], _tope(c, y) - y['cant'])
        if pasa > 0:
            y['cant'] += pasa
            x['cant'] -= pasa
            if not x['cant']:
                origen[i] = None
            return
    origen[i], destino[j] = y, x


def guardar(c, p, k, a=None):
    """Mochila k -> deposito a (None = donde entre: primero apila). (ok, mensaje)."""
    bol, b, ab = p['bolsa'], de(p), abiertas(p)
    if not (0 <= k < len(bol)) or not bol[k]:
        return False, ''
    it = c.item(bol[k]['item']) or {}
    if it.get('categoria') in ('任務',):
        return False, 'Quest items cannot be stored.'          # (h) el texto
    if a is None:
        x = bol[k]
        if _tope(c, x) > 1:
            for j in sorted(ab):
                y = b['items'][j]
                if y and y['item'] == x['item'] and not y.get('vence') and y['cant'] < _tope(c, y):
                    _soltar(c, bol, k, b['items'], j)
                    if not bol[k]:
                        return True, ''
        libre = next((j for j in sorted(ab) if b['items'][j] is None), None)
        if libre is None:
            return False, 'The storehouse is full.'            # (h) el texto
        b['items'][libre], bol[k] = bol[k], None
        return True, ''
    if a not in ab:
        return False, c.s(869, defecto='The warehouse has not been opened yet.')
    _soltar(c, bol, k, b['items'], a)
    return True, ''


def sacar(c, p, j, a=None):
    """Deposito j -> mochila a (None = donde entre)."""
    bol, b = p['bolsa'], de(p)
    if not (0 <= j < CASILLAS) or not b['items'][j]:
        return False, ''
    if a is None:
        if not _items.colocar(c, p, dict(b['items'][j])):
            return False, 'Your backpack is full.'
        b['items'][j] = None
        return True, ''
    if not (0 <= a < len(bol)):
        return False, ''
    _soltar(c, b['items'], j, bol, a)
    return True, ''


def mover(c, p, i, j, n=None):
    """Dentro del deposito (op 47 sub 14; sub 15 parte n de la pila a una casilla vacia)."""
    b, ab = de(p), abiertas(p)
    if i not in ab or j not in ab or i == j or not b['items'][i]:
        return False, ''
    x = b['items'][i]
    if n and 0 < n < x['cant']:
        if b['items'][j] is not None:
            return False, ''
        b['items'][j] = dict(x, cant=n)
        x['cant'] -= n
        return True, ''
    _soltar(c, b['items'], i, b['items'], j)
    return True, ''


def tirar(p, j):
    b = de(p)
    if 0 <= j < CASILLAS and b['items'][j]:
        b['items'][j] = None
        return True
    return False


def oro(p, n):
    """n > 0 guarda, n < 0 saca (tope 2.000.000.000 como getmoney)."""
    b = de(p)
    n = int(n)
    if n > 0:
        n = min(n, int(p.get('oro') or 0), 2_000_000_000 - int(b['oro']))
    else:
        n = -min(-n, int(b['oro']))
    if not n:
        return False
    p['oro'] = int(p.get('oro') or 0) - n
    b['oro'] = int(b['oro']) + n
    return True
