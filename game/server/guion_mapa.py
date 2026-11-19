"""Las acciones y condiciones de los eventos del .mpc que faltaban (setting/eventdef.xml
de MAO, <DEFINE EVENT_ACT_*> / <DEFINE EVENT_COND_*>), las que usan las etapas:

  21 MAKE_NPC [npc, evento, dialogo, vida s, TAG]: un NPC de npc.xml en ese TAG (0 = donde
     paso: el monstruo que murio) con su dialogo; vida -1/0 = se queda (Barlov, Demeter,
     el Pegasus del 142, el Iron Meow de Celestial Yard).
  24 CLOSE_MESSAGE: cierra el dialogo.
  33 ENABLE_GENERATOR [TAG, 0/1] y la condicion 15 GENERATOR_ENABLE: un generador apagado no
     repone; prenderlo saca los de evento que no estan (como AO, script_r40: los vivos quedan).
  38 SET_LIFE / 44 SET_TARGET_LIFE [s]: lo que puso el evento (el NPC, el monstruo) se va a los s.
  53 GOTO_TAG [TAG, 1 el que lo dispara / 2 y su equipo]: salta a ese TAG del mismo mapa (los
     pisos TEST黃 de las etapas, 816 usos).
  54 CAST [hechizo, 0 el que lo dispara / 1 su equipo / 2 el lanzador, lanzador]: le lanza el hechizo.
  60 ENABLE_TIMER [TAG, 0/1, demora] y las condiciones 30 TIMER_ENABLE / 31 TIMER_COUNTER: los
     relojes 計時器 del .mpc (u16[4]>>8 TAG, u16[6] evento, u16[13] cada cuantos s, u16[15]
     prendido) corren el disparador 0 de su evento en cada vuelta y cuentan las vueltas.
  76 SET_INSTANCE_ENTER [mapa, 0/1]: habilita entrar a esa etapa (las de jefe: Deep Into The
     Yard abre Pandora Altar). Se guarda en el personaje.
  78 SET_MAP_PARMANENT_BUFF [hechizo]: al que entra al mapa le pone ese buff.
  81 SET_TRIGGERTIME [s, mapa]: pone un tiempo limite; en 0 corre el disparador 15 時限歸零.
  85 CHANGE_EVENT [evento]: el objeto pasa a correr otro evento (0 = ninguno).
  96 MAKE_REVENGE_MONSTER [monstruo, evento, odio, vida, TAG]: un monstruo ya enojado con el jugador.
 101 FORCE_ALLPLAYER_TO_MAP [s, mapa, TAG, mapa origen, solo poner]: a los s, todos al mapa.
 102 REMOVE_NPC_AT_MAP_BY_TAG [mapa, TAG]: saca el NPC parado en ese TAG.
  32 SET_GENERATOR [grupo, objeto, tiempo, cantidad, ...]: cambia que y cuantos saca el proximo GENERATE de ese grupo;
     la condicion 70 WEEKDAY [dia] (0 domingo .. 6 sabado).
 105 VALENTINE_FIRE [TAG, puntos]: fuegos artificiales del cliente en esos TAG (fuegos.js).
 123 / 112: las pasadas del Oracle Gate (el %1 de 55059).
 59 HITPARADE: abre la ventana del ranking (los datos del sitio, /api/site/ranking).

Lo que no esta en la data va marcado (h).
"""
import logging
import random
import time

import content as _contenido

log = logging.getLogger('guion_mapa')

REGLAS = {
    'guion_gen_evento_s': 1,        # (h) un generador de evento prendido (33) saca su monstruo a los N s
    'guion_reloj_min_s': 1,         # (h) ningun reloj corre mas seguido
}
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)

_avisados = set()


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _punto(mapa, tag, cerca=None):
    pts = mapa.mundo.c.punto(mapa.id, tag) if tag else []
    if not pts:
        return None
    if cerca is not None:
        return min(pts, key=lambda q: (q[0] - cerca.x) ** 2 + (q[1] - cerca.y) ** 2)
    return random.choice(pts)


# ------------------------------------------------------------------ estado por mapa
def estado(mapa):
    """Lo que los eventos cambian en un mapa (o en la copia de una etapa)."""
    st = getattr(mapa, '_guion', None)
    if st is None:
        st = mapa._guion = {'gen_off': set(), 'gen_on': set(), 'eventos': {}, 'relojes': relojes(mapa),
                            'limite': None, 'buff': 0}
    return st


