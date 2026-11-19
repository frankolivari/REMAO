"""Los emotes (emotion.l, ventanas 3001 chica / 3011 grande). Ver docs/re/notas_oro_pd_emotes.md.

- 12 gratis (0..11: Help, Thanks, ...) y los comprados con las tarjetas 表情卡 (動態資料1 = i 0..52 -> emote 12+i;
  el set de S->C 93). FREE_EMOT_NUM 12, MAX_EMOT_NUM 100.
- e < 34: icono 4012+T[e] (othericon.xml: emot/emNNN), dibujo 512+T[e] (emNNN_k sobre la cabeza, NNN = T+12),
  nombre string 1512+T[e], sonido g/b(T+17).ogg segun el genero (opcion EmotSound).
- e >= 34 (las tarjetas de Mao Gu): icono 動態資料3 (4046.. = emot/phiz/001..), dibujo 動態資料2 (549.. = phiz NNN),
  nombre 動態資料4; sin sonido.
- Usar: C->S 22 sub 1 a=e -> S->C 26 [charId][e] a todo el mapa (el cliente no tiene cooldown).
- Barra rapida: 10 casillas (57101..57110), C->S 22 sub 6 a=(slot<<16)|e (0xFFFF borra); S->C 30 tipo 6 la repone.
"""
import json

GRATIS = 12
MAXIMO = 100
CASILLAS = 10
# la tabla de 0x894660: e -> T (icono 4012+T, dibujo 512+T, string 1512+T, sonido T+17)
T = [0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 20, 22, 8, 9, 10, 13, 14, 15, 16, 17, 18, 19, 21, 23, 24, 25, 26, 27, 28, 29,
     30, 31, 32, 33]


def _cartas(c):
    """i (動態資料1) -> (dibujo, icono, string) de las tarjetas 表情卡."""
    def f():
        d = {}
        for r in c.q("select id, datos from items where categoria='表情卡'"):
            if c.oculto('items', r['id']):
                continue
            try:
                j = json.loads(r['datos'] or '{}')
                d.setdefault(int(j.get('動態資料1')), (int(j.get('動態資料2')), int(j.get('動態資料3')), int(j.get('動態資料4'))))
            except (TypeError, ValueError):
                pass
        return d
    return c._c(('emote_cartas', c.al2()), f)


def info(c, e):
    """{e, icono, em | ph, nombre, sonido} del emote e, o None si no existe."""
    e = int(e)
    if 0 <= e < len(T):
        t = T[e]
        return {'e': e, 'icono': 4012 + t, 'em': 12 + t, 'nombre': c.s(1512 + t), 'sonido': t + 17}
    x = _cartas(c).get(e - GRATIS)
    if not x:
        return None
    dib, ico, st = x
    r = {'e': e, 'icono': ico, 'nombre': c.s(st)}
    if dib >= 549:
        r['ph'] = dib - 548              # shape/emot/phiz/NNN_k
    else:
        r['em'] = dib - 500
    return r


def comprados(p):
    return sorted({int(i) for i in p.get('emotes') or [] if 0 <= int(i) < MAXIMO})


def tiene(p, e):
    e = int(e)
    return 0 <= e < GRATIS or (e - GRATIS) in comprados(p)


def barra(p):
    b = list(p.get('emote_barra') or [])
    return (b + [-1] * CASILLAS)[:CASILLAS]


def vista(c, p):
    """'emotes': la lista de la ventana grande (los 12 gratis + los comprados), la barra (S->C 30 tipo 6) y el
    genero para el sonido."""
    lista = [info(c, e) for e in range(GRATIS)] + [info(c, GRATIS + i) for i in comprados(p)]
    return {'t': 'emotes', 'lista': [x for x in lista if x], 'barra': barra(p), 'genero': p.get('genero', 'b')}


def aprender(c, p, i):
    """Usar una tarjeta 表情卡 (動態資料1 = i): 920 si ya lo tiene, 921 si lo suma (y S->C 93)."""
    i = int(i)
    if not (0 <= i < MAXIMO) or not info(c, GRATIS + i):
        return False, 'That emoticon does not exist.'
    if i in comprados(p):
        return False, c.s(920)
    p['emotes'] = comprados(p) + [i]
    return True, c.s(921)


def usar(s, e):
    """C->S 22 sub 1: el emote sobre la cabeza, a todo el mapa (S->C 26)."""
    e = int(e)
    if not s.j or s.j.muerto or not tiene(s.p, e):
        return
    x = info(s.c, e)
    if not x:
        return
    m = {'t': 'emote', 'id': s.j.id, 'e': e, 'genero': s.p.get('genero', 'b')}
    if 'ph' in x:
        m['ph'] = x['ph']
    else:
        m['n'] = x['em']
        if e < len(T):
            m['sonido'] = x['sonido']
    s.j.mapa.difundir(m)


def poner(p, k, e):
    """C->S 22 sub 6: la casilla k de la barra (e = -1 / 0xFFFF la borra)."""
    k = int(k)
    if not (0 <= k < CASILLAS):
        return False
    e = int(e)
    if e < 0 or e == 0xFFFF:
        e = -1
    elif not tiene(p, e):
        return False
    b = barra(p)
    b[k] = e
    p['emote_barra'] = b
    return True
