"""El DotA (逗塔, 戰場類型 6): docs/research/DOTA.md.

Lo que viene en el cliente:
- server/battlefield6.xml: el mapa 154 (copia por partida), la inscripcion en el 64 (戰備前線) y el regreso al TAG 2;
  por equipo el TAG de renacer, la base (本陣, la que decide la partida), 3 cuarteles, 25 torres y 72 filas de creeps
  (12 tandas x 3 carriles x 2 tipos: comienzo, cada cuanto sale la ola, cuantas olas, por que ruta del mapa); 9
  refuerzos (4 unidades por llamada, plata + 10 KP, 3 en reserva, 1 mas cada 40 s); los premios por tramo de nivel y
  el de la primera victoria del dia (1007 x 200).
- setting/big5/hero.xml: los 47 heroes (sprite, escala, proyectil, 4 habilidades, stats base, AGI / CON / MND en
  milesimas y lo que suben por nivel); level.xml columna 英雄: la EXP de los 20 niveles del heroe.
- setting/big5/dotamake.xml: las 32 recetas (resultado, costo, hasta 6 materiales).
- las tiendas 50-58 (guiones del mapa 154 D1..D7 = OPEN_SHOP) con los DOTA道具: 6 casillas, se venden a la mitad.
- string 3324-3507 y msg 40922-40946.

Lo que no esta (h, todo en REGLAS): el NPC del maestro (2371) en el mapa 64, el TAG del renacer del equipo 2 (102), el
oro inicial y por segundo, las recompensas por muerte y asistencia, el KP, como salen la vida, el MP, el ataque y la
velocidad de ataque de los atributos, el tiempo de renacer, los puntos de habilidad por nivel, a quien le pegan las
torres y los creeps, el modo moral, la cuenta regresiva antes de empezar y la sala de practica (1 jugador: sin premio).
"""
import math
import random
import time
import xml.etree.ElementTree as ET

import content as _contenido

MAPA, LOBBY = 154, 64
REGLAS = {
    'dota_activo': True,                     # el DotA abierto (el maestro 2371 en el Battlefront Area)
    'dota_oro_inicial': 600,                 # (h) el oro de DotA al entrar
    'dota_oro_seg': 2,                       # oro por segundo (la pagina oficial: "2 gold per second")
    'dota_heroe_oro': 200,                   # (h) matar un heroe: base + por nivel de la victima
    'dota_heroe_oro_nivel': 20,
    'dota_asist_oro_pct': 50,                # (h) las asistencias se reparten este % de lo que gana el que mata
    'dota_asist_s': 15,                      # (h) cuenta como asistencia haberle pegado en los ultimos N s
    'dota_heroe_exp': 100,                   # (h) EXP de heroe por matar un heroe: base + por nivel de la victima
    'dota_heroe_exp_nivel': 30,
    'dota_exp_radio': 15,                    # (h) la EXP de una muerte se reparte entre los heroes del equipo a N casillas
    'dota_kp_creep': 1, 'dota_kp_heroe': 5, 'dota_kp_asist': 2, 'dota_kp_torre': 3,     # (h)
    'dota_torre_oro_equipo': True,           # (h) el oro de una estructura va a todo el equipo
    'dota_hp_por_con': 100,                  # (h) vida por punto de CON (los atributos de hero.xml son milesimas)
    'dota_mp_base': 200,                     # (h) MP base de todos los heroes
    'dota_mp_por_mnd': 20,                   # (h) MP por punto de MND
    'dota_atk_por_attr': 2,                  # (h) ataque por punto del atributo principal
    'dota_def_por_agi': 0.2,                 # (h) defensa por punto de AGI
    'dota_vel_atk_por_agi': 1,               # (h) velocidad de ataque (+%) por punto de AGI
    'dota_golpe_ms': 1600,                   # (h) el intervalo del golpe con velocidad de ataque 0
    'dota_regen_hp_con': 0.06,               # (h) vida por segundo por punto de CON
    'dota_regen_mp_mnd': 0.05,               # (h) MP por segundo por punto de MND
    'dota_puntos_nivel': 1,                  # (h) puntos de habilidad por nivel del heroe
    'dota_revivir_s': 5, 'dota_revivir_nivel_s': 2,     # (h) segundos para renacer: base + por nivel
    'dota_limite_s': 7200,                   # empate a las 2 horas (65231, 40942)
    'dota_espera_s': 3600,                   # 1 hora entre partidas (3394)
    'dota_espera_salir_s': 7200,             # 2 horas si se abandona (40944)
    'dota_elegir_s': 30,                     # (h) tiempo para elegir heroe
    'dota_prep_s': 5,                        # (h) la cuenta regresiva de 3359 antes de entrar
    'dota_volver_s': 20,                     # (h) al terminar: todos al mapa 64 a los N s
    'dota_max_unidades': 160,                # (h) tope de creeps vivos por partida (rendimiento)
    'dota_aggro_creep': 8,                   # (h) a cuantas casillas un creep ve a un enemigo
    'dota_tag_renacer_2': 102,               # el TAG 2 no esta en el mapa 154: las marcas rojas 102 (h)
    'dota_maestro_pos': [30, 37],            # (h) el maestro 2371 en el mapa 64 (no esta puesto en la data)
    'dota_salas_max': 20,                    # (h) partidas a la vez (3343)
    'dota_fuente_pct': 7,                    # la fuente (2403, 12833): 7 % de vida y MP por segundo a 20 casillas
    'dota_heroes_pagos': [],                 # (h) heroes 需購買 (piden la carta 10490-10530); en hero.xml todos son gratis
    # Modo moral (3332): el cliente solo trae el nombre y los avisos 3383 "Our morale is increased to %d" / 3384
    # "dropped to %d"; las cifras son (h). Cada equipo arranca en dota_moral_inicial, sube cuando mata y baja cuando
    # pierde, y el dano de sus heroes y unidades cambia dota_moral_pct % por cada punto lejos del inicial.
    'dota_moral_inicial': 50,
    'dota_moral_max': 100,
    'dota_moral_heroe': 5,                   # (h) matar / perder un heroe
    'dota_moral_torre': 10,                  # (h) tirar / perder una torre
    'dota_moral_cuartel': 15,                # (h) tirar / perder un cuartel
    'dota_moral_pct': 0.4,                   # (h) % de dano por punto: 100 de moral = +20 %, 0 = -20 %
}
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)

TIPO = {'靈敏型': 'agi', '體質型': 'con', '心靈型': 'mnd'}
TIPO_NOMBRE = {'agi': 'Agility', 'con': 'Constitution', 'mnd': 'Mind'}
NIVELES_ULTI = (6, 11, 15)                  # 技能等限 de las definitivas (3 niveles)
SLOTS = 6


def _i(x, d=0):
    try:
        return int(float(x))
    except (TypeError, ValueError):
        return d


def R(c, k):
    v = c.regla(k)
    return REGLAS.get(k) if v is None else v


# ------------------------------------------------------------------ la data
_D = {}


def datos():
    if 'd' in _D:
        return _D['d']
    import assets
    try:
        raiz = ET.fromstring(assets.leer('server/battlefield6.xml').decode('utf-8-sig'))
    except (KeyError, OSError, ET.ParseError):
        # sin los xml de MAO (el mundo propio): no hay DotA
        _D['d'] = {'equipos': {}, 'premios': [], 'heroes': {}, 'exp': [0], 'recetas': {}, 'regreso': 2}
        return _D['d']
    dm = next(raiz.iter('DOTA地圖'))
    equipos = {}
    for t in dm.findall('隊伍'):
        n = _i(t.get('隊伍編號'))
        b = t.find('本陣資訊')
        e = {'renace': _i(t.findtext('重生TAG')), 'base': (_i(b.get('產生TAG')), _i(b.get('NPC編號'))),
             'torres': {}, 'cuarteles': {}, 'creeps': [], 'refuerzos': {}}
        for x in t.findall('塔資訊'):
            e['torres'][_i(x.get('編號'))] = (_i(x.get('產生TAG')), _i(x.get('NPC編號')))
        for x in t.findall('兵營資訊'):
            e['cuarteles'][_i(x.get('編號'))] = (_i(x.get('產生TAG')), _i(x.get('NPC編號')))
        for x in t.findall('小兵資訊'):
            e['creeps'].append({'t0': _i(x.get('開始時間')), 'npc': _i(x.get('NPC編號')), 'cuartel': _i(x.get('兵營編號')),
                                'ruta': _i(x.get('行走路徑')), 'n': max(1, _i(x.get('數量'), 1)),
                                'olas': _i(x.get('總產生波數'), 1), 'cada': max(1, _i(x.get('波次間隔時間'), 25))})
        for x in t.findall('援兵資訊'):
            e['refuerzos'][_i(x.get('編號'))] = {'npc': _i(x.get('NPC編號')), 'cuartel': _i(x.get('兵營編號')),
                                                 'ruta': _i(x.get('行走路徑')), 'n': max(1, _i(x.get('數量'), 1)),
                                                 'oro': _i(x.get('花費')), 'kp': _i(x.get('花費KP')),
                                                 'total': max(1, _i(x.get('總量'), 1)), 'cada': max(1, _i(x.get('補充間隔'), 40))}
        equipos[n] = e
    premios = []
    for x in raiz.iter('獎賞'):
        premios.append({'tope': _i(x.get('等級區間')),
                        'gana': (_i(x.get('勝利角色經驗')), _i(x.get('勝利技能經驗')), _i(x.get('勝利道具')), _i(x.get('勝利道具數量'))),
                        'pierde': (_i(x.get('失敗角色經驗')), _i(x.get('失敗技能經驗')), _i(x.get('失敗道具')), _i(x.get('失敗道具數量'))),
                        'dia': (_i(x.get('給予道具')), _i(x.get('給予道具數量')))})
    premios.sort(key=lambda p: p['tope'])
    heroes = {}
    hx = ET.fromstring(assets.leer('setting/big5/hero.xml').decode('utf-8-sig'))
    for x in hx.iter('hero'):
        a = x.attrib
        if a.get('顯示方式') not in (None, '', '顯示'):
            continue
        hid = _i(a.get('編號'))
        heroes[hid] = {
            'id': hid, 'orden': _i(a.get('順序')), 'nombre': a.get('名稱') or f'Hero {hid}', 'tipo': TIPO.get(a.get('類型'), 'agi'),
            'sprite': _i(a.get('圖號1')), 'escala': _i(a.get('比例'), 1000) / 1000, 'proyectil': _i(a.get('投射特效')),
            'skills': [_i(a.get(f'技能{k}')) for k in range(1, 5) if _i(a.get(f'技能{k}'))],
            'hp': _i(a.get('HP')), 'mp': _i(a.get('MP')), 'atk': _i(a.get('攻擊')), 'atk_var': _i(a.get('攻擊變數')),
            'def': _i(a.get('防禦')), 'vel': _i(a.get('移動速度'), 85), 'vel_atk': _i(a.get('攻擊速度'), 35),
            'rango': max(1, _i(a.get('攻擊範圍'), 2)), 'critico': _i(a.get('爆擊')), 'esquiva': _i(a.get('閃躲')),
            'agi': _i(a.get('敏捷')) / 1000, 'con': _i(a.get('體質')) / 1000, 'mnd': _i(a.get('心靈')) / 1000,
            'g_agi': _i(a.get('提昇敏捷')) / 1000, 'g_con': _i(a.get('提昇體質')) / 1000, 'g_mnd': _i(a.get('提昇心靈')) / 1000,
            'g_def': _i(a.get('提昇防禦')), 'g_atk': _i(a.get('提昇攻擊')), 'g_hp': _i(a.get('提昇HP')),
            'gratis': a.get('使用方式') != '需購買'}
    exp = []
    lx = ET.fromstring(assets.leer('setting/level.xml').decode('utf-8-sig'))
    for x in lx.iter('exp'):
        if x.findtext('英雄') is not None and _i(x.get('等級')) >= 1:
            exp.append((_i(x.get('等級')), _i(x.findtext('英雄'))))
    exp = [v for _, v in sorted(exp)][:20] or [0]
    recetas = {}
    mx = ET.fromstring(assets.leer('setting/big5/dotamake.xml').decode('utf-8-sig'))
    for x in mx.iter('dotamake'):
        mats = [_i(x.get(f'合成材料{k}')) for k in range(1, 7) if _i(x.get(f'合成材料{k}'))]
        recetas[_i(x.get('合成物品'))] = {'fee': _i(x.get('合成費用')), 'mats': mats}   # la fila de abajo gana
    _D['d'] = {'equipos': equipos, 'premios': premios, 'heroes': heroes, 'exp': exp, 'recetas': recetas,
               'regreso': _i(dm.get('回傳TAG'), 2)}
    return _D['d']


