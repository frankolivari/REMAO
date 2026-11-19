"""El deposito del gremio (Guild Warehouse, string 685; el propio es 684 "Private warehouse").

Lo que dice el cliente:
- msg 5449: "When the guild reaches level 3, you can start to use the guild warehouse".
- las habilidades 6013 / 6014 "[Community] Bank Expansion I / II": +5 / +10 casillas.
- string 682 "%s is using the guild warehouse.": lo usa uno a la vez.
- la ventana 579 (Bulletin) tiene las columnas de permisos "Bank" (596, bit 1: retirar objetos) y "Silver" (597, bit 2:
  retirar plata) por rango: guardar puede cualquiera, sacar segun esos bits.
- strings 2691 / 2692: el registro "Receive [%s]x%d from Guild Bank" / "Deposit [%s]x%d to the guild bank".
La opcion "Open Guild Bank" (msg 5102) del guardian del deposito esta comentada en los guiones: aca se abre desde el
mismo deposito del NPC, con una pestana (la ventana tiene los dos titulos 684 / 685).
Lo que no dice (h, REGLAS): cuantas casillas tiene de base (gremio_almacen_base) y el nivel (gremio_almacen_nivel).
"""
import time

import banco as _banco
import gremio as _gremio

LOG_MAX = 200


def _regla(c, k, defecto):
    v = c.regla(k)
    return defecto if v is None else int(v)


def datos(g):
    b = g.setdefault('almacen', {})
    b.setdefault('items', [None] * _banco.CASILLAS)
    if len(b['items']) < _banco.CASILLAS:
        b['items'] += [None] * (_banco.CASILLAS - len(b['items']))
    b.setdefault('oro', 0)
    b.setdefault('log', [])
    return b


def casillas(c, g):
    sk = g.get('skills') or {}
    extra = 10 if int(sk.get('6013', 0)) >= 2 else 5 if int(sk.get('6013', 0)) >= 1 else 0
    return min(_banco.CASILLAS, _regla(c, 'gremio_almacen_base', 20) + extra)


def disponible(s):
    """(ok, motivo): el gremio del jugador tiene deposito."""
    g = _gremio.de(s)
    if not g:
        return False, s.c.s(665, defecto='You are not in a guild.')
    if int(g.get('nivel', 1)) < _regla(s.c, 'gremio_almacen_nivel', 3):
        return False, 'The guild warehouse opens when the guild reaches level 3.'
    return True, ''


def _en_uso(s):
    if getattr(s.mundo, 'almacen_en_uso', None) is None:
        s.mundo.almacen_en_uso = {}
    return s.mundo.almacen_en_uso


def tomar(s):
    """El deposito del gremio es de uno a la vez (682). (ok, motivo)."""
    ok, msg = disponible(s)
    if not ok:
        return ok, msg
    g = _gremio.de(s)
    uso = _en_uso(s)
    otro = uso.get(g['id'])
    if otro is not None and otro is not s and getattr(otro, 'banco_modo', None) == 'gremio' and getattr(otro, 'p', None):
        return False, s.c.s(682, otro.p.get('nombre', '?'), defecto=f"{otro.p.get('nombre', '?')} is using the guild warehouse.")
    uso[g['id']] = s
    return True, ''


def soltar(s):
    uso = getattr(s.mundo, 'almacen_en_uso', None) or {}
    for gid, x in list(uso.items()):
        if x is s:
            del uso[gid]


class _Proxy(dict):
    """Lo que banco.py espera de un personaje, con el deposito del gremio en vez del propio."""


def proxy(s, g):
    pr = _Proxy(s.p)                                 # copia superficial: la mochila es la misma lista
    pr['banco'] = datos(g)
    pr['_abiertas'] = set(range(casillas(s.c, g)))
    return pr


