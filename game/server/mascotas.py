"""Las mascotas (寵物, petinfo.l). Ver docs/re/notas_mascotas.md.

La mascota es un objeto de la mochila (categoria 寵物, 動態資料1 = id de pet.xml, 使用不扣): sus datos (nivel, EXP, HP,
saciedad, intimidad, potencial, nombre, modo, skills) viven en el objeto (x['m']). Se saca arrastrandola a una casilla
de la formacion 43000 (C->S 47 sub 47 [slot][pos]; la 12 es el dueño) y se retira con el comando 7 (C->S 62).
Pelea en el servidor segun el modo: 15 Aggro (ataca a lo que se acerca y ayuda al dueño), 0 Support (devuelve golpes y
ayuda), -1 Safe (solo sigue). Gana la EXP de lo que mata el dueño si su nivel no pasa el del dueño (2397), con la
saciedad > 0 (1832); sube con la columna 寵物A de level.xml y al llegar a 升階等級 cambia de forma (升階變化1-3 segun el
potencial: 40 elite, 120 heroe...). Muerta (HP 0) queda en la mochila hasta que la reviva el NPC (accion 46, tabla
por nivel); la alimenta el NPC (accion 79) o la comida (使用公式 4).

Stats (h): la curva petattrib.xml del 寵物類型 y el nivel, mas un plus de la forma tirado entre el valor de pet.xml y su
上限 al nacer o al cambiar de forma.
"""
import json
import math
import random
import time

import habilidades as _hab

AGGRO, SUPPORT, SAFE = 15, 0, -1
IA_DE_CMD = {0: SUPPORT, 1: AGGRO, 2: SAFE}
IA_MSG = {SUPPORT: 608, AGGRO: 609, SAFE: 942}
CENTRO = 12
SAC_MAX, INI_MAX = 250, 100
SAC_CADA = 120                       # (h) -1 de saciedad cada 2 min afuera
SACAR_CADA = 3                       # 974: no se puede sacar de seguido (h: 3 s)
# precio de revivir por nivel (DAT_00893bd0[(nivel - 1) / 5])
REVIVIR = [10, 20, 30, 90, 150, 400, 930, 2300, 4500, 6600, 8700, 15000, 25000, 41000, 60000, 90000, 110000, 150000,
           240000, 470000]
# plus de la forma: columna de pet.xml -> su 上限
PLUS = {'hp': 'HP上限', 'mp': 'MP上限', 'atk_avg': '平均攻擊上限', 'def': '防禦上限', 'matk': '魔攻上限', 'mdef': '魔防上限',
        'accuracy': '精準上限', 'agility': '靈敏上限', '格擋': '格擋上限'}