def relojes(mapa):
    import json
    out = {}
    for r in mapa.mundo.c.q("select x, y, f from mpc_objetos where mapa=? and nombre='計時器'", (mapa.id,)):
        f = json.loads(r['f'] or '[]')
        if len(f) < 16:
            continue
        tag, ev, cada = f[4] >> 8, f[6], f[13]
        if not tag:
            continue
        out[tag] = {'evento': ev, 'cada': max(mapa.mundo.c.regla('guion_reloj_min_s'), cada or 1),
                    'on': bool(f[15]), 'cuenta': 0, 'prox': time.monotonic() + (cada or 1), 'x': r['x'], 'y': r['y']}
    return out


def gen_prendido(mapa, tag):
    st = estado(mapa)
    return tag not in st['gen_off']


def tick(mapa, ahora):
    """Relojes y tiempo limite (Mapa.tick, con alguien adentro)."""
    st = getattr(mapa, '_guion', None)
    if st is None:
        if not mapa.mundo.c.q1("select 1 from mpc_objetos where mapa=? and nombre='計時器' limit 1", (mapa.id,)):
            return
        st = estado(mapa)
    js = mapa.jugadores()
    if not js:
        return
    for tag, r in st['relojes'].items():
        if r['on'] and ahora >= r['prox']:
            r['prox'] = ahora + r['cada']
            r['cuenta'] += 1
            try:
                js[0].sesion.evento(r['evento'], 0, None)
            except Exception:
                log.exception('reloj %s del mapa %s', tag, mapa.clave)
    if st['limite'] is not None and ahora >= st['limite']:
        st['limite'] = None
        for j in js:
            j.sesion._eventos_de_tipo(15)          # 時限歸零


def al_entrar(s):
    """78 SET_MAP_PARMANENT_BUFF: el buff del mapa al que entra (lo pone el evento 14 進入地圖)."""
    st = getattr(s.j.mapa, '_guion', None)
    if st and st.get('buff'):
        _buff(s, st['buff'])


def _buff(s, hz):
    import habilidades as _hab
    d = s.c.hechizo_datos(hz)
    if not d:
        return
    _hab.poner_buff(s.c, s.p, hz, d)
    s.j.recalcular()
    s.j.yo()
    s.j._mandar_buffs()


# ------------------------------------------------------------------ condiciones
def cond(s, cod, a):
    """None si no es una de estas."""
    from script import CMP
    mapa = s.j.mapa
    if cod == 15:                                 # GENERATOR_ENABLE [TAG, comparar, 0/1]
        return CMP.get(a[1], CMP[0])(1 if gen_prendido(mapa, a[0]) else 0, a[2])
    if cod == 70 and a:                           # WEEKDAY [dia]: 0 domingo .. 6 sabado (como 星期幾舉辦 de los horarios)
        return (time.localtime().tm_wday + 1) % 7 == a[0]
    if cod in (30, 31):                           # TIMER_ENABLE / TIMER_COUNTER [TAG, comparar, n]
        r = estado(mapa)['relojes'].get(a[0])
        v = (1 if r and r['on'] else 0) if cod == 30 else (r['cuenta'] if r else 0)
        return CMP.get(a[1], CMP[0])(v, a[2])
    return None


