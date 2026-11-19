"""Las habilidades (技能) de MAO: cuales tiene cada clase, donde van en la
ventana, como se aprenden y suben, que suman las pasivas y los buffs, y el
dano de las de ataque.

De donde sale cada regla:
  - LA VENTANA (wnd06.xml, ventana 36000 "Skill") tiene dos pestanas: Active
    (columnas Universal, la clase en dos columnas de 8 + 1 y Mysteries) y
    Passive (Universal, las dos ramas de la clase con los nombres de class.xml
    skillStr1/skillStr2 -Onslaught y Guard del Warrior- y Mysteries, cuyas
    casillas abren a los niveles 100, 112, ..., 184). Con clase avanzada
    aparece "2nd Job" y la lista "Second Job Passives" (71201).
  - QUE HABILIDAD VA EN CADA CASILLA lo tiene el cliente escrito en
    FUN_0062a180 de bao.dat (columna, clase) -> lista de hechizos: COLUMNAS.
  - Cada habilidad es una LINEA de hechizos con ids consecutivos (Mighty Slash
    I..X = 1001..1010): FUN_0062c0d0 busca el nivel aprendido mirando base+k
    mientras el 群組編號 siga igual.
  - Los SECRETOS (奧義) son aparte: se aprenden de pergaminos, se agrupan por
    群組編號 (FUN_00630780, las listas "Active/Passive secret skills") y se
    ponen en las casillas Mysteries para usarlos.
  - 學習方式: 0 = se aprende de un pergamino (item 卷軸, 動態資料1 = el hechizo;
    "Sold by the Skill Vendor", "Dropped by Wind Element") o viene con la
    clase; 1 = se sube gastando EXPERIENCIA DE HABILIDAD (學習需求 = cuanta);
    2 = se compra con PUNTOS DE HABILIDAD (學習需求 = cuantos). Lo explica el
    Skill Vendor de Celestial Athens (msg 10124/10125: "Active skills gain
    skill experience by killing monsters... Passive skills gain skill points
    as their levels increase") y los textos de la ventana (string 2512 "Upgrade
    cost: %I64u Skill EXP", 2513 "Upgrade cost: %d Skill Point").
  - La experiencia de habilidad la da cada monstruo al morir (monster.xml
    技能經驗; string 503 "Gain %s skill experience points.").
  - Un personaje nuevo tiene 3 habilidades (msg 10128 del Skill Vendor: "you
    will find that there are 3 skills available"): Rush I (通用主動) y las dos
    de nivel 1 de su clase que no vienen en pergamino (Mighty Slash I y
    Defense I del Warrior).
Lo que no esta en los datos queda en content.REGLAS marcado (h).
"""
import json
import random
import re
import time

import character as _pj

# 技能限制1 -> clase. Los mas largos primero ('狂戰士' contiene '戰士').
RAMA_CLASE = [('聖域騎士', 6), ('聖域戰士', 6), ('黑暗領主', 10), ('魔法武士', 14), ('聖拳鬥士', 17), ('狂戰士', 5),
              ('風行者', 7), ('大法師', 9), ('驅魔師', 11), ('魔劍士', 13), ('武鬥家', 16), ('魔槍士', 18),
              ('迅影', 8), ('神官', 12), ('賢者', 15), ('戰士', 1), ('獵人', 2), ('法師', 3), ('牧師', 4), ('通用', 0)]
ARMA = {'近戰': 'a melee weapon', '劍': 'a sword', '弓箭': 'a bow', '盾': 'a shield', '雙手武器': 'a two-handed weapon',
        '杖': 'a staff', '大劍': 'a great sword', '雙持': 'two weapons', '彈弓': 'a slingshot', '槍': 'a spear',
        '拳套': 'fist blades', '匕首': 'a dagger', '法器': 'a magic weapon', '斧': 'an axe', '大斧': 'a big axe',
        '錘': 'a hammer', '大鎚': 'a sledgehammer'}
# lo que un buff o una pasiva suma, campo de magic.xml -> clave de character.derivados
STAT = {'atk': 'atk', 'def': 'def', 'matk': 'matk', 'mdef': 'mdef', 'accuracy': 'precision', '格擋': 'bloqueo'}
BARRA = 24                     # la barra del cliente (33500): F1..F12, 2 paginas de 12 (QUICK_COMMAND_PAGE 0 / 1, quickcmd.lua)
SI = '是'
# elementos: campo de ataque y probabilidad del hechizo / monstruo, resistencia del
# monstruo (monster.xml) y del jugador (stats de los items). magic.xml: DEFINE
# 無屬性 0, 火屬性 1, 雷屬性 2, 冰屬性 3, 暗屬性 4.
ELEMENTOS = {'fuego': ('火焰攻擊', '火焰機率', 'res_fire'), 'rayo': ('雷電攻擊', '雷電機率', 'res_lightning'),
             'hielo': ('寒冰攻擊', '寒冰機率', 'res_ice'), 'corrosion': ('腐蝕攻擊', '腐蝕機率', '暗影防禦')}
MONSTRUO_ELEM = {'fuego': ('火焰攻擊', '火焰機率'), 'rayo': ('雷電攻擊', '雷電機率'), 'hielo': ('寒冰攻擊', '寒冰機率'),
                 'corrosion': ('暗影攻擊', '暗影機率')}
# 魔法狀態: numeros de bit de los DEFINE de magic.xml (沉默 0x2, 封招 0x4, 暈眩 0x7,
# 捆綁 0x8, 麻痺 0x18, 恐懼 0x807, 媚惑 0x1000, 隱身 0x100, 隱遁 0x100000...): bit n = 1 << (n-1)
B_INMOVIL, B_SILENCIO, B_SELLO, B_ATADO, B_SIN_GOLPE = 1, 2, 3, 4, 5
B_INVISIBLE, B_MIEDO, B_ENCANTO, B_SIGILO = 9, 12, 13, 21
B_INMUNE_FISICO, B_INMUNE_MAGIA = 29, 30
# inmunidades de monster.xml a cada bit
INMUNIDAD = {B_INMOVIL: ('免疫暈', '免疫無法動作'), B_SILENCIO: ('免疫無法施法',), B_SELLO: ('免疫無法施招',),
             B_ATADO: ('免疫無法移動',), B_SIN_GOLPE: ('免疫無法動作',), B_MIEDO: ('免疫隨機亂跑',), B_ENCANTO: ('免疫媚惑',)}


