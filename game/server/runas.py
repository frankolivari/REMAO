"""Las runas (符石系統, la ventana 62000 "Runestone System" de script/rune.l).

Lo que esta en la data:
- setting/big5/runerule.xml: los 25 tipos (符石名稱 Strength, Birth, Harvest...; su icono 原型介面 71035..71059 =
  shape/item/rune01..25; 1 a 5 habilidades 符石能力種類N / 符石能力數值N, todas de 100).
- Las reglas del investigador (msg 6181-6191, 6201-6202) y de la ventana (string 3529-3576, 3630-3633):
  * una runa sale de SACRIFICAR un equipo reforzado +3 o mas (3529, 3630), que no sea de tiempo (3632) y cuyo nivel
    requerido sea menor que el del personaje (3538); "no siempre sale" (6183, 3530);
  * nivel de la runa = el del equipo redondeado a 20 (6185: 1~20 -> Lv20, 21~40 -> Lv40...);
  * el tipo sale de la clase de equipo (6186-6188: dagas y puños -> Disintegrate, espadas / hachas / mazas / lanzas ->
    Strength, baculos y orbes -> Wisdom, arcos -> Intuition, cabeza -> Self (guerrero, cazador) / Journey (mago,
    sacerdote), cuerpo -> Defense / Protection, pies -> Joy / Possession, manos -> Open / Stasis, capa -> Luck,
    accesorio -> Birth, escudo -> Suppression, montura -> Harvest);
  * la calidad sale del refuerzo (6189): Normal +3~5, Refined +6~8, Perfect +9~10 (3549-3551);
  * "el equipo azul sale mas facil que el blanco; el amarillo sale siempre y puede dar runas raras" (6184);
  * una por nivel y tipo: la mejor reemplaza a la peor (6202); se ponen con clic derecho y el cupo depende del
    nivel de energia runica (6183, 3553), que sube sacrificando trajes (3537): cuerpo 3, pies 1, arma 7, espalda 10,
    otros 2 (6191);
  * la casilla 25 de cada pagina (Fate, 直接傷害) se abre sola cuando estan las otras 24 (3568).
- script/rune.l: 13 paginas (MAX_RUNE_PAGE; una por nivel, Lv20 .. Lv260), 5 x 5 casillas, la lista de las puestas
  ("Runestones in equipment 20/20").
Lo que no esta (h, REGLAS): las probabilidades (runedrop.xml trae 16 tipos con 10 / 40 / 80 / 20 sin decir de que:
aca blanco 10 %, azul 40 %, amarillo 100 % con 20 % de rara), cual es la rara de cada tipo (la de dos habilidades que
empieza con la misma: Strength -> Conquest...), cuanto vale cada habilidad (100 x nivel / 20 x 1 / 1.5 / 2 por
calidad), el cupo (5 + 1 por nivel de energia, tope 20) y la experiencia por nivel de energia.
"""
import random

import content as _contenido

REGLAS = {
    'runa_exito': {'blanco': 10, 'azul': 40, 'amarillo': 100},   # (h) runedrop.xml 10 / 40; 6184 el amarillo siempre
    'runa_rara_pct': 20,                    # (h) con equipo amarillo: chance de la rara (el grupo de 20 de runedrop)
    'runa_mult': [1, 1.5, 2],               # (h) Normal / Refined / Perfect: x el 符石能力數值 y x nivel / 20
    'runa_cupo_base': 5,                    # (h) runas puestas con energia 0 (ALO2: "5 slots at first")
    'runa_cupo_max': 20,                    # la ventana: "Runestones in equipment 20/20"
    'runa_exp_nivel': 20,                   # (h) experiencia de energia para pasar del nivel L al L+1: esto x (L + 1)
    'runa_exp_traje': {'cuerpo': 3, 'pies': 1, 'arma': 7, 'espalda': 10, 'otro': 2},     # msg 6191
}
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)

