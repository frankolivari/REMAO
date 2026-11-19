"""El pase de temporada de AL2 TW (通行證, script/battlepass.l; solo con la capa AL2 TW: c.al2()).

Lo que esta en la data (setting/battlepass.xml, battlepassprize.xml, battlepasstask.xml del cliente taiwanes, que la
capa de assets agrega porque MAO no los tiene):
- battlepass: las temporadas con su nombre, desde / hasta (AAMMDDhhmm), hasta cuando valen las tareas, el grupo de
  premios y los grupos de tareas: diarias fijas, diarias al azar (N), semanales fijas, semanales al azar (N), y cuando
  se reinician (每日任務重置時間 1200 = 12:00; 每週任務重置時間 41200 = jueves 12:00);
- battlepassprize: por nivel (1..40) la experiencia que pide, el premio libre y el pago (大獎 = el grande);
- battlepasstask: las tareas por tipo de regla (sus textos: string 4043..4058, "Defeat %s-type monsters %d times"...),
  la experiencia que dan y 動態參數1 = cuantas veces (打怪類: 動態參數2 = la raza del monstruo, el DEFINE de
  monster.xml 人型 1 .. 創造物 11).
- El pase pago y los niveles: los objetos 開通道具ID / 升級道具ID de la temporada (33448 Premium Pass, 33449 Pass
  Upgrade Stone, "use it through the Pass interface"); la piedra esta en el Item Mall de AL2 TW (1.000 AG).
Lo que no esta (h, REGLAS): donde se conseguia el Premium Pass (no esta en el mall): aca, si no se tiene, la ventana
lo vende por Angel Gold.
"""
import datetime
import random
import time

import content as _contenido

REGLAS = {
    'pase_premium_ag': 3000,                 # (h) el Premium Pass (33448) si no se tiene: no esta en el mall de AL2 TW
    'pase_temporada': 0,                     # 0 = la que corresponde a la fecha; N = forzar esa temporada
}
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)

RAZAS = {1: 'Humanoid', 2: 'Animal', 3: 'Plant', 4: 'Giant', 5: 'Dragon', 6: 'Insect', 7: 'Elemental', 8: 'Undead',
         9: 'Demon', 10: 'Holy', 11: 'Construct'}
RAZA_ZH = {'人型': 1, '動物': 2, '植物': 3, '巨人': 4, '龍': 5, '昆蟲': 6, '元素': 7, '死靈': 8, '惡魔': 9, '聖靈': 10,
           '創造物': 11}
# 規則 -> el string con su texto (las filas DEFINE de battlepasstask.xml)
REGLA_STR = {'打怪類': 4043, '登入遊戲類': 4044, '融合道具類': 4045, '完成通行證任務類': 4046, '完成副本類': 4047,
             '完成揭示板任務類': 4048, '完成福利會任務類': 4049, '製作符石類': 4050, '強化裝備類': 4051, '分解物品類': 4052,
             '打倒王類': 4053, '抽取星核類': 4054, '物品製作類': 4055, '贏得PK類': 4056, '克瑞爾斯戰場類': 4057,
             '智天使學院類': 4058}
# los eventos del juego (los llama cada sistema con evento(s, tipo, ...)) -> 規則
EVENTOS = {'mata': '打怪類', 'login': '登入遊戲類', 'fusion': '融合道具類', 'etapa': '完成副本類', 'tablero': '完成揭示板任務類',
           'bienestar': '完成福利會任務類', 'runa': '製作符石類', 'refuerzo': '強化裝備類', 'descomp': '分解物品類',
           'jefe': '打倒王類', 'estrella': '抽取星核類', 'fabrica': '物品製作類', 'pk': '贏得PK類', 'campo': '克瑞爾斯戰場類',
           'academia': '智天使學院類'}