def estado_de(bs):
    """El globo de estado que el cliente dibuja sobre la cabeza (shape/emot: em048
    las estrellas de aturdido, em056 miedo...) segun los bits de 魔法狀態."""
    if B_MIEDO in bs:
        return 'miedo'
    if B_ENCANTO in bs:
        return 'encanto'
    if B_INMOVIL in bs:
        return 'aturdido'
    if B_ATADO in bs:
        return 'atado'
    if B_SILENCIO in bs:
        return 'silencio'
    if B_SELLO in bs:
        return 'sellado'
    if bs & {B_INVISIBLE, B_SIGILO}:
        return 'invisible'
    return None


def bits(d):
    """Los bits de 魔法狀態 de un hechizo ('1,2,3,4,5' -> {1, 2, 3, 4, 5})."""
    out = set()
    for x in str((d or {}).get('魔法狀態') or '').split(','):
        x = x.strip()
        if x.isdigit():
            out.add(int(x))
    return out


def clase_de_rama(rama):
    if not rama or rama.startswith('寵物'):
        return None
    for pre, k in RAMA_CLASE:
        if rama.startswith(pre):
            return k
    return None


def _n(v, defecto=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return defecto


# ------------------------------------------------------------------ las columnas del cliente
# FUN_0062a180 de bao.dat, tal cual: (columna, clase base) -> hechizos base de
# cada casilla. Columna 0 = Universal activa, 1 = la clase activa (17: las 8 de
# la izquierda, la de abajo al medio y las 8 de la derecha), 3 = Universal
# pasiva, 4 / 5 = las dos ramas pasivas.
COL_ACTIVA_UNIVERSAL = [101, 111, 121, 131, 141, 151, 161, 171]
COL_PASIVA_UNIVERSAL = [301, 311, 321, 331, 341, 351, 361, 371]
COL_ACTIVA = {
    1: [1001, 1021, 1041, 1061, 1081, 1101, 1121, 1141, 1161, 1011, 1031, 1051, 1071, 1091, 1111, 1131, 1151],
    2: [1501, 1521, 1541, 1561, 1581, 1601, 1621, 1641, 1661, 1511, 1531, 1551, 1571, 1591, 1611, 1631, 1651],
    3: [2001, 2021, 2041, 2061, 2081, 2101, 2121, 2141, 2161, 2011, 2031, 2051, 2071, 2091, 2111, 2131, 2151],
    4: [2501, 2521, 2541, 2561, 2581, 2601, 2621, 2641, 2661, 2511, 2531, 2551, 2571, 2591, 2611, 2631, 2651],
    13: [9781, 9801, 9821, 9841, 9861, 9881, 9901, 9921, 9941, 9791, 9811, 9831, 9851, 9871, 9891, 9911, 9931],
    16: [30001, 30021, 30041, 30061, 30081, 30101, 30121, 30141, 30161, 30011, 30031, 30051, 30071, 30091, 30111,
         30131, 30151]}
COL_RAMA1 = {1: [1301, 1311, 1321, 1331, 1341, 1351, 1361, 1371], 2: [1801, 1811, 1821, 1831, 1841, 1851, 1861, 1871],
             3: [2301, 2311, 2321, 2331, 2341, 2351, 2361, 2371], 4: [2801, 2811, 2821, 2831, 2841, 2851, 2861, 2871],
             13: [10021, 10031, 10041, 10051, 10061, 10071, 10081, 10091],
             16: [30171, 30191, 30211, 30231, 30251, 30271, 30291, 30311]}
COL_RAMA2 = {1: [1381, 1391, 1401, 1411, 1421, 1431, 1441, 1451], 2: [1881, 1891, 1901, 1911, 1921, 1931, 1941, 1951],
             3: [2381, 2391, 2401, 2411, 2421, 2431, 2441, 2451], 4: [2881, 2891, 2901, 2911, 2921, 2931, 2941, 2951],
             13: [10101, 10111, 10121, 10131, 10141, 10151, 10161, 10171],
             16: [30181, 30201, 30221, 30241, 30261, 30281, 30301, 30321]}
# columna 7 ("2nd Job", 39 casillas): Excitation (3611) y 38 lineas de a 10 ids
_BASE7 = {5: 0x195b, 6: 0x1af5, 7: 0x1c8f, 8: 0x1e29, 9: 0x1fc3, 10: 0x215d, 11: 0x22f7, 12: 0x2491, 17: 0x779d,
          18: 0x792d}
# columna 9 ("Second Job Passives", 16)
_BASE9 = {5: 0x44cb, 6: 0x456b, 7: 0x460b, 8: 0x46ab, 9: 0x474b, 10: 0x47eb, 11: 0x488b, 12: 0x492b, 14: 0x49cb,
          15: 0x4a6b, 17: 0x7c07, 18: 0x7ca7}
# las casillas Mysteries pasivas: wnd06.xml 71401..71408 "Open when character level is N"
MISTERIO_PASIVO_NIVEL = [100, 112, 124, 136, 148, 160, 172, 184]
MISTERIOS_ACTIVOS = 8          # 36090..36097


def col_segunda_activa(k):
    k = int(k)
    if k == 14:
        f = lambda i: i * 10 + 0x281f if i < 32 else (i - 32) * 10 + 0x74d7 if i < 36 else (i - 36) * 10 + 0x7d47
    elif k == 15:
        f = lambda i: i * 10 + 0x4007 if i < 32 else (i - 32) * 10 + 0x74ff if i < 36 else (i - 36) * 10 + 0x7d83
    elif k in _BASE7:
        f = lambda i: i * 10 + _BASE7[k]
    else:
        return []
    return [0xe1b] + [f(i) for i in range(1, 39)]


def col_segunda_pasiva(k):
    return [i * 10 + _BASE9[int(k)] for i in range(16)] if int(k) in _BASE9 else []


def base_de(k):
    return _pj.BASE_CLASE.get(int(k or 0), int(k or 0))


def es_avanzada(k):
    return int(k or 0) not in (0, 1, 2, 3, 4, 13, 16)


# ------------------------------------------------------------------ el indice
RELLENO = re.compile(r'Reserve|保留|Secret Area|Mystery Area|Reserve Area')
ROMANO = re.compile(r'\s*[IVX]+$')


def _filas(c):
    def f():
        out = {}
        for r in c.q('select id, nombre, icono, rama, nivel, nivel_req, datos from hechizos'):
            d = json.loads(r['datos'])
            out[r['id']] = {'id': r['id'], 'nombre': r['nombre'] or '', 'icono': r['icono'], 'rama': r['rama'] or '',
                            'nivel': r['nivel'] or 0, 'req': r['nivel_req'] or 0, 'grupo': _n(d.get('群組編號'), -1),
                            'aprende': _n(d.get('學習方式'), -1), 'costo': _n(d.get('學習需求'))}
        return out
    return c._c('hab_filas', f)


def _linea(filas, base):
    """Los niveles de una linea de la ventana: base, base+1... mientras el
    群組編號 no cambie (FUN_0062c0d0)."""
    b = filas.get(base)
    if not b or RELLENO.search(b['nombre']):
        return None
    niveles = {}
    for k in range(10):
        f = filas.get(base + k)
        if not f or f['grupo'] != b['grupo'] or RELLENO.search(f['nombre']):
            break
        niveles[k + 1] = f
    return niveles or None


def indice(c):
    """{clave: linea}. Las de la ventana tienen clave = su hechizo base (1001 =
    Mighty Slash); los secretos, el id mas bajo de su 群組編號."""
    def f():
        filas = _filas(c)
        lineas, por_hz = {}, {}

        def poner(base, columna, clase):
            if base in lineas:
                return
            nv = _linea(filas, base)
            if not nv:
                return
            rama = nv[1]['rama'] or filas[base]['rama']
            lineas[base] = {'grupo': base, 'columna': columna, 'clase': clase, 'rama': rama,
                            'nombre': ROMANO.sub('', nv[1]['nombre']).strip() or nv[1]['nombre'],
                            'niveles': nv, 'max': max(nv), 'min': 1, 'pasiva': '被動' in rama, 'secreta': False}
            for n in nv.values():
                por_hz[n['id']] = base

        for b in COL_ACTIVA_UNIVERSAL:
            poner(b, 'activa_universal', 0)
        for b in COL_PASIVA_UNIVERSAL:
            poner(b, 'pasiva_universal', 0)
        for k, lst in COL_ACTIVA.items():
            for b in lst:
                poner(b, 'activa', k)
        for tabla, nombre in ((COL_RAMA1, 'rama1'), (COL_RAMA2, 'rama2')):
            for k, lst in tabla.items():
                for b in lst:
                    poner(b, nombre, k)
        for k in list(_BASE7) + [14, 15]:
            for b in col_segunda_activa(k):
                poner(b, 'segunda_activa', 0 if b == 0xe1b else k)
        for k in _BASE9:
            for b in col_segunda_pasiva(k):
                poner(b, 'segunda_pasiva', k)
        # secretos: por 群組編號 dentro de las pestanas 奧義
        grupos = {}
        for x in filas.values():
            if '奧義' in x['rama'] and x['grupo'] > 0 and not x['rama'].startswith('寵物') \
                    and not RELLENO.search(x['nombre']) and x['nivel'] > 0:
                grupos.setdefault((x['rama'], x['grupo']), []).append(x)
        for (rama, g), xs in grupos.items():
            k = clase_de_rama(rama)
            if k is None:
                continue
            xs.sort(key=lambda x: (x['nivel'], x['id']))
            nv = {}
            for x in xs:
                nv.setdefault(x['nivel'], x)
            clave = min(x['id'] for x in xs)
            if clave in lineas:
                continue
            lineas[clave] = {'grupo': clave, 'columna': 'secreto', 'clase': k, 'rama': rama,
                             'nombre': ROMANO.sub('', nv[min(nv)]['nombre']).strip() or nv[min(nv)]['nombre'],
                             'niveles': nv, 'max': max(nv), 'min': min(nv), 'pasiva': '被動' in rama, 'secreta': True}
            for n in nv.values():
                por_hz.setdefault(n['id'], clave)
        return {'grupos': lineas, 'por_hz': por_hz}
    return c._c('hab_indice2', f)


def grupo(c, g):
    try:
        return indice(c)['grupos'].get(int(g))
    except (TypeError, ValueError):
        return None


def grupo_de(c, hz):
    return indice(c)['por_hz'].get(int(hz))


def clases_de(p):
    k = int(p.get('clase') or 0)
    return {0, base_de(k), k}


def disponible(p, info):
    """La linea es de este personaje: la Universal, las de su clase base, las de
    su clase avanzada (2nd Job) y los secretos de su clase."""
    if not info:
        return False
    k = int(p.get('clase') or 0)
    col = info['columna']
    if col in ('activa_universal', 'pasiva_universal'):
        return True
    if col in ('activa', 'rama1', 'rama2'):
        return info['clase'] == base_de(k)
    if col in ('segunda_activa', 'segunda_pasiva'):
        return es_avanzada(k) and info['clase'] in (0, k)
    return info['clase'] in clases_de(p)


def iniciales(c, clase):
    """Las 3 del principio (msg 10128 del Skill Vendor): Rush I y las primeras
    de cada columna de la clase (las dos que no vienen en pergamino)."""
    libros = c.libros()
    out = [101] if grupo(c, 101) else []
    for b in COL_ACTIVA.get(base_de(clase), []):
        info = grupo(c, b)
        if info and info['niveles'][1]['aprende'] == 0 and info['niveles'][1]['req'] <= 1 \
                and info['niveles'][1]['id'] not in libros:
            out.append(b)
    return out[1:] + out[:1]


def asegurar(c, p):
    p.setdefault('hab', {})
    p.setdefault('exp_hab', 0)
    p.setdefault('pts_hab', max(0, (int(p.get('nivel') or 1) - 1) * c.regla('puntos_hab_por_nivel')))
    p.setdefault('barra', [None] * BARRA)
    p.setdefault('buffs', [])
    p.setdefault('mist_a', [None] * MISTERIOS_ACTIVOS)
    p.setdefault('mist_p', [None] * len(MISTERIO_PASIVO_NIVEL))
    if len(p['barra']) < BARRA:
        p['barra'] += [None] * (BARRA - len(p['barra']))
    # claves viejas (de antes de las columnas) que ya no existen: fuera
    p['hab'] = {k: v for k, v in p['hab'].items() if grupo(c, k)}
    p['barra'] = [g if g is None or grupo(c, g) else None for g in p['barra']]
    if not p['hab'] and int(p.get('clase') or 0):
        dar_iniciales(c, p)
    dar_por_nivel(c, p)
    return p


def dar_iniciales(c, p):
    for k, g in enumerate(iniciales(c, p.get('clase') or 0)):
        p['hab'][str(g)] = 1
        if k < BARRA and not p['barra'][k]:
            p['barra'][k] = g


def dar_por_nivel(c, p):
    """(h) Las habilidades de 2nd Job de nivel I no tienen pergamino (Addiction I
    del Berserker, 學習方式 0, 技能等限 80): las damos al llegar a su nivel
    siendo de esa clase. Devuelve los nombres de las nuevas."""
    k = int(p.get('clase') or 0)
    if not es_avanzada(k):
        return []
    libros = c.libros()
    nuevas = []
    for b in col_segunda_activa(k) + col_segunda_pasiva(k):
        info = grupo(c, b)
        if not info or nivel(p, b):
            continue
        n1 = info['niveles'][1]
        if n1['aprende'] == 0 and n1['req'] <= int(p.get('nivel') or 1) and n1['id'] not in libros:
            p['hab'][str(b)] = 1
            nuevas.append(n1['nombre'])
            if not info['pasiva'] and b not in p['barra'] and None in p['barra']:
                p['barra'][p['barra'].index(None)] = b
    return nuevas


def olvidar_segunda(c, p):
    """Al cambiar de clase avanzada "all original career change skills will be
    forgotten" (msg de Ares en Eye of the Sky)."""
    for g in list(p['hab']):
        info = grupo(c, g)
        if info and info['columna'] in ('segunda_activa', 'segunda_pasiva') and info['clase']:
            del p['hab'][g]
            p['barra'] = [None if x == int(g) else x for x in p['barra']]


def nivel(p, g):
    return int((p.get('hab') or {}).get(str(int(g)), 0))


def hechizo_actual(c, p, g):
    info = grupo(c, g)
    lv = nivel(p, g)
    if not info or not lv:
        return None
    while lv > 0 and lv not in info['niveles']:
        lv -= 1
    return info['niveles'][lv]['id'] if lv else None


def siguiente(c, p, g):
    """Lo que cuesta el proximo nivel: {'nivel', 'req', 'costo', 'tipo'}; tipo
    'exp' (學習方式 1), 'pts' (2), 'libro' (0: pergamino), 'clase' (0 de 2nd Job:
    viene con la clase al llegar al nivel) o 'no'."""
    info = grupo(c, g)
    if not info:
        return None
    lv = nivel(p, g)
    sig = next((x for x in sorted(info['niveles']) if x > lv), None)
    if sig is None:
        return None
    n = info['niveles'][sig]
    tipo = {0: 'libro', 1: 'exp', 2: 'pts'}.get(n['aprende'], 'no')
    if tipo == 'exp' and not lv:
        tipo = 'libro'
    if tipo == 'libro' and info['columna'].startswith('segunda') and n['id'] not in c.libros():
        tipo = 'clase'
    return {'nivel': sig, 'req': n['req'], 'costo': n['costo'], 'tipo': tipo, 'hz': n['id'], 'nombre': n['nombre']}


def subir(c, p, g):
    """Sube un nivel la habilidad g (el boton + de la casilla, c2s 0x28 con el
    hechizo: FUN_00511680). Devuelve (ok, texto)."""
    info = grupo(c, g)
    if not info or not disponible(p, info):
        return False, 'Your class cannot learn that skill.'
    s = siguiente(c, p, g)
    if not s:
        return False, 'That skill is already at its highest level.'
    if s['req'] > int(p.get('nivel') or 1):
        return False, f"Level {s['req']} required."
    if s['tipo'] == 'exp':
        if p['exp_hab'] < s['costo']:
            return False, f"Not enough skill experience ({p['exp_hab']:,} / {s['costo']:,})."
        p['exp_hab'] -= s['costo']
    elif s['tipo'] == 'pts':
        if p['pts_hab'] < s['costo']:
            return False, 'Not enough skill points.'
        p['pts_hab'] -= s['costo']
    elif s['tipo'] == 'libro':
        return False, 'Learn it from a skill book (Skill Vendor or monster drops).'
    elif s['tipo'] == 'clase':
        return False, f"It comes with your class at level {s['req']}."
    else:
        return False, 'That skill cannot be learned here.'
    p['hab'][str(info['grupo'])] = s['nivel']
    return True, f"You learned {s['nombre']}."


def _niveles_por_puntos(c, p, g):
    """Los niveles de la pasiva g que se pagaron con puntos (學習方式 2) y lo que costaron, de arriba abajo."""
    info = grupo(c, g)
    if not info or not info['pasiva']:
        return []
    lv = nivel(p, g)
    return [(k, info['niveles'][k]['costo']) for k in sorted(info['niveles'], reverse=True)
            if k <= lv and info['niveles'][k]['aprende'] == 2]


def bajar_pasiva(c, p, g):
    """Wash Some Crystals (5422, 使用公式 30 sobre una habilidad): baja un nivel una pasiva y devuelve su
    punto. (ok, texto)."""
    pagos = _niveles_por_puntos(c, p, g)
    if not pagos:
        return False, 'Choose a passive skill learned with skill points.'
    k, costo = pagos[0]
    info = grupo(c, g)
    abajo = [x for x in sorted(info['niveles']) if x < k]
    if abajo:
        p['hab'][str(info['grupo'])] = abajo[-1]
    else:
        p['hab'].pop(str(info['grupo']), None)
    p['pts_hab'] = int(p.get('pts_hab') or 0) + costo
    return True, f"{info['nombre']} goes down one level; {costo} skill point{'s' if costo != 1 else ''} refunded."


def reiniciar_pasivas(c, p):
    """Reset Crystal (5423, 使用公式 30): "Reset all passive skills of the player and refund all skill
    points". Quedan los niveles que no se pagaron con puntos (los de pergamino). (ok, texto)."""
    total = 0
    for g in list(p.get('hab') or {}):
        pagos = _niveles_por_puntos(c, p, g)
        if not pagos:
            continue
        info = grupo(c, g)
        total += sum(x for _, x in pagos)
        quedan = [x for x in sorted(info['niveles']) if x <= nivel(p, g) and info['niveles'][x]['aprende'] != 2]
        if quedan:
            p['hab'][str(info['grupo'])] = quedan[-1]
        else:
            p['hab'].pop(str(info['grupo']), None)
    if not total:
        return False, 'You have no skill points spent on passive skills.'
    p['pts_hab'] = int(p.get('pts_hab') or 0) + total
    return True, f'All passive skills were reset: {total} skill points refunded.'


def aprender_libro(c, p, hz):
    """Un pergamino (卷軸) ensena el hechizo hz (y con el, su nivel)."""
    g = grupo_de(c, hz)
    info = grupo(c, g) if g else None
    if not info:
        return False, 'Nothing happens.'
    if not disponible(p, info):
        return False, 'Your class cannot learn that skill.'
    lv = next(k for k, v in info['niveles'].items() if v['id'] == int(hz))
    if info['niveles'][lv]['req'] > int(p.get('nivel') or 1):
        return False, f"Level {info['niveles'][lv]['req']} required."
    if nivel(p, g) >= lv:
        return False, 'You already know that skill.'
    p['hab'][str(g)] = lv
    if info['secreta']:
        lista = p['mist_p'] if info['pasiva'] else p['mist_a']
        libres = [i for i, x in enumerate(lista) if x is None and misterio_abierto(p, info['pasiva'], i)]
        if g not in lista and libres:
            lista[libres[0]] = g
    elif not info['pasiva'] and g not in p['barra'] and None in p['barra']:
        p['barra'][p['barra'].index(None)] = g
    return True, f"You learned {info['niveles'][lv]['nombre']}."


def misterio_abierto(p, pasivo, k):
    if not pasivo:
        return 0 <= k < MISTERIOS_ACTIVOS
    return 0 <= k < len(MISTERIO_PASIVO_NIVEL) and int(p.get('nivel') or 1) >= MISTERIO_PASIVO_NIVEL[k]


def poner_misterio(c, p, pasivo, k, g):
    """Pone un secreto aprendido en la casilla k de Mysteries (o la vacia)."""
    lista = p['mist_p'] if pasivo else p['mist_a']
    if not 0 <= k < len(lista):
        return False, ''
    if g is not None:
        info = grupo(c, g)
        if not info or not info['secreta'] or info['pasiva'] != bool(pasivo) or not nivel(p, g):
            return False, 'That is not a secret skill you know.'
        if not misterio_abierto(p, pasivo, k):
            return False, f'That slot opens at level {MISTERIO_PASIVO_NIVEL[k]}.'
        if g in lista:
            lista[lista.index(g)] = lista[k]
    lista[k] = g
    return True, ''


def usable(c, p, g):
    """Se puede lanzar / suma: aprendida, de su clase y, si es secreto, puesta."""
    info = grupo(c, g)
    if not info or not nivel(p, g) or not disponible(p, info):
        return False
    if info['secreta']:
        return int(g) in (p.get('mist_p') if info['pasiva'] else p.get('mist_a')) or []
    if info['pasiva']:
        # las pasivas con 裝備限制 (las exclusivas de 2nd Job: Unforgivable 雙手武器 / 雙持) solo valen con esa arma
        hz = hechizo_actual(c, p, g)
        d = c.hechizo_datos(hz) if hz else None
        if d and arma_ok(c, p, d):
            return False
    return True


def sabe(c, p, hz):
    """El personaje tiene aprendido el hechizo hz (o un nivel mas alto de su
    linea): lo que pide 消耗法術 de los hechizos derivados (las tacticas)."""
    g = grupo_de(c, hz)
    info = grupo(c, g) if g else None
    if not info:
        return False
    lv = next((k for k, v in info['niveles'].items() if v['id'] == int(hz)), 99)
    return usable(c, p, g) and nivel(p, g) >= lv


def ganar_exp(c, p, n):
    """Suma experiencia de habilidad hasta el tope del nivel. Devuelve lo sumado."""
    tope = c.tope_exp_hab(p.get('nivel') or 1)
    antes = int(p.get('exp_hab') or 0)
    p['exp_hab'] = max(antes, min(tope, antes + int(n)))
    return p['exp_hab'] - antes


def al_subir_nivel(c, p, niveles):
    p['pts_hab'] = int(p.get('pts_hab') or 0) + niveles * c.regla('puntos_hab_por_nivel')
    return dar_por_nivel(c, p)


def gasolinera(c, p, puntos):
    """La estacion de experiencia de habilidad (ventana 66002): "Every 5 silver
    can increase 1 skill experience point, up to a maximum of 70%" (del tope).
    (h) 'silver' = la moneda del juego."""
    tope = int(c.tope_exp_hab(p.get('nivel') or 1) * 0.7)
    puntos = max(0, min(int(puntos), tope - int(p.get('exp_hab') or 0)))
    costo = puntos * c.regla('hab_gasolinera_precio')
    if not puntos:
        return False, 'Your skill experience is already at 70% of the limit.' if p['exp_hab'] >= tope else ''
    if p['oro'] < costo:
        return False, 'Not enough money.'
    p['oro'] -= costo
    p['exp_hab'] += puntos
    return True, f'Gain {puntos:,} skill experience points (cost {costo:,}).'


def costo_mp(d, mp_max):
    n = _n(d.get('消耗MP'))
    if d.get('消耗MP定義') in ('最大值百分比', '百分比'):
        return max(1, mp_max * n // 100) if n else 0
    return n


def arma_ok(c, p, d):
    """None si el arma sirve para el hechizo (裝備限制1/2); si no, el motivo."""
    reqs = [d[k] for k in ('裝備限制1', '裝備限制2') if d.get(k)]
    if not reqs:
        return None
    eq = p.get('equipo') or {}
    der = c.item(eq['mano_der']['item']) if eq.get('mano_der') else None
    izq = c.item(eq['mano_izq']['item']) if eq.get('mano_izq') else None
    for r in reqs:
        if r == '近戰':
            # (h) sin arma tambien cuenta como cuerpo a cuerpo
            if not der or ((der.get('stats') or {}).get('rango') or 1) <= 2:
                return None
        elif r == '盾':
            if izq and izq.get('categoria') == '盾':
                return None
        elif r == '雙手武器':
            if der and der.get('dos_manos'):
                return None
        elif r == '雙持':
            if izq and izq.get('categoria') not in ('盾', '箭矢', '彈藥', '法器'):
                return None
        elif (der and der.get('categoria') == r) or (izq and izq.get('categoria') == r):
            return None
    return 'Requires ' + ' or '.join(ARMA.get(r, r) for r in reqs) + '.'


def _mods_de(d, out):
    for campo, k in STAT.items():
        v = _n(d.get(campo))
        if v:
            out[k] = out.get(k, 0) + v
    for campo, k in (('hp', 'hp_max'), ('mp', 'mp_max')):
        v = _n(d.get(campo))
        defin = d.get('HP定義' if campo == 'hp' else 'MP定義')
        if v and defin == '最大值':
            out[k] = out.get(k, 0) + v
        elif v and defin == '最大值百分比':
            out[k + '_pct'] = out.get(k + '_pct', 0) + v
    if _n(d.get('move_speed')):
        out['vel_pct'] = out.get('vel_pct', 0) + _n(d.get('move_speed'))
    for e, (ca, cp, _) in ELEMENTOS.items():     # ataque elemental de los buffs (Fire Sword: 火焰攻擊 160)
        if _n(d.get(ca)):
            out['el_' + e] = out.get('el_' + e, 0) + _n(d.get(ca))
    if _n(d.get('直接傷害')) and d.get('攻擊型') != SI and not d.get('觸發方式'):
        # 直接傷害 de los buffs y pasivas (Holy Blade, Eye of Precision, [President] All Assault): fijo, como el de las
        # gemas (los de ataque lo suman a su propio golpe; los que disparan algo lo usan como parametro)
        out['directo'] = out.get('directo', 0) + _n(d.get('直接傷害'))
    if _n(d.get('BP最大值')):
        # se suman al tope (Unyielding fighting spirit I..X: +1..+10, Sublimation +10, Continuum +20 "Increase the
        # upper limit of your own combat skill value by 20"): con un maximo no servirian los de +1
        out['bp_max'] = out.get('bp_max', 0) + _n(d.get('BP最大值'))
    if _n(d.get('atk_speed')):
        out['vel_atk_pct'] = out.get('vel_atk_pct', 0) + _n(d.get('atk_speed'))
    if _n(d.get('綠字率加倍')):                      # 綠字率 (Leadership Style...: string 2383, +N % de verdes en lo que cae)
        out['verde_pct'] = out.get('verde_pct', 0) + _n(d.get('綠字率加倍'))
    # 經驗加倍 / 技能經驗加倍 / 掉寶加倍 (Prophetic Style, las tarjetas de 計時道具): es un % EXTRA, no un factor: 100 =
    # "2x Pet EXP card", 200 = "Experience value tripled", 400 = "5 times", 150 = "2.5x card", 3 = Leadership Style
    # (+3 %). Multiplican, no se suman (h: dos a la vez cuenta el mayor)
    for campo, k in (('經驗加倍', 'x_exp'), ('技能經驗加倍', 'x_exp_hab'), ('掉寶加倍', 'x_botin')):
        if _n(d.get(campo)) > 0:
            out[k] = max(out.get(k, 1), 1 + _n(d.get(campo)) / 100)
    # los % de dano y de reduccion de dano (las pociones de mascota del mall: 物理傷害 5 = "+5 % physical damage",
    # 物理傷害抵銷 5 = "-5 % physical damage received") y 爆擊加成 de los buffs (+N a la probabilidad de critico)
    for campo, k in (('物理傷害', 'dano_fis_pct'), ('魔法傷害', 'dano_mag_pct'), ('物理傷害抵銷', 'red_fis_pct'),
                     ('魔法傷害抵銷', 'red_mag_pct'), ('爆擊加成', 'critico')):
        if _n(d.get(campo)):
            out[k] = out.get(k, 0) + _n(d.get(campo))


def mods(c, p):
    """Lo que suman las pasivas (las de la ventana y los secretos pasivos puestos
    en Mysteries) y los buffs vigentes."""
    out = {}
    for g in list((p.get('hab') or {})):
        info = grupo(c, g)
        if info and info['pasiva'] and usable(c, p, g):
            hz = hechizo_actual(c, p, g)
            d = c.hechizo_datos(hz) if hz else None
            if d:
                _mods_de(d, out)
    for hz in p.get('_g_mist') or []:                # los misterios del gremio (gremio_skills.mist_*)
        d = c.hechizo_datos(hz)
        if d and d.get('攻擊型') != SI:
            _mods_de(d, out)
    ahora = time.time()
    for b in p.get('buffs') or []:
        if b.get('hasta', 0) > ahora:
            d = c.hechizo_datos(b['hz'])
            if d:
                _mods_de(d, out)
            for k, v in (b.get('extra') or {}).items():      # lo calculado al ponerlo (Pet Breeding: de la mascota)
                out[k] = out.get(k, 0) + v
    import conjuntos as _set
    for hz in _set.pasivas(c, p):      # los 使用裝備觸發 permanentes del equipo y de los sets (Hellfire)
        d = c.hechizo_datos(hz)
        if d:
            _mods_de(d, out)
    import logros as _logros
    _logros.mods(c, p, out)           # los bonos 附加能力 de los logros cumplidos
    import runas as _runas
    _runas.mods(c, p, out)            # las runas puestas (符石)
    return out


def es_buff(d):
    return d.get('攻擊型') != SI and _n(d.get('持續時間')) != 0


def sp_interno(c, v):
    """(h) 消耗SP燈 y el campo SP de magic.xml van en centesimos de lampara
    (Fury Attack I: 100 = una lampara; los secretos de 6 estrellas: 200; los
    pergaminos de SP: 100..500). Por dentro se cuenta como en las capturas de AO,
    sp_por_lampara (1000) por lampara."""
    return int(v) * c.regla('sp_por_lampara') // 100


def poner_buff(c, p, hz, d):
    """Pone (o renueva) un buff. Los de igual 高權位 se pisan (同類無法使用)."""
    R = c.regla
    dur = _n(d.get('持續時間'))
    if dur < 0:
        # -1: hasta que se cambie (las posturas del Fighter, 死亡不消失) o (h) media hora
        dur = 10 ** 8 if d.get('死亡不消失') == SI else R('hab_buff_permanente_s')
    clave = _n(d.get('高權位')) or -int(hz)
    p['buffs'] = [b for b in p.get('buffs') or [] if b.get('clave') != clave and b.get('hasta', 0) > time.time()]
    b = {'hz': int(hz), 'clave': clave, 'hasta': time.time() + dur}
    cada = _n(d.get('作用間隔'))
    if cada and _n(d.get('hp')) and d.get('HP定義') == '數值':
        b['cada'], b['hp'], b['prox'] = cada, _n(d.get('hp')), time.time() + cada
    if cada and _n(d.get('SP')) > 0:                    # Ghost Tactics: "Recover 2sp every 2 seconds"
        b['cada'], b['sp'], b['prox'] = cada, sp_interno(c, _n(d.get('SP'))), time.time() + cada
        b.setdefault('hp', 0)
    if d.get('護盾類型') in ('吸收盾', '法力盾'):
        # Light Shield (吸收盾, 護盾值 400): absorbe hasta 護盾值 (sin 護盾值, 護盾參數: Fighter Will "Absorb 10,000 points
        # of damage"); Mana Shield (法力盾, 護盾值 1400 "Total damage shielded from mana", 護盾參數 10): ademas gasta MP
        b['escudo'] = _n(d.get('護盾值')) or _n(d.get('護盾參數'))
        if d['護盾類型'] == '法力盾':
            b['escudo_mp'] = _n(d.get('護盾參數'), 10)
    p['buffs'].append(b)
    cnt = p.setdefault('logro_n', {})       # 被施放指定編號buff次數 (logros.py)
    cnt[f'buff:{int(hz)}'] = int(cnt.get(f'buff:{int(hz)}', 0)) + 1
    return b


# 顯示效果類型 (magic.xml DEFINE): 1 script特效 (status%03d de magic.so), 2 頭上顯示OBD (sprite sobre la cabeza),
# 3 自體閃爍 (parpadeo de color), 4 自體變色 (tinte fijo); el color es RRGGBB en % decimal (bao.dat 0x43c750)
VIS = {'script特效': 1, '頭上顯示OBD': 2, '自體閃爍': 3, '自體變色': 4}


def buffs_vista(c, p):
    ahora = time.time()
    out = []
    for b in p.get('buffs') or []:
        if b.get('hasta', 0) > ahora:
            h = c.hechizo(b['hz']) or {}
            v = {'hz': b['hz'], 'nombre': h.get('nombre', ''), 'icono': h.get('icono', 0),
                 'resta': round(b['hasta'] - ahora, 1)}
            if b.get('escudo') is not None:
                v['escudo'] = int(b['escudo'])
            d = c.hechizo_datos(b['hz']) or {}
            tv = VIS.get(d.get('顯示效果類型') or '')
            if tv and _n(d.get('顯示效果')):
                v['vis'] = [tv, _n(d.get('顯示效果'))]   # el efecto visual del buff (scene.js -> FX.estados / tinte)
            est = estado_de(bits(c.hechizo_datos(b['hz'])))
            if est:
                v['estado'] = est
            out.append(v)
    return out


def dano_elemental(a, b, d):
    """(h) El dano elemental: por cada elemento con ataque (el del hechizo,
    火焰攻擊 108 de Fireball I, mas el de los buffs del atacante: Fire Sword) y
    si sale su probabilidad (火焰機率), suma ataque - resistencia del blanco
    (res_fire de monster.xml; 9999 = inmune). Va aparte de la defensa."""
    extra = 0
    for e, (ca, cp, _) in ELEMENTOS.items():
        atk = _n((d or {}).get(ca)) + (a.stat('el_' + e) if a is not None else 0)
        if atk <= 0:
            continue
        prob = _n((d or {}).get(cp), 100) if (d or {}).get(ca) else 100
        if random.random() * 100 < prob:
            extra += max(0, atk - b.stat('res_' + e))
    return extra


def dano(c, a, b, d):
    """(h) El dano de un hechizo de ataque. magic.xml da hp (百分比 = % del
    ataque), 平均傷害 y 傷害變數 (lo fijo); la formula del servidor (公式 39, 1,
    23...) no se conoce. Fisico (物理型): ataque del arma * hp% + fijo; magico:
    ataque magico * hp% + fijo / hab_div_fijo_magico. Menos la mitad de la
    defensa, como el golpe normal."""
    fisico = d.get('物理型') == SI
    pct = _n(d.get('hp'), 100) if d.get('HP定義') == '百分比' else 100
    fijo = _n(d.get('平均傷害'))
    var = _n(d.get('傷害變數'))
    extra = fijo + (random.randint(-var, var) if var else 0)
    defensa = 0 if d.get('無視防禦') == SI else 0.5            # 無視防禦: ignora la defensa
    if fisico:
        v = a.stat('atk_var')
        base = a.stat('atk') + (random.randint(-v, v) if v else 0)
        valor = base * pct / 100 + extra - b.stat('def') * defensa
    elif d.get('HP定義') == '數值' and _n(d.get('hp')) and not fijo:
        valor = _n(d.get('hp')) - b.stat('mdef') * defensa      # dano fijo (hp 數值)
    else:
        valor = a.stat('matk') * pct / 100 + extra / c.regla('hab_div_fijo_magico') - b.stat('mdef') * defensa
    valor += dano_elemental(a, b, d)
    # los % de los buffs (物理傷害 / 魔法傷害 del que pega, 物理傷害抵銷 / 魔法傷害抵銷 del que recibe)
    tipo = 'fis' if fisico else 'mag'
    valor = valor * (100 + a.stat(f'dano_{tipo}_pct')) / 100 * max(0, 100 - b.stat(f'red_{tipo}_pct')) / 100
    valor += _n(d.get('直接傷害'))         # (h) "Increases direct damage by 750": fijo, despues de la defensa
    # 爆擊加成: suma (o resta: -100 = nunca) a la probabilidad de critico
    prob = (a.stat('critico') or 0) + _n(d.get('爆擊加成'))
    crit = random.random() * 100 < prob
    valor = max(1, int(valor))
    if crit:
        valor = int(valor * c.regla('critico_mult'))
    return valor, crit


# ------------------------------------------------------------------ vista
def _resumen(c, hz):
    d = c.hechizo_datos(hz) or {}
    h = c.hechizo(hz) or {}
    return {'hz': hz, 'mp': _n(d.get('消耗MP')), 'mp_pct': d.get('消耗MP定義') in ('最大值百分比', '百分比'),
            'cd': _n(d.get('後置時間')), 'cast': _n(d.get('前置時間')), 'rango': _n(d.get('射程')),
            'area': _n(d.get('範圍')), 'objetivo': d.get('對象', ''), 'ataque': d.get('攻擊型') == SI,
            'suelo': str(d.get('對象', '')).startswith('地面'), 'duracion': _n(d.get('持續時間')),
            'arma': [ARMA.get(d[k], d[k]) for k in ('裝備限制1', '裝備限制2') if d.get(k)],
            'desc': re.sub(r'/c(\$[0-9a-fA-F]|\*|#[0-9a-fA-F]{6})|/s#[0-9a-fA-F]{6}|/i#[0-9a-fA-F]+', '',
                           h.get('descripcion') or '').replace('\\n', '\n')}


def casilla(c, p, g):
    """Lo que dibuja una casilla de la ventana (None si no hay habilidad)."""
    info = grupo(c, g)
    if not info:
        return None
    lv = nivel(p, g)
    n = info['niveles'].get(lv) or info['niveles'][info['min']]
    s = siguiente(c, p, g)
    if s:
        s['puede'] = (disponible(p, info) and s['req'] <= p['nivel']
                      and (s['tipo'] == 'exp' and p['exp_hab'] >= s['costo']
                           or s['tipo'] == 'pts' and p['pts_hab'] >= s['costo']))
    return {'grupo': info['grupo'], 'nombre': info['nombre'], 'nivel': lv, 'max': info['max'], 'icono': n['icono'],
            'pasiva': info['pasiva'], 'secreta': info['secreta'], 'req1': info['niveles'][info['min']]['req'],
            'sig': s, **_resumen(c, n['id'])}


def nombre_clase(c, k):
    return next((x['nombre'] for x in c.clases() if x['id'] == int(k)), '')


def titulos_ramas(c, k):
    """class.xml skillStr1 / skillStr2 (string.xml 2101.. Onslaught, 2105.. Guard)
    de la clase base: las cabeceras de las dos columnas pasivas (FUN_0062e4e0)."""
    b = base_de(k)
    r = c.q1('select datos from clases where id=?', (b,))
    d = json.loads(r['datos']) if r else {}
    return [c.texto(_n(d.get('skillStr1')), 'string') or 'Branch 1', c.texto(_n(d.get('skillStr2')), 'string') or 'Branch 2']


def vista(c, p):
    """El mensaje 'habilidades': la ventana como la del cliente."""
    k = int(p.get('clase') or 0)
    b = base_de(k)
    fila = lambda lst: [casilla(c, p, g) for g in lst]
    secretos = {'activos': [], 'pasivos': []}
    for g, lv in (p.get('hab') or {}).items():
        info = grupo(c, g)
        if info and info['secreta'] and lv and disponible(p, info):
            secretos['pasivos' if info['pasiva'] else 'activos'].append(casilla(c, p, int(g)))
    for v in secretos.values():
        v.sort(key=lambda x: (x['req1'], x['grupo']))
    t1, t2 = titulos_ramas(c, k)
    out = {'t': 'habilidades', 'exp': p['exp_hab'], 'tope': c.tope_exp_hab(p['nivel']), 'puntos': p['pts_hab'],
           'barra': p['barra'], 'clase': k, 'nombre_clase': nombre_clase(c, b),
           'activa': {'universal': fila(COL_ACTIVA_UNIVERSAL), 'clase': fila(COL_ACTIVA.get(b, [])),
                      'misterios': [casilla(c, p, g) if g else None for g in p['mist_a']]},
           'pasiva': {'universal': fila(COL_PASIVA_UNIVERSAL), 'rama1': fila(COL_RAMA1.get(b, [])),
                      'rama2': fila(COL_RAMA2.get(b, [])), 'titulos': ['Universal', t1, t2],
                      'misterios': [casilla(c, p, g) if g else None for g in p['mist_p']],
                      'misterios_nivel': MISTERIO_PASIVO_NIVEL},
           'secretos': secretos,
           'gasolinera': {'precio': c.regla('hab_gasolinera_precio'), 'max': int(c.tope_exp_hab(p['nivel']) * 0.7)}}
    if es_avanzada(k):
        out['segunda'] = {'nombre': nombre_clase(c, k), 'activas': fila(col_segunda_activa(k)),
                          'pasivas': fila(col_segunda_pasiva(k))}
    return out