# ------------------------------------------------------------------ acciones
def accion(s, cod, a, o):
    """Hace la accion `cod`; None si no es de aca, True si termina el dialogo."""
    import world as W
    mapa, c, j = s.j.mapa, s.c, s.j
    a = list(a or [])
    if cod == 24:                                 # CLOSE_MESSAGE
        s.mandar({'t': 'dialogo_fin'})
        return True
    if cod in (21, 96) and a and a[0] > 0:        # MAKE_NPC / MAKE_REVENGE_MONSTER
        tag = a[4] if len(a) > 4 else 0
        lugar = _punto(mapa, tag) if tag else None
        if lugar is None:
            ref = o if o is not None and hasattr(o, 'x') else j
            lugar = (int(ref.x), int(ref.y)) if not isinstance(ref, dict) else (ref['x'], ref['y'])
        x, y = mapa.libre_cerca(int(lugar[0]), int(lugar[1]), 4)
        vida = a[3] if len(a) > 3 else 0
        vengativo = cod == 96
        if cod == 21 and not c.npc(a[0]) and c.monstruo(a[0]):
            cod = 96                                  # (h) un numero que no es NPC pero si monstruo: un monstruo
        if cod == 21:
            n = c.npc(a[0])
            if not n:
                return False
            e = W.Npc(mapa, {'nombre': n['nombre'], 'x': x, 'y': y, 'ref': a[0], 'sprite': n['sprite'],
                             'datos': {'evento': a[1] if len(a) > 1 else 0, 'entrada': a[2] if len(a) > 2 else 0}})
        else:
            m = c.monstruo(a[0])
            if not m:
                return False
            e = W.Monstruo(mapa, {'datos': {'suelto': True, 'evento': a[1] if len(a) > 1 else 0}, 'radio': 2,
                                  'ref': a[0], 'x': x, 'y': y}, m, x, y)
            if vengativo:
                e.trabar(j)                            # MAKE_REVENGE_MONSTER: ya enojado con el jugador
        e.tag_evento = tag
        mapa.poner(e)
        s._ultimo_puesto = e
        if vida and vida > 0:
            mapa.mundo.programar(vida, lambda: mapa.quitar(e) if mapa.ents.get(e.id) is e else None)
        if cod == 21:
            mapa._vida_de(e)                           # su disparador 10 (物件建立後)
        return False
    if cod in (38, 44) and a:                     # SET_LIFE / SET_TARGET_LIFE [s]
        e = o if o is not None and hasattr(o, 'id') and not isinstance(o, dict) else getattr(s, '_ultimo_puesto', None)
        if e is not None and e is not j and a[0] > 0:
            mapa.mundo.programar(a[0], lambda: mapa.quitar(e) if mapa.ents.get(e.id) is e else None)
        return False
    if cod == 33 and a:                           # ENABLE_GENERATOR [TAG, 0/1]
        st = estado(mapa)
        tag = a[0]
        if len(a) > 1 and a[1]:
            st['gen_off'].discard(tag)
            mapa.mundo.programar(c.regla('guion_gen_evento_s'), lambda: mapa.despertar_grupo(tag) if mapa.mundo.mapas.get(mapa.clave) is mapa else None)
        else:
            st['gen_off'].add(tag)
        return False
    if cod == 53 and a:                           # GOTO_TAG [TAG, objetivo]
        q = _punto(mapa, a[0])
        if q:
            x, y = mapa.libre_cerca(int(q[0]), int(q[1]), 4)
            j.ruta = []
            j.x, j.y = float(x), float(y)
            mapa.difundir({'t': 'pos', 'id': j.id, 'x': j.x, 'y': j.y, 'salto': True})
            j.ultima_casilla = (x, y)
        return False
    if cod == 54 and a:                           # CAST [hechizo, objetivo, lanzador]
        h = c.hechizo(a[0]) or {}
        if h.get('efecto'):
            mapa.difundir({'t': 'efecto', 'id': j.id, 'src': j.id, 'efecto': h['efecto'], 'hz': a[0]})
        d = c.hechizo_datos(a[0]) or {}
        if d.get('攻擊型') == '是':
            src = o if isinstance(o, W.Monstruo) else None
            if src is not None:
                W.aplicar(src, j, a[0], mapa, prof=1, principal=True)
        else:
            W.aplicar(j, j, a[0], mapa, prof=1)
        return False
    if cod == 60 and a:                           # ENABLE_TIMER [TAG, 0/1, demora]
        r = estado(mapa)['relojes'].get(a[0])
        if r is not None:
            r['on'] = bool(len(a) > 1 and a[1])
            if r['on']:
                r['cuenta'] = 0
                r['prox'] = time.monotonic() + (a[2] if len(a) > 2 and a[2] else r['cada'])
        return False
    if cod == 76 and a:                           # SET_INSTANCE_ENTER [mapa, 0/1]
        ab = s.p.setdefault('instancias', {})
        if len(a) > 1 and a[1]:
            if not ab.get(str(a[0])):
                ab[str(a[0])] = 1
                nom = (c.mapa(a[0]) or {}).get('nombre')
                if nom:
                    s.aviso(f'{nom} is now open.', 'sistema')
        else:
            ab.pop(str(a[0]), None)
        return False
    if cod == 78 and a:                           # SET_MAP_PARMANENT_BUFF [hechizo]
        estado(mapa)['buff'] = a[0]
        _buff(s, a[0])
        return False
    if cod == 81 and a:                           # SET_TRIGGERTIME [s, mapa]
        estado(mapa)['limite'] = time.monotonic() + max(1, a[0])
        return False
    if cod == 85:                                 # CHANGE_EVENT [evento]
        if o is not None:
            nuevo = a[0] if a else 0
            if isinstance(o, dict):
                o['evento'] = nuevo
            elif hasattr(o, 'evento'):
                o.evento = nuevo
        return False
    if cod == 101 and len(a) >= 2:                # FORCE_ALLPLAYER_TO_MAP [s, mapa, TAG, ...]
        dest, tag = a[1], a[2] if len(a) > 2 else 0

        def echar():
            for jj in list(mapa.jugadores()):
                jj.sesion.viajar(dest, tag)
        mapa.mundo.programar(max(0, a[0]), echar)
        return False
    if cod == 32 and len(a) >= 4:                 # SET_GENERATOR [grupo, objeto, tiempo, cantidad, posicion, evento, ruta, dialogo]
        # el proximo GENERATE (31) de ese grupo saca `cantidad` de `objeto` (Temple of memory: 7 / 6 / 5 Memory
        # apostles segun el dia, WEEKDAY 70); tiempo, posicion, evento, ruta y dialogo quedan los del generador (h)
        mapa.__dict__.setdefault('gen_set', {})[a[0]] = {'ref': a[1], 'cantidad': a[3]}
        return False
    if cod == 102 and len(a) >= 2:                # REMOVE_NPC_AT_MAP_BY_TAG [mapa, TAG]
        pts = set(c.punto(mapa.id, a[1]))
        for e in list(mapa.ents.values()):
            if isinstance(e, W.Npc) and (getattr(e, 'tag_evento', 0) == a[1] or
                                         any(abs(e.x - x) <= 2 and abs(e.y - y) <= 2 for x, y in pts)):
                mapa.quitar(e)
        return False
    if cod == 123:                                # INCREASE_FINISH_STAGE_BY_KILLER [objetivo]
        # el que mato al objeto del evento suma una "pasada" de ese objeto (por id de monstruo); la lee 112.
        # (h) el objetivo (ComboTarget2) no se distingue: cuenta el que lo disparo.
        mid = str((getattr(o, 'm', None) or {}).get('id') or getattr(o, 'ref', 0) or 0)
        d = s.p.setdefault('pasadas', {})
        d[mid] = int(d.get(mid) or 0) + 1
        return False
    if cod == 112 and len(a) >= 3:                # SET_MSGARGByID [n, que, objeto]: %n del dialogo
        # que = 1: cuantas "pasadas" (123) tiene el jugador de ese objeto (el unico uso: 55059 "You have currently
        # passed %1 Oracle Gate challenges", objeto 588 Oracle King). Los otros valores de ComboMsgArgbyID no se usan.
        if a[1] == 1:
            s.__dict__.setdefault('msg_args', {})[a[0]] = str(int((s.p.get('pasadas') or {}).get(str(a[2])) or 0))
        return False
    if cod == 105 and a:                          # VALENTINE_FIRE [TAG centro, puntos 1..5]: fuegos en esos TAG
        pts = []
        for tag in a[1:6] or a[:1]:
            q = _punto(mapa, tag)
            if q:
                pts.append([int(q[0]), int(q[1])])
        if pts:
            mapa.difundir({'t': 'fuegos', 'puntos': pts})
        return False
    if cod == 59:                                 # HITPARADE: abre el ranking (el mismo del sitio web)
        s.mandar({'t': 'dialogo_fin'})
        s.mandar({'t': 'ranking_abrir'})
        return True
    if cod in (108, 119, 2, 0):                   # logros (logros.py), nombre del dialogo: nada aca
        return False
    if cod not in _avisados:
        _avisados.add(cod)
        log.info('accion %s %s sin hacer', cod, a)
    return None
