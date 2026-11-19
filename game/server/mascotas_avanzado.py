"""Reencarnacion (轉生, 68102), secretos (寵物奧義, 68150 / 68180) y crianza de bestias fantasma (幻獸培養皿, 61646) de las
mascotas. Ver docs/re/notas_mascotas2.md §4-§6.

Del cliente:
  - Jalea (使用公式 18 en una 一般, 物品等級 = nivel exigido, d1 = reencarnaciones que ya tiene: 3861): pone la mascota "en
    reencarnacion" (+0x146, no se puede sacar: 2304). Su energia (+0x144) sube con pociones (52 d1 1, |d2| = energia;
    d2 < 0: si falla resta, 3862) y mezclas (52 d1 2, +d2 % de exito). Probabilidad (FUN_005c7db0): escalon de
    energia + |d2| <= 100/120/140/160/180/190/mas -> 100/80/60/40/20/10/5 %, + la mezcla. Con >= 100 se reencarna
    (C->S 0x16 [106]); el contador es "Reincarnations: %d/10" (2299).
  - Secretos: el objeto 寵物奧義 (18, d1 = magia 601-710) se aprende (3855); 10 casillas, la i abierta si i < reencarnaciones
    (3858), C->S 0x54 [107][mascota][casilla][magia] (0 = quitar). 4016 si no la aprendio.
  - Crianza: el huevo (幻獸培養皿 sin 使用公式, d1 = tabla de drop con las mascotas, d2 = energia) recibe una mascota
    guardada con 培育點數 >= 0 (3773); aporta 培育點數 + round(0.2 x suma de las de sus secundarias de fusion)
    (FUN_00512880). Una conversion a la vez; S->C 385 [segundos][huevo]; con la energia llena 61653 la despierta
    (C->S 0x16 [93]). Las lagrimas (51: d1 1 -> d2 %, d1 2 -> d2 minutos) acortan la espera (3755, 3753).
Lo que decide el servidor original y no se conoce (reglas (h)):
  - las validaciones de la jalea: etapa 頂階V段 (3851), nivel (3850), rareza 精英 o mas ("middle level", 3852), potencial
    >= 轉生需求潛能 (2290), maximo 10 (2291); la energia +1 por hora hasta 100 (texto de la jalea);
  - la reencarnacion sigue la guia oficial (al2.uj.com.tw, 寵物轉生): empieza en el nivel 10 x reencarnaciones, conserva
    del potencial y de los verdes el % de CONSERVA segun la energia (+5 % de verdes por reencarnacion previa); (h) que
    siga con la misma forma (la guia dice que vuelve a la original y a la rareza inicial);
  - la regla de casilla 3863: la casilla (1..10) >= 所屬階層 de la magia; los secretos pasivos (對象 自己) se los pone la
    mascota en pelea, los de ataque los lanza como sus skills;
  - el tiempo de conversion: crianza_seg_por_punto segundos por punto (h), la energia se suma al terminar y la mascota
    invertida se pierde al empezar; al despertar se sortea una mascota de la tabla d1 (prob / factor).
"""
import json
import random
import time

ESCALON = [(100, 100), (120, 80), (140, 60), (160, 40), (180, 20), (190, 10)]
# lo que conserva al reencarnar segun la energia (al2.uj.com.tw, 寵物轉生): (tope, % de los verdes, % del potencial);
# los verdes ademas +5 % por cada reencarnacion que ya tenia
CONSERVA = [(100, 5, 25), (120, 10, 30), (140, 15, 35), (160, 20, 40), (180, 30, 50), (190, 40, 60), (200, 50, 70)]
RAREZA_MIN = ('精英', '英雄', '傳說', '史詩', '太古')
REGLAS = {'renacer_pot': 50, 'crianza_seg_por_punto': 60}


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _ms():
    import mascotas
    return mascotas


def _items():
    import items
    return items


def _r(c, k):
    v = c.regla(k)
    return REGLAS[k] if v is None else v


# ---------------------------------------------------------------- reencarnacion
def prob(energia, pocion_d2, mezcla_d2):
    v = energia + abs(pocion_d2)
    base = next((p for tope, p in ESCALON if v <= tope), 5)
    return min(100, base + max(0, mezcla_d2))


