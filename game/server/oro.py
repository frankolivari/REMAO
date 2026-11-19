"""El cambio de monedas de oro (Gold coin exchange, ventana 59020, CGoldExchanger). Ver docs/re/notas_oro_pd_emotes.md.

Los vendedores publican plata (la sacan de la mochila al publicar) y los compradores pagan Angel Gold (el AG de la cuenta,
el del item mall). Lo comprado, lo cobrado y lo retirado o vencido va a la boveda (Safe), de donde se saca con un 2 %
de almacenaje. Ventas + boveda: como mucho 10 entre las dos. Una venta dura 24 h.

C->S 84 sub 0x4F, a = accion 1..12 (b, c):
  1 publicar (plata, AG) | 2 mis ventas | 3 boveda (pagina) | 4/5 mercado por plata desc/asc | 6/7 por AG |
  8/9 por relacion | 10 comprar (orden) | 11 retirar mi venta (orden) | 12 sacar de la boveda (entrada)
S->C 348 [tipo][n][total][n x {id, plata, AG, tipo de boveda, dueño, vence}]: tipo 1 mercado (20 por pagina, hasta
20 paginas), 2 boveda, 3 mis ventas. S->C 30 tipo 87 (10,1) compra hecha / (11,1) 3126. El resto de los textos
(3074-3082, 3112/3113, 3116, 3121, 3124, 3125) los manda el servidor.

Boveda: tipo 1 = plata retirada o vencida (3117), tipo 2 con dueño = yo = AG cobrado de una venta (3118), tipo 2 con
otro dueño = plata comprada a ese vendedor (3119).
"""
import math
import time

PLATA_MIN, PLATA_MAX = 100_000, 100_000_000        # 3110
AG_MIN, AG_MAX = 50, 10_000                        # 3111
LIMITE = 10                                        # 3116 / 3121
DURA = 24 * 3600
POR_PAGINA, PAGINAS = 20, 20
ALMACENAJE = 2                                     # % al sacar de la boveda (59031, punto 6)

ESQUEMA = """
create table if not exists oro_ventas(id integer primary key autoincrement, pid integer, usuario text, plata integer,
    ag integer, vence real);
create table if not exists oro_boveda(id integer primary key autoincrement, pid integer, tipo integer, plata integer,
    ag integer, dueno integer, fecha real);
"""
ORDEN = {4: ('plata', 'desc'), 5: ('plata', 'asc'), 6: ('ag', 'desc'), 7: ('ag', 'asc'),
         8: ('plata * 1.0 / max(ag, 1)', 'desc'), 9: ('plata * 1.0 / max(ag, 1)', 'asc')}


def _db(pt):
    if not getattr(pt, '_oro_listo', False):
        with pt._lock:
            pt._db.executescript(ESQUEMA)
        pt._oro_listo = True
    return pt


def vencer(pt, ahora=None):
    """Las ventas de mas de 24 h pasan a la boveda de su dueño como plata retirada (tipo 1)."""
    ahora = ahora or time.time()
    for i, pid, plata in _db(pt)._q('select id, pid, plata from oro_ventas where vence<=?', (ahora,)):
        pt._q('delete from oro_ventas where id=?', (i,))
        pt._q('insert into oro_boveda(pid, tipo, plata, ag, dueno, fecha) values (?,?,?,?,?,?)', (pid, 1, plata, 0, pid, ahora))


def _fila(r, pid):
    i, plata, ag, tb, dueno, vence = r
    return {'id': i, 'plata': plata, 'ag': ag, 'tipo': tb, 'dueno': dueno, 'vence': int(vence or 0), 'mio': dueno == pid}


def cuantos(pt, pid):
    v = _db(pt)._q('select count(*) from oro_ventas where pid=?', (pid,))[0][0]
    b = pt._q('select count(*) from oro_boveda where pid=?', (pid,))[0][0]
    return v, b


def lista(pt, pid, a, pagina=0):
    """S->C 348 para las acciones 2..9."""
    vencer(pt)
    v, b = cuantos(pt, pid)
    libres = max(0, LIMITE - v - b)                # 59125 / 59126: 3123 / 3122
    if a == 2:
        filas = pt._q('select id, plata, ag, 0, pid, vence from oro_ventas where pid=? order by id', (pid,))
        return {'t': 'oro_lista', 'tipo': 3, 'total': len(filas), 'pagina': 0, 'lista': [_fila(r, pid) for r in filas], 'libres': libres}
    if a == 3:
        filas = pt._q('select id, plata, ag, tipo, dueno, fecha from oro_boveda where pid=? order by id', (pid,))
        return {'t': 'oro_lista', 'tipo': 2, 'total': len(filas), 'pagina': 0,
                'lista': [dict(_fila(r, pid), vence=0) for r in filas], 'libres': libres}
    col, dirc = ORDEN.get(a, ORDEN[8])
    pagina = max(0, min(PAGINAS - 1, int(pagina or 0)))
    total = pt._q('select count(*) from oro_ventas')[0][0]
    filas = pt._q(f'select id, plata, ag, 0, pid, vence from oro_ventas order by {col} {dirc}, id limit ? offset ?',
                  (POR_PAGINA, pagina * POR_PAGINA))
    return {'t': 'oro_lista', 'tipo': 1, 'total': min(total, POR_PAGINA * PAGINAS), 'pagina': pagina, 'orden': a,
            'lista': [_fila(r, pid) for r in filas], 'libres': libres}