PAGINAS = 13                                # rune.l MAX_RUNE_PAGE: Lv20 .. Lv260
DESTINO = 13                                # 命運 (直接傷害): la casilla 25, se abre con las otras 24 (3568)
BASICAS = (1, 2, 3, 4, 5, 6, 10, 11, 15, 16, 20, 21, 22, 23, 24, 25)   # las de runedrop.xml
RARA = {1: 7, 24: 8, 23: 9, 6: 12, 22: 14, 11: 17, 16: 18, 21: 19}      # (h) la de dos habilidades del mismo tipo
CALIDAD_STR = (3549, 3550, 3551)            # Lv%d Normal / Refined / Perfect Runestone-%s
OBTENIDA_STR = (3574, 3575, 3576)
# 符石能力種類 -> stat del personaje (los de logros.STATS; 靈敏 / 體質 / 心靈 no tienen equivalente, como alli)
STATS = {'HP最大值': 'hp_max', 'MP最大值': 'mp_max', '物攻': 'atk', '物防': 'def', '魔攻': 'matk', '魔防': 'mdef',
         '精準': 'precision', '格擋': 'bloqueo', '爆擊': 'critico', '火焰抗性': 'res_fuego', '寒冰抗性': 'res_hielo',
         '雷電抗性': 'res_rayo', '暗影抗性': 'res_corrosion', '直接傷害': 'directo'}
ARMAS = {'劍': 1, '大劍': 1, '斧': 1, '大斧': 1, '錘': 1, '大鎚': 1, '槍': 1, '匕首': 23, '拳套': 23,
         '杖': 11, '法器': 11, '弓箭': 21, '彈弓': 21, '盾': 24}
# ranura -> (guerrero / cazador, mago / sacerdote)
ARMADURA = {'cabeza': (4, 5), 'cuerpo': (6, 16), 'pies': (20, 10), 'manos': (25, 15)}
OTRAS = {'espalda': 22, 'accesorio': 2, 'montura': 3}


