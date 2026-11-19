"""La durabilidad (耐久) y la reparacion (ventana 2900). Ver docs/re/notas_boda_durabilidad.md §2 y notas_reforzar.md.

Del cliente:
  - maximo = max(0, base + delta), base = 耐久 de item.xml (stats 'durabilidad') + el verde de tipo 43, solo si la base
    no es 0 (FUN_004978d0 / FUN_00497a30); el objeto lleva la actual (+0x2c) y el delta (+0x2e).
  - el tooltip 2269 "Durability %d /" max (verde si pasa la base, rojo si queda abajo; toda la linea roja con 0);
  - el icono puesto se tiñe de rojo con 0 y de amarillo con actual*100/max <= 9;
  - una pieza rota (actual 0) no cuenta para el set;
  - la reparacion: coste = max(1, trunc((max - actual) / base * precio * 0.1)) (0x635f93), C->S 0x3B una / 0x3C todo
    lo puesto; la accion de NPC 28 la abre (修理費用 = 1: gratis).
Lo decide el servidor original y no se conoce (reglas (h)): cuanto se gasta al pegar, al recibir y al morir
(3326 "Cupid's Guardian" la evita), el umbral del aviso 916 y si una pieza rota deja de dar stats.
"""
import random

REGLAS = {
    'dur_arma_cada': 25,        # (h) -1 al arma cada N golpes dados
    'dur_armadura_cada': 25,    # (h) -1 a una pieza de armadura al azar cada N golpes recibidos
    'dur_muerte_pct': 10,       # (h) % del maximo que pierde cada pieza al morir
    'dur_aviso_pct': 10,        # (h) el umbral del aviso 916
    'dur_rota_sin_stats': 1,    # (h) con 0 la pieza no da stats
}
ARMADURA = ('cabeza', 'cuerpo', 'manos', 'pies', 'espalda', 'mano_izq', 'accesorio1', 'accesorio2')
DESCUENTO = {0: 50, 1: 30, 2: 10}   # radio 59001..59003 (el cliente manda 50 / 30 / 10)


def _r(c, k):
    try:
        v = c.regla(k)
    except Exception:
        v = None
    return REGLAS[k] if v is None else v


def base(c, e):
    it = c.item(e['item']) if e and e.get('item') else None
    return int(((it or {}).get('stats') or {}).get('durabilidad') or 0)


def maxima(c, e):
    b = base(c, e)
    if not b:
        return 0
    extra = sum(int(v) for t, v in (e.get('verdes') or []) if int(t) == 43)
    return max(0, b + extra + int(e.get('dur_delta') or 0))


def actual(c, e):
    m = maxima(c, e)
    v = e.get('dur')
    return m if v is None else max(0, min(m, int(v)))


def rota(c, e):
    return maxima(c, e) > 0 and actual(c, e) <= 0


def vista(c, e):
    """Para el tooltip y el tinte del icono."""
    m = maxima(c, e)
    if not m and not base(c, e):
        return None
    return {'act': actual(c, e), 'max': m, 'base': base(c, e)}


def gastar(s, ranura, n=1):
    """Resta n a la pieza de esa casilla; avisa 916 al cruzar el umbral y 917 al romperse."""
    c, p = s.c, s.p
    e = (p.get('equipo') or {}).get(ranura)
    if not e or not maxima(c, e):
        return False
    m, antes = maxima(c, e), actual(c, e)
    if antes <= 0:
        return False
    e['dur'] = max(0, antes - n)
    nombre = (c.item(e['item']) or {}).get('nombre', '')
    um = _r(c, 'dur_aviso_pct')
    if e['dur'] <= 0:
        s.aviso(c.s(917, nombre), 'malo')
        return True
    if antes * 100 > m * um >= e['dur'] * 100:
        s.aviso(c.s(916, nombre, um), 'malo')
    return False


def _cambio(s, rompio):
    import items as _items
    import character as _pj
    s.mandar(_items.vista(s.c, s.p))
    if rompio and s.j is not None:
        s.j.recalcular()
        s.mandar({'t': 'ficha', **_pj.ficha(s.c, s.p, s.j.d)})


def al_pegar(s):
    c = s.c
    s._dur_golpes = getattr(s, '_dur_golpes', 0) + 1
    cada = _r(c, 'dur_arma_cada')
    if cada and s._dur_golpes % cada == 0:
        _cambio(s, gastar(s, 'mano_der'))


def al_recibir(s):
    c = s.c
    s._dur_recibidos = getattr(s, '_dur_recibidos', 0) + 1
    cada = _r(c, 'dur_armadura_cada')
    if not cada or s._dur_recibidos % cada:
        return
    eq = s.p.get('equipo') or {}
    cand = [r for r in ARMADURA if eq.get(r) and actual(c, eq[r]) > 0]
    if cand:
        _cambio(s, gastar(s, random.choice(cand)))