def _sesion(s, pid):
    for j in s.mundo.jugadores():
        if j.p.get('id') == pid and getattr(j, 'sesion', None):
            return j.sesion
    return None


def publicar(s, plata, ag):
    """Accion 1: publica plata por AG (la plata sale de la mochila y queda retenida)."""
    pt, p, c = _db(s.mundo.partidas), s.p, s.c
    plata, ag = int(plata), int(ag)
    if not PLATA_MIN <= plata <= PLATA_MAX:
        return False, c.s(3110, f'{PLATA_MIN:,}', f'{PLATA_MAX:,}')
    if not AG_MIN <= ag <= AG_MAX:
        return False, c.s(3111, AG_MIN, f'{AG_MAX:,}')
    vencer(pt)
    if sum(cuantos(pt, p['id'])) >= LIMITE:
        return False, c.s(3116)
    if int(p.get('oro') or 0) < plata:
        return False, c.s(3113, f'{plata:,}')
    p['oro'] = int(p.get('oro') or 0) - plata
    pt._q('insert into oro_ventas(pid, usuario, plata, ag, vence) values (?,?,?,?,?)',
          (p['id'], s.usuario, plata, ag, time.time() + DURA))
    return True, None


def comprar(s, orden):
    """Accion 10: paga el AG de la cuenta; la plata va a la boveda del comprador y el AG a la del vendedor."""
    pt, p, c = _db(s.mundo.partidas), s.p, s.c
    vencer(pt)
    r = pt._q('select id, pid, plata, ag from oro_ventas where id=?', (int(orden),))
    if not r:
        return False, c.s(3081)
    i, vend, plata, ag = r[0]
    if vend == p['id']:
        return False, c.s(3124)
    if sum(cuantos(pt, p['id'])) >= LIMITE:
        return False, c.s(3121)
    if pt.sumar_ag(s.usuario, -ag) is None:
        return False, c.s(839, defecto="You don't have enough Angel Gold to purchase.")
    with pt._lock:                                 # que no la compren dos a la vez
        borrada = pt._db.execute('delete from oro_ventas where id=?', (i,)).rowcount
    if not borrada:
        pt.sumar_ag(s.usuario, ag)
        return False, c.s(3081)
    ahora = time.time()
    pt._q('insert into oro_boveda(pid, tipo, plata, ag, dueno, fecha) values (?,?,?,?,?,?)', (p['id'], 2, plata, 0, vend, ahora))
    pt._q('insert into oro_boveda(pid, tipo, plata, ag, dueno, fecha) values (?,?,?,?,?,?)', (vend, 2, 0, ag, vend, ahora))
    o = _sesion(s, vend)
    if o:
        o.aviso(c.s(3112, f'{plata:,}', f'{ag:,}'), 'sistema')
    return True, c.s(3082, f'{ag:,}')


def retirar(s, orden):
    """Accion 11: la venta vuelve como plata retirada (tipo 1) a la boveda."""
    pt, p, c = _db(s.mundo.partidas), s.p, s.c
    r = pt._q('select id, plata from oro_ventas where id=? and pid=?', (int(orden), p['id']))
    if not r:
        return False, c.s(3079)
    with pt._lock:
        borrada = pt._db.execute('delete from oro_ventas where id=?', (r[0][0],)).rowcount
    if not borrada:
        return False, c.s(3079)
    pt._q('insert into oro_boveda(pid, tipo, plata, ag, dueno, fecha) values (?,?,?,?,?,?)',
          (p['id'], 1, r[0][1], 0, p['id'], time.time()))
    return True, c.s(3126)


def sacar(s, entrada):
    """Accion 12: saca una entrada de la boveda pagando el 2 % de almacenaje en la misma moneda (h: lo paga del
    saldo; 3078 / 3080 si no alcanza)."""
    pt, p, c = _db(s.mundo.partidas), s.p, s.c
    r = pt._q('select id, plata, ag from oro_boveda where id=? and pid=?', (int(entrada), p['id']))
    if not r:
        return False, c.s(3079)
    i, plata, ag = r[0]
    if ag:
        fee = math.ceil(ag * ALMACENAJE / 100)
        if pt.ag(s.usuario) + ag < fee:
            return False, c.s(3078, fee)
    else:
        fee = math.ceil(plata * ALMACENAJE / 100)
        if int(p.get('oro') or 0) + plata < fee:
            return False, c.s(3080, f'{fee:,}')
    with pt._lock:
        borrada = pt._db.execute('delete from oro_boveda where id=?', (i,)).rowcount
    if not borrada:
        return False, c.s(3079)
    if ag:
        pt.sumar_ag(s.usuario, ag - fee)
        return True, c.s(3076, f'{ag - fee:,}')
    p['oro'] = int(p.get('oro') or 0) + plata - fee
    return True, f'Received {plata - fee:,} silver (storage fee {fee:,}).'