def _n(v, de=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return de


def reglas_runa(c):
    """id -> {id, nombre, icono, habs: [(tipo, valor)]} de runerule.xml."""
    def f():
        import mao
        out = {}
        try:
            texto = mao.xml('runerule.xml')
        except Exception:
            return out
        import sources
        for a in sources.filas_xml(texto, 'runerule'):
            i = _n(a.get('編號'))
            if not i:
                continue
            habs = []
            for k in ('', '2', '3', '4', '5'):
                t = a.get(f'符石能力種類{k}')
                if t:
                    habs.append((t, _n(a.get(f'符石能力數值{k}'))))
            out[i] = {'id': i, 'zh': a.get('符石名稱', ''), 'icono': _n(a.get('原型介面')), 'habs': habs}
        return out
    return c._c(('runerule',), f)


# Los nombres en ingles (string 3549 "Lv%d Normal Runestone-%s" usa el nombre; el cliente de MAO no los traduce:
# son los de msg 6186-6188 y del texto de la ventana)
NOMBRES = {1: 'Strength', 2: 'Birth', 3: 'Harvest', 4: 'Self', 5: 'Journey', 6: 'Defense', 7: 'Conquest',
           8: 'Heritage', 9: 'Change', 10: 'Possession', 11: 'Wisdom', 12: 'Action', 13: 'Fate', 14: 'Fulfillment',
           15: 'Stasis', 16: 'Protection', 17: 'Victory', 18: 'Mystery', 19: 'Gift', 20: 'Joy', 21: 'Intuition',
           22: 'Luck', 23: 'Disintegrate', 24: 'Suppression', 25: 'Open'}


def nombre(i):
    return NOMBRES.get(int(i), f'Rune {i}')


def _estado(p):
    r = p.setdefault('runas', {})
    r.setdefault('tengo', {})          # "nivel:tipo" -> calidad 0..2
    r.setdefault('puestas', [])        # ["nivel:tipo", ...]
    r.setdefault('energia', 0)
    r.setdefault('exp', 0)
    return r


def cupo(c, p):
    r = _estado(p)
    return min(int(c.regla('runa_cupo_max')), int(c.regla('runa_cupo_base')) + int(r['energia']))


def exp_nivel(c, nivel):
    return int(c.regla('runa_exp_nivel')) * (int(nivel) + 1)


def valor(c, tipo_valor, nivel, calidad):
    mult = (c.regla('runa_mult') or [1, 1.5, 2])
    return int(round(tipo_valor * (int(nivel) / 20) * float(mult[min(int(calidad), len(mult) - 1)])))


def habilidades(c, clave, calidad):
    """[(tipo, valor)] de la runa 'nivel:tipo' con esa calidad."""
    nv, t = (int(x) for x in clave.split(':'))
    regla = reglas_runa(c).get(t) or {}
    return [(k, valor(c, v, nv, calidad)) for k, v in regla.get('habs', [])]


def mods(c, p, out):
    """habilidades.mods: lo que suman las runas puestas."""
    r = p.get('runas') or {}
    for clave in r.get('puestas') or []:
        cal = (r.get('tengo') or {}).get(clave)
        if cal is None:
            continue
        for t, v in habilidades(c, clave, cal):
            k = STATS.get(t)
            if k:
                out[k] = out.get(k, 0) + v
    return out


# ---------------------------------------------------------------- crear (sacrificar un equipo)
def calidad_equipo(c, x, it):
    """(h) 'amarillo' si es de un set, 'azul' si tiene atributos verdes, si no 'blanco'."""
    try:
        import conjuntos as _set
        if _set.de_item(c, it['id']):
            return 'amarillo'
    except Exception:
        pass
    return 'azul' if (x or {}).get('verdes') else 'blanco'


def tipo_de(c, it):
    """El tipo de runa que da un equipo (msg 6186-6188), o None."""
    r = it.get('ranura')
    cat = it.get('categoria') or ''
    if cat in ARMAS:
        return ARMAS[cat]
    if r in ARMADURA:
        clases = set(it.get('clases') or [])
        import character as _ch
        bases = {_ch.BASE_CLASE.get(k, k) for k in clases}
        magia = bool(bases) and bases <= {3, 4}
        return ARMADURA[r][1 if magia else 0]
    return OTRAS.get(r)


def puede_sacrificar(c, p, x):
    """None o el texto del motivo."""
    it = c.item(x['item']) if x else None
    if not it or not it.get('ranura') or it['ranura'] in ('fashion', 'insignia'):
        return c.s(3535)
    if x.get('vence') or int(it.get('duracion_min') or 0) > 0:
        return c.s(3632)
    if tipo_de(c, it) is None:
        return c.s(3535)
    if int((x or {}).get('ref') or 0) < 3:
        return c.s(3529)
    if int(it.get('nivel_req') or 0) >= int(p.get('nivel') or 1) and int(it.get('nivel_req') or 0) > 1:
        return c.s(3538)
    return None


def crear(s, k):
    """C->S: sacrificar el equipo de la casilla k de la bolsa."""
    import items as _items
    c, p = s.c, s.p
    try:
        k = int(k)
        x = p['bolsa'][k]
    except (TypeError, ValueError, IndexError):
        return
    motivo = puede_sacrificar(c, p, x)
    if motivo:
        return s.aviso(motivo, 'malo')
    it = c.item(x['item'])
    tipo = tipo_de(c, it)
    ref = int(x.get('ref') or 0)
    calidad = 2 if ref >= 9 else 1 if ref >= 6 else 0
    nv = min(PAGINAS * 20, max(20, (int(it.get('nivel') or it.get('nivel_req') or 1) + 19) // 20 * 20))
    color = calidad_equipo(c, x, it)
    p['bolsa'][k] = None                     # el equipo se va, salga o no (6183)
    s.mandar(_items.vista(c, p))
    exito = (c.regla('runa_exito') or {}).get(color, 10)
    if random.random() * 100 >= exito:
        s.aviso(c.s(3530), 'malo')
        return ventana(s)
    import pase as _pase
    _pase.evento(s, 'runa')                        # 製作符石類 (el pase de AL2 TW)
    if color == 'amarillo' and tipo in RARA and random.random() * 100 < int(c.regla('runa_rara_pct')):
        tipo = RARA[tipo]
    poner(s, nv, tipo, calidad)
    ventana(s)


def poner(s, nv, tipo, calidad):
    """Suma la runa (la mejor de ese nivel y tipo se queda: 6202) y abre la 25 si corresponde (3568)."""
    c, p = s.c, s.p
    r = _estado(p)
    clave = f'{nv}:{tipo}'
    ya = r['tengo'].get(clave)
    if ya is None or calidad > ya:
        r['tengo'][clave] = calidad
    s.aviso(c.s(OBTENIDA_STR[calidad], nv, nombre(tipo)), 'nivel')
    otras = [t for t in range(1, 26) if t != DESTINO]
    fate = f'{nv}:{DESTINO}'
    if fate not in r['tengo'] and all(f'{nv}:{t}' in r['tengo'] for t in otras):
        r['tengo'][fate] = min(r['tengo'][f'{nv}:{t}'] for t in otras)
        s.aviso(c.s(OBTENIDA_STR[r['tengo'][fate]], nv, nombre(DESTINO)), 'nivel')
    if s.j:
        s.j.recalcular()
        s.j.yo()
        import character as _pj
        s.mandar({'t': 'ficha', **_pj.ficha(c, p, s.j.d)})


# ---------------------------------------------------------------- energia (sacrificar un traje)
def clase_traje(c, it):
    import json
    d = it.get('datos')
    d = json.loads(d) if isinstance(d, str) else (d or {})
    if d.get('身體裝備') == '是' or d.get('身體袍') == '是':
        return 'cuerpo'
    if d.get('腳部裝備') == '是':
        return 'pies'
    if d.get('右手裝備') == '是' or d.get('左手裝備') == '是' or d.get('雙手裝備') == '是':
        return 'arma'
    if d.get('背部裝備') == '是':
        return 'espalda'
    return 'otro'


def energia(s, k):
    """C->S: sacrificar el traje de la casilla k para la energia runica (3537)."""
    import items as _items
    c, p = s.c, s.p
    try:
        k = int(k)
        x = p['bolsa'][k]
    except (TypeError, ValueError, IndexError):
        return
    it = c.item(x['item']) if x else None
    if not it or it.get('ranura') != 'fashion':
        return s.aviso(c.s(3535), 'malo')
    if x.get('vence') or int(it.get('duracion_min') or 0) > 0:
        return s.aviso(c.s(3632), 'malo')
    r = _estado(p)
    if cupo(c, p) >= int(c.regla('runa_cupo_max')):
        return s.aviso('Your rune energy is already at its highest level.', 'malo')
    pts = int((c.regla('runa_exp_traje') or {}).get(clase_traje(c, it), 2))
    if int(x.get('cant') or 1) > 1:
        x['cant'] -= 1
    else:
        p['bolsa'][k] = None
    s.mandar(_items.vista(c, p))
    r['exp'] = int(r['exp']) + pts
    s.aviso(c.s(3537, pts).split('\n')[0], 'sistema')
    while r['exp'] >= exp_nivel(c, r['energia']) and cupo(c, p) < int(c.regla('runa_cupo_max')):
        r['exp'] -= exp_nivel(c, r['energia'])
        r['energia'] = int(r['energia']) + 1
        s.aviso(f"Rune energy level {r['energia']}: you can equip {cupo(c, p)} runestones.", 'nivel')
    ventana(s)


# ---------------------------------------------------------------- poner y sacar (clic derecho / clear rune)
def equipar(s, clave):
    c, p = s.c, s.p
    r = _estado(p)
    if clave not in r['tengo']:
        return s.aviso(c.s(3552), 'malo')
    if clave in r['puestas']:
        return quitar(s, clave)
    if len(r['puestas']) >= cupo(c, p):
        return s.aviso(c.s(3553), 'malo')
    r['puestas'].append(clave)
    if s.j:
        s.j.recalcular()
        s.j.yo()
        import character as _pj
        s.mandar({'t': 'ficha', **_pj.ficha(c, p, s.j.d)})
    ventana(s)


def quitar(s, clave=None):
    c, p = s.c, s.p
    r = _estado(p)
    if clave is None:
        r['puestas'] = []
        s.aviso(c.s(3540), 'sistema')
    elif clave in r['puestas']:
        nv, t = clave.split(':')
        r['puestas'].remove(clave)
        s.aviso(c.s(3539, t, int(nv) // 20), 'sistema')
    if s.j:
        s.j.recalcular()
        s.j.yo()
        import character as _pj
        s.mandar({'t': 'ficha', **_pj.ficha(c, p, s.j.d)})
    ventana(s)


# ---------------------------------------------------------------- la ventana
def ventana(s):
    c, p = s.c, s.p
    r = _estado(p)
    from logros import HAB, HAB_STR
    nombre_hab = {t: c.s(i) for t, i in zip(HAB, HAB_STR)}
    reglas = reglas_runa(c)
    tipos = [{'id': i, 'nombre': nombre(i), 'icono': x['icono'],
              'habs': [nombre_hab.get(t, t) for t, _v in x['habs']]} for i, x in sorted(reglas.items())]
    tengo = []
    for clave, cal in r['tengo'].items():
        nv, t = (int(v) for v in clave.split(':'))
        tengo.append({'clave': clave, 'nivel': nv, 'tipo': t, 'calidad': cal,
                      'nombre': c.s(CALIDAD_STR[cal], nv, nombre(t)),
                      'habs': [[nombre_hab.get(k, k), v] for k, v in habilidades(c, clave, cal)],
                      'puesta': clave in r['puestas']})
    total = {}
    for clave in r['puestas']:
        for k, v in habilidades(c, clave, r['tengo'].get(clave, 0)):
            total[nombre_hab.get(k, k)] = total.get(nombre_hab.get(k, k), 0) + v
    equipos, trajes = [], []
    for k, x in enumerate(p.get('bolsa') or []):
        it = c.item(x['item']) if x else None
        if not it or not it.get('ranura'):
            continue
        fila = {'k': k, 'item': x['item'], 'nombre': it['nombre'], 'icono': it.get('icono'), 'ref': int(x.get('ref') or 0)}
        if it['ranura'] == 'fashion':
            if not x.get('vence') and not int(it.get('duracion_min') or 0):
                trajes.append(dict(fila, pts=int((c.regla('runa_exp_traje') or {}).get(clase_traje(c, it), 2))))
        elif tipo_de(c, it) is not None:
            motivo = puede_sacrificar(c, p, x)
            nv = min(PAGINAS * 20, max(20, (int(it.get('nivel') or it.get('nivel_req') or 1) + 19) // 20 * 20))
            equipos.append(dict(fila, ok=motivo is None, motivo=motivo or '', tipo=tipo_de(c, it), nivel=nv,
                                calidad=calidad_equipo(c, x, it)))
    s.mandar({'t': 'runas', 'equipos': equipos, 'trajes': trajes, 'tipos': tipos, 'tengo': tengo, 'puestas': list(r['puestas']), 'cupo': cupo(c, p),
              'cupo_max': int(c.regla('runa_cupo_max')), 'energia': r['energia'], 'exp': r['exp'],
              'exp_max': exp_nivel(c, r['energia']), 'total': total, 'paginas': PAGINAS,
              'reglas': c.s(3536), 'destino': DESTINO})
