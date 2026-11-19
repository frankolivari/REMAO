"""El refuerzo (+N) del equipo con los 強化道具 ("N★ Pestle", "LvN Strengthened Golden Hammer"). Ver
docs/re/notas_reforzar.md.

- Se usa la piedra y se elige el equipo (modo de cursor 14): C->S 0x151 [destino] pide la tasa, S->C 401 [mostrar][nivel]
  [tasa][costo] la muestra en 23600 (736 si el nivel es < 10 o 25, 3814 con el costo si no) y OK manda C->S 0x2E.
- Se refuerzan las categorias 2-17, 25 y 52-56 (FUN_00497a80). Las piedras normales (物品等級 = 10 N) sirven para equipo de
  nivel <= 10 N + 9 (sus descripciones; si no, 2166) y llegan a +10; Stellar / Celestial / Ethereal Pestle van de +10 a
  +15, +15 a +20 y +20 a +25 (3833 si no se llega); Luxe Pestle no dice limite de nivel.
- Resultado: 1613 / 1614, 2519 si no se puede mas, anuncios 3431-3434 de +7 a +10. Segun la descripcion de los martillos
  (3866) desde el 4.o refuerzo puede fallar y el equipo que falla desaparece.
- El +N sube los stats con la formula del tooltip del cliente (FUN_0060ca20), con L = +N e ilv = 物品等級,
  f = (L - 1)^2 x ilv / 100 + L: armadura HP += trunc(f) x 3 + L^2 x ilv^2 / 500 (y si L > 10 靈敏 += L x ilv / 4);
  arma g = f x (ilv + 100) / 100 x 3: 魔攻 += g, ataque y variacion += max(g, L); montura con 0.08 y velocidad += 2 L.

Lo que el cliente NO tiene y esta en el servidor original: la tasa de exito desde +4 y el costo desde +10. Aca son las
reglas refuerzo_prob (h: la misma curva que el cliente usa para engarzar gemas, 100 100 100 90 80 70 60 50 40 30 20) y
refuerzo_costo (h: 0).
"""
import math
import random

ARMADURA = {'頭飾', '衣服', '手套', '鞋子', '飾品', '背包', '披風', '盾', '法器'}
ARMA = {'劍', '匕首', '斧', '錘', '槍', '杖', '弓箭', '彈弓', '拳套', '大劍', '大斧', '大鎚'}
MONTURA = {'座騎'}
REFORZABLE = ARMADURA | ARMA | MONTURA
# las piedras sin limite de nivel (物品等級 300): (desde, hasta) del +N
ESPECIALES = {'Stellar Pestle': (10, 15), 'Celestial Pestle': (15, 20), 'Ethereal Pestle': (20, 25), 'Luxe Pestle': (0, 10)}
MAX_NORMAL = 10
CURVA = [100, 100, 100, 90, 80, 70, 60, 50, 40, 30, 20]


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def es_piedra(c, x):
    it = c.item(x['item']) if x else None
    if not it or (it.get('categoria') or '') != '強化道具':
        return False
    import items as _items
    return _items.datos(it).get('使用公式') != '37'          # 37: martillos de "forjar" piedras, no de refuerzo


def reforzable(c, x):
    it = c.item(x['item']) if x else None
    return bool(it and (it.get('categoria') or '') in REFORZABLE)


def nivel(x):
    return int((x or {}).get('ref') or 0)


def tasa(c, L):
    """La probabilidad (%) de pasar de +L a +L+1 (h salvo las tres primeras, que no fallan)."""
    if L < 3:
        return 100
    v = c.regla('refuerzo_prob')
    try:
        t = [int(float(x)) for x in str('' if v is None else v).split(',') if x.strip()]
    except ValueError:
        t = []
    t = t or CURVA
    return t[min(L, len(t) - 1)]


def costo(c, L):
    return _n(c.regla('refuerzo_costo')) if L >= 10 else 0


def _rango(c, piedra, objetivo):
    """(desde, hasta) del +N que permite la piedra para el objetivo, o un mensaje."""
    import items as _items
    pi, ob = c.item(piedra['item']) or {}, c.item(objetivo['item']) or {}
    base = (pi.get('nombre') or '').strip()
    for nombre, r in ESPECIALES.items():
        if base.endswith(nombre):
            return r
    tope = _n(_items.datos(pi).get('物品等級')) + 9
    if _n(ob.get('nivel')) > tope:
        return c.s(2166, ob.get('nombre', ''))
    return 0, MAX_NORMAL


def chequear(c, piedra, objetivo):
    """(ok, nivel actual, mensaje)."""
    if not reforzable(c, objetivo):
        return False, 0, c.s(823, (c.item(objetivo['item']) or {}).get('nombre', ''))
    r = _rango(c, piedra, objetivo)
    if isinstance(r, str):
        return False, 0, r
    L = nivel(objetivo)
    nom = (c.item(objetivo['item']) or {}).get('nombre', '')
    if L < r[0]:
        return False, L, c.s(3833)
    if L >= r[1]:
        return False, L, c.s(2519, nom)
    return True, L, ''


