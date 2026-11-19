"""La herencia de refuerzo (強化繼承): pasar el +N de un equipo a otro. La ventana 71830 "Equipment enhancement
inheritance" (wnd: 71842 la carta, 71845 el equipo destino, 71843 el auxiliar, 71844 el equipo original, 71840 Inherit,
71841 cerrar); la abre la accion de NPC 131 EVENT_ACT_OPEN_REINFORCEMENT_INHERIT del "Enhanced Inheritance Merchant".

Del cliente (strings 3978-3989, msg 80833-80836, 71850 y las descripciones de los objetos):
  - "inheriting the enhancement level of the original equipment to the new equipment"; solo el +N: los verdes y las
    gemas no cambian (80836); el original queda en +0 pase lo que pase (80835);
  - el original tiene que tener +3 o mas (3979); los dos tienen que poder reforzarse (3978); el 物品等級 de los dos no
    puede diferir en mas de 20 (3980, 71850);
  - la carta (強化繼承書) dice la probabilidad de herencia perfecta y cuantos niveles puede bajar si falla: Junior
    10 % 5-15 / 4-12 / 3-9, Intermediate 10 % 3-7 / 2-6 / 1-5, Rare 50 % 1-5 / 1-3; el auxiliar (強化繼承輔助道具) suma
    +10 / +20 / +30 % (動態資料1 101 / 102 / 103);
  - "Strengthening inheritance is successful, strengthening level %s" (3982) / "... failed, the enhancement level is
    reduced to %s" (3983); la confirmacion 3986 + 3987 (probabilidad) + 3988 (cuanto puede bajar).
Lo que las cartas no dicen (Advanced, Special, Secretly Transmitted, Taboo) va como regla (h) en herencia_libros.
"""
import random

import items as _items
import refuerzo as _ref

# 動態資料1 de la carta -> [probabilidad perfecta %, baja minima, baja maxima]
LIBROS = {
    1: [10, 5, 15], 2: [10, 4, 12], 3: [10, 3, 9],          # Junior (sus descripciones)
    4: [10, 3, 7], 5: [10, 2, 6], 6: [10, 1, 5],            # Intermediate (sus descripciones)
    51: [50, 1, 5], 52: [50, 1, 3],                         # Rare (sus descripciones)
    # (h) sin descripcion: siguiendo la escala
    7: [15, 1, 4], 8: [15, 1, 3], 57: [15, 1, 3], 9: [15, 1, 2],     # Advanced
    10: [25, 1, 3], 11: [25, 1, 2], 12: [25, 0, 1],                  # Special
    53: [70, 1, 2], 54: [70, 0, 1],                                  # Secretly Transmitted
    55: [100, 0, 0], 56: [100, 0, 0],                                # Taboo
}
AUX = {101: 10, 102: 20, 103: 30, 1: 10, 2: 20, 3: 30}
REGLAS = {'herencia_libros': {str(k): v for k, v in LIBROS.items()}, 'herencia_aux': {str(k): v for k, v in AUX.items()},
          'herencia_dif_nivel': 20, 'herencia_min': 3}


def _r(c, k):
    v = c.regla(k)
    return REGLAS[k] if v is None else v


def _cosa(s, d):
    """Lo de una casilla: {cont: 'bolsa', k} o {cont: 'equipo', r} -> (objeto, donde) o (None, None)."""
    return _ref._destino(s, d)


def _libro(c, x):
    it = c.item(x['item']) if x else None
    if not it or it.get('categoria') != '強化繼承書':
        return None
    v = _r(c, 'herencia_libros').get(str(_items._n(_items.datos(it).get('動態資料1'))))
    return v


def _aux(c, x):
    it = c.item(x['item']) if x else None
    if not it or it.get('categoria') != '強化繼承輔助道具':
        return None
    return _r(c, 'herencia_aux').get(str(_items._n(_items.datos(it).get('動態資料1'))))


def revisar(s, m):
    """(ok, texto, datos): las validaciones del cliente y la confirmacion 3986-3988."""
    c = s.c
    libro, _ = _cosa(s, m.get('libro'))
    aux, _ = _cosa(s, m.get('aux')) if m.get('aux') else (None, None)
    ori, _ = _cosa(s, m.get('origen'))
    dst, _ = _cosa(s, m.get('destino'))
    if not libro or not ori or not dst:
        return False, 'Put the inheritance letter and both pieces of equipment in their squares.', None
    v = _libro(c, libro)
    if v is None:
        return False, c.s(3984, defecto='This item is not an inheritance letter'), None
    extra = 0
    if aux is not None:
        extra = _aux(c, aux)
        if extra is None:
            return False, c.s(3985, defecto='This item is not an auxiliary inheritance item'), None
    if ori is dst or not _ref.reforzable(c, ori) or not _ref.reforzable(c, dst):
        return False, c.s(3978, defecto='This item cannot be enhanced and inherited'), None
    if _ref.nivel(ori) < int(_r(c, 'herencia_min')):
        return False, c.s(3979, defecto='Only equipment with an enhancement level of +3 (inclusive) or above can be used as inherited equipment.'), None
    na, nb = _items._n((c.item(ori['item']) or {}).get('nivel')), _items._n((c.item(dst['item']) or {}).get('nivel'))
    if abs(na - nb) > int(_r(c, 'herencia_dif_nivel')):
        return False, c.s(3980, defecto='The level difference between enhanced items cannot exceed 20 levels.'), None
    pct = min(100, int(v[0]) + int(extra))
    L = _ref.nivel(ori)
    nombre = (c.item(dst['item']) or {}).get('nombre', '')
    texto = (c.s(3986, '+' + str(L) + ' ', nombre, defecto='Are you sure you want to inherit the enhancement level to [%s%s]?\n')
             + c.s(3987, pct, defecto='Success probability of perfect inheritance: %d\n')
             + c.s(3988, int(v[1]), int(v[2]), defecto='Possible regression series:%d-%d\n'))
    return True, texto, {'pct': pct, 'baja': (int(v[1]), int(v[2])), 'L': L}


def heredar(s, m):
    c, p = s.c, s.p
    ok, texto, d = revisar(s, m)
    if not ok:
        return s.aviso(texto, 'malo')
    libro, (_, kl) = _cosa(s, m.get('libro'))
    aux, daux = _cosa(s, m.get('aux')) if m.get('aux') else (None, None)
    ori, _ = _cosa(s, m.get('origen'))
    dst, _ = _cosa(s, m.get('destino'))
    for x, donde in ((libro, ('bolsa', kl)), (aux, daux)):
        if x is None:
            continue
        x['cant'] -= 1
        if x['cant'] <= 0 and donde and donde[0] == 'bolsa':
            p['bolsa'][donde[1]] = None
    L = d['L']
    if random.random() * 100 < d['pct']:
        nuevo = L
        s.aviso(c.s(3982, nuevo, defecto='Strengthening inheritance is successful, strengthening level %s'), 'sistema')
    else:
        nuevo = max(0, L - random.randint(*d['baja']))
        s.aviso(c.s(3983, nuevo, defecto='Enhancement inheritance failed, the enhancement level is reduced to %s'), 'malo')
    ori['ref'] = 0                                 # "the enhancement level of the original equipment will be reset to zero"
    dst['ref'] = nuevo
    if s.j is not None:
        s.j.recalcular()
        s.j.yo()
    s.guardar()
    s.mandar(_items.vista(c, p))
    s.mandar({'t': 'herencia', 'hecho': True, 'nivel': nuevo, 'perfecta': nuevo == L})