def heroe(hid):
    return datos()['heroes'].get(int(hid or 0))


def skill_hz(h, i, nivel):
    """El hechizo de la habilidad i (0..3) del heroe en ese nivel (1..4; la definitiva 1..3): ids seguidos."""
    if not nivel or i >= len(h['skills']):
        return 0
    return h['skills'][i] + nivel - 1


def nivel_max_skill(i, nivel_heroe):
    if i == 3:
        return sum(1 for n in NIVELES_ULTI if nivel_heroe >= n)
    return min(4, (nivel_heroe + 1) // 2)


def es_pasiva(c, hz):
    d = c.hechizo_datos(hz) or {}
    return _i(d.get('持續時間')) < 0 and not _i(d.get('消耗MP')) and d.get('攻擊型') != '是'


# ------------------------------------------------------------------ los objetos de DotA
def item_dota(c, iid):
    it = c.item(iid)
    if not it or it.get('categoria') != 'DOTA道具':
        return None
    import items as _items
    return it, _items.datos(it)


def stats_objetos(c, p):
    """Lo que suman las 6 casillas del heroe."""
    out = {'atk': 0, 'def': 0, 'hp': 0, 'mp': 0, 'agi': 0, 'con': 0, 'mnd': 0, 'vel_atk': 0, 'vel': 0, 'rhp': 0, 'rmp': 0}
    for s in (p.get('dota') or {}).get('items') or []:
        x = item_dota(c, s['item']) if s else None
        if not x:
            continue
        _, d = x
        out['atk'] += _i(d.get('atk_avg'))
        out['def'] += _i(d.get('def'))
        if d.get('HP定義') in (None, '', '最大值'):
            out['hp'] += _i(d.get('hp'))
        if d.get('MP定義') in (None, '', '最大值'):
            out['mp'] += _i(d.get('mp'))
        out['agi'] += _i(d.get('敏捷'))
        out['con'] += _i(d.get('res_body'))
        out['mnd'] += _i(d.get('res_mind'))
        out['vel_atk'] += _i(d.get('atk_speed'))
        out['vel'] = max(out['vel'], _i(d.get('move_speed')))      # "Running speed cannot be stacked"
        if _i(d.get('使用公式')) == 2:
            out['rhp'] += _i(d.get('動態資料1'))
            out['rmp'] += _i(d.get('動態資料2'))
    return out


def fuentes_objetos(c, p):
    """[(fila del objeto, hechizo)] de los objetos con 觸發方式 (para world.disparar)."""
    out = []
    for s in (p.get('dota') or {}).get('items') or []:
        x = item_dota(c, s['item']) if s else None
        if x and x[1].get('觸發方式') and x[1].get('觸發方式') != '使用裝備觸發' and _i(x[1].get('常駐法術')):
            out.append((x[1], _i(x[1].get('常駐法術'))))
    return out


def pasivas(c, p):
    """Los hechizos que valen siempre: las pasivas aprendidas del heroe y los 使用裝備觸發 de sus objetos."""
    dt = p.get('dota') or {}
    h = heroe(dt.get('heroe'))
    out = []
    if h:
        for i, nv in enumerate(dt.get('skills') or []):
            hz = skill_hz(h, i, nv)
            if hz and es_pasiva(c, hz):
                out.append(hz)
    for s in dt.get('items') or []:
        x = item_dota(c, s['item']) if s else None
        if x and x[1].get('觸發方式') == '使用裝備觸發' and _i(x[1].get('常駐法術')):
            out.append(_i(x[1].get('常駐法術')))
    return out


def atributos(c, p):
    dt = p['dota']
    h = heroe(dt['heroe'])
    lv = max(1, int(dt.get('nivel') or 1))
    ob = stats_objetos(c, p)
    agi = h['agi'] + h['g_agi'] * (lv - 1) + ob['agi']
    con = h['con'] + h['g_con'] * (lv - 1) + ob['con']
    mnd = h['mnd'] + h['g_mnd'] * (lv - 1) + ob['mnd']
    return h, lv, ob, agi, con, mnd


def derivados(c, p):
    """character.derivados para el heroe: hero.xml + nivel + objetos + pasivas y buffs."""
    import habilidades as _hab
    h, lv, ob, agi, con, mnd = atributos(c, p)
    hb = {}
    for hz in pasivas(c, p):
        d = c.hechizo_datos(hz)
        if d:
            _hab._mods_de(d, hb)
    ahora = time.time()
    for b in p.get('buffs') or []:
        if b.get('hasta', 0) > ahora:
            d = c.hechizo_datos(b['hz'])
            if d:
                _hab._mods_de(d, hb)
    prim = {'agi': agi, 'con': con, 'mnd': mnd}[h['tipo']]
    hp_max = h['hp'] + h['g_hp'] * (lv - 1) + int(con * R(c, 'dota_hp_por_con')) + ob['hp'] + hb.get('hp_max', 0)
    hp_max = int(hp_max * (100 + hb.get('hp_max_pct', 0)) / 100)
    mp_max = (h['mp'] or R(c, 'dota_mp_base')) + int(mnd * R(c, 'dota_mp_por_mnd')) + ob['mp'] + hb.get('mp_max', 0)
    mp_max = int(mp_max * (100 + hb.get('mp_max_pct', 0)) / 100)
    atk = h['atk'] + h['g_atk'] * (lv - 1) + int(prim * R(c, 'dota_atk_por_attr')) + ob['atk'] + hb.get('atk', 0)
    deff = h['def'] + h['g_def'] * (lv - 1) + int(agi * R(c, 'dota_def_por_agi')) + ob['def'] + hb.get('def', 0)
    vel_atk = h['vel_atk'] + agi * R(c, 'dota_vel_atk_por_agi') + ob['vel_atk'] + hb.get('vel_atk_pct', 0)
    intervalo = max(350, int(R(c, 'dota_golpe_ms') * 100 / (100 + max(-50, vel_atk))))
    vel = (h['vel'] + ob['vel']) * c.regla('vel_casillas_por_punto')
    vel *= (100 + hb.get('vel_pct', 0) * c.regla('hab_vel_por_punto_pct')) / 100
    out = {
        'hp_max': max(1, hp_max), 'mp_max': max(0, mp_max), 'atk': max(0, atk), 'atk_var': h['atk_var'],
        'matk': int(mnd * 10) + hb.get('matk', 0), 'def': max(0, deff), 'mdef': int(mnd * 2) + hb.get('mdef', 0),
        'precision': c.regla('precision_base') + 10 * lv + hb.get('precision', 0), 'bloqueo': hb.get('bloqueo', 0) + h['esquiva'],
        'critico': h['critico'] + hb.get('critico', 0), 'intervalo_ms': intervalo, 'rango': h['rango'], 'vel': vel,
        **{f'res_{e}': hb.get(f'res_{e}', 0) for e in ('fuego', 'rayo', 'hielo', 'corrosion')},
        **{f'el_{e}': hb.get(f'el_{e}', 0) for e in ('fuego', 'rayo', 'hielo', 'corrosion')},
        **{k: hb.get(k, 0) for k in ('dano_fis_pct', 'dano_mag_pct', 'red_fis_pct', 'red_mag_pct')},
        'directo': hb.get('directo', 0), 'verde_pct': 0, 'lamparas': 0, 'x_exp': 1, 'x_exp_hab': 1, 'x_botin': 1, 'bp_max': 0,
        'regen_hp': con * R(c, 'dota_regen_hp_con') + ob['rhp'], 'regen_mp': mnd * R(c, 'dota_regen_mp_mnd') + ob['rmp'],
        'agi': agi, 'con': con, 'mnd': mnd,
    }
    for hz in pasivas(c, p):                      # las pasivas con 作用間隔 y vida (Victory Recovery: +2 por segundo)
        d = c.hechizo_datos(hz) or {}
        if _i(d.get('作用間隔')) and _i(d.get('hp')) > 0 and d.get('HP定義') in ('數值', None, ''):
            out['regen_hp'] += _i(d.get('hp')) / max(1, _i(d.get('作用間隔')))
    return out


def vista_jugador(j):
    dt = j.p.get('dota') or {}
    h = heroe(dt.get('heroe')) if dt else None
    if not h:
        return {}
    v = {'escala': round(h['escala'], 3), 'heroe': h['id']}
    if h['proyectil']:
        v['pr'], v['pra'] = h['proyectil'], 40
    return v


# ------------------------------------------------------------------ las salas
SALAS = {}
_n_sala = [0]


class Sala:
    def __init__(self, mundo, host, nombre, clave, nivel, gente, modo, repetir):
        _n_sala[0] += 1
        self.id = _n_sala[0]
        self.mundo = mundo
        self.nombre, self.clave, self.nivel = nombre, clave, nivel
        self.gente, self.modo, self.repetir = gente, modo, repetir
        self.host = host                       # pid
        self.equipos = {1: [], 2: []}          # pids
        self.nombres = {}                      # pid -> nombre (para la lista aunque se desconecte)
        self.niveles = {}
        self.clases = {}
        self.estado = 'espera'                 # espera | elige | prep | juego | fin
        self.creada = time.time()
        self.heroes = {}                       # pid -> hero id
        self.hasta = 0
        self.mapa = None
        self.t0 = 0
        self.st = {}                           # pid -> {k, d, a, oro, kp}
        self.refuerzos = {1: {}, 2: {}}         # id -> [en reserva, proxima recarga]
        self.olas = {1: {}, 2: {}}              # fila -> olas que salieron
        self.ganador = None
        self.vivos_n = 0
        self.moral = {1: 0, 2: 0}              # modo moral (modo 1): se pone en _empezar

    @property
    def practica(self):
        return self.gente == 1

    def pids(self):
        return self.equipos[1] + self.equipos[2]

    def equipo(self, pid):
        for t in (1, 2):
            if pid in self.equipos[t]:
                return t
        return None

    def lleno(self, t):
        return len(self.equipos[t]) >= self.gente

    def vista(self, detalle=False):
        v = {'id': self.id, 'nombre': self.nombre, 'clave': bool(self.clave), 'nivel': self.nivel, 'gente': self.gente,
             'modo': self.modo, 'repetir': self.repetir, 'estado': self.estado, 'n': len(self.pids()),
             'espera': int(time.time() - self.creada), 'host': self.nombres.get(self.host, '')}
        if detalle:
            v['equipos'] = {t: [{'pid': pid, 'nombre': self.nombres.get(pid, '?'), 'nivel': self.niveles.get(pid, 0),
                                 'clase': self.clases.get(pid, ''), 'host': pid == self.host,
                                 'heroe': (heroe(self.heroes.get(pid)) or {}).get('nombre')} for pid in self.equipos[t]]
                            for t in (1, 2)}
        return v


def sala_de(pid):
    for s in SALAS.values():
        if pid in s.pids():
            return s
    return None


def _ses(mundo, pid):
    for j in mundo.jugadores():
        if j.p.get('id') == pid:
            return j.sesion
    return None


def _clase_nombre(c, p):
    return {x['id']: x['nombre'] for x in c.clases()}.get(p.get('clase', 0), '')


def equipo_de(j):
    s = getattr(j.mapa, 'dota', None)
    return s.equipo(j.p.get('id')) if s else None


def enemigos(a, b):
    s = getattr(a.mapa, 'dota', None)
    if s is None or s.estado != 'juego':
        return False
    ta, tb = s.equipo(a.p.get('id')), s.equipo(b.p.get('id'))
    return ta is not None and tb is not None and ta != tb


def _txt(c, i, *a, defecto=''):
    return c.s(i, *a, defecto=defecto) or defecto


# ------------------------------------------------------------------ el lobby (A115 OPEN_DOTALOBBY)
def abrir_lobby(s):
    c = s.c
    if not R(c, 'dota_activo'):
        return s.aviso('The DotA arena is closed right now.', 'malo')
    s.mandar({'t': 'dota_lobby', **lobby_vista(s)})


def lobby_vista(s):
    pid = s.p.get('id')
    mia = sala_de(pid)
    espera = max(0, int((s.p.get('dota_espera') or 0) - time.time()))
    return {'salas': [x.vista() for x in sorted(SALAS.values(), key=lambda x: x.id) if x.estado != 'fin'],
            'mia': mia.vista(detalle=True) if mia else None, 'yo': pid, 'espera': espera,
            'host': bool(mia and mia.host == pid)}


def _avisar_sala(sala):
    for pid in sala.pids():
        ses = _ses(sala.mundo, pid)
        if ses is not None:
            ses.mandar({'t': 'dota_lobby', **lobby_vista(ses)})


def _avisar_lobby(mundo):
    """Los que tienen la lista abierta (los del mapa 64) la ven cambiar."""
    for j in list(mundo.jugadores()):
        if j.mapa.id == LOBBY and getattr(j.sesion, 'dota_lobby', False):
            j.sesion.mandar({'t': 'dota_lobby', **lobby_vista(j.sesion)})


def _puede(s):
    c = s.c
    if not R(c, 'dota_activo'):
        return 'The DotA arena is closed right now.'
    if s.j is None or s.j.mapa.id != LOBBY:
        return 'Talk to the DotA Master in the Battlefront Area to join a match.'
    if sala_de(s.p.get('id')):
        return _txt(c, 3342, defecto='You are already in another match.')
    if (s.p.get('dota_espera') or 0) > time.time():
        return _txt(c, 3394, defecto='Less than an hour has passed since your last match.')
    return None


def accion(s, m):
    """c2s 'dota': {a: lista | crear | unirse | rapido | salir | lado | echar | empezar | heroe | aprender | skill |
    comprar | vender | sintetizar | usar | mover | refuerzo | abandonar | cerrar}"""
    a = m.get('a') or 'lista'
    c = s.c
    pid = s.p.get('id')
    if a in ('lista', 'cerrar'):
        s.dota_lobby = a == 'lista'
        if a == 'lista':
            return s.mandar({'t': 'dota_lobby', **lobby_vista(s)})
        return
    if a == 'crear':
        err = _puede(s)
        if err:
            return s.aviso(err, 'malo')
        nombre = str(m.get('nombre') or '').strip()[:16]
        if not nombre:
            return s.aviso(_txt(c, 3333, defecto='Enter a name for the match.'), 'malo')
        if len([x for x in SALAS.values() if x.estado != 'fin']) >= R(c, 'dota_salas_max'):
            return s.aviso(_txt(c, 3343, defecto='Too many matches are running. Try again later.'), 'malo')
        gente = 1 if _i(m.get('gente'), 5) == 1 else 5
        nivel = max(1, min(120, _i(m.get('nivel'), 1)))
        sala = Sala(s.mundo, pid, nombre, str(m.get('clave') or '')[:8], nivel, gente, _i(m.get('modo')) and 1 or 0,
                    bool(m.get('repetir', True)))
        SALAS[sala.id] = sala
        _entrar_sala(s, sala, 1)
        s.aviso(_txt(c, 3356, defecto='Match created.'), 'sistema')
        return _avisar_lobby(s.mundo)
    if a in ('unirse', 'rapido'):
        err = _puede(s)
        if err:
            return s.aviso(err, 'malo')
        if a == 'rapido':
            libres = [x for x in SALAS.values() if x.estado == 'espera' and not x.clave and s.p.get('nivel', 1) >= x.nivel
                      and not (x.lleno(1) and x.lleno(2)) and not x.practica]
            if not libres:
                return s.aviso(_txt(c, 3355, defecto='No open match found.'), 'malo')
            sala = min(libres, key=lambda x: x.creada)
        else:
            sala = SALAS.get(_i(m.get('sala')))
            if sala is None:
                return s.aviso(_txt(c, 3340, defecto='That match no longer exists.'), 'malo')
            if sala.estado != 'espera':
                return s.aviso(_txt(c, 3358, defecto='That match is not taking players.'), 'malo')
            if sala.clave and str(m.get('clave') or '') != sala.clave:
                return s.aviso(_txt(c, 3347, defecto='Wrong password.'), 'malo')
            if s.p.get('nivel', 1) < sala.nivel:
                return s.aviso(_txt(c, 3420, defecto='Your level is too low for that match.'), 'malo')
        t = 1 if len(sala.equipos[1]) <= len(sala.equipos[2]) else 2
        if sala.lleno(t):
            t = 3 - t
        if sala.lleno(t):
            return s.aviso(_txt(c, 3348, defecto='That match is full.'), 'malo')
        _entrar_sala(s, sala, t)
        s.aviso(_txt(c, 3349, defecto='You joined the match.'), 'sistema')
        return _avisar_lobby(s.mundo)
    sala = sala_de(pid)
    if a == 'salir':
        if sala is None:
            return s.aviso(_txt(c, 3350, defecto='You are not in a match.'), 'malo')
        if sala.estado in ('juego', 'prep'):
            return abandonar(s)
        _sacar(sala, pid)
        s.aviso(_txt(c, 3351, defecto='You left the match.'), 'sistema')
        s.mandar({'t': 'dota_lobby', **lobby_vista(s)})
        return _avisar_lobby(s.mundo)
    if sala is None:
        return
    if a == 'lado' and sala.estado == 'espera':
        t = 3 - sala.equipo(pid)
        if sala.lleno(t):
            return s.aviso(_txt(c, 3364, defecto='That team is full.'), 'malo')
        sala.equipos[3 - t].remove(pid)
        sala.equipos[t].append(pid)
        return _avisar_sala(sala)
    if a == 'echar' and sala.estado == 'espera':
        if sala.host != pid:
            return s.aviso(_txt(c, 3367, defecto='Only the host can remove players.'), 'malo')
        quien = _i(m.get('pid'))
        if quien not in sala.pids() or quien == pid:
            return
        nombre = sala.nombres.get(quien, '')
        _sacar(sala, quien)
        otro = _ses(s.mundo, quien)
        if otro is not None:
            otro.aviso(_txt(c, 3370, nombre, defecto='%s was removed from the match.'), 'malo')
            otro.mandar({'t': 'dota_lobby', **lobby_vista(otro)})
        for x in sala.pids():
            o = _ses(s.mundo, x)
            if o:
                o.aviso(_txt(c, 3370, nombre, defecto='%s was removed from the match.'), 'sistema')
        return _avisar_lobby(s.mundo)
    if a == 'empezar' and sala.estado == 'espera':
        if sala.host != pid:
            return s.aviso('Only the host can start the match.', 'malo')
        if not sala.practica and not (sala.equipos[1] and sala.equipos[2]):
            return s.aviso('Each team needs at least one player.', 'malo')
        return _elegir(sala)
    if a == 'heroe':
        return elegir_heroe(s, sala, _i(m.get('heroe')))
    if sala.estado != 'juego' or s.j is None or getattr(s.j.mapa, 'dota', None) is not sala:
        return
    if a == 'aprender':
        return aprender(s, _i(m.get('i'), -1))
    if a == 'skill':
        return usar_skill(s, _i(m.get('i'), -1), m.get('tgt'), m.get('x'), m.get('y'))
    if a == 'comprar':
        return comprar(s, _i(m.get('item')))
    if a == 'vender':
        return vender(s, _i(m.get('k'), -1))
    if a == 'sintetizar':
        return sintetizar(s, _i(m.get('item')))
    if a == 'usar':
        return usar_objeto(s, _i(m.get('k'), -1), m.get('tgt'), m.get('x'), m.get('y'))
    if a == 'mover':
        return mover(s, _i(m.get('de'), -1), _i(m.get('hacia'), -1))
    if a == 'refuerzo':
        return refuerzo(s, _i(m.get('id'), -1))
    if a == 'abandonar':
        return abandonar(s)


def _entrar_sala(s, sala, t):
    pid = s.p.get('id')
    sala.equipos[t].append(pid)
    sala.nombres[pid] = s.p.get('nombre', '')
    sala.niveles[pid] = s.p.get('nivel', 1)
    sala.clases[pid] = _clase_nombre(s.c, s.p)
    for x in sala.pids():
        if x != pid:
            o = _ses(s.mundo, x)
            if o:
                o.aviso(_txt(s.c, 3353, s.p.get('nombre', ''), defecto='%s joined the match.'), 'sistema')
    _avisar_sala(sala)


def _sacar(sala, pid):
    t = sala.equipo(pid)
    if t is None:
        return
    sala.equipos[t].remove(pid)
    nombre = sala.nombres.get(pid, '')
    if not sala.pids():
        SALAS.pop(sala.id, None)
        return
    for x in sala.pids():
        o = _ses(sala.mundo, x)
        if o:
            o.aviso(_txt(sala.mundo.c, 3352, nombre, defecto='%s left the match.'), 'sistema')
    if sala.host == pid:
        sala.host = sala.pids()[0]
        for x in sala.pids():
            o = _ses(sala.mundo, x)
            if o:
                o.aviso(_txt(sala.mundo.c, 3368, sala.nombres.get(sala.host, ''), defecto='%s is the new host.'), 'sistema')
    _avisar_sala(sala)


def al_desconectar(s):
    """Se fue del juego: de una sala en espera sale; de una partida, su heroe queda afuera (puede volver)."""
    pid = (s.p or {}).get('id')
    sala = sala_de(pid) if pid else None
    if sala is not None and sala.estado in ('espera', 'elige'):
        _sacar(sala, pid)
        _avisar_lobby(sala.mundo)


# ------------------------------------------------------------------ elegir heroe
def roster():
    return [{'id': h['id'], 'nombre': h['nombre'], 'tipo': h['tipo'], 'sprite': h['sprite'], 'rango': h['rango'],
             'hp': h['hp'], 'atk': h['atk'], 'atk_var': h['atk_var'], 'def': h['def'], 'vel_atk': h['vel_atk'],
             'agi': h['agi'], 'con': h['con'], 'mnd': h['mnd'], 'g': [h['g_agi'], h['g_con'], h['g_mnd']],
             'skills': h['skills']} for h in sorted(datos()['heroes'].values(), key=lambda h: h['orden'])]


def _elegir(sala):
    c = sala.mundo.c
    sala.estado = 'elige'
    sala.hasta = time.time() + R(c, 'dota_elegir_s')
    _mandar_eleccion(sala)
    _avisar_lobby(sala.mundo)
    sala.mundo.programar(R(c, 'dota_elegir_s') + 0.2, lambda: _fin_eleccion(sala))


def _mandar_eleccion(sala):
    c = sala.mundo.c
    hs = roster()
    skills = {}
    for h in hs:
        for hz in h['skills']:
            x = c.hechizo(hz) or {}
            skills[hz] = {'nombre': x.get('nombre', ''), 'icono': x.get('icono', 0), 'desc': x.get('descripcion', '')}
    for pid in sala.pids():
        ses = _ses(sala.mundo, pid)
        if ses is None:
            continue
        t = sala.equipo(pid)
        tomados = [sala.heroes[x] for x in sala.equipos[t] if x in sala.heroes and x != pid] if not sala.repetir else []
        bloqueados = [x['id'] for x in hs if not libre(ses.p, x['id'], c)]
        ses.mandar({'t': 'dota_elegir', 'heroes': hs, 'skills': skills, 'hasta': sala.hasta, 'mio': sala.heroes.get(pid),
                    'tomados': tomados + bloqueados, 'tipos': TIPO_NOMBRE})


def elegir_heroe(s, sala, hid):
    c = s.c
    if sala.estado != 'elige':
        return
    h = heroe(hid)
    if not h:
        return s.aviso(_txt(c, 3395, defecto='You cannot use this hero.'), 'malo')
    pid = s.p.get('id')
    t = sala.equipo(pid)
    if not libre(s.p, hid, c):
        return s.aviso(_txt(c, 3396, defecto='You need this hero\'s card to use it.'), 'malo')
    if not sala.repetir and any(sala.heroes.get(x) == hid for x in sala.equipos[t] if x != pid):
        return s.aviso(_txt(c, 3503, defecto='A teammate already chose this hero. Pick another one.'), 'malo')
    sala.heroes[pid] = hid
    _mandar_eleccion(sala)
    if all(x in sala.heroes for x in sala.pids()):
        _fin_eleccion(sala)


def _fin_eleccion(sala):
    if sala.estado != 'elige':
        return
    c = sala.mundo.c
    ids = list(datos()['heroes'])
    for pid in sala.pids():
        if pid not in sala.heroes:
            t = sala.equipo(pid)
            usados = {sala.heroes.get(x) for x in sala.equipos[t]}
            ses = _ses(sala.mundo, pid)
            libres = [h for h in ids if (sala.repetir or h not in usados) and (ses is None or libre(ses.p, h, c))]
            sala.heroes[pid] = random.choice(libres or ids)
    sala.estado = 'prep'
    n = R(c, 'dota_prep_s')
    for pid in sala.pids():
        ses = _ses(sala.mundo, pid)
        if ses:
            ses.mandar({'t': 'dota_elegir', 'nada': True})
            ses.aviso(_txt(c, 3359, n, defecto='The match starts in %s seconds.'), 'sistema')
    sala.mundo.programar(n, lambda: _empezar(sala))


# ------------------------------------------------------------------ la partida
def _empezar(sala):
    if sala.estado != 'prep':
        return
    mundo, c = sala.mundo, sala.mundo.c
    import world as _w
    clave = f'{MAPA}#d{sala.id}'
    mapa = _w.Mapa(mundo, MAPA, clave=clave)
    mapa.dota = sala
    mundo.mapas[clave] = mapa
    sala.mapa, sala.clave_mapa = mapa, clave
    sala.estado = 'juego'
    sala.t0 = time.time()
    if sala.modo == 1:
        sala.moral = {1: R(c, 'dota_moral_inicial'), 2: R(c, 'dota_moral_inicial')}
    sala.ultimo_s = -1
    d = datos()
    for t in (1, 2):
        e = d['equipos'][t]
        _estructura(sala, t, 'base', *e['base'])
        for k, (tag, npc) in sorted(e['cuarteles'].items()):
            u = _estructura(sala, t, 'cuartel', tag, npc)
            if u is not None:
                u.cuartel = k
        for k, (tag, npc) in sorted(e['torres'].items()):
            m = c.npc_datos(npc) or {}
            _estructura(sala, t, 'fuente' if m.get('不扣血模式') == '是' else 'torre', tag, npc)
        for rid, r in e['refuerzos'].items():
            sala.refuerzos[t][rid] = [r['total'], 0]
    for pid in list(sala.pids()):
        ses = _ses(mundo, pid)
        if ses is None:
            continue
        _preparar_heroe(sala, ses)
        _meter(sala, ses)
    mundo.programar(1, lambda: _tick(sala))
    _avisar_lobby(mundo)


def _estructura(sala, t, clase, tag, npc):
    import world as _w
    mapa, c = sala.mapa, sala.mundo.c
    pts = c.punto(MAPA, tag)
    m = c.monstruo_npc(npc)
    if not pts or not m:
        return None
    x, y = pts[0]
    s = {'datos': {'suelto': True}, 'ref': npc, 'npc': True, 'bando': t, 'radio': 0}
    u = _w.DotaUnidad(mapa, s, m, x, y, t, clase)
    mapa.poner(u, avisar=False)
    return u


def _preparar_heroe(sala, ses):
    c = ses.c
    pid = ses.p.get('id')
    ses.p['dota'] = {'sala': sala.id, 'heroe': sala.heroes.get(pid), 'nivel': 1, 'exp': 0, 'puntos': R(c, 'dota_puntos_nivel'),
                     'skills': [0, 0, 0, 0], 'items': [None] * SLOTS, 'oro': R(c, 'dota_oro_inicial'), 'kp': 0}
    sala.st[pid] = {'k': 0, 'd': 0, 'a': 0}
    ses.p['buffs'] = []                          # (h) los buffs del personaje no pasan al heroe


def punto_renacer(sala, t):
    c = sala.mundo.c
    tag = datos()['equipos'][t]['renace']
    pts = c.punto(MAPA, tag) or (c.punto(MAPA, R(c, 'dota_tag_renacer_2')) if t == 2 else [])
    return random.choice(pts) if pts else (None, None)


def _meter(sala, ses):
    t = sala.equipo(ses.p.get('id'))
    x, y = punto_renacer(sala, t)
    ses.entrar_mapa(MAPA, x, y, llave=False, dota=sala.clave_mapa)
    j = ses.j
    j.recalcular()
    ses.p['hp'], ses.p['mp'] = j.d['hp_max'], j.d['mp_max']
    ses.actualizar_apariencia()
    j.yo()
    ses.mandar({'t': 'pvp', 'zona': 'dota', 'bando': t})
    mandar_estado(ses)
    import habilidades as _hab
    ses.mandar(_hab.vista(ses.c, ses.p))


def capas_heroe(s):
    """actualizar_apariencia: el heroe se dibuja con su sprite de hero.xml."""
    h = heroe((s.p.get('dota') or {}).get('heroe'))
    return [h['sprite']] if h else None


def al_entrar(s):
    sala = getattr(s.j.mapa, 'dota', None)
    if sala is None:
        return False
    s.mandar({'t': 'pvp', 'zona': 'dota', 'bando': sala.equipo(s.p.get('id'))})
    mandar_estado(s)
    return True


def mandar_estado(s):
    c = s.c
    dt = s.p.get('dota')
    sala = SALAS.get((dt or {}).get('sala'))
    if not dt or sala is None:
        return s.mandar({'t': 'dota_estado', 'nada': True})
    h = heroe(dt['heroe'])
    exp = datos()['exp']
    lv = dt['nivel']
    skills = []
    ahora = time.monotonic()
    for i, base in enumerate(h['skills']):
        nv = dt['skills'][i]
        hz = skill_hz(h, i, nv) or base
        x = c.hechizo(hz) or {}
        d = c.hechizo_datos(hz) or {}
        cd = s.j.cds.get(('dota', i), 0) - ahora if s.j else 0
        skills.append({'i': i, 'hz': hz, 'nombre': x.get('nombre', ''), 'icono': x.get('icono', 0), 'nivel': nv,
                       'max': 3 if i == 3 else 4, 'puede': nv < nivel_max_skill(i, lv) and dt['puntos'] > 0,
                       'pasiva': es_pasiva(c, hz), 'mp': _i(d.get('消耗MP')), 'cd': max(0, round(cd, 1)),
                       'cd_total': _i(d.get('後置時間')) / 1000, 'suelo': str(d.get('對象') or '').startswith('地面'),
                       'objetivo': d.get('對象', ''), 'desc': x.get('descripcion', '')})
    items = []
    for k, sl in enumerate(dt['items']):
        x = item_dota(c, sl['item']) if sl else None
        if not x:
            items.append(None)
            continue
        it, dd = x
        items.append({'k': k, 'item': it['id'], 'nombre': it['nombre'], 'icono': it['icono'], 'cant': sl.get('cant', 1),
                      'usable': dd.get('可使用') == '是', 'venta': _i(dd.get('收購價格')),
                      'cd': max(0, round(s.j.cds.get(('dota_it', it['id']), 0) - ahora, 1)) if s.j else 0})
    d = s.j.d if s.j else {}
    t = sala.equipo(s.p.get('id'))
    s.mandar({'t': 'dota_estado', 'heroe': {'id': h['id'], 'nombre': h['nombre'], 'tipo': h['tipo'], 'sprite': h['sprite']},
              'nivel': lv, 'exp': dt['exp'], 'exp_nivel': exp[lv - 1] if lv - 1 < len(exp) else 0,
              'exp_sig': exp[lv] if lv < len(exp) else 0, 'puntos': dt['puntos'], 'oro': int(dt['oro']), 'kp': dt['kp'],
              'skills': skills, 'items': items, 'equipo': t, 'st': sala.st.get(s.p.get('id')),
              'attr': {k: round(d.get(k, 0), 1) for k in ('agi', 'con', 'mnd')},
              'stats': {'atk': d.get('atk', 0), 'def': d.get('def', 0), 'vel_atk': round(1000 / max(1, d.get('intervalo_ms', 1000)), 2)},
              'tiempo': int(time.time() - sala.t0), 'refuerzos': _refuerzos_vista(sala, t), 'practica': sala.practica,
              'moral': [sala.moral[1], sala.moral[2]] if sala.modo == 1 else None})


def mandar_reloj(s, sala, seg):
    """Lo que cambia cada segundo (el resto va en dota_estado cuando cambia): oro, KP, el reloj, los enfriamientos y
    los refuerzos en reserva."""
    dt = s.p.get('dota')
    if not dt or s.j is None:
        return
    ahora = time.monotonic()
    t = sala.equipo(s.p.get('id'))
    s.mandar({'t': 'dota_reloj', 'oro': int(dt['oro']), 'kp': dt['kp'], 'tiempo': seg,
              'cds': [max(0, round(s.j.cds.get(('dota', i), 0) - ahora, 1)) for i in range(4)],
              'quedan': [st[0] for _, st in sorted(sala.refuerzos[t].items())], 'st': sala.st.get(s.p.get('id')),
              'marcador': [sum(sala.st.get(pid, {}).get('k', 0) for pid in sala.equipos[x]) for x in (1, 2)],
              'moral': [sala.moral[1], sala.moral[2]] if sala.modo == 1 else None})


def _refuerzos_vista(sala, t):
    d = datos()['equipos'][t]['refuerzos']
    c = sala.mundo.c
    out = []
    for rid, r in sorted(d.items()):
        st = sala.refuerzos[t].get(rid) or [0, 0]
        m = c.monstruo_npc(r['npc']) or {}
        out.append({'id': rid, 'nombre': m.get('nombre', ''), 'carril': {0: 'Mid', 1: 'Top', 2: 'Bottom'}.get(r['cuartel'], ''),
                    'oro': r['oro'], 'kp': r['kp'], 'quedan': st[0], 'total': r['total'],
                    'cuartel_vivo': _cuartel_vivo(sala, t, r['cuartel'])})
    return out


def _cuartel_vivo(sala, t, k):
    import world as _w
    for e in sala.mapa.ents.values():
        if isinstance(e, _w.DotaUnidad) and e.clase == 'cuartel' and e.bando == t and getattr(e, 'cuartel', None) == k:
            return not e.muerto
    return False


def _heroes(sala):
    import world as _w
    if sala.mapa is None:
        return []
    return [j for j in sala.mapa.jugadores() if isinstance(j, _w.Jugador) and j.p.get('dota')]


def _tick(sala):
    """Una vez por segundo: oro, regeneracion, fuente, olas, refuerzos, renacer, alertas y el tiempo limite."""
    if sala.estado != 'juego' or sala.mapa is None:
        return
    mundo, c = sala.mundo, sala.mundo.c
    try:
        ahora = time.time()
        seg = int(ahora - sala.t0)
        heroes = _heroes(sala)
        for j in heroes:
            dt = j.p['dota']
            dt['oro'] = dt.get('oro', 0) + R(c, 'dota_oro_seg')
            if not j.muerto:
                hp = min(j.d['hp_max'], j.p['hp'] + j.d.get('regen_hp', 0))
                mp = min(j.d['mp_max'], j.p['mp'] + j.d.get('regen_mp', 0))
                if int(hp) != int(j.p['hp']) or int(mp) != int(j.p['mp']):
                    j.p['hp'], j.p['mp'] = hp, mp
                    j.p['hp'] = int(j.p['hp']) if j.p['hp'] >= j.d['hp_max'] else j.p['hp']
                    j.yo()
        _fuentes(sala)
        for s_ in range(sala.ultimo_s + 1, seg + 1):
            _olas(sala, s_)
        sala.ultimo_s = seg
        if seg in (30, 60) and seg < 90:
            for j in heroes:
                j.sesion.aviso(_txt(c, 3380, 90 - seg, defecto='%d seconds until the first wave of soldiers.'), 'sistema')
        if seg == 90:
            for j in heroes:
                j.sesion.aviso(_txt(c, 3381, defecto='The first wave of soldiers is on its way!'), 'sistema')
        for t in (1, 2):
            for rid, st in sala.refuerzos[t].items():
                r = datos()['equipos'][t]['refuerzos'][rid]
                if st[0] < r['total'] and st[1] and ahora >= st[1]:
                    st[0] += 1
                    st[1] = ahora + r['cada'] if st[0] < r['total'] else 0
        for j in heroes:
            mandar_reloj(j.sesion, sala, seg)
        if seg >= R(c, 'dota_limite_s'):
            return terminar(sala, None)
        if not sala.mapa.jugadores() and not any(_ses(mundo, pid) for pid in sala.pids()):
            return terminar(sala, None, abandonada=True)
    except Exception:
        import logging
        logging.getLogger('dota').exception('tick de la sala %s', sala.id)
    mundo.programar(1, lambda: _tick(sala))


def _fuentes(sala):
    import world as _w
    c = sala.mundo.c
    pct = R(c, 'dota_fuente_pct')
    fuentes = [e for e in sala.mapa.ents.values() if isinstance(e, _w.DotaUnidad) and e.clase == 'fuente' and not e.muerto]
    for f in fuentes:
        for j in _heroes(sala):
            if j.muerto or equipo_de(j) != f.bando or _w.dist(f, j) > 20:
                continue
            if j.p['hp'] < j.d['hp_max'] or j.p['mp'] < j.d['mp_max']:
                j.curar(j.d['hp_max'] * pct // 100, max(7, j.d['mp_max'] * pct // 100), src=f)


# ---- las olas
_RUTAS = {}


def ruta_carril(mapa, rid):
    """Los tramos del camino rid (rutas del mapa 154) ya resueltos con A* (se calcula una vez)."""
    if rid in _RUTAS:
        return _RUTAS[rid]
    pts = mapa.mundo.c.ruta_patrulla(MAPA, rid)
    out = []
    ant = None
    for x, y in pts:
        p = mapa.libre_cerca(int(x), int(y), 4)
        if ant is None:
            out.append(list(p))
        else:
            tramo = mapa.camino(ant, p, limite=20000) or [list(p)]
            out.extend(tramo)
        ant = tuple(out[-1])
    _RUTAS[rid] = out
    return out


def _olas(sala, seg):
    c = sala.mundo.c
    for t in (1, 2):
        e = datos()['equipos'][t]
        for k, f in enumerate(e['creeps']):
            if seg < f['t0'] or (seg - f['t0']) % f['cada']:
                continue
            hechas = sala.olas[t].get(k, 0)
            if f['olas'] >= 0 and hechas >= f['olas']:
                continue
            if not _cuartel_vivo(sala, t, f['cuartel']):
                continue                              # 若該兵營已不存在，則不會繼續出兵
            sala.olas[t][k] = hechas + 1
            _sacar_unidades(sala, t, f['npc'], f['ruta'], f['n'], 'creep')


def _sacar_unidades(sala, t, npc, rid, n, clase):
    import world as _w
    c = sala.mundo.c
    mapa = sala.mapa
    vivos = sum(1 for e in mapa.ents.values() if isinstance(e, _w.DotaUnidad) and e.clase in ('creep', 'refuerzo') and not e.muerto)
    if vivos >= R(c, 'dota_max_unidades'):
        return
    m = c.monstruo_npc(npc)
    ruta = ruta_carril(mapa, rid)
    if not m or not ruta:
        return
    x0, y0 = ruta[0]
    for k in range(n):
        x, y = mapa.libre_cerca(int(x0) + random.randint(-2, 2), int(y0) + random.randint(-2, 2), 4)
        s = {'datos': {'suelto': True}, 'ref': npc, 'npc': True, 'bando': t, 'radio': 0}
        u = _w.DotaUnidad(mapa, s, m, x, y, t, clase, ruta)
        u.prox = time.monotonic() + 0.2 * k
        mapa.poner(u)


# ---- la IA de las unidades
def _enemigos_cerca(u, radio):
    import world as _w
    sala = u.mapa.dota
    out = []
    for e in u.mapa.ents.values():
        if e.muerto or e is u:
            continue
        if isinstance(e, _w.DotaUnidad):
            if e.bando != u.bando and e.clase != 'fuente':
                pass
            else:
                continue
        elif isinstance(e, _w.Jugador):
            if sala.equipo(e.p.get('id')) in (None, u.bando) or e.invisible():
                continue
        else:
            continue
        d = _w.dist(u, e)
        if d <= radio:
            out.append((d, e))
    return out


def _prioridad(u, e):
    """(h) Las torres y los creeps prefieren creeps, despues heroes, despues estructuras (y entre iguales, el mas cerca)."""
    import world as _w
    if isinstance(e, _w.DotaUnidad):
        return 0 if e.clase in ('creep', 'refuerzo') else 2
    return 1


def tick_unidad(u, ahora, dt):
    import world as _w
    import habilidades as _hab
    if u.muerto:
        return
    if u.estados and ahora >= u.prox_estados:
        u.prox_estados = ahora + 0.25
        u._tick_estados(ahora)
        if u.muerto:
            return
    bs = u.bits() if u.estados else ()
    if _hab.B_INMOVIL in bs or _hab.B_ENCANTO in bs:
        return
    if u.clase in ('base', 'cuartel'):
        return
    u.avanzar(dt)
    rango = u.m['rango_atk'] or 1
    o = u.objetivo
    if o is not None and (o.muerto or o.mapa is not u.mapa or getattr(o, 'bando', None) == u.bando
                          or (isinstance(o, _w.Jugador) and o.invisible())):
        o = u.objetivo = None
    vista = rango + 0.5 if u.inmovil else max(rango + 1, u.mapa.mundo.c.regla('dota_aggro_creep') or 8)
    if o is not None and _w.dist(u, o) > vista + (0 if u.inmovil else 4):
        o = u.objetivo = None
    if ahora >= u.prox_busca:
        u.prox_busca = ahora + 0.5
        cand = _enemigos_cerca(u, vista)
        if cand and (o is None or (isinstance(o, _w.DotaUnidad) and o.clase not in ('creep', 'refuerzo'))):
            cand.sort(key=lambda de: (_prioridad(u, de[1]), de[0]))
            nuevo = cand[0][1]
            if nuevo is not o:
                u.objetivo = o = nuevo
    if o is not None:
        if _w.dist(u, o) <= rango + 0.5:
            if u.ruta:
                u.parar()
            if ahora >= u.prox_golpe and _hab.B_SIN_GOLPE not in bs:
                u.prox_golpe = ahora + u.intervalo
                u.dir = _w.direccion(o.x - u.x, o.y - u.y)
                _w.golpe(u, o)
            return
        if u.inmovil or _hab.B_ATADO in bs:
            return
        if ahora >= u.prox:
            u.prox = ahora + 0.7
            ruta = u.mapa.camino(u.casilla(), o.casilla(), limite=1500, parar_a=int(rango))
            if ruta:
                u.ir(ruta[:6])
                u.desviado = True
        return
    if u.inmovil or _hab.B_ATADO in bs or not u.ruta_dota:
        return
    if u.ruta and not getattr(u, 'desviado', False):
        return
    if ahora < u.prox:
        return
    u.prox = ahora + 0.8
    # sigue su carril: el punto del camino mas cercano hacia adelante
    k0 = u.paso_dota
    mejor, kd = None, 1e9
    for k in range(k0, min(len(u.ruta_dota), k0 + 8)):
        x, y = u.ruta_dota[k]
        d = abs(x - u.x) + abs(y - u.y)
        if d < kd:
            mejor, kd = k, d
    if mejor is None:
        return
    while mejor < len(u.ruta_dota) - 1 and abs(u.ruta_dota[mejor][0] - u.x) + abs(u.ruta_dota[mejor][1] - u.y) < 2:
        mejor += 1
    u.paso_dota = mejor
    destino = u.ruta_dota[mejor]
    u.desviado = False
    if u.mapa.linea_libre(u.casilla(), (int(destino[0]), int(destino[1]))):
        u.ir(u.ruta_dota[mejor:mejor + 12])
    else:
        r = u.mapa.camino(u.casilla(), (int(destino[0]), int(destino[1])), limite=2000)
        if r:
            u.ir(r + u.ruta_dota[mejor + 1:mejor + 10])
            u.desviado = True


def al_recibir(u, atacante, dano):
    """El dano que le llega a una unidad (None = nada): la fuente no pierde vida, los del mismo lado no se pegan."""
    import world as _w
    if u.md.get('不扣血模式') == '是':
        return None
    if atacante is not None and getattr(atacante, 'bando', None) == u.bando and isinstance(atacante, _w.DotaUnidad):
        return None
    if isinstance(atacante, _w.Jugador) and u.mapa.dota.equipo(atacante.p.get('id')) == u.bando:
        return None
    if isinstance(atacante, _w.Jugador):
        u.ultimo_golpe[atacante.p.get('id')] = time.time()
    # el aviso de 3425 cuando una estructura cae del 50 % y del 25 % (h)
    if u.clase in ('torre', 'cuartel', 'base') and u.hp_max:
        antes = 100 * u.hp / u.hp_max
        despues = 100 * max(0, u.hp - dano) / u.hp_max
        for umbral in (50, 25):
            if antes > umbral >= despues:
                _avisar_equipo(u.mapa.dota, u.bando, _txt(u.mapa.mundo.c, 3425, u.nombre, umbral,
                                                          defecto="%s's HP is below %s%%!"), 'malo')
    return dano_moral(u.mapa, atacante, dano)


def _avisar_equipo(sala, t, texto, tipo='sistema'):
    for j in _heroes(sala):
        if sala.equipo(j.p.get('id')) == t:
            j.sesion.aviso(texto, tipo)


def _avisar_todos(sala, texto, tipo='sistema'):
    for j in _heroes(sala):
        j.sesion.aviso(texto, tipo)


# ------------------------------------------------------------------ modo moral
def cambiar_moral(sala, t, n):
    """Suma n a la moral del equipo t (modo moral) y le avisa con 3383 / 3384."""
    if sala is None or sala.modo != 1 or t not in (1, 2) or not n:
        return
    c = sala.mundo.c
    antes = sala.moral[t]
    sala.moral[t] = max(0, min(R(c, 'dota_moral_max'), antes + n))
    if sala.moral[t] == antes:
        return
    if n > 0:
        _avisar_equipo(sala, t, _txt(c, 3383, sala.moral[t], defecto='Our morale has risen to %d'), 'sistema')
    else:
        _avisar_equipo(sala, t, _txt(c, 3384, sala.moral[t], defecto='Our morale has dropped to %d'), 'malo')


def factor_moral(sala, t):
    """El multiplicador de dano del equipo t: 1 fuera del modo moral."""
    if sala is None or sala.modo != 1 or t not in (1, 2):
        return 1.0
    c = sala.mundo.c
    return max(0.1, 1 + (sala.moral[t] - R(c, 'dota_moral_inicial')) * float(R(c, 'dota_moral_pct')) / 100)


def _equipo_de_atacante(sala, atacante):
    import world as _w
    if atacante is None:
        return None
    if isinstance(atacante, _w.Jugador):
        return sala.equipo(atacante.p.get('id'))
    b = getattr(atacante, 'bando', None)
    if b in (1, 2):
        return b
    dueno = getattr(atacante, 'dueno', None)                  # invocaciones y mascotas del heroe
    if dueno is not None and hasattr(dueno, 'p'):
        return sala.equipo(dueno.p.get('id'))
    return None


def dano_moral(mapa, atacante, dano):
    """El dano con la moral del equipo del atacante (unidades y heroes del DotA)."""
    sala = getattr(mapa, 'dota', None)
    if sala is None or sala.modo != 1 or not dano:
        return dano
    f = factor_moral(sala, _equipo_de_atacante(sala, atacante))
    return max(1, int(round(dano * f))) if f != 1.0 else dano


# ------------------------------------------------------------------ muertes y premios
def _dar_oro(s, n, motivo=None):
    dt = s.p.get('dota')
    if not dt or not n:
        return
    dt['oro'] = max(0, dt['oro'] + int(n))
    if motivo:
        s.mandar({'t': 'dota_oro', 'n': int(n), 'motivo': motivo})


def _dar_exp(s, n):
    dt = s.p.get('dota')
    if not dt or n <= 0:
        return
    exp = datos()['exp']
    dt['exp'] += int(n)
    subio = False
    while dt['nivel'] < len(exp) and dt['exp'] >= exp[dt['nivel']]:
        dt['nivel'] += 1
        dt['puntos'] += R(s.c, 'dota_puntos_nivel')
        subio = True
    if subio and s.j:
        s.j.recalcular()
        s.p['hp'], s.p['mp'] = s.j.d['hp_max'], s.j.d['mp_max']
        s.j.yo()
        s.j.mapa.difundir({'t': 'efecto', 'id': s.j.id, 'efecto': 'nivel'})
        s.aviso(_txt(s.c, 3324, dt['nivel'], defecto='Hero level %s!'), 'nivel')
    if s.j is not None:
        s.mandar({'t': 'dota_exp', 'nivel': dt['nivel'], 'exp': dt['exp'], 'puntos': dt['puntos'],
                  'exp_nivel': exp[dt['nivel'] - 1], 'exp_sig': exp[dt['nivel']] if dt['nivel'] < len(exp) else 0})
        if subio:
            mandar_estado(s)


def _cerca_del_equipo(sala, t, centro, radio):
    import world as _w
    return [j for j in _heroes(sala) if not j.muerto and sala.equipo(j.p.get('id')) == t and _w.dist(j, centro) <= radio]


def _asesino_heroe(sala, asesino):
    import world as _w
    if isinstance(asesino, _w.Jugador) and asesino.p.get('dota'):
        return asesino
    return None


def murio(mapa, e, asesino):
    """Una unidad, una estructura o un neutral muertos: oro (el botin de npc.xml: 3260 creeps, 3261 torres, 3262-3266
    la selva), EXP de heroe (exp_value) y KP; la base termina la partida."""
    import world as _w
    sala = mapa.dota
    if sala is None or sala.estado != 'juego':
        return
    c = mapa.mundo.c
    md = e.md or {}
    killer = _asesino_heroe(sala, asesino)
    tk = sala.equipo(killer.p.get('id')) if killer else (getattr(asesino, 'bando', None) if asesino is not None else None)
    bot = c.botin(_i(md.get('一般掉寶'))) or {}
    base, var = _i(bot.get('oro')), abs(_i(bot.get('oro_var')))
    oro = max(0, base + random.randint(-var, var)) if bot else 0
    exp = _i(md.get('exp_value'))
    es_estructura = isinstance(e, _w.DotaUnidad) and e.clase in ('torre', 'cuartel', 'base', 'fuente')
    if tk in (1, 2):
        if es_estructura and R(c, 'dota_torre_oro_equipo'):
            for j in _heroes(sala):
                if sala.equipo(j.p.get('id')) == tk:
                    _dar_oro(j.sesion, oro, e.nombre)
                    j.p['dota']['kp'] += R(c, 'dota_kp_torre')
        elif killer is not None:
            _dar_oro(killer.sesion, oro, e.nombre)
            killer.p['dota']['kp'] += R(c, 'dota_kp_creep')
        reparto = _cerca_del_equipo(sala, tk, e, R(c, 'dota_exp_radio'))
        if killer is not None and killer not in reparto:
            reparto.append(killer)
        for j in reparto:
            _dar_exp(j.sesion, exp / max(1, len(reparto)))
    if isinstance(e, _w.DotaUnidad) and es_estructura:
        quien = killer.nombre if killer else (asesino.nombre if asesino is not None else '?')
        _avisar_equipo(sala, e.bando, _txt(c, 3389, e.nombre, quien, defecto='Our %s was destroyed by %s.'), 'malo')
        if tk in (1, 2):
            _avisar_equipo(sala, tk, f'The enemy {e.nombre} was destroyed!', 'sistema')
        if e.clase in ('torre', 'cuartel'):
            n = R(c, 'dota_moral_torre' if e.clase == 'torre' else 'dota_moral_cuartel')
            cambiar_moral(sala, 3 - e.bando, n)
            cambiar_moral(sala, e.bando, -n)
        if e.clase == 'base':
            terminar(sala, 3 - e.bando)


def heroe_murio(s):
    """El heroe cayo (session.al_morir): oro y EXP al que lo mato y a los que ayudaron, el aviso de muerte para todos y
    el renacer en la base."""
    import world as _w
    j = s.j
    sala = getattr(j.mapa, 'dota', None)
    if sala is None or sala.estado != 'juego':
        return False
    c = s.c
    pid = s.p.get('id')
    dt = s.p['dota']
    sala.st.setdefault(pid, {'k': 0, 'd': 0, 'a': 0})['d'] += 1
    asesino = getattr(j, 'asesino_j', None)
    t = sala.equipo(pid)
    if asesino is not None and asesino.p.get('dota') and sala.equipo(asesino.p.get('id')) not in (None, t):
        apid = asesino.p.get('id')
        sala.st.setdefault(apid, {'k': 0, 'd': 0, 'a': 0})['k'] += 1
        oro = R(c, 'dota_heroe_oro') + R(c, 'dota_heroe_oro_nivel') * dt['nivel']
        exp = R(c, 'dota_heroe_exp') + R(c, 'dota_heroe_exp_nivel') * dt['nivel']
        ahora = time.time()
        ayuda = [h for h in _heroes(sala) if h is not asesino and h.p.get('id') in getattr(j, 'golpes_dota', {})
                 and ahora - j.golpes_dota[h.p.get('id')] <= R(c, 'dota_asist_s') and sala.equipo(h.p.get('id')) != t]
        _dar_oro(asesino.sesion, oro, j.nombre)
        asesino.p['dota']['kp'] += R(c, 'dota_kp_heroe')
        _dar_exp(asesino.sesion, exp)
        for h in ayuda:
            sala.st.setdefault(h.p.get('id'), {'k': 0, 'd': 0, 'a': 0})['a'] += 1
            _dar_oro(h.sesion, oro * R(c, 'dota_asist_oro_pct') // 100 // max(1, len(ayuda)), j.nombre)
            h.p['dota']['kp'] += R(c, 'dota_kp_asist')
            _dar_exp(h.sesion, exp // 2 // max(1, len(ayuda)))
        texto = _txt(c, 3385 if sala.equipo(apid) == 1 else 3386, asesino.nombre, j.nombre, defecto='[Team %s] %s > %s')
        _avisar_todos(sala, texto, 'sistema')
        cambiar_moral(sala, sala.equipo(apid), R(c, 'dota_moral_heroe'))
        cambiar_moral(sala, t, -R(c, 'dota_moral_heroe'))
    else:
        quien = getattr(j, 'asesino', '') or '?'
        _avisar_todos(sala, _txt(c, 3390, j.nombre, quien, defecto='%s was knocked down by %s.'), 'sistema')
    j.golpes_dota = {}
    espera = R(c, 'dota_revivir_s') + R(c, 'dota_revivir_nivel_s') * dt['nivel']
    s.mandar({'t': 'muerte', 'texto': _txt(c, 3335, espera, defecto='You will rise again at your base in %s seconds.'),
              'auto': True, 'cuenta': espera})

    def volver():
        if s.j is j and j.muerto and sala.estado == 'juego':
            x, y = punto_renacer(sala, t)
            s.p['hp'], s.p['mp'] = j.d['hp_max'], j.d['mp_max']
            s.entrar_mapa(MAPA, x, y, llave=False, dota=sala.clave_mapa)
            s.mandar({'t': 'revivio'})
            al_entrar(s)
    s.mundo.programar(espera, volver)
    return True


def golpe_a_heroe(j, atacante):
    """Para las asistencias: quien le pego al heroe y cuando."""
    import world as _w
    if isinstance(atacante, _w.Jugador) and atacante.p.get('dota'):
        if not hasattr(j, 'golpes_dota'):
            j.golpes_dota = {}
        j.golpes_dota[atacante.p.get('id')] = time.time()


def terminar(sala, ganador, abandonada=False):
    if sala.estado == 'fin':
        return
    sala.estado = 'fin'
    sala.ganador = ganador
    mundo, c = sala.mundo, sala.mundo.c
    filas = []
    for t in (1, 2):
        for pid in sala.equipos[t]:
            st = sala.st.get(pid, {'k': 0, 'd': 0, 'a': 0})
            ses = _ses(mundo, pid)
            dt = (ses.p.get('dota') if ses else None) or {}
            filas.append({'equipo': t, 'nombre': sala.nombres.get(pid, ''), 'kp': dt.get('kp', 0), 'oro': int(dt.get('oro', 0)),
                          'k': st['k'], 'd': st['d'], 'a': st['a'], 'heroe': (heroe(sala.heroes.get(pid)) or {}).get('nombre', '')})
    for pid in sala.pids():
        ses = _ses(mundo, pid)
        if ses is None:
            continue
        t = sala.equipo(pid)
        premio = [] if (abandonada or sala.practica) else _premiar(ses, ganador == t if ganador else None)
        if not sala.practica and not abandonada:
            ses.p['dota_espera'] = time.time() + R(c, 'dota_espera_s')
        res = 'draw' if ganador is None else ('win' if ganador == t else 'lose')
        if not sala.practica and not abandonada:     # para el ranking de DotA (Hall of Fame: wins, win rate, kills)
            ds = ses.p.setdefault('dota_st', {'partidas': 0, 'victorias': 0, 'kills': 0})
            ds['partidas'] += 1
            ds['victorias'] += res == 'win'
            ds['kills'] += sala.st.get(pid, {}).get('k', 0)
            try:
                ses.guardar()                           # el ranking lee lo guardado
            except Exception:
                pass
        ses.mandar({'t': 'dota_fin', 'resultado': res, 'filas': filas, 'premio': premio, 'volver': R(c, 'dota_volver_s')})
        if res == 'win':
            ses.aviso(_txt(c, 3423, defecto='Victory is ours!'), 'nivel')
    mundo.programar(R(c, 'dota_volver_s'), lambda: _cerrar(sala))


def _premiar(ses, gano):
    """Los premios de 獎賞 por el tramo del nivel del personaje (y el de la primera victoria del dia)."""
    import character as _pj
    import habilidades as _hab
    import items as _items
    c, p = ses.c, ses.p
    nv = p.get('nivel', 1)
    filas = [x for x in datos()['premios'] if x['tope'] > 0]
    fila = next((x for x in filas if nv <= x['tope']), None)
    out = []
    if fila is None or gano is None:
        return out
    exp, eh, item, n = fila['gana'] if gano else fila['pierde']
    if exp:
        _pj.ganar_exp(c, p, exp)
        out.append(f'{exp:,} EXP')
    if eh:
        _hab.ganar_exp(c, p, eh)
        out.append(f'{eh:,} skill experience')
    if item and n:
        _items.agregar(c, p, item, n)
        out.append(f"{(c.item(item) or {}).get('nombre', item)} x{n}")
    hoy = time.strftime('%Y-%m-%d')
    dia = next((x for x in datos()['premios'] if x['tope'] == 0), None)
    if gano and dia and dia['dia'][0] and p.get('dota_dia') != hoy:
        p['dota_dia'] = hoy
        _items.agregar(c, p, dia['dia'][0], dia['dia'][1])
        out.append(f"First win of the day: {(c.item(dia['dia'][0]) or {}).get('nombre', '')} x{dia['dia'][1]}")
    return out


def _cerrar(sala):
    mundo, c = sala.mundo, sala.mundo.c
    for pid in list(sala.pids()):
        ses = _ses(mundo, pid)
        if ses is None:
            continue
        salir_del_heroe(ses)
        if ses.j is not None and getattr(ses.j.mapa, 'dota', None) is sala:
            _al_lobby(ses)
    SALAS.pop(sala.id, None)
    if sala.mapa is not None:
        mundo.mapas.pop(sala.clave_mapa, None)
    _avisar_lobby(mundo)


def salir_del_heroe(ses):
    """Vuelve a ser el personaje: sin heroe, con su vida."""
    if not ses.p.get('dota'):
        return
    ses.p.pop('dota', None)
    ses.p['buffs'] = []
    if ses.j is not None:
        ses.j.recalcular()
        ses.p['hp'], ses.p['mp'] = ses.j.d['hp_max'], ses.j.d['mp_max']
    ses.mandar({'t': 'dota_estado', 'nada': True})
    ses.mandar({'t': 'dota_fin_cerrar'})


def _al_lobby(ses):
    c = ses.c
    pts = c.punto(LOBBY, datos()['regreso']) or c.punto(LOBBY, 1)
    x, y = random.choice(pts) if pts else (None, None)
    if ses.j is not None and ses.j.muerto:
        ses.j.muerto = False
    ses.entrar_mapa(LOBBY, x, y, llave=False)
    ses.mandar({'t': 'revivio'})


def abandonar(s):
    """Salir de la partida en curso (65511: el oro de DotA se pierde): 2 h de espera."""
    c = s.c
    pid = s.p.get('id')
    sala = sala_de(pid)
    if sala is None:
        return
    if s.j is not None and s.j.muerto and sala.estado == 'juego':
        return s.aviso(_txt(c, 3429, defecto='You cannot leave while you are dead.'), 'malo')
    t = sala.equipo(pid)
    sala.equipos[t].remove(pid)
    if not sala.practica:
        s.p['dota_espera'] = time.time() + R(c, 'dota_espera_salir_s')
    salir_del_heroe(s)
    if s.j is not None and getattr(s.j.mapa, 'dota', None) is sala:
        _al_lobby(s)
    _avisar_todos(sala, _txt(c, 3352, s.p.get('nombre', ''), defecto='%s left the match.'), 'sistema')
    if sala.estado == 'juego' and not sala.equipos[t] and not sala.practica:
        terminar(sala, 3 - t)                        # (h) un equipo vacio pierde
    elif not sala.pids():
        terminar(sala, None, abandonada=True)


def al_conectar(s):
    """Al entrar al juego con el personaje: si su partida sigue, vuelve a ella; si no, deja de ser heroe y, si estaba en
    el mapa 154, aparece en el 64. Devuelve (mapa, x, y, clave de la copia o None)."""
    p = s.p
    pid = p.get('id')
    sala = sala_de(pid)
    if p.get('dota') and sala is not None and sala.estado == 'juego' and sala.mapa is not None:
        x, y = punto_renacer(sala, sala.equipo(pid))
        return MAPA, x, y, sala.clave_mapa
    if p.get('dota'):
        p.pop('dota', None)
        p['buffs'] = []
    if int(p.get('mapa') or 0) == MAPA:
        pts = s.c.punto(LOBBY, datos()['regreso']) or s.c.punto(LOBBY, 1)
        x, y = random.choice(pts) if pts else (None, None)
        return LOBBY, x, y, None
    return None


# ------------------------------------------------------------------ habilidades
def aprender(s, i):
    c = s.c
    dt = s.p['dota']
    h = heroe(dt['heroe'])
    if not (0 <= i < len(h['skills'])):
        return
    if dt['puntos'] <= 0:
        return s.aviso(_txt(c, 3336, defecto='No skill points left.'), 'malo')
    nv = dt['skills'][i]
    tope = 3 if i == 3 else 4
    if nv >= tope:
        return s.aviso(_txt(c, 3409, defecto='That skill is already at its highest level.'), 'malo')
    if nv >= nivel_max_skill(i, dt['nivel']):
        return s.aviso(_txt(c, 3408, defecto='Your hero level is too low to learn that.'), 'malo')
    dt['skills'][i] = nv + 1
    dt['puntos'] -= 1
    s.j.recalcular()
    s.j.yo()
    mandar_estado(s)


def usar_skill(s, i, tgt, x, y):
    c = s.c
    dt = s.p['dota']
    h = heroe(dt['heroe'])
    if not (0 <= i < len(h['skills'])):
        return
    nv = dt['skills'][i]
    if not nv:
        return s.aviso('Learn that skill first (the + button).', 'malo')
    hz = skill_hz(h, i, nv)
    if es_pasiva(c, hz):
        return s.aviso('That skill is passive: it works by itself.', 'malo')
    hd = c.hechizo_datos(hz) or {}
    o = s.j.mapa.ents.get(_i(tgt)) if tgt else None
    if hd.get('不能對NPC施放') == '是' and hd.get('對象') == '角色' and o is not None and not hasattr(o, 'p'):
        return s.aviso('This skill can only target enemy heroes.', 'malo')
    err = s.j.usar_hechizo(hz, tgt, x, y, clave=('dota', i))
    if err:
        s.aviso(err.replace('That item is not ready yet.', 'That skill is not ready yet.'), 'malo')
    mandar_estado(s)


# ------------------------------------------------------------------ objetos, tiendas y recetas
TIENDAS = (50, 52, 53, 54, 56, 57, 58)


def abrir_tienda(s, tid, npc=None):
    """OPEN_SHOP en el mapa 154: la tienda de DotA (oro de DotA, las 6 casillas, recetas)."""
    c = s.c
    t = c.tienda(tid)
    if not t or not s.p.get('dota'):
        return False
    rec = datos()['recetas']
    lista = []
    for iid in t['items']:
        x = item_dota(c, iid)
        if not x:
            continue
        it, d = x
        r = rec.get(iid)
        lista.append({'id': iid, 'nombre': it['nombre'], 'icono': it['icono'], 'precio': _i(d.get('price')) or it['precio'],
                      'desc': it.get('descripcion') or '', 'receta': {'fee': r['fee'], 'mats': r['mats']} if r else None,
                      'apilable': d.get('可堆疊') == '是'})
    s.tienda_dota = (int(tid), getattr(npc, 'id', None))
    s.mandar({'t': 'dialogo_fin'})
    s.mandar({'t': 'dota_tienda', 'id': int(tid), 'nombre': getattr(npc, 'nombre', ''), 'items': lista,
              'nombres': {i: (c.item(i) or {}).get('nombre', '') for x in lista if x['receta'] for i in x['receta']['mats']}})
    return True


def _cerca_tienda(s):
    """Las tiendas se usan al lado del mercader (h: 8 casillas)."""
    import world as _w
    tid, nid = getattr(s, 'tienda_dota', None) or (None, None)
    if tid not in TIENDAS or s.j is None:
        return None
    o = s.j.mapa.ents.get(nid) if nid else None
    if o is not None and _w.dist(s.j, o) > 8:
        s.aviso('Move closer to the merchant.', 'malo')
        return None
    return tid


def _libre(dt):
    for k, sl in enumerate(dt['items']):
        if not sl:
            return k
    return None


def comprar(s, iid):
    c = s.c
    tid = _cerca_tienda(s)
    t = c.tienda(tid) if tid else None
    if not t or iid not in t['items']:
        return
    x = item_dota(c, iid)
    if not x:
        return
    it, d = x
    dt = s.p['dota']
    precio = _i(d.get('price')) or it['precio']
    if dt['oro'] < precio:
        return s.aviso('Not enough DotA gold.', 'malo')
    apila = d.get('可堆疊') == '是'
    k = next((k for k, sl in enumerate(dt['items']) if apila and sl and sl['item'] == iid), None)
    if k is None:
        k = _libre(dt)
    if k is None:
        return s.aviso('Your 6 item slots are full. Sell something first.', 'malo')
    dt['oro'] -= precio
    if dt['items'][k]:
        dt['items'][k]['cant'] = dt['items'][k].get('cant', 1) + 1
    else:
        dt['items'][k] = {'item': iid, 'cant': 1}
    _tras_objetos(s)
    s.aviso(f"You bought {it['nombre']}.", 'sistema')


def vender(s, k):
    c = s.c
    if _cerca_tienda(s) is None:
        return s.aviso('Talk to a merchant to sell items.', 'malo')
    dt = s.p['dota']
    if not (0 <= k < SLOTS) or not dt['items'][k]:
        return
    x = item_dota(c, dt['items'][k]['item'])
    venta = _i(x[1].get('收購價格')) if x else 0
    sl = dt['items'][k]
    if sl.get('cant', 1) > 1:
        sl['cant'] -= 1
    else:
        dt['items'][k] = None
    dt['oro'] += venta
    _tras_objetos(s)
    s.aviso(f"Sold for {venta:,} DotA gold.", 'sistema')


def sintetizar(s, iid):
    """dotamake: con los materiales en las casillas (uno de cada uno que pida) y el costo, el objeto."""
    c = s.c
    if _cerca_tienda(s) is None:
        return
    r = datos()['recetas'].get(iid)
    if not r:
        return s.aviso('That item has no recipe.', 'malo')
    dt = s.p['dota']
    usadas = []
    for m in r['mats']:
        k = next((k for k, sl in enumerate(dt['items']) if sl and sl['item'] == m and k not in usadas), None)
        if k is None:
            return s.aviso(f"Missing material: {(c.item(m) or {}).get('nombre', m)}.", 'malo')
        usadas.append(k)
    if dt['oro'] < r['fee']:
        return s.aviso('Not enough DotA gold.', 'malo')
    dt['oro'] -= r['fee']
    for k in usadas:
        sl = dt['items'][k]
        if sl.get('cant', 1) > 1:
            sl['cant'] -= 1
        else:
            dt['items'][k] = None
    k = _libre(dt)
    dt['items'][k] = {'item': iid, 'cant': 1}
    _tras_objetos(s)
    s.aviso(f"Combined: {(c.item(iid) or {}).get('nombre', '')}!", 'nivel')


def mover(s, de, hacia):
    dt = s.p['dota']
    if not (0 <= de < SLOTS and 0 <= hacia < SLOTS) or de == hacia:
        return
    dt['items'][de], dt['items'][hacia] = dt['items'][hacia], dt['items'][de]
    mandar_estado(s)


def usar_objeto(s, k, tgt, x, y):
    """Casillas 1..6: los libros de hechizo (使用公式 1 + 可使用, 使用不扣: se quedan) y las pociones (se gastan)."""
    c = s.c
    dt = s.p['dota']
    if not (0 <= k < SLOTS) or not dt['items'][k]:
        return
    sl = dt['items'][k]
    xd = item_dota(c, sl['item'])
    if not xd:
        return
    it, d = xd
    hz = _i(d.get('常駐法術'))
    if d.get('可使用') != '是' or not hz:
        return s.aviso('That item works by itself while you carry it.', 'sistema')
    err = s.j.usar_hechizo(hz, tgt, x, y, clave=('dota_it', it['id']))
    if err:
        return s.aviso(err, 'malo')
    if d.get('使用不扣') != '是':
        if sl.get('cant', 1) > 1:
            sl['cant'] -= 1
        else:
            dt['items'][k] = None
        _tras_objetos(s)
    else:
        mandar_estado(s)


def _tras_objetos(s):
    s.j.recalcular()
    s.j.yo()
    s.j.mandar({'t': 'ficha', **__import__('character').ficha(s.c, s.p, s.j.d)})
    mandar_estado(s)


# ------------------------------------------------------------------ refuerzos
def refuerzo(s, rid):
    c = s.c
    pid = s.p.get('id')
    sala = sala_de(pid)
    t = sala.equipo(pid)
    r = datos()['equipos'][t]['refuerzos'].get(rid)
    st = sala.refuerzos[t].get(rid)
    if not r or st is None:
        return
    dt = s.p['dota']
    if not _cuartel_vivo(sala, t, r['cuartel']):
        return s.aviso(_txt(c, 3405, defecto='Reinforcements cannot be called right now.'), 'malo')
    if st[0] <= 0:
        falta = max(0, int(st[1] - time.time()))
        return s.aviso(_txt(c, 3424, falta, defecto='No reinforcements left. Wait %s seconds.'), 'malo')
    if dt['oro'] < r['oro']:
        return s.aviso(_txt(c, 3406, defecto='Not enough DotA gold for reinforcements.'), 'malo')
    if dt['kp'] < r['kp']:
        return s.aviso(_txt(c, 3466, defecto='Not enough KP for reinforcements.'), 'malo')
    dt['oro'] -= r['oro']
    dt['kp'] -= r['kp']
    st[0] -= 1
    if not st[1]:
        st[1] = time.time() + r['cada']
    _sacar_unidades(sala, t, r['npc'], r['ruta'], r['n'], 'refuerzo')
    m = c.monstruo_npc(r['npc']) or {}
    carril = {0: 'Mid', 1: 'Top', 2: 'Bottom'}.get(r['cuartel'], '')
    _avisar_equipo(sala, t, _txt(c, 3407, s.p.get('nombre', ''), m.get('nombre', ''), carril,
                                 defecto='%s called reinforcements: %s (%s lane).'), 'sistema')
    mandar_estado(s)


def gm(s, args):
    """Comandos de GM para probar: /dota tiempo N (el reloj de la partida), oro N, exp N, fin [equipo ganador]."""
    sala = sala_de(s.p.get('id'))
    if sala is None or sala.estado != 'juego' or not args:
        return s.aviso('/dota tiempo N | oro N | exp N | fin [1|2] | moral TEAM N (inside a match)', 'sistema')
    k, n = args[0], _i(args[1]) if len(args) > 1 else 0
    if k == 'tiempo':
        sala.t0 = time.time() - n
        sala.ultimo_s = n - 1
    elif k == 'oro':
        s.p['dota']['oro'] += n
    elif k == 'exp':
        _dar_exp(s, n)
    elif k == 'fin':
        terminar(sala, n or None)
    elif k == 'tp' and s.j is not None:             # al lado de una entidad (para probar)
        e = s.j.mapa.ents.get(n)
        if e is not None:
            s.entrar_mapa(MAPA, int(e.x) + 1, int(e.y), llave=False, dota=sala.clave_mapa)
    elif k == 'ir' and len(args) > 2:
        s.entrar_mapa(MAPA, n, _i(args[2]), llave=False, dota=sala.clave_mapa)
    elif k == 'moral' and len(args) > 2:            # /dota moral EQUIPO N: suma N a la moral (modo moral)
        cambiar_moral(sala, n, _i(args[2]))
    mandar_estado(s)


# ------------------------------------------------------------------ las cartas de heroe (使用公式 48: 10490-10530)
def libre(p, hid, c):
    """El heroe se puede usar: gratis (試用免費 en hero.xml y fuera de la regla dota_heroes_pagos) o con su carta."""
    h = heroe(hid)
    if not h:
        return False
    if h['gratis'] and int(hid) not in (R(c, 'dota_heroes_pagos') or []):
        return True
    hasta = (p.get('dota_heroes') or {}).get(str(int(hid)))
    return hasta is not None and (hasta == 0 or hasta > time.time())


def usar_carta(s, hid, segundos):
    """La carta de heroe: el heroe para siempre (動態資料2 0) o hasta una fecha (3449 / 3450 / 3451)."""
    c = s.c
    h = heroe(hid)
    if not h:
        s.aviso('This hero card does not work on this server.', 'malo')
        return False
    hs = s.p.setdefault('dota_heroes', {})
    k = str(int(hid))
    if hs.get(k) == 0:
        s.aviso(_txt(c, 3451, h['nombre'], defecto='You can already use %s permanently.'), 'malo')
        return False
    if not segundos:
        hs[k] = 0
        s.aviso(_txt(c, 3449, h['nombre'], defecto='You can now use the hero %s permanently.'), 'sistema')
    else:
        base = max(time.time(), hs.get(k) or 0)
        hs[k] = base + segundos
        f = time.localtime(hs[k])
        s.aviso(f"You can now use the hero {h['nombre']} until {time.strftime('%Y-%m-%d %H:%M', f)}.", 'sistema')
    if h['gratis'] and int(hid) not in (R(c, 'dota_heroes_pagos') or []):
        s.aviso('(On this server every hero is free to play: the card is kept on your character for later.)', 'sistema')
    return True