def _subir_energia(m):
    """+1 por hora hasta 100 (texto de la jalea)."""
    if not m.get('renac_en'):
        return
    ahora = time.time()
    t = float(m.get('renac_t') or ahora)
    horas = int((ahora - t) // 3600)
    if horas > 0:
        if int(m.get('renac_e') or 0) < 100:
            m['renac_e'] = min(100, int(m.get('renac_e') or 0) + horas)
        m['renac_t'] = t + horas * 3600


def jalea(s, x, it, d):
    """使用公式 18 (una 一般) sobre la mascota: la pone en reencarnacion. Devuelve (hecho, mensaje)."""
    ms = _ms()
    c = s.c
    m = ms.datos(c, x)
    fo = ms.forma(c, m['pid']) or {}
    if int(m.get('renac') or 0) >= 10:
        return False, c.s(2291, defecto='The pet has reached the maximum number of reincarnations.')
    if _n(d.get('動態資料1')) != int(m.get('renac') or 0):
        return False, c.s(3861, defecto='The number of pet reincarnations does not match.')
    if fo.get('階段') != '頂階V段':
        return False, c.s(3851, defecto='The pet must reach the top stage V.')
    if m['nivel'] < _n(d.get('物品等級')):
        return False, c.s(3850, _n(d.get('物品等級')), defecto=f"The pet must reach level {_n(d.get('物品等級'))}.")
    if fo.get('稀有度') not in RAREZA_MIN:
        return False, c.s(3852, c.s(2294), defecto='The pet rarity is not high enough.')
    if int(m['pot']) < _n(fo.get('轉生需求潛能')):
        return False, c.s(2290, _n(fo.get('轉生需求潛能')), defecto='Not enough potential.')
    if m.get('renac_en'):
        return False, 'The pet is already being reincarnated.'
    if m['uid'] in ms.afuera(s):
        ms.retirar(s, m['uid'])
    m['renac_en'], m['renac_e'], m['renac_t'] = True, 0, time.time()
    return True, c.s(3857, m['nombre'], defecto=f"{m['nombre']} begins reincarnation!")


def vista_renacer(s, k):
    ms = _ms()
    c, p = s.c, s.p
    x = p['bolsa'][k] if 0 <= k < len(p['bolsa']) else None
    if not x or not (x.get('m') or {}).get('renac_en'):
        return None
    m = x['m']
    _subir_energia(m)
    fo = ms.forma(c, m['pid']) or {}
    return {'t': 'renacer', 'k': k, 'uid': m['uid'], 'nombre': m['nombre'], 'energia': int(m.get('renac_e') or 0),
            'renac': int(m.get('renac') or 0), 'retrato': _n(fo.get('頭像編號')), 'icono': (c.item(x['item']) or {}).get('icono', 0),
            'pociones': _pociones(c, p)}


def _pociones(c, p):
    out = {}
    for x in p['bolsa']:
        it = c.item(x['item']) if x else None
        d = _items().datos(it) if it else {}
        if d.get('使用公式') == '52':
            e = out.setdefault(int(x['item']), {'id': int(x['item']), 'cant': 0, 'icono': it.get('icono', 0), 'nombre': it['nombre'],
                                                 'tipo': _n(d.get('動態資料1')), 'd2': _n(d.get('動態資料2'))})
            e['cant'] += x['cant']
    return list(out.values())


def inyectar(s, k, pocion, mezcla=0):
    """C->S 0x54 [105][mascota][idPocion][idMezcla]: ids de plantilla."""
    c, p = s.c, s.p
    I = _items()
    x = p['bolsa'][k] if 0 <= k < len(p['bolsa']) else None
    if not x or not (x.get('m') or {}).get('renac_en'):
        return
    m = x['m']
    _subir_energia(m)
    dp = I.datos(c.item(int(pocion)) or {})
    if dp.get('使用公式') != '52' or _n(dp.get('動態資料1')) != 1 or I.cuantos(p, int(pocion)) <= 0:
        return s.aviso('Put an energy potion in the potion square.', 'malo')
    dm = I.datos(c.item(int(mezcla)) or {}) if mezcla else {}
    if mezcla and (dm.get('使用公式') != '52' or _n(dm.get('動態資料1')) != 2 or I.cuantos(p, int(mezcla)) <= 0):
        mezcla, dm = 0, {}
    e = int(m.get('renac_e') or 0)
    if e >= 200:
        return s.aviso(c.s(2303, defecto='The energy is full!'), 'malo')
    d2 = _n(dp.get('動態資料2'))
    pr = prob(e, d2, _n(dm.get('動態資料2')))
    I.quitar(c, p, int(pocion), 1)
    if mezcla:
        I.quitar(c, p, int(mezcla), 1)
    if random.random() * 100 < pr:
        m['renac_e'] = min(200, e + abs(d2))
        s.aviso(c.s(3853, m['nombre'], abs(d2), defecto=f"{m['nombre']} reincarnation energy increased by {abs(d2)} points"), 'sistema')
    elif d2 < 0:
        m['renac_e'] = max(0, e - abs(d2))
        s.aviso(c.s(3862, m['nombre'], abs(d2), defecto=f"{m['nombre']} reincarnation energy reduced by {abs(d2)} points"), 'malo')
    else:
        s.aviso(c.s(3860, defecto='Pets have no reaction after eating it.'), 'malo')
    s.mandar(I.vista(c, p))
    v = vista_renacer(s, k)
    if v:
        s.mandar(v)


def reencarnar(s, k):
    """C->S 0x16 [106][mascota] con energia >= 100 (2289, 3854: se abre una casilla de secreto)."""
    ms = _ms()
    c, p = s.c, s.p
    x = p['bolsa'][k] if 0 <= k < len(p['bolsa']) else None
    if not x or not (x.get('m') or {}).get('renac_en'):
        return
    m = x['m']
    _subir_energia(m)
    e = int(m.get('renac_e') or 0)
    if e < 100:
        return s.aviso(c.s(2301, defecto='Reincarnation is possible when the energy reaches 100.'), 'malo')
    antes = int(m.get('renac') or 0)
    _, verde_pct, pot_pct = next((x for x in CONSERVA if e <= x[0]), CONSERVA[-1])
    verde_pct += 5 * antes
    m['renac'] = antes + 1
    m['renac_en'], m['renac_e'] = False, 0
    # "Reincarnations 0 through 10 start at levels 1, 10, 20 … 100"
    m['nivel'] = 10 * m['renac']
    m['exp'] = ms.exp_nivel(c, m['nivel'])
    m['pot'] = int(m['pot']) * pot_pct // 100
    viejo = dict(m.get('plus') or {})
    m['plus'] = ms._tirar_plus(ms.forma(c, m['pid']) or {})
    for kk, v in viejo.items():                   # conserva parte de los verdes que tenia
        m['plus'][kk] = int(m['plus'].get(kk, 0)) + int(v) * verde_pct // 100
    st = ms.stats(c, m)
    m['hp'], m['mp'] = st['hp_max'], st['mp_max']
    nombre = (ms.forma(c, m['pid']) or {}).get('name', m['nombre'])
    s.aviso(c.s(2289, nombre, defecto=f'The pet is reincarnated as {nombre}!'), 'nivel')
    s.aviso(c.s(3854, nombre, defecto='%s was reincarnated successfully and opened a new secret.'), 'sistema')
    s.mandar(_items().vista(c, p))
    s.mandar({'t': 'renacer', 'k': k, 'cerrar': True})


# ---------------------------------------------------------------- secretos
def aprender_secreto(s, x, d):
    """El objeto 寵物奧義 (18, d1 = magia) sobre la mascota."""
    ms = _ms()
    c = s.c
    m = ms.datos(c, x)
    hz = _n(d.get('動態資料1'))
    h = c.hechizo(hz)
    if not h:
        return False, 'Nothing happens.'
    apr = set(m.get('sec_apr') or [])
    if hz in apr:
        return False, 'The pet has already learned this secret.'
    m['sec_apr'] = sorted(apr | {hz})
    secretos_mandar(s, m)
    return True, c.s(3855, m['nombre'], h.get('nombre', ''), defecto=f"{m['nombre']} successfully learned {h.get('nombre', '')} skill")


def secretos_vista(c, m):
    """Lo aprendido agrupado por 高權位 con el de mayor 低權位 (FUN_005c8a40) y las 10 casillas."""
    grupos = {}
    for hz in m.get('sec_apr') or []:
        d = c.hechizo_datos(hz) or {}
        g = _n(d.get('高權位')) or -hz
        if g not in grupos or _n(d.get('低權位')) > _n((c.hechizo_datos(grupos[g]) or {}).get('低權位')):
            grupos[g] = hz
    uno = lambda hz: {'hz': hz, 'nombre': (c.hechizo(hz) or {}).get('nombre', ''), 'icono': (c.hechizo(hz) or {}).get('icono', 0),
                      'nivel': _n((c.hechizo_datos(hz) or {}).get('低權位')), 'capa': _n((c.hechizo_datos(hz) or {}).get('所屬階層')),
                      'desc': (c.hechizo_datos(hz) or {}).get('desc', '')} if hz else None
    return {'t': 'secretos', 'uid': m['uid'], 'nombre': m['nombre'], 'renac': int(m.get('renac') or 0),
            'lista': [uno(hz) for hz in sorted(grupos.values())][:40],
            'casillas': [uno(hz) for hz in (list(m.get('secretos') or []) + [0] * 10)[:10]]}


def secretos_mandar(s, m):
    s.mandar(secretos_vista(s.c, m))


def poner_secreto(s, uid, casilla, hz):
    """C->S 0x54 [107][mascota][casilla][magia] (0 = quitar)."""
    ms = _ms()
    c = s.c
    _, _, x = ms.buscar(s.p, int(uid or 0))
    if x is None:
        return
    m = x['m']
    casilla, hz = int(casilla), int(hz or 0)
    if not 0 <= casilla < 10:
        return
    if casilla >= int(m.get('renac') or 0):
        return s.aviso(c.s(3858, defecto='This grid has not been opened yet!'), 'malo')
    sec = (list(m.get('secretos') or []) + [0] * 10)[:10]
    if hz:
        if hz not in (m.get('sec_apr') or []):
            return s.aviso(c.s(4016, defecto='Pets have not learned this secret.'), 'malo')
        capa = _n((c.hechizo_datos(hz) or {}).get('所屬階層'))
        if casilla + 1 < capa:
            return s.aviso(c.s(3863, capa, defecto=f'This mystery must be equipped in a skill slot above Lv.{capa}'), 'malo')
        g = _n((c.hechizo_datos(hz) or {}).get('高權位'))
        sec = [0 if v and _n((c.hechizo_datos(v) or {}).get('高權位')) == g else v for v in sec]
    sec[casilla] = hz
    m['secretos'] = sec
    if hz:
        s.aviso(c.s(3856, defecto='Installed.'), 'sistema')
    secretos_mandar(s, m)


def secretos_de(m):
    return [hz for hz in (m.get('secretos') or [])[:int(m.get('renac') or 0)] if hz]


# ---------------------------------------------------------------- crianza de bestias fantasma
def puntos(c, x):
    """培育點數 + round(0.2 x suma de max(0, 培育點數) de sus secundarias); -1 si no se puede (3773)."""
    ms = _ms()
    m = ms.datos(c, x)
    propio = _n((ms.forma(c, m['pid']) or {}).get('培育點數'), -1)
    if propio < 0:
        return -1
    extra = sum(max(0, _n((ms.forma(c, pid) or {}).get('培育點數'))) for pid in m.get('fus') or [])
    return propio + int(round(0.2 * extra + 1e-9))


def _huevo(c, x):
    it = c.item(x['item']) if x else None
    d = _items().datos(it) if it else {}
    return (it or {}).get('categoria') == '幻獸培養皿' and not d.get('使用公式'), d


def conversion(p):
    """(k, huevo) con la conversion en marcha, o (None, None)."""
    for k, x in enumerate(p['bolsa']):
        if x and x.get('conv'):
            return k, x
    return None, None


def vista_crianza(s, k):
    c, p = s.c, s.p
    x = p['bolsa'][k] if 0 <= k < len(p['bolsa']) else None
    ok, d = _huevo(c, x)
    if not ok:
        return None
    terminar(s)
    kc, xc = conversion(p)
    t = c.botin(_n(d.get('動態資料1'))) or {}
    posibles = []
    for e in (t.get('items') or [])[:20]:
        i, pr = int(e['item']), int(e.get('prob') or 0)
        it = c.item(i) or {}
        posibles.append({'id': i, 'nombre': it.get('nombre', ''), 'icono': it.get('icono', 0), 'prob': pr})
    return {'t': 'crianza', 'k': k, 'energia': int(x.get('energia') or 0), 'necesita': _n(d.get('動態資料2')),
            'conv': (int(xc['conv']['fin'] - time.time()) if xc else 0), 'este': kc == k, 'posibles': posibles}


def invertir(s, kh, km):
    """C->S 0x2F [91][huevo][mascota]: la mascota se va y empieza la conversion."""
    ms = _ms()
    c, p = s.c, s.p
    bol = p['bolsa']
    if not (0 <= kh < len(bol) and 0 <= km < len(bol)) or not bol[kh] or not bol[km]:
        return
    ok, d = _huevo(c, bol[kh])
    if not ok or not ms.es_mascota(c, bol[km]):
        return
    terminar(s)
    if conversion(p)[1] is not None:
        return s.aviso(c.s(3776, defecto='The egg of the fantasy beast is undergoing energy conversion.'), 'malo')
    if ms.en_uso(s, bol[km]) or (bol[km].get('m') or {}).get('renac_en'):
        return s.aviso(c.s(615, defecto='The pet is in use.'), 'malo')
    n = puntos(c, bol[km])
    if n < 0:
        return s.aviso(c.s(3773, defecto='This pet cannot be used as an energy source.'), 'malo')
    bol[km] = None
    seg = max(1, n * int(_r(c, 'crianza_seg_por_punto')))
    bol[kh]['conv'] = {'fin': time.time() + seg, 'puntos': n}
    s.mandar(_items().vista(c, p))
    s.mandar(vista_crianza(s, kh))


def terminar(s):
    """Si la conversion termino: suma la energia (3775)."""
    p = s.p
    k, x = conversion(p)
    if x is None or time.time() < x['conv']['fin']:
        return False
    x['energia'] = int(x.get('energia') or 0) + int(x['conv']['puntos'])
    x.pop('conv', None)
    s.aviso(s.c.s(3775, defecto='Energy conversion completed.'), 'sistema')
    s.mandar(_items().vista(s.c, p))
    return True


def despertar(s, kh):
    """C->S 0x16 [93][huevo] con la energia llena: sortea la mascota de la tabla d1."""
    c, p = s.c, s.p
    bol = p['bolsa']
    x = bol[kh] if 0 <= kh < len(bol) else None
    ok, d = _huevo(c, x)
    if not ok:
        return
    terminar(s)
    if int(x.get('energia') or 0) < _n(d.get('動態資料2')):
        return s.aviso('The energy is not full yet.', 'malo')
    t = c.botin(_n(d.get('動態資料1'))) or {}
    filas = [(int(e['item']), max(0, int(e.get('prob') or 0))) for e in (t.get('items') or [])]
    total = sum(pr for _, pr in filas)
    if not filas or total <= 0:
        return s.aviso('Nothing happens.', 'malo')
    r, sale = random.random() * total, filas[-1][0]
    for i, pr in filas:
        r -= pr
        if r < 0:
            sale = i
            break
    bol[kh] = None
    _items().agregar(c, p, sale, 1)
    s.aviso(f"The phantom beast {(c.item(sale) or {}).get('nombre', '')} wakes up!", 'nivel')
    s.mandar(_items().vista(c, p))
    s.mandar({'t': 'crianza', 'k': kh, 'cerrar': True})


def lagrimas(s, d):
    """使用公式 51: d1 1 -> d2 % de lo que falta; d1 2 -> d2 minutos (3755 / 3753)."""
    c, p = s.c, s.p
    terminar(s)
    k, x = conversion(p)
    if x is None:
        return False, c.s(3753, defecto='There is no phantom beast undergoing energy conversion.')
    falta = max(0, x['conv']['fin'] - time.time())
    menos = falta * _n(d.get('動態資料2')) / 100 if _n(d.get('動態資料1')) == 1 else _n(d.get('動態資料2')) * 60
    x['conv']['fin'] -= menos
    terminar(s)
    v = vista_crianza(s, k)
    if v:
        s.mandar(v)
    return True, c.s(3755, int(menos), defecto=f'The waiting time is reduced by {int(menos)} seconds.')


import content as _contenido
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)