def _destino(s, d):
    """El objeto destino: {cont: 'bolsa', k} o {cont: 'equipo', r}."""
    if not isinstance(d, dict):
        return None, None
    if d.get('cont') == 'equipo':
        eq = s.p.get('equipo') or {}
        r = str(d.get('r') or '')
        return (eq.get(r), ('equipo', r)) if eq.get(r) else (None, None)
    k = _n(d.get('k'), -1)
    bol = s.p['bolsa']
    return (bol[k], ('bolsa', k)) if 0 <= k < len(bol) and bol[k] else (None, None)


def pedir_tasa(s, kp, destino):
    """C->S 0x151 -> S->C 401."""
    c = s.c
    bol = s.p['bolsa']
    kp = _n(kp, -1)
    piedra = bol[kp] if 0 <= kp < len(bol) else None
    obj, _ = _destino(s, destino)
    if not piedra or not es_piedra(c, piedra) or not obj:
        return s.mandar({'t': 'refuerzo_tasa', 'mostrar': 0})
    ok, L, msg = chequear(c, piedra, obj)
    if not ok:
        s.aviso(msg, 'malo')
        return s.mandar({'t': 'refuerzo_tasa', 'mostrar': 0})
    nom = (c.item(obj['item']) or {}).get('nombre', '')
    t, co = tasa(c, L), costo(c, L)
    texto = c.s(736, nom, L + 1, t) if L + 1 < 10 or L + 1 == 25 else c.s(3814, nom, L + 1, t, co)
    s.mandar({'t': 'refuerzo_tasa', 'mostrar': 1, 'nivel': L + 1, 'tasa': t, 'costo': co, 'texto': texto,
              'k': kp, 'destino': destino})


def reforzar(s, kp, destino):
    """C->S 0x2E: gasta la piedra (y el costo); sale con la tasa o el equipo desaparece (desde +4)."""
    import items as _items
    c, p = s.c, s.p
    bol = p['bolsa']
    kp = _n(kp, -1)
    piedra = bol[kp] if 0 <= kp < len(bol) else None
    obj, donde = _destino(s, destino)
    if not piedra or not es_piedra(c, piedra) or not obj:
        return
    ok, L, msg = chequear(c, piedra, obj)
    if not ok:
        return s.aviso(msg, 'malo')
    co = costo(c, L)
    if co and int(p.get('oro') or 0) < co:
        return s.aviso(c.s(379, defecto='Not enough money'), 'malo')
    p['oro'] = int(p.get('oro') or 0) - co
    piedra['cant'] -= 1
    if piedra['cant'] <= 0:
        bol[kp] = None
    nom = (c.item(obj['item']) or {}).get('nombre', '')
    equipado = donde[0] == 'equipo'
    import pase as _pase
    _pase.evento(s, 'refuerzo')                    # 強化裝備類 (el pase de AL2 TW)
    if random.random() * 100 < tasa(c, L):
        obj['ref'] = L + 1
        s.aviso(c.s(1613, nom), 'sistema')
        if L + 1 in (7, 8, 9, 10):
            texto = (c.s(3431, p['nombre'], nom, '', L + 1) if L + 1 == 7
                     else c.s({8: 3432, 9: 3433, 10: 3434}[L + 1], 'REMAO', p['nombre']))
            for j in s.mundo.jugadores():
                j.sesion.mandar({'t': 'aviso', 'texto': texto, 'tipo': 'sistema'})
    else:
        if equipado:
            (p.get('equipo') or {}).pop(donde[1], None)
        else:
            bol[donde[1]] = None
        s.aviso(c.s(1614, nom), 'malo')
    if equipado:
        s._equipo_cambio()
    else:
        s.mandar(_items.vista(c, p))


def bono(c, x):
    """Los stats que suma el +N (FUN_0060ca20)."""
    L = nivel(x)
    it = c.item(x['item']) if x else None
    if not L or not it:
        return {}
    ilv = _n(it.get('nivel'))
    cat = it.get('categoria') or ''
    f = (L - 1) ** 2 * ilv / 100 + L
    if cat in ARMADURA:
        out = {'hp': int(f) * 3 + L * L * ilv * ilv // 500}
        if L > 10:
            out['agilidad'] = L * ilv // 4
        return out
    if cat in ARMA:
        g = int(f * (ilv + 100) / 100 * 3)
        return {'matk': g, 'atk': max(g, L), 'atk_var': max(g, L)}
    if cat in MONTURA:
        st = it.get('stats') or {}
        a = max(math.floor((st.get('atk', 0) + st.get('atk_var', 0)) / 2 * 0.08) * L * 3, L)
        return {'atk': a, 'atk_var': a, 'matk': max(math.floor(st.get('matk', 0) * 0.08) * L * 3, L), 'vel_mov': 2 * L}
    return {}


import content as _contenido
for _k, _v in {'refuerzo_prob': ','.join(map(str, CURVA)), 'refuerzo_costo': 0}.items():
    _contenido.REGLAS.setdefault(_k, _v)