def _n(v, de=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return de


def _filas(nombre, etiqueta):
    import mao
    import sources
    try:
        return [a for a in sources.filas_xml(mao.xml(nombre), etiqueta) if str(a.get('編號', '')).isdigit()]
    except Exception:
        return []


def datos(c):
    def f():
        temporadas = {}
        for a in _filas('battlepass.xml', 'battlepass'):
            temporadas[_n(a['編號'])] = a
        premios = {}
        for a in _filas('battlepassprize.xml', 'battlepassprize'):
            premios.setdefault(_n(a.get('群組編號')), {})[_n(a.get('等級'))] = a
        tareas = {}
        for a in _filas('battlepasstask.xml', 'battlepasstask'):
            tareas[_n(a['編號'])] = a
        return {'temporadas': temporadas, 'premios': premios, 'tareas': tareas}
    return c._c(('pase',), f)


def _fecha(v):
    """AAMMDDhhmm -> epoch (hora local)."""
    s = str(v or '').strip()
    if len(s) != 10 or not s.isdigit():
        return 0
    return time.mktime(datetime.datetime(2000 + int(s[:2]), int(s[2:4]), int(s[4:6]), int(s[6:8]), int(s[8:10])).timetuple())


def temporada(c, ahora=None):
    """La temporada vigente {id, nombre, desde, hasta, ...} o None (o sin la capa AL2 TW)."""
    if not c.al2():
        return None
    d = datos(c)
    forzada = _n(c.regla('pase_temporada'))
    if forzada and forzada in d['temporadas']:
        return d['temporadas'][forzada]
    ahora = ahora or time.time()
    for t in d['temporadas'].values():
        if _fecha(t.get('開始時間')) <= ahora <= _fecha(t.get('結束時間')):
            return t
    return None


def _estado(c, p, t):
    e = p.get('pase')
    if not e or e.get('temporada') != _n(t['編號']):
        e = p['pase'] = {'temporada': _n(t['編號']), 'exp': 0, 'premium': False, 'libre': [], 'pago': [],
                         'dia': None, 'semana': None}
    return e


def _clave_dia(t, ahora):
    """El "dia" del pase: cambia a la hora de 每日任務重置時間 (1200 = 12:00)."""
    hhmm = _n(t.get('每日任務重置時間'), 0)
    lt = datetime.datetime.fromtimestamp(ahora) - datetime.timedelta(hours=hhmm // 100, minutes=hhmm % 100)
    return lt.strftime('%Y-%m-%d')


def _clave_semana(t, ahora):
    """La semana: 每週任務重置時間 41200 = el dia 4 (jueves) a las 12:00."""
    v = _n(t.get('每週任務重置時間'), 41200)
    dia, hhmm = v // 10000, v % 10000
    lt = datetime.datetime.fromtimestamp(ahora) - datetime.timedelta(hours=hhmm // 100, minutes=hhmm % 100)
    lt -= datetime.timedelta(days=(lt.isoweekday() % 7 - dia) % 7)
    return lt.strftime('%Y-%m-%d')


def _sortear(d, fijo, azar, cuantos, rnd):
    tareas = d['tareas']
    fijas = [i for i, x in tareas.items() if _n(x.get('群組編號')) == fijo]
    pool = [i for i, x in tareas.items() if _n(x.get('群組編號')) == azar]
    return fijas + rnd.sample(pool, min(len(pool), cuantos))


def _tareas(c, p, t, ahora=None):
    """Las tareas vigentes del dia y de la semana (se sortean al cambiar; las al azar, por personaje)."""
    ahora = ahora or time.time()
    e = _estado(c, p, t)
    d = datos(c)
    kd, ks = _clave_dia(t, ahora), _clave_semana(t, ahora)
    if not e.get('dia') or e['dia'].get('clave') != kd:
        rnd = random.Random(f"{p.get('id')}:{kd}")
        e['dia'] = {'clave': kd, 'ids': _sortear(d, _n(t.get('每日固定任務群組ID')), _n(t.get('每日隨機任務群組ID')),
                                                 _n(t.get('每日隨機任務數量')), rnd), 'prog': {}, 'hechas': []}
    if not e.get('semana') or e['semana'].get('clave') != ks:
        rnd = random.Random(f"{p.get('id')}:{ks}:s")
        e['semana'] = {'clave': ks, 'ids': _sortear(d, _n(t.get('每週固定任務群組ID')), _n(t.get('每週隨機任務群組ID')),
                                                    _n(t.get('每週隨機任務數量')), rnd), 'prog': {}, 'hechas': []}
    return e


def nivel(c, t, exp):
    """(nivel, exp en el nivel, lo que pide el siguiente) segun battlepassprize."""
    filas = datos(c)['premios'].get(_n(t.get('獎勵群組ID')), {})
    nv, resto = 0, int(exp)
    for k in sorted(filas):
        pide = _n(filas[k].get('經驗值'), 10)
        if resto < pide:
            return nv, resto, pide
        resto -= pide
        nv = k
    return nv, resto, 0


def evento(s, tipo, n=1, raza=None):
    """Un paso hacia las tareas del pase (lo llaman los sistemas: mata, etapa, refuerzo, runa...)."""
    c, p = s.c, s.p
    if not p:
        return
    t = temporada(c)
    if not t or time.time() > _fecha(t.get('任務結束時間')) + 86399:
        return
    regla = EVENTOS.get(tipo)
    if not regla:
        return
    e = _tareas(c, p, t)
    d = datos(c)
    ganado = 0
    for bloque in (e['dia'], e['semana']):
        for i in bloque['ids']:
            x = d['tareas'].get(i) or {}
            if x.get('規則') != regla or i in bloque['hechas']:
                continue
            if regla == '打怪類' and _n(x.get('動態參數2')) and _n(x.get('動態參數2')) != raza:
                continue
            meta = max(1, _n(x.get('動態參數1'), 1))
            bloque['prog'][str(i)] = min(meta, int(bloque['prog'].get(str(i), 0)) + int(n))
            if bloque['prog'][str(i)] >= meta:
                bloque['hechas'].append(i)
                ganado += _n(x.get('經驗值'), 1)
                s.aviso(f"Pass task complete: {texto_tarea(c, x)} (+{_n(x.get('經驗值'), 1)} pass EXP)", 'mision')
                ganado += _completar_meta(c, s, e, d)
    if ganado:
        sumar_exp(s, t, ganado)


def _completar_meta(c, s, e, d):
    """完成通行證任務類: cuenta las otras tareas hechas (sin contarse a si mismas)."""
    extra = 0
    for bloque in (e['dia'], e['semana']):
        hechas = [i for i in bloque['hechas'] if (d['tareas'].get(i) or {}).get('規則') != '完成通行證任務類']
        for i in bloque['ids']:
            x = d['tareas'].get(i) or {}
            if x.get('規則') != '完成通行證任務類' or i in bloque['hechas']:
                continue
            meta = max(1, _n(x.get('動態參數1'), 1))
            bloque['prog'][str(i)] = min(meta, len(hechas))
            if len(hechas) >= meta:
                bloque['hechas'].append(i)
                extra += _n(x.get('經驗值'), 1)
                s.aviso(f"Pass task complete: {texto_tarea(c, x)} (+{_n(x.get('經驗值'), 1)} pass EXP)", 'mision')
    return extra


def sumar_exp(s, t, n):
    c, p = s.c, s.p
    e = _estado(c, p, t)
    antes = nivel(c, t, e['exp'])[0]
    e['exp'] = int(e['exp']) + int(n)
    ahora = nivel(c, t, e['exp'])[0]
    if ahora > antes:
        s.aviso(f"Pass level {ahora}! Claim your rewards in the Pass window.", 'nivel')
        s.mandar({'t': 'pase_aviso', 'nivel': ahora})


def texto_tarea(c, x):
    t = c.s(REGLA_STR.get(x.get('規則'), 0)) or x.get('規則', '')
    meta = _n(x.get('動態參數1'), 1)
    if x.get('規則') == '打怪類':
        return t.replace('%s', RAZAS.get(_n(x.get('動態參數2')), 'any')).replace('%d', str(meta), 1)
    return t.replace('%d', str(meta), 1)


# ---------------------------------------------------------------- reclamar, comprar, la ventana
def reclamar(s, nv, pago=False):
    import items as _items
    c, p = s.c, s.p
    t = temporada(c)
    if not t:
        return s.aviso('There is no pass season right now.', 'malo')
    e = _estado(c, p, t)
    nv = int(nv)
    if nv > nivel(c, t, e['exp'])[0]:
        return s.aviso('Reach that pass level first.', 'malo')
    if pago and not e['premium']:
        return s.aviso('Unlock the premium pass to claim premium rewards.', 'malo')
    lista = e['pago' if pago else 'libre']
    if nv in lista:
        return s.aviso('Already claimed.', 'malo')
    fila = datos(c)['premios'].get(_n(t.get('獎勵群組ID')), {}).get(nv) or {}
    pref = '付費' if pago else '免費'
    dar = [(_n(fila.get(f'{pref}獎勵{k}道具ID')), _n(fila.get(f'{pref}獎勵{k}道具數量'), 1)) for k in (1, 2)]
    dar = [(i, n) for i, n in dar if i and c.item(i)]
    libres = sum(1 for x in p['bolsa'] if x is None)
    if len(dar) > libres:
        return s.aviso(c.s(318) or 'Your bag is full.', 'malo')
    for i, n in dar:
        _items.agregar(c, p, i, n)
    lista.append(nv)
    s.mandar(_items.vista(c, p))
    s.aviso('Claimed: ' + ', '.join(f"{c.item(i)['nombre']} x{n}" for i, n in dar), 'sistema')
    ventana(s)


def comprar(s, que):
    """'premium': usa el Premium Pass (開通道具ID) o, sin el, lo cobra en Angel Gold (h); 'nivel': usa una Pass Upgrade
    Stone (升級道具ID, del Item Mall)."""
    import items as _items
    c, p = s.c, s.p
    t = temporada(c)
    if not t:
        return
    e = _estado(c, p, t)
    if que == 'premium':
        if e['premium']:
            return
        obj = _n(t.get('開通道具ID'))
        if obj and _items.cuantos(p, obj):
            _items.quitar(c, p, obj, 1)
            s.mandar(_items.vista(c, p))
        else:
            costo = int(c.regla('pase_premium_ag'))
            pt = s.mundo.partidas
            if pt.ag(s.usuario) < costo or pt.sumar_ag(s.usuario, -costo) is None:
                return s.aviso(c.s(839, defecto="You don't have enough Angel Gold to purchase."), 'malo')
            s.aviso(c.s(3077, f'{costo:,}', defecto='Pay %s angel gold coins.'), 'sistema')
            s.mandar(s._mall_saldos())
        e['premium'] = True
        s.aviso('Premium pass unlocked!', 'nivel')
    else:
        nv, resto, pide = nivel(c, t, e['exp'])
        if not pide:
            return s.aviso('The pass is already at its highest level.', 'malo')
        obj = _n(t.get('升級道具ID'))
        if not obj or not _items.cuantos(p, obj):
            nombre = (c.item(obj) or {}).get('nombre', 'Pass Upgrade Stone')
            return s.aviso(f'You need a {nombre} (Item Mall).', 'malo')
        _items.quitar(c, p, obj, 1)
        s.mandar(_items.vista(c, p))
        sumar_exp(s, t, pide - resto)
    ventana(s)


def ventana(s):
    c, p = s.c, s.p
    t = temporada(c)
    if not t:
        return s.mandar({'t': 'pase', 'nada': True, 'capa': c.al2()})
    e = _tareas(c, p, t)
    d = datos(c)
    nv, resto, pide = nivel(c, t, e['exp'])
    filas = d['premios'].get(_n(t.get('獎勵群組ID')), {})

    def premio(fila, pref):
        out = []
        for k in (1, 2):
            i, n = _n(fila.get(f'{pref}獎勵{k}道具ID')), _n(fila.get(f'{pref}獎勵{k}道具數量'), 1)
            it = c.item(i) if i else None
            if it:
                out.append({'id': i, 'n': n, 'nombre': it['nombre'], 'icono': it.get('icono')})
        return out
    niveles = [{'nivel': k, 'exp': _n(f.get('經驗值')), 'grande': f.get('大獎') == '是', 'libre': premio(f, '免費'),
                'pago': premio(f, '付費'), 'ya_libre': k in e['libre'], 'ya_pago': k in e['pago']}
               for k, f in sorted(filas.items())]

    def tareas(b):
        out = []
        for i in b['ids']:
            x = d['tareas'].get(i) or {}
            out.append({'id': i, 'texto': texto_tarea(c, x), 'exp': _n(x.get('經驗值'), 1),
                        'prog': int(b['prog'].get(str(i), 0)), 'meta': max(1, _n(x.get('動態參數1'), 1)),
                        'hecha': i in b['hechas']})
        return out
    s.mandar({'t': 'pase', 'temporada': _n(t['編號']), 'nombre': nombre_temporada(t),
              'hasta': _fecha(t.get('結束時間')), 'tareas_hasta': _fecha(t.get('任務結束時間')) + 86399,
              'nivel': nv, 'exp': resto, 'pide': pide, 'premium': e['premium'], 'niveles': niveles,
              'diarias': tareas(e['dia']), 'semanales': tareas(e['semana']),
              'precio_premium': int(c.regla('pase_premium_ag')),
              'tengo_premium': _items_cuantos(c, p, _n(t.get('開通道具ID'))),
              'tengo_piedras': _items_cuantos(c, p, _n(t.get('升級道具ID'))),
              'piedra': (c.item(_n(t.get('升級道具ID'))) or {}).get('nombre', '')})


def _items_cuantos(c, p, i):
    import items as _items
    return _items.cuantos(p, i) if i else 0


# Los nombres de las temporadas (battlepass.xml name) en ingles (h: traduccion)
TEMPORADAS_EN = {'雅典娜守護': "Athena's Guard", '堤豐恐懼': "Typhon's Dread", '克羅蒂睥睨': "Cloty's Disdain"}


def nombre_temporada(t):
    return TEMPORADAS_EN.get(t.get('名稱', ''), t.get('名稱', ''))