def al_morir(s):
    """(h) -dur_muerte_pct % del maximo a cada pieza, salvo con el buff de 3326 (Cupid's Guardian)."""
    c, p = s.c, s.p
    pct = _r(c, 'dur_muerte_pct')
    if not pct or _guardian(c, p):
        return
    if s.j is not None and s.j.mapa.id in (155, 65, 447, 448, 64, 66, 67, 68, 69, 154):  # 不懲罰: Green Vine Ruins (57627), los campos de batalla (mapas.datos)
        return
    import gremio_skills as _gsk
    if _gsk.seguro(s):                           # Group Insurance del gremio
        s.aviso('Guild skill Group Insurance: no death penalty this time.', 'sistema')
        return
    rompio = False
    for r, e in (p.get('equipo') or {}).items():
        m = maxima(c, e) if e else 0
        if m:
            rompio = gastar(s, r, max(1, m * pct // 100)) or rompio
    _cambio(s, rompio)


def _guardian(c, p):
    import time
    for b in p.get('buffs') or []:
        if b.get('hasta', 0) > time.time():
            d = c.hechizo_datos(b['hz']) or {}
            if 'durability penalty' in (d.get('desc') or '').lower() or 'durability penalty' in (d.get('name') or '').lower():
                return True
    return False


# ---------------------------------------------------------------- reparacion
def coste(c, e, gratis=False):
    m, a, b = maxima(c, e), actual(c, e), base(c, e)
    if not b or a >= m:
        return 0
    if gratis:
        return 0
    precio = int((c.item(e['item']) or {}).get('precio') or 0)
    return max(1, int((m - a) / b * precio * 0.10000000149011612))


def lista(s):
    """Las que tienen actual < max: la mochila y lo puesto (FUN_00635c90)."""
    c, p = s.c, s.p
    gratis = bool(getattr(s, 'reparar_gratis', False))
    out = []
    for r, e in (p.get('equipo') or {}).items():
        if e and maxima(c, e) and actual(c, e) < maxima(c, e):
            out.append({'donde': 'equipo', 'k': r, 'icono': (c.item(e['item']) or {}).get('icono', 0),
                        'nombre': (c.item(e['item']) or {}).get('nombre', ''), 'act': actual(c, e), 'max': maxima(c, e),
                        'coste': coste(c, e, gratis)})
    for k, x in enumerate(p['bolsa']):
        if x and maxima(c, x) and actual(c, x) < maxima(c, x):
            out.append({'donde': 'bolsa', 'k': k, 'icono': (c.item(x['item']) or {}).get('icono', 0),
                        'nombre': (c.item(x['item']) or {}).get('nombre', ''), 'act': actual(c, x), 'max': maxima(c, x),
                        'coste': coste(c, x, gratis)})
    return out


def abrir(s, gratis=False):
    """Accion de NPC 28 (EVENT_ACT_OPEN_REPAIR; 修理費用 = 1: gratis): S->C op 80."""
    s.reparar_abierto = True
    s.reparar_gratis = bool(gratis)
    mandar(s)


def mandar(s):
    s.mandar({'t': 'reparar', 'lista': lista(s), 'oro': int(s.p.get('oro') or 0), 'gratis': bool(getattr(s, 'reparar_gratis', False))})


def reparar(s, cuales, ventana=True):
    """C->S 0x3B (una: [donde, k]) / 0x3C (todo lo puesto). Cobra la suma; sin plata no repara nada (h)."""
    c, p = s.c, s.p
    if not getattr(s, 'reparar_abierto', False):
        return
    gratis = bool(getattr(s, 'reparar_gratis', False))
    objs = []
    for donde, k in cuales:
        e = (p.get('equipo') or {}).get(k) if donde == 'equipo' else (p['bolsa'][int(k)] if 0 <= int(k) < len(p['bolsa']) else None)
        if e and maxima(c, e) and actual(c, e) < maxima(c, e):
            objs.append(e)
    if not objs:
        return s.aviso('There is nothing to repair.', 'malo')
    total = sum(coste(c, e, gratis) for e in objs)
    if int(p.get('oro') or 0) < total:
        return s.aviso(c.s(379, defecto='Not enough money'), 'malo')
    p['oro'] = int(p['oro']) - total
    for e in objs:
        e['dur'] = maxima(c, e)
    s.aviso(f'Repaired ({total} silver).' if total else 'Repaired.', 'sistema')
    _cambio(s, True)
    if ventana:
        mandar(s)


def todo_puesto(s):
    return [('equipo', r) for r, e in (s.p.get('equipo') or {}).items() if e]


import content as _contenido
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)


# ---------------------------------------------------------------- los Mender (使用公式 21, modo de cursor: sobre el equipo)
def mender(s, kp, destino):
    """Stellar Mender / 7★..9★ Mender: "Repair the durability and upper limit of durability" del objeto elegido.
    El 7★ dice "Equipment with item level below level 79" (物品等級 70): sirve hasta 物品等級 del mender + 9."""
    import items as _items
    import refuerzo as _ref
    c, p = s.c, s.p
    try:
        kp = int(kp)
    except (TypeError, ValueError):
        return
    x = p['bolsa'][kp] if 0 <= kp < len(p['bolsa']) else None
    it = c.item(x['item']) if x else None
    if not it or _items.datos(it).get('使用公式') != '21':
        return
    obj, _ = _ref._destino(s, destino)
    if not obj or not maxima(c, obj) and not base(c, obj):
        return s.aviso('That item has no durability.', 'malo')
    tope = int(_items.datos(it).get('物品等級') or 0) + 9
    nivel_obj = int((c.item(obj['item']) or {}).get('nivel') or 0)
    if tope < 300 and nivel_obj > tope:
        return s.aviso(f'This mender works on equipment up to item level {tope}.', 'malo')
    if int(obj.get('dur_delta') or 0) >= 0 and actual(c, obj) >= maxima(c, obj):
        return s.aviso('That item is already fully repaired.', 'sistema')
    if int(obj.get('dur_delta') or 0) < 0:
        obj['dur_delta'] = 0                  # el tope vuelve al de base (+ verdes)
    obj['dur'] = maxima(c, obj)
    x['cant'] -= 1
    if x['cant'] <= 0:
        p['bolsa'][kp] = None
    _cambio(s, True)
    s.aviso(f"{(c.item(obj['item']) or {}).get('nombre', '')}: durability {obj['dur']} / {maxima(c, obj)}.", 'sistema')