RAREZA = {'精英': 2294, '英雄': 2295, '傳說': 2296, '史詩': 2297, '太古': 2298}
ETAPA = {'原型': 2417, '初階I段': 2418, '初階II段': 2419, '中階I段': 2420, '中階II段': 2421, '中階III段': 2422,
         '高階I段': 2423, '高階II段': 2424, '高階III段': 2425, '高階IV段': 2426, '頂階I段': 2427, '頂階II段': 2428,
         '頂階III段': 2429, '頂階IV段': 2430, '頂階V段': 2431}


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _f(v, d=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return d


# ---------------------------------------------------------------- datos
def forma(c, pid):
    def f():
        r = c.q1('select datos from mascotas where id=?', (int(pid),))
        return json.loads(r['datos']) if r else None
    return c._c(('mascota', int(pid)), f)


def curva(c, tipo, nivel):
    def f():
        r = c.q1('select datos from mascota_attrib where tipo=? and nivel=?', (int(tipo), max(1, min(300, int(nivel)))))
        return json.loads(r['datos']) if r else {}
    return c._c(('mascota_attrib', int(tipo), max(1, min(300, int(nivel)))), f)


def exp_nivel(c, nv):
    """EXP acumulada para el nivel nv: la columna 寵物A de level.xml (经验等级表 升級表A en todas)."""
    def f():
        t = {}
        for r in c.q('select nivel, datos from niveles'):
            t[r['nivel']] = _n(json.loads(r['datos']).get('寵物A'))
        return t
    t = c._c('exp_mascota', f)
    nv = int(nv)
    if nv in t:
        return t[nv]
    u = max(t) if t else 1
    return t.get(u, 0) + (nv - u) * max(1, t.get(u, 0) - t.get(u - 1, 0))


def es_mascota(c, x):
    it = c.item(x['item']) if x else None
    return bool(it and (it.get('categoria') or '') == '寵物')


def _tirar_plus(fo):
    out = {}
    for k, tope in PLUS.items():
        a, b = _n(fo.get(k)), _n(fo.get(tope))
        if a or b:
            out[k] = random.randint(min(a, b or a), max(a, b or a))
    return out


def datos(c, x):
    """La mascota del objeto x (la crea la primera vez: nivel 1, saciedad 100, intimidad 50 (h), potencial 1..20 (h))."""
    m = x.get('m')
    if m:
        return m
    it = c.item(x['item']) or {}
    d = json.loads(it['datos']) if isinstance(it.get('datos'), str) else (it.get('datos') or {})
    pid = _n(d.get('動態資料1'))
    fo = forma(c, pid) or {}
    m = {'uid': random.randint(1, 2 ** 31), 'pid': pid, 'nivel': 1, 'exp': 0, 'hp': None, 'mp': None, 'sac': 100,
         'ini': 50, 'pot': random.randint(1, 20), 'ia': SUPPORT, 'sk': [1, 1, 1, 1], 'nombre': fo.get('name') or it.get('nombre', ''),
         'plus': _tirar_plus(fo), 'renac': 0}
    x['m'] = m
    st = stats(c, m)
    m['hp'], m['mp'] = st['hp_max'], st['mp_max']
    return m


def stats(c, m):
    fo = forma(c, m['pid']) or {}
    cu = curva(c, _n(fo.get('寵物類型')), m['nivel'])
    pl = dict(m.get('plus') or {})
    fb = bono_fusion(c, m) if m.get('fus') else {}
    for k, col in (('hp', 'hp_max'), ('mp', 'mp_max'), ('atk_avg', 'atk'), ('def', 'def'), ('matk', 'matk'), ('mdef', 'mdef'),
                   ('accuracy', 'precision'), ('agility', 'agilidad'), ('格擋', 'bloqueo')):
        if fb.get(col):
            pl[k] = pl.get(k, 0) + fb[col]
    v = lambda k: _f(cu.get(k)) + pl.get(k, 0)
    return {'hp_max': max(1, int(v('hp'))), 'mp_max': max(0, int(v('mp'))), 'atk': int(v('atk_avg')), 'atk_var': int(_f(cu.get('atk_var'))),
            'directo': int(_f(cu.get('直接傷害'))) + fb.get('directo', 0), 'def': int(v('def')), 'matk': int(v('matk')), 'mdef': int(v('mdef')),
            'precision': int(v('accuracy')), 'agilidad': int(v('agility')), 'bloqueo': int(v('格擋')),
            'critico': _n(fo.get('crit_rate')) + fb.get('critico', 0), 'res_fuego': _n(fo.get('res_fire')) + fb.get('res_fuego', 0),
            'res_hielo': _n(fo.get('res_ice')) + fb.get('res_hielo', 0), 'res_rayo': _n(fo.get('res_lightning')) + fb.get('res_rayo', 0),
            'res_corrosion': _n(fo.get('res_corrosion')) + fb.get('res_corrosion', 0),
            'estamina': _n(fo.get('res_body')) + fb.get('estamina', 0), 'alma': _n(fo.get('res_mind')) + fb.get('alma', 0)}


# ---------------------------------------------------------------- fusion (57700 pestaña 57703, __PET_FUSE)
# los 20 融合* de pet.xml -> la stat (FUN_00601cb0: el tooltip suma los de las secundarias, leidos como enteros)
FUSION = {'融合HP': 'hp_max', '融合MP': 'mp_max', '融合平均攻擊': 'atk', '融合直接傷害': 'directo', '融合防禦': 'def',
          '融合魔攻': 'matk', '融合魔防': 'mdef', '融合精準': 'precision', '融合靈敏': 'agilidad', '融合格擋': 'bloqueo',
          '融合爆擊': 'critico', '融合火焰防禦': 'res_fuego', '融合寒冰防禦': 'res_hielo', '融合雷電防禦': 'res_rayo',
          '融合腐蝕防禦': 'res_corrosion', '融合體質抵抗': 'estamina', '融合心靈抵抗': 'alma'}
# 稀有度 -> tope de fusiones (DAT_0084c96c: 一般 3, 稀有 3, 精英 6, 英雄 10, 傳說 8, 史詩 10, 太古 10; fuera: 3)
FUSIONES = {'一般': 3, '稀有': 3, '精英': 6, '英雄': 10, '傳說': 8, '史詩': 10, '太古': 10}
JUGOS = (7098, 9972)                 # Pet Juice: "double the fusion effect"
CATALIZADORES = (6839, 7098, 9972)   # lo unico que admite la casilla 57712 (0x1f7)


def fusiones_max(fo):
    return FUSIONES.get((fo or {}).get('稀有度') or '一般', 3)


def bono_fusion(c, m):
    out = {}
    for pid in m.get('fus') or []:
        fo = forma(c, pid) or {}
        for col, k in FUSION.items():
            v = _n(fo.get(col))
            if v > 0:
                out[k] = out.get(k, 0) + v
    return out


def puede_secundaria(c, x):
    fo = forma(c, datos(c, x)['pid']) or {}
    return _n(fo.get('融合HP'), 0) != -1


def fundir(s, prin, sec, cat):
    """Las dos mascotas de la fusion: la secundaria desaparece y queda anotada en la principal (+0x11c, hasta 20 ids);
    la principal suma sus 融合* (el tooltip del cliente). Lo que pasa la secundaria lo decide el servidor original (h):
    mascota_fus_pot % de su potencial y, si tiene nivel >= 20, mascota_fus_exp % de su EXP; el Pet Juice lo duplica.
    Devuelve el mensaje de error o None."""
    c = s.c
    a, b = datos(c, prin), datos(c, sec)
    fa = forma(c, a['pid']) or {}
    if len(a.get('fus') or []) >= min(20, fusiones_max(fa)):
        return c.s(2787)
    if not puede_secundaria(c, sec):
        return c.s(3784)
    mult = 2 if cat and int(cat['item']) in JUGOS else 1
    a['fus'] = list(a.get('fus') or []) + [b['pid']]
    a['pot'] = int(a['pot']) + int(b['pot']) * int(c.regla('mascota_fus_pot') or 0) * mult // 100
    if b['nivel'] >= 20:
        ganado = int(b['exp']) * int(c.regla('mascota_fus_exp') or 0) * mult // 100
        a['exp'] = int(a['exp']) + ganado
        while a['nivel'] < min(300, s.p.get('nivel', 1)) and a['exp'] >= exp_nivel(c, a['nivel'] + 1):
            a['nivel'] += 1
    st = stats(c, a)
    a['hp'], a['mp'] = st['hp_max'], st['mp_max']
    return None


def quitar_fusion(c, x, i):
    """La mantequilla (使用公式 34): saca la secundaria i del registro ("The removed pet will disappear")."""
    m = datos(c, x)
    fus = list(m.get('fus') or [])
    if not 0 <= int(i) < len(fus):
        return False
    fus.pop(int(i))
    m['fus'] = fus
    st = stats(c, m)
    m['hp'], m['mp'] = min(m.get('hp') or st['hp_max'], st['hp_max']), min(m.get('mp') or 0, st['mp_max'])
    return True


def evo_siguiente(c, pid):
    """La forma siguiente de una secundaria (使用公式 50: "can only be upgraded by one stage, but cannot be upgraded in
    rarity"): la de 升階變化1-3 con el mismo 稀有度 y la etapa siguiente (h: la primera que cumpla)."""
    fo = forma(c, pid) or {}
    for i in (1, 2, 3):
        o = _n(fo.get(f'升階變化{i}'))
        no = forma(c, o) if o else None
        if no and no.get('稀有度') == fo.get('稀有度') and etapa_idx(no) > etapa_idx(fo):
            return o
    return 0


def evo_sec_lista(c, x, tope):
    """El menu de 3637: cada secundaria con su etapa y lo que puede (3638) o por que no (3635 / 3639)."""
    m = datos(c, x)
    out = []
    for i, pid in enumerate(m.get('fus') or []):
        fo = forma(c, pid) or {}
        sig = evo_siguiente(c, pid)
        etapa = c.s(ETAPA.get(fo.get('階段'), 2417))
        v = {'i': i, 'pid': pid, 'nombre': fo.get('name', ''), 'etapa': etapa, 'ok': False}
        if etapa_idx(fo) >= tope:
            v['texto'] = c.s(3635)
        elif not sig:
            v['texto'] = c.s(3639, fo.get('name', ''), etapa).strip()
        else:
            nf = forma(c, sig) or {}
            v.update(ok=True, a=nf.get('name', ''), a_etapa=c.s(ETAPA.get(nf.get('階段'), 2417)))
        out.append(v)
    return out


def evo_sec(c, x, i, tope):
    """Sube una etapa la secundaria i del registro de fusion. Devuelve (nombre, etapa vieja, etapa nueva) o un error."""
    m = datos(c, x)
    fus = list(m.get('fus') or [])
    if not 0 <= int(i) < len(fus):
        return None
    fo = forma(c, fus[int(i)]) or {}
    if etapa_idx(fo) >= tope:
        return c.s(3635)
    sig = evo_siguiente(c, fus[int(i)])
    if not sig:
        return c.s(3639, fo.get('name', ''), '').strip()
    nf = forma(c, sig) or {}
    fus[int(i)] = sig
    m['fus'] = fus
    st = stats(c, m)
    m['hp'], m['mp'] = min(m.get('hp') or st['hp_max'], st['hp_max']), min(m.get('mp') or 0, st['mp_max'])
    return (fo.get('name', ''), c.s(ETAPA.get(fo.get('階段'), 2417)), c.s(ETAPA.get(nf.get('階段'), 2417)), nf.get('name', ''))


def lista_fusion(c, x):
    m = datos(c, x)
    out = []
    for pid in m.get('fus') or []:
        fo = forma(c, pid) or {}
        out.append({'pid': pid, 'nombre': fo.get('name', ''), 'bono': {FUSION[k]: _n(fo.get(k)) for k in FUSION if _n(fo.get(k)) > 0}})
    return out


def skills(c, m):
    fo = forma(c, m['pid']) or {}
    out = []
    for i in range(4):
        hz = _n(fo.get(f'技能{i + 1}'))
        h = c.hechizo(hz) if hz else None
        out.append({'hz': hz, 'nombre': (h or {}).get('nombre', ''), 'icono': (h or {}).get('icono', 0),
                    'on': bool((m.get('sk') or [1, 1, 1, 1])[i])} if hz else None)
    return out


def _pasiva(c, p, formula):
    """La suma de 動態參數1 de las pasivas aprendidas con ese 公式 (28 Pet Control: +N controlables; 27 Pet Training:
    +N % de EXP)."""
    import habilidades as _hab
    total = 0
    for g in (p.get('hab') or {}):
        hz = _hab.hechizo_actual(c, p, g)
        d = c.hechizo_datos(hz) if hz else None
        if d and _n(d.get('公式')) == formula:
            total += _n(d.get('動態參數1'))
    return total


def maximo(c, p):
    return 1 + _pasiva(c, p, 28)


def buscar(p, uid):
    """(lista, k, x) del objeto mascota con ese uid (en la mochila)."""
    for k, x in enumerate(p['bolsa']):
        if x and (x.get('m') or {}).get('uid') == uid:
            return p['bolsa'], k, x
    return None, None, None


def afuera(s):
    return getattr(s, 'mascotas', None) or {}


def en_uso(s, x):
    """Las sacadas no se tiran, venden, comercian ni guardan (615-619)."""
    return bool(x and x.get('m') and x['m']['uid'] in afuera(s))


# ---------------------------------------------------------------- vista
def resumen(c, x):
    """Lo que va en la casilla de la mochila (el tooltip 605)."""
    m = x.get('m')
    if not m:
        return None
    fo = forma(c, m['pid']) or {}
    return {'uid': m['uid'], 'nivel': m['nivel'], 'nombre': m['nombre'], 'hp': m.get('hp') or 0, 'pot': m['pot'],
            'sac': m['sac'], 'ini': m['ini'], 'forma': fo.get('name', ''),
            'rareza': c.s(RAREZA.get(fo.get('稀有度'), 2292)), 'etapa': c.s(ETAPA.get(fo.get('階段'), 2417)),
            'fus': len(m.get('fus') or []), 'fus_max': fusiones_max(fo), 'gema': gema_vista(c, m),
            'fusion': {k: _n(fo.get(col)) for col, k in FUSION.items() if _n(fo.get(col)) > 0},
            'renac': int(m.get('renac') or 0), 'renac_en': bool(m.get('renac_en')), 'cria': _cria(c, m)}


def _cria(c, m):
    """[培育點數 propio, bono de fusion] (FUN_00512880) o None si no se puede invertir."""
    propio = _n((forma(c, m['pid']) or {}).get('培育點數'), -1)
    if propio < 0:
        return None
    extra = sum(max(0, _n((forma(c, pid) or {}).get('培育點數'))) for pid in m.get('fus') or [])
    return [propio, int(round(0.2 * extra + 1e-9))]


def vista(s):
    """Mis mascotas sacadas (S->C 102 de cada una) y la cuenta n/max (43008)."""
    c, p = s.c, s.p
    lista = []
    for uid, e in afuera(s).items():
        _, k, x = buscar(p, uid)
        if x is None:
            continue
        m = x['m']
        fo = forma(c, m['pid']) or {}
        st = stats(c, m)
        lista.append({'uid': uid, 'k': k, 'id': e.id if e else 0, 'pos': getattr(e, 'pos', 0), 'pid': m['pid'],
                      'nombre': m['nombre'], 'nivel': m['nivel'], 'exp': m['exp'], 'exp_ini': exp_nivel(c, m['nivel']),
                      'exp_sig': exp_nivel(c, m['nivel'] + 1), 'hp': int(e.hp if e else m['hp'] or 0), 'hp_max': st['hp_max'],
                      'mp': m.get('mp') or 0, 'mp_max': st['mp_max'], 'sac': m['sac'], 'ini': m['ini'], 'pot': m['pot'],
                      'ia': m['ia'], 'renac': m.get('renac', 0), 'skills': skills(c, m), 'stats': st,
                      'retrato': _n(fo.get('頭像編號')), 'rareza': c.s(RAREZA.get(fo.get('稀有度'), 2292)),
                      'etapa': c.s(ETAPA.get(fo.get('階段'), 2417)), 'icono': (c.item(x['item']) or {}).get('icono', 0),
                      'gema': gema_vista(c, m), 'evo': _n(fo.get('升階等級')), 'fus': len(m.get('fus') or []),
                      'fus_max': fusiones_max(fo)})
    return {'t': 'mascotas', 'lista': lista, 'max': maximo(c, p), 'modo_exp': int(p.get('mascota_modo_exp') or 0)}


def mandar(s):
    s.mandar(vista(s))


# ---------------------------------------------------------------- sacar y retirar
def sacar(s, k, pos):
    """C->S 47 sub 47 [slot][pos]."""
    import world as _w
    c, p, j = s.c, s.p, s.j
    k, pos = int(k), int(pos)
    if not j or j.muerto or not (0 <= k < len(p['bolsa'])) or not es_mascota(c, p['bolsa'][k]):
        return
    if not 0 <= pos <= 24 or pos == CENTRO:
        return s.aviso('Put the pet in a square around you.', 'malo')
    x = p['bolsa'][k]
    m = datos(c, x)
    if m['uid'] in afuera(s):                       # ya esta afuera: la cambia de casilla
        afuera(s)[m['uid']].pos = pos
        _formar(s)
        return mandar(s)
    if (m.get('hp') or 0) <= 0:
        return s.aviso(c.s(604), 'malo')
    if m.get('renac_en'):
        return s.aviso(c.s(2304, defecto='The pet is being reincarnated and cannot be summoned.'), 'malo')
    if time.time() - getattr(s, 'mascota_ult', 0) < SACAR_CADA:
        return s.aviso(c.s(974), 'malo')
    if len(afuera(s)) >= maximo(c, p):
        return s.aviso(c.s(2324), 'malo')
    if m['nivel'] > p.get('nivel', 1):
        return s.aviso(c.s(1829), 'malo')
    if any(getattr(e, 'pos', None) == pos for e in afuera(s).values()):
        return s.aviso('That square is taken.', 'malo')
    s.mascota_ult = time.time()
    if not hasattr(s, 'mascotas') or s.mascotas is None:
        s.mascotas = {}
    s.mascotas[m['uid']] = _w.crear_mascota(j, m, pos)
    aplicar_buffs(s, s.mascotas[m['uid']])
    s.mandar({'t': 'aviso', 'texto': c.s(613, p['nombre'] + "'", m['nombre']), 'tipo': 'sistema'})   # 613 "%ss pet %s"
    _formar(s)
    mandar(s)
    s.mandar(_items_vista(s))


def _items_vista(s):
    import items as _items
    return _items.vista(s.c, s.p)


def retirar(s, uid, avisar=True):
    """Comando 7 (uid 0 = todas): S->C 30 tipo 17 a=11."""
    for u in ([uid] if uid else list(afuera(s))):
        e = afuera(s).pop(u, None)
        _, _, x = buscar(s.p, u)
        if e is not None:
            if x is not None:
                x['m']['hp'] = max(0, int(e.hp))
            if e.mapa and e.mapa.ents.get(e.id) is e:
                e.mapa.quitar(e)
            e.muerto = True
    _formar(s)
    if avisar:
        mandar(s)
        s.mandar(_items_vista(s))


def _formar(s):
    import formaciones as _form
    if s.j is not None:
        _form.aplicar(s)


def recolocar(s):
    """Al cambiar de mapa las sacadas vuelven a aparecer al lado del dueño."""
    import world as _w
    if not afuera(s) or not s.j:
        return
    for uid, e in list(afuera(s).items()):
        _, _, x = buscar(s.p, uid)
        if x is None or (x['m'].get('hp') or 0) <= 0:
            afuera(s).pop(uid, None)
            continue
        if e is not None and e.mapa is s.j.mapa and e.mapa.ents.get(e.id) is e:
            continue
        if e is not None:
            x['m']['hp'] = max(1, int(e.hp))
            if e.mapa.ents.get(e.id) is e:
                e.mapa.quitar(e)                    # la del mapa anterior
            e.muerto = True
        s.mascotas[uid] = _w.crear_mascota(s.j, x['m'], getattr(e, 'pos', 0))
        aplicar_buffs(s, s.mascotas[uid])
    _formar(s)
    mandar(s)


def comando(s, uid, cmd):
    """C->S 62 [uid (0 = todas)][cmd]: 0 Support, 1 Aggro, 2 Safe, 7 retirar, 8-11 skill 1-4 si / no."""
    c, p = s.c, s.p
    uid, cmd = int(uid or 0), int(cmd)
    if cmd == 7:
        return retirar(s, uid)
    if cmd == 3:                                       # sacar la gema de EXP (926 -> 938 -> petcommand(3))
        return sacar_gema(s, uid)
    uids = [uid] if uid else list(afuera(s))
    for u in uids:
        _, _, x = buscar(p, u)
        if x is None:
            continue
        m = datos(c, x)
        if cmd in IA_DE_CMD:
            m['ia'] = IA_DE_CMD[cmd]
            e = afuera(s).get(u)
            if e is not None:
                e.objetivo = None
        elif 8 <= cmd <= 11:
            sk = list(m.get('sk') or [1, 1, 1, 1])
            sk[cmd - 8] = 0 if sk[cmd - 8] else 1
            m['sk'] = sk
    if cmd in IA_DE_CMD:
        s.aviso(c.s(IA_MSG[IA_DE_CMD[cmd]]), 'sistema')
    mandar(s)


def nombrar(s, uid, nombre):
    """C->S 61 [uid][nombre[13]]: S->C 82 a todo el mapa."""
    _, _, x = buscar(s.p, int(uid or 0))
    nombre = str(nombre or '').strip()[:12]
    if x is None or not nombre:
        return
    x['m']['nombre'] = nombre
    e = afuera(s).get(x['m']['uid'])
    if e is not None:
        e.nombre = nombre
        e.mapa.difundir({'t': 'nombre', 'id': e.id, 'nombre': nombre})
    mandar(s)
    s.mandar(_items_vista(s))


# ---------------------------------------------------------------- EXP, nivel y forma
def ganar_exp(s, exp):
    """La EXP de una muerte del dueño: a cada sacada viva (repartida si el modo es 1), +Pet Training %, si su nivel no
    pasa el del dueño y tiene saciedad."""
    c, p = s.c, s.p
    vivas = [(u, e) for u, e in afuera(s).items() if e is not None and not e.muerto]
    if not vivas or exp <= 0:
        return
    exp = int(exp * (100 + _pasiva(c, p, 27)) / 100)
    exp = int(exp * (100 + sum(_hab._n(d.get('經驗加倍')) for _, d in buffs(s))) / 100)   # 2x Pet EXP Card
    if int(p.get('mascota_modo_exp') or 0) == 1:
        exp = max(1, exp // len(vivas))
    cambio = False
    for u, e in vivas:
        _, _, x = buscar(p, u)
        if x is None:
            continue
        m = x['m']
        if m['nivel'] >= p.get('nivel', 1):
            if not getattr(s, '_aviso2397', 0) or time.time() - s._aviso2397 > 60:
                s._aviso2397 = time.time()
                s.aviso(c.s(2397), 'malo')
            continue
        if m['sac'] <= 0:
            if not getattr(s, '_aviso1832', 0) or time.time() - s._aviso1832 > 60:
                s._aviso1832 = time.time()
                s.aviso(c.s(1832), 'malo')
            continue
        m['exp'] += exp
        cambio = True
        subio = 0
        g = m.get('gema')                      # la gema de EXP: guarda un d2 % extra hasta d1 (使用公式 6)
        if g and g['exp'] < g['cap']:
            g['exp'] = min(g['cap'], g['exp'] + exp * g['pct'] // 100)
        while m['nivel'] < min(300, p.get('nivel', 1)) and m['exp'] >= exp_nivel(c, m['nivel'] + 1):
            m['nivel'] += 1
            subio += 1
            if c.regla('mascota_evo_auto'):
                evolucionar(s, x, e)
        if subio:
            st = stats(c, m)
            m['hp'], m['mp'] = st['hp_max'], st['mp_max']
            e = afuera(s).get(u)
            if e is not None:
                e.actualizar(m)
                e.mapa.difundir({'t': 'efecto', 'id': e.id, 'efecto': 'nivel'})
            s.aviso(c.s(941, m['nivel']), 'nivel')
    if cambio:
        mandar(s)


def subir_niveles(s, x, exp):
    """EXP directa (gema llena, esencia): sube como con una muerte, sin pasar el nivel del dueño."""
    c, p = s.c, s.p
    m = x['m']
    m['exp'] += int(exp)
    subio = 0
    while m['nivel'] < min(300, p.get('nivel', 1)) and m['exp'] >= exp_nivel(c, m['nivel'] + 1):
        m['nivel'] += 1
        subio += 1
    if subio:
        st = stats(c, m)
        m['hp'], m['mp'] = st['hp_max'], st['mp_max']
        e = afuera(s).get(m['uid'])
        if e is not None:
            e.actualizar(m)
            e.mapa.difundir({'t': 'efecto', 'id': e.id, 'efecto': 'nivel'})
        s.aviso(c.s(941, m['nivel']), 'nivel')


def etapa_idx(fo):
    return list(ETAPA).index(fo.get('階段')) if fo.get('階段') in ETAPA else 0


def evolucionar(s, x, e):
    """Al llegar a 升階等級 pasa a 升階變化1-3: la de mayor 升階變化機率 que no pase el potencial (h: los 機率 son umbrales
    de potencial). Gana 升階潛能獲得 + 0..潛能獲得變動 de potencial y un plus nuevo."""
    c = s.c
    m = x['m']
    fo = forma(c, m['pid']) or {}
    if not _n(fo.get('升階等級')) or m['nivel'] < _n(fo.get('升階等級')):
        return False
    opciones = [(_n(fo.get(f'升階變化機率{i}')), _n(fo.get(f'升階變化{i}'))) for i in (1, 2, 3) if _n(fo.get(f'升階變化{i}'))]
    validas = [o for o in opciones if o[0] <= m['pot'] and forma(c, o[1])]
    if not validas:
        return False
    nuevo = max(validas)[1]
    nf = forma(c, nuevo)
    m['pid'] = nuevo
    m['pot'] += _n(nf.get('升階潛能獲得')) + random.randint(0, max(0, _n(nf.get('潛能獲得變動'))))
    m['plus'] = _tirar_plus(nf)
    viejo = m['nombre']
    if m['nombre'] == fo.get('name'):
        m['nombre'] = nf.get('name') or m['nombre']
    rz = nf.get('稀有度')
    texto = f"{viejo} evolved into {nf.get('name', '')}!"
    if rz == '精英':
        texto = c.s(3440, 'REMAO', s.p['nombre'], defecto=texto)
    elif rz == '英雄':
        texto = c.s(3441, 'REMAO', s.p['nombre'], defecto=texto)
    s.aviso(texto, 'nivel')
    if e is not None:
        e.cambiar_forma(m)
    return True


def murio(s, e):
    """HP 0: queda en la mochila muerta (604), -10 de intimidad (h)."""
    c = s.c
    uid = e.m_mascota['uid']
    afuera(s).pop(uid, None)
    _, _, x = buscar(s.p, uid)
    import items as _items
    amu = next((i for i in c.regla('mascota_amuleto_items') or [] if _items.cuantos(s.p, i)), None)
    if amu is not None and x is not None and s.j is not None:
        # Pet Amulet: "automatically deducted and the pet will be resurrected with full HP, and there will be no death
        # penalty"
        _items.quitar(c, s.p, amu, 1)
        x['m']['hp'] = stats(c, x['m'])['hp_max']
        pos = getattr(e, 'pos', 0)

        def volver():
            import world as _w
            if s.j is None or uid in afuera(s) or buscar(s.p, uid)[2] is None:
                return
            s.mascotas[uid] = _w.crear_mascota(s.j, x['m'], pos)
            aplicar_buffs(s, s.mascotas[uid])
            _formar(s)
            mandar(s)
        s.mundo.programar(1.5, volver)
        s.aviso(f"{x['m']['nombre']} was saved by a {(c.item(amu) or {}).get('nombre', 'Pet Amulet')}.", 'sistema')
        s.mandar(_items_vista(s))
        return
    protegida = any(int(b['hz']) in (c.regla('mascota_proteccion_hz') or []) for b, _ in buffs(s))
    if x is not None:
        x['m']['hp'] = 0
        if not protegida:                       # Pet Protection Scroll: "no death penalty"
            x['m']['ini'] = max(0, x['m']['ini'] - 10)
    s.aviso(c.s(604), 'malo')
    _formar(s)
    mandar(s)
    s.mandar(_items_vista(s))


def tick(s, ahora):
    """Cada SAC_CADA s afuera: -1 de saciedad."""
    if not afuera(s):
        return
    if ahora - getattr(s, 'mascota_sac', 0) < SAC_CADA:
        return
    s.mascota_sac = ahora
    for u in list(afuera(s)):
        _, _, x = buscar(s.p, u)
        if x is not None and x['m']['sac'] > 0:
            x['m']['sac'] -= 1
            if x['m']['sac'] in (20, 10, 5):
                s.aviso(s.c.s(967, x['m']['sac']), 'malo')
        elif x is not None:
            # con la saciedad en 0 "no gana EXP y la intimidad empieza a bajar" (al2.uj.com.tw, 寵物系統); cuanto, (h)
            x['m']['ini'] = max(0, x['m']['ini'] - int(s.c.regla('mascota_ini_hambre') or 0))
    mandar(s)


# ---------------------------------------------------------------- comida, intimidad, revivir
def costo_comida(m):
    """FUN_0063f1c0: (100 - saciedad) x 10 x (1 + nivel / 10.0), truncado (_ftol)."""
    return int(max(0, 100 - m['sac']) * 10 * (1 + m['nivel'] / 10.0))


def alimentar(s, uid):
    """C->S 79 [uid] / 80 (uid 0: todas las sacadas vivas con saciedad < 100), en la ventana del NPC (accion 79)."""
    c, p = s.c, s.p
    if not getattr(s, 'comida_abierta', False):
        return
    uids = [int(uid)] if uid else list(afuera(s))
    total, hechas = 0, []
    for u in uids:
        _, _, x = buscar(p, u)
        if x is None or u not in afuera(s) or x['m']['sac'] >= 100:
            continue
        total += costo_comida(x['m'])
        hechas.append(x['m'])
    if not hechas:
        return s.aviso(c.s(957), 'malo')
    if int(p.get('oro') or 0) < total:
        return s.aviso(c.s(379, defecto='Not enough money'), 'malo')
    p['oro'] = int(p['oro']) - total
    for m in hechas:
        s.aviso(c.s(969, 100 - m['sac']), 'sistema')
        m['sac'] = 100
    mandar(s)
    s.mandar(_items_vista(s))


def lista_comida(s):
    return [{'uid': x['m']['uid'], 'nombre': x['m']['nombre'], 'nivel': x['m']['nivel'], 'sac': x['m']['sac'],
             'costo': costo_comida(x['m']), 'icono': (s.c.item(x['item']) or {}).get('icono', 0),
             'retrato': _n((forma(s.c, x['m']['pid']) or {}).get('頭像編號'))}
            for u in afuera(s) for _, _, x in [buscar(s.p, u)] if x is not None and x['m']['sac'] < 100]


def costo_revivir(m):
    return REVIVIR[min(len(REVIVIR) - 1, max(0, (m['nivel'] - 1) // 5))]


def lista_muertas(s):
    return [{'k': k, 'uid': x['m']['uid'], 'nombre': x['m']['nombre'], 'nivel': x['m']['nivel'], 'ini': x['m']['ini'],
             'costo': costo_revivir(x['m']), 'icono': (s.c.item(x['item']) or {}).get('icono', 0),
             'retrato': _n((forma(s.c, x['m']['pid']) or {}).get('頭像編號'))}
            for k, x in enumerate(s.p['bolsa']) if x and x.get('m') and (x['m'].get('hp') or 0) <= 0]


def revivir(s, ks):
    """C->S 74 [n][slots]: en la ventana 2963 (accion 46). Con intimidad < 40 puede escaparse (960; h: 30 %)."""
    c, p = s.c, s.p
    if not getattr(s, 'revivir_abierto', False):
        return
    muertas = [(k, p['bolsa'][k]) for k in ks if 0 <= int(k) < len(p['bolsa']) and p['bolsa'][int(k)]
               and (p['bolsa'][int(k)].get('m') or {}).get('hp', 1) <= 0]
    if not muertas:
        return
    total = sum(costo_revivir(x['m']) for _, x in muertas)
    if int(p.get('oro') or 0) < total:
        return s.aviso(c.s(379, defecto='Not enough money'), 'malo')
    p['oro'] = int(p['oro']) - total
    for k, x in muertas:
        m = x['m']
        if m['ini'] < 40 and random.random() < 0.3:
            p['bolsa'][int(k)] = None
            s.aviso(c.s(960, m['nombre']), 'malo')
            continue
        m['hp'] = stats(c, m)['hp_max']
        s.aviso(c.s(961, m['nombre']), 'sistema')
    s.mandar(_items_vista(s))
    s.mandar({'t': 'mascotas_muertas', 'lista': lista_muertas(s)})


FORMULAS = ('3', '4', '5', '6', '28', '29', '33', '49')
SOPA = [100, 90, 80, 70, 60, 50, 40, 30]         # DAT_00848e9c: exito de la sopa por potencial / 10 (>= 71: 30)


def prob_sopa(pot):
    return SOPA[pot // 10] if 0 <= pot < 71 else 30


def _objetivo(s, uid, f):
    """El objeto mascota al que va: el uid elegido, o la unica sacada (la intimidad 5 vale tambien guardada)."""
    lista, k, x = buscar(s.p, int(uid or 0)) if uid else (None, None, None)
    if x is not None:
        return x
    uids = list(afuera(s))
    if len(uids) == 1:
        return buscar(s.p, uids[0])[2]
    if f == '5' and not uids:
        cand = [y for y in s.p['bolsa'] if y and y.get('m')]
        return cand[0] if len(cand) == 1 else None
    return None


def digiriendo(c, p, hz):
    """El buff 4960-4969 "Experience essence is being digested and absorbed" (同類無法使用): otra gema o esencia no."""
    d = c.hechizo_datos(hz) if hz else None
    if not d:
        return False
    clave = _n(d.get('高權位')) or -int(hz)
    return any(b.get('clave') == clave and b.get('hasta', 0) > time.time() for b in p.get('buffs') or [])


def exp_esencia(c, d, tabla):
    """使用公式 28: d2 % de la EXP del nivel d1 (h: la que va de d1 a d1+1, de la tabla del que la recibe)."""
    nv, pct = _n(d.get('動態資料1')), _n(d.get('動態資料2'))
    if tabla == 'pj':
        tramo = c.exp_nivel(nv + 1) - c.exp_nivel(nv)
    else:
        tramo = exp_nivel(c, nv + 1) - exp_nivel(c, nv)
    return max(1, tramo * pct // 100)


def usar_en(s, uid, it, d, f, x_obj=None):
    """Un objeto sobre una mascota (C->S 46 [slot][netId][0]). Devuelve (hecho, mensaje); hecho = se gasta.
      3 evolucion (d1 = etapa actual exigida, d2 = renacimientos; el nivel 升階等級 de la forma), 4 saciedad (+d1, hasta
      250: 2416), 5 intimidad (aun muerta), 6 gema de EXP (la equipa: d1 capacidad, d2 %; 944 si ya tiene) o, si la
      gema trae EXP guardada, se la da; 28 esencia (d2 % de la EXP del nivel d1), 29 digestivo (quita el buff de
      digestion), 33 sopa de potencial (+d1 si sale, d2 si no; prob. SOPA), 49 cristal de vida (sin objetivo: cura a
      todas las sacadas, d1 cargas)."""
    c, p = s.c, s.p
    if f == '49':
        return cristal(s, it, d, x_obj)
    x = _objetivo(s, uid, f)
    if x is None:
        return False, (c.s(2379) if not afuera(s) else 'Choose the pet first (click its portrait).')
    m = datos(c, x)
    v = _n(d.get('動態資料1'))
    fo = forma(c, m['pid']) or {}
    if f in ('3', '6', '28', '33') and (m.get('hp') or 0) <= 0:
        return False, c.s(604)
    if f == '4':
        if (m.get('hp') or 0) <= 0:
            return False, c.s(604)
        if m['sac'] >= SAC_MAX:
            return False, c.s(957)
        m['sac'] = min(SAC_MAX, m['sac'] + v)
        msg = c.s(969, v)
    elif f == '5':
        if m['ini'] >= INI_MAX:
            return False, c.s(958)
        m['ini'] = min(INI_MAX, m['ini'] + v)
        msg = c.s(956, v, defecto=f"The pet's intimacy increases by {v}.")
    elif f == '3':
        if etapa_idx(fo) != v or int(m.get('renac') or 0) != _n(d.get('動態資料2')):
            return False, 'This item cannot be used on this pet.'
        if not _n(fo.get('升階等級')):
            return False, 'This pet cannot evolve any further.'
        if m['nivel'] < _n(fo.get('升階等級')):
            return False, f"The pet must reach level {_n(fo.get('升階等級'))}."
        if not evolucionar(s, x, afuera(s).get(m['uid'])):
            return False, 'This pet cannot evolve any further.'
        msg = ''
    elif f == '6' and not (x_obj or {}).get('gexp'):
        if m.get('gema'):
            return False, c.s(944)
        if int(it.get('nivel_req') or 0) > p.get('nivel', 1):
            return False, f"Level {it['nivel_req']} required."
        m['gema'] = {'id': int(it['id']), 'cap': v, 'pct': _n(d.get('動態資料2')), 'exp': 0}
        msg = c.s(2277)
    elif f in ('6', '28'):                              # EXP guardada (gema llena) o esencia, a la mascota
        if time.time() < float(m.get('digiere') or 0):
            return False, 'The pet is still digesting experience.'
        exp = int((x_obj or {}).get('gexp') or 0) if f == '6' else exp_esencia(c, d, 'mascota')
        if m['nivel'] >= p.get('nivel', 1):
            return False, c.s(2397)
        hz = _n(d.get('常駐法術'))
        dur = _n((c.hechizo_datos(hz) or {}).get('持續時間')) if hz else 0
        if dur > 0:
            m['digiere'] = time.time() + dur
        subir_niveles(s, x, exp)
        msg = f"{m['nombre']} gains {exp} experience."
    elif f == '29':
        if m.get('digiere') and time.time() < float(m['digiere']):
            m['digiere'] = 0
        else:                                           # (h) si la mascota no digiere nada, el del dueño
            antes = len(p.get('buffs') or [])
            p['buffs'] = [b for b in p.get('buffs') or [] if not 4960 <= int(b.get('hz') or 0) <= 4969]
            if len(p['buffs']) == antes:
                return False, 'There is nothing to digest.'
            if s.j is not None:
                s.j.yo()
        msg = 'The experience has been digested.'
    elif f == '33':
        exito = random.random() * 100 < prob_sopa(int(m['pot']))
        delta = v if exito else _n(d.get('動態資料2'))
        m['pot'] = max(0, int(m['pot']) + delta)
        msg = f"Potential {'+' if delta >= 0 else ''}{delta} ({'success' if exito else 'failure'})."
    else:
        return False, ''
    mandar(s)
    s.mandar(_items_vista(s))
    return True, msg


def cristal(s, it, d, x):
    """使用公式 49 (Pet Life Crystal): cura a todas las sacadas vivas con el 常駐法術 (4950: hp), d1 cargas (h: comparte
    el enfriamiento con la pocion roja de mascota, que aca no se cuenta)."""
    c = s.c
    vivas = [(u, e) for u, e in afuera(s).items() if e is not None and not e.muerto]
    if not vivas:
        return False, c.s(2379)
    hd = c.hechizo_datos(_n(d.get('常駐法術'))) or {}
    hp = _n(hd.get('hp'))
    for u, e in vivas:
        _, _, y = buscar(s.p, u)
        mx = stats(c, y['m'])['hp_max'] if y else e.hp
        e.hp = min(mx, e.hp + hp)
        if y:
            y['m']['hp'] = int(e.hp)
        e.mapa.difundir({'t': 'hp', 'id': e.id, 'hp': round(100 * e.hp / max(1, mx))})
    if x is not None:
        if x.get('cargas') is None:
            x['cargas'] = _n(d.get('動態資料1')) or 1
        x['cargas'] -= 1
        if x['cargas'] <= 0:
            for k, y in enumerate(s.p['bolsa']):
                if y is x:
                    s.p['bolsa'][k] = None
    mandar(s)
    s.mandar(_items_vista(s))
    return True, f'Your pets recover {hp} HP.'


def sacar_gema(s, uid):
    """Comando 3 (C->S 62 [netId][3], tras la confirmacion 938): la gema vuelve a la mochila con su EXP (objeto +0x78).
    945 si no esta llena (h: regla mascota_gema_llena) y la intimidad baja mascota_gema_ini (970; h)."""
    import items as _items
    c, p = s.c, s.p
    _, _, x = buscar(p, int(uid or 0))
    if x is None:
        return
    m = x['m']
    g = m.get('gema')
    if not g:
        return s.aviso(c.s(946), 'malo')
    if c.regla('mascota_gema_llena') and g['exp'] < g['cap']:
        return s.aviso(c.s(945), 'malo')
    if not _items.cabe(c, p, g['id'], 1):
        return s.aviso(c.s(376, defecto='Your backpack is full.'), 'malo')
    k = _items.agregar(c, p, g['id'], 1)
    nuevo = next((y for y in reversed(p['bolsa']) if y and y['item'] == g['id'] and not y.get('gexp')), None)
    if nuevo is not None:
        nuevo['gexp'] = g['exp']
    m['gema'] = None
    m['ini'] = max(0, m['ini'] - int(c.regla('mascota_gema_ini') or 0))
    mandar(s)
    s.mandar(_items_vista(s))


def gema_vista(c, m):
    g = m.get('gema')
    if not g:
        return None
    return {'id': g['id'], 'icono': (c.item(g['id']) or {}).get('icono', 0), 'exp': g['exp'], 'cap': g['cap'], 'pct': g['pct']}


import content as _contenido
for _k, _v in {'mascota_evo_auto': 0, 'mascota_gema_llena': 1, 'mascota_gema_ini': 10, 'mascota_fus_pot': 10,
               'mascota_fus_exp': 10}.items():
    _contenido.REGLAS.setdefault(_k, _v)


# ---------------------------------------------------------------- los buffs de "todas las mascotas" (las pociones del mall)
# Los objetos con 使用目標 目標寵物, sin 使用公式 y con un 常駐法術 cuyo 對象 es 只有寵物 (Pet Strength Potion: atk +120,
# 2x Pet EXP Card: 經驗加倍 100...) o el Pet Protection Scroll (4625): "all pets" durante 持續時間. Quedan en el dueño
# (p['buffs_mascota']) para que las mascotas que se saquen despues tambien los tengan.
def buffs(s):
    """[(buff, datos del hechizo)] vigentes."""
    ahora = time.time()
    l = [b for b in s.p.get('buffs_mascota') or [] if b.get('hasta', 0) > ahora]
    if len(l) != len(s.p.get('buffs_mascota') or []):
        s.p['buffs_mascota'] = l
    return [(b, s.c.hechizo_datos(b['hz']) or {}) for b in l]


def es_buff_mascotas(c, it, d):
    hz = _hab._n(d.get('常駐法術'))
    if not hz or d.get('使用公式') or d.get('使用目標') != '目標寵物':
        return False
    hd = c.hechizo_datos(hz) or {}
    return hd.get('對象') == '只有寵物' or hz in (c.regla('mascota_proteccion_hz') or [])


def usar_buff(s, it, d):
    """(ok, msg)."""
    c = s.c
    hz = _hab._n(d.get('常駐法術'))
    hd = c.hechizo_datos(hz) or {}
    dur = _hab._n(hd.get('持續時間')) or 1800
    clave = _hab._n(hd.get('高權位')) or -hz
    l = [b for b in s.p.get('buffs_mascota') or [] if b.get('clave') != clave and b.get('hasta', 0) > time.time()]
    l.append({'hz': hz, 'clave': clave, 'hasta': time.time() + dur})
    s.p['buffs_mascota'] = l
    for e in afuera(s).values():
        if e is not None and not e.muerto:
            aplicar_buffs(s, e)
    h = c.hechizo(hz) or {}
    return True, f"{h.get('nombre') or it['nombre']}: {dur // 60} min for all your pets."


def aplicar_buffs(s, e):
    """Pone en la mascota e los buffs vigentes del dueño (lo que les queda de tiempo)."""
    ahora = time.time()
    for b, hd in buffs(s):
        mods = {}
        _hab._mods_de(hd, mods)
        if not mods:
            continue                            # (EXP y proteccion no tocan los atributos)
        d2 = dict(hd, **{'持續時間': str(max(1, int(b['hasta'] - ahora)))})
        try:
            e.poner_estado(s.j, b['hz'], d2)
        except Exception:
            pass