def vista(s):
    g = _gremio.de(s)
    c = s.c
    b = datos(g)
    n = casillas(c, g)

    def uno(k, x):
        if k >= n:
            return {'cerrada': 1 + min(4, max(0, (k - _banco.BASE) // _banco.TRAMO))}
        if not x:
            return None
        from items import info
        i = dict(info(c, x['item']) or {'id': x['item'], 'nombre': f"Item {x['item']}", 'icono': 0}, cant=x['cant'])
        for kk in ('vence', 'cargas'):
            if x.get(kk) is not None:
                i[kk] = x[kk]
        return i
    r = _gremio.rango_de(g, s.p['id'])
    return {'t': 'banco', 'modo': 'gremio', 'titulo': c.s(685, defecto='Guild Warehouse'), 'gremio_nombre': g['nombre'],
            'items': [uno(k, x) for k, x in enumerate(b['items'])], 'oro': b['oro'], 'abiertas': n,
            'puede_items': _gremio.puede(g, s.p['id'], _gremio.RETIRAR_ITEM) or r == _gremio.PRESIDENTE,
            'puede_oro': _gremio.puede(g, s.p['id'], _gremio.RETIRAR_ORO) or r == _gremio.PRESIDENTE,
            'log': b['log'][-60:], 'pestanas': True}


def anotar(s, g, accion, item=None, cant=0):
    b = datos(g)
    nombre = ''
    if item:
        it = s.c.item(item) or {}
        nombre = it.get('nombre') or f'Item {item}'
    b['log'].append({'t': int(time.time()), 'quien': s.p['nombre'], 'accion': accion, 'item': nombre, 'cant': int(cant)})
    del b['log'][:-LOG_MAX]


def operar(s, a, num):
    """Las mismas acciones que el deposito propio, sobre el del gremio. (ok, mensaje)."""
    g = _gremio.de(s)
    if not g:
        return False, ''
    pr = proxy(s, g)
    c = s.c
    b = pr['banco']
    pid = s.p['id']
    presidente = _gremio.rango_de(g, pid) == _gremio.PRESIDENTE
    antes = [dict(x) if x else None for x in b['items']]
    if a == 'guardar':
        k = num('k')
        x = s.p['bolsa'][k] if k is not None and 0 <= k < len(s.p['bolsa']) else None
        it = c.item(x['item']) if x else None
        if x and (x.get('intransferible') or (it or {}).get('intransferible')):
            return False, 'Bound items cannot go into the guild warehouse.'
        ok, msg = _banco.guardar(c, pr, k, num('a'))
        if ok and x:
            anotar(s, g, 'guardo', x['item'], x['cant'])
    elif a == 'sacar':
        if not (presidente or _gremio.puede(g, pid, _gremio.RETIRAR_ITEM)):
            return False, 'Your guild rank cannot take items out of the guild warehouse.'
        j = num('b')
        x = b['items'][j] if j is not None and 0 <= j < len(b['items']) else None
        ok, msg = _banco.sacar(c, pr, j, num('a'))
        if ok and x:
            anotar(s, g, 'saco', x['item'], x['cant'])
    elif a == 'mover':
        ok, msg = _banco.mover(c, pr, num('de'), num('a'), num('n'))
    elif a == 'tirar':
        if not presidente:
            return False, 'Only the guild president can destroy items in the guild warehouse.'
        j = num('b')
        x = b['items'][j] if j is not None and 0 <= j < len(b['items']) else None
        ok, msg = _banco.tirar(pr, j), ''
        if ok and x:
            anotar(s, g, 'tiro', x['item'], x['cant'])
    elif a == 'oro':
        n = num('n') or 0
        if n < 0 and not (presidente or _gremio.puede(g, pid, _gremio.RETIRAR_ORO)):
            return False, 'Your guild rank cannot take silver out of the guild warehouse.'
        antes_oro = b['oro']
        ok, msg = _banco.oro(pr, n), ''
        if ok:
            s.p['oro'] = pr['oro']
            anotar(s, g, 'oro_mas' if b['oro'] > antes_oro else 'oro_menos', None, abs(b['oro'] - antes_oro))
    else:
        return False, ''
    if ok:
        _gremio._mundo_gremios(s).guardar(g)
    elif b['items'] != antes:
        b['items'][:] = antes
    return ok, msg
