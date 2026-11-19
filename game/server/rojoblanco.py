"""El Holy Battlefield (聖戰場 / 紅白戰場, mapa 65): dos legiones se roban los cristales y levantan puertas.

Lo que esta en la data (los eventos del mapa 65 y los guiones de 64 / 65; docs/research/BATTLEFIELDS.md):
- Equipo 1 = Legion of Epimetheus (oeste, entra por el TAG 51), equipo 2 = Legion of Prometheus (este, TAG 1). El
  inscribirse cuesta una Mark of Hope (2428, 19454 o 7417) y el guion llama a EVENT_ACT_GOTO_BATTLEFIELD_AUTO_TEAMID 97.
- Los cristales (祕海水晶, objeto 60117): el del equipo 2 en el TAG 2 (evento 2), el del 1 en el TAG 52 (evento 52). Al
  tocar el del enemigo: CHANGE_EVENT 0, CHANGE_STATICOBJ -> 60118 (sin cristal), EVENT_ACT_BATTLE_GOT_CRYSTAL 90 y el
  estado 5727 / 5792 "Calamity descends" (mas daño recibido, sin agilidad). Se entrega al general propio (2011
  Epimetheus, evento 54; 2017 Prometheus, evento 4): EVENT_COND_BATTLE_CHECK_CRYSTAL 53 + EVENT_ACT_BATTLE_GIVE_CRYSTAL
  86. Gana el primero en llegar a 20 o el que tenga mas al terminar; puede haber empate (40051, 2606 / 2607).
- Las puertas: seis por legion, con 20 / 20 / 15 / 15 / 30 / 40 Building Materials (7416) cada una (40018-40023):
  EVENT_ACT_BATTLE_INFUSION_MAT_WALL 89 [n] lleva los materiales del jugador a la puerta n de su equipo;
  EVENT_COND_BATTLE_CHECK_WALL_MATERIAL 57 [n, comparar, cuantos faltan], EVENT_COND_BATTLE_WALL_ALIVE 55 [equipo, n, si]
  y _SELF 59 [n, si]. Con la puerta levantada salen sus dos guardias (generadores 40+n del equipo 2, 90+n del equipo 1)
  y los suyos (y los espectadores) la cruzan (los eventos 21-26 / 31-36 / 71-76 / 81-86 ya lo hacen con 55).
- Sin castigo por morir; "vuelve al punto de reaparicion y revive a los tres segundos" (2626).
Lo que no esta (h, REGLAS): que pasa con el cristal si el que lo lleva muere o se va (aca vuelve a su campamento,
2614), que basta un guardia muerto para tirar la puerta (40011: "as long as ... defeat the guards on one side"), los
puntos personales y los premios (EXP y creditos de guerra 功勳 por punto), la reaparicion en la base de la legion.
Los dos Resource Managers (2016 oeste, 2022 este) rechazan en la data a la legion de su propio lado (D2 / D3 al reves);
`rb_intendentes_al_reves` lo da vuelta. El estado 5792 (equipo 2) y el 5727 que pide la entrega son el mismo
高權位 372: la condicion 38 compara por 高權位 (script.py).
"""
import logging
import time

import content as _contenido
import campo as _campo

log = logging.getLogger('rojoblanco')

MAPA = 65
META = 20                                   # 40051: el primero que junta 20
COSTO_PUERTA = {1: 20, 2: 20, 3: 15, 4: 15, 5: 30, 6: 40}
MATERIAL = 7416
CRISTAL = {1: (52, 52), 2: (2, 2)}          # cristal del equipo -> (evento, TAG)
OBJ_CRISTAL, OBJ_SIN = 60117, 60118
ESTADOS_CRISTAL = (5727, 5792)
BASE = {1: 51, 2: 1}                        # TAG de entrada de cada legion
REGLAS = {
    'rb_puntos_cristal': 10,                # (h) puntos personales por entregar un cristal
    'rb_puntos_robar': 3,                   # (h) por robar el cristal enemigo
    'rb_puntos_puerta': 5,                  # (h) por tirar una puerta enemiga (matar su guardia)
    'rb_puntos_material': 1,                # (h) por cada material puesto en una puerta
    'rb_exp_gana': 1000,                    # (h) EXP x nivel para la legion ganadora (2608)
    'rb_exp_pierde': 400,                   # (h) EXP x nivel para la otra (2609) y en el empate
    'rb_creditos_por_punto': 1,             # (h) creditos de guerra (功勳, el canje 功勳兌換) por punto personal
    'rb_creditos_participar': 10,           # (h) a todos los que terminan adentro
    'rb_puntos_muerte': 2,                  # (h) por derribar a un jugador de la otra legion
    'rb_revivir_s': 3,                      # 2626: tres segundos
    'rb_intendentes_al_reves': 1,           # (h) los Resource Managers atienden a la legion de su lado
}
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)


def estado(cp):
    st = cp.__dict__.get('rb')
    if st is None:
        st = cp.rb = {'cristales': {1: 0, 2: 0}, 'portadores': {}, 'puertas': {}, 'fin': False}
        for t in (1, 2):
            for n, k in COSTO_PUERTA.items():
                st['puertas'][(t, n)] = {'falta': k, 'viva': False}
    return st


def _cp(mundo):
    return _campo.de(mundo, MAPA)


def _nombre(c, t):
    return c.s(_campo.NOMBRE_EQUIPO.get(t, 2601))


def _mapa(cp):
    return cp.mundo.mapas.get(MAPA)


# ---- fases (campo.py)
def preparar(cp):
    cp.rb = None
    cp.__dict__.pop('rb', None)
    estado(cp)
    m = _mapa(cp)
    if m:
        _reponer_cristales(m)


def empezar(cp):
    st = estado(cp)
    st['fin'] = False
    st['t0'] = time.time()
    marcador(cp)
    _todos_pvp(cp)


def terminar(cp, ganador=None):
    st = estado(cp)
    if st.get('fin'):
        return
    st['fin'] = True
    c = cp.mundo.c
    cr = st['cristales']
    if ganador is None:
        ganador = 1 if cr[1] > cr[2] else 2 if cr[2] > cr[1] else 0
    if ganador:
        cp.en_mapa(c.s(2606, _nombre(c, ganador)), 'nivel')
    else:
        cp.en_mapa(c.s(2607), 'sistema')
    m = _mapa(cp)
    filas = []
    for j in (m.jugadores() if m else []):
        s = j.sesion
        t = cp.equipo(s.p['id'])
        if t not in (1, 2):
            continue
        nv = int(s.p.get('nivel') or 1)
        exp = nv * int(c.regla('rb_exp_gana' if t == ganador else 'rb_exp_pierde'))
        s.dar_exp(exp)
        s.aviso(c.s(2608 if t == ganador else 2609, _nombre(c, t), exp), 'nivel' if t == ganador else 'sistema')
        pts = int(cp.puntos.get(int(s.p['id']), 0))
        cred = pts * int(c.regla('rb_creditos_por_punto')) + int(c.regla('rb_creditos_participar'))
        s.p['creditos'] = int(s.p.get('creditos') or 0) + cred
        filas.append({'nombre': s.p['nombre'], 'nivel': nv, 'equipo': t, 'puntos': pts, 'creditos': cred})
    filas.sort(key=lambda f: (-f['puntos'], f['nombre']))
    for i, f in enumerate(filas):
        jj = next((x for x in (m.jugadores() if m else []) if x.sesion.p['nombre'] == f['nombre']), None)
        if jj is not None:
            jj.sesion.aviso(c.s(2701, i + 1), 'sistema')
    for j in (m.jugadores() if m else []):
        j.mandar({'t': 'campo_fin', 'mapa': MAPA, 'ganador': ganador, 'cristales': {'1': cr[1], '2': cr[2]},
                  'ranking': filas[:30], 'equipos': {'1': _nombre(c, 1), '2': _nombre(c, 2)}})
    cp.fase, cp.forzado = 'fin', False
    marcador(cp)
    _todos_pvp(cp)
    _campo.avisar_todos(cp)
    _campo.echar(cp)


def marcador(cp, a=None):
    """La tabla de arriba (45301 los cristales + 45311 las puertas): a uno o a todo el mapa."""
    st = estado(cp)
    c = cp.mundo.c
    m = _mapa(cp)
    base = {'t': 'campo_marcador', 'mapa': MAPA, 'fase': cp.fase, 'hasta': cp.hasta, 'meta': META,
            'cristales': {'1': st['cristales'][1], '2': st['cristales'][2]},
            'equipos': {'1': _nombre(c, 1), '2': _nombre(c, 2)},
            'puertas': {f'{t}:{n}': {'viva': d['viva'], 'falta': d['falta'], 'costo': COSTO_PUERTA[n]} for (t, n), d in st['puertas'].items()},
            'portadores': [s_nombre for s_nombre in _portadores_nombres(cp)]}
    for j in ([a] if a is not None else (m.jugadores() if m else [])):
        pid = int(j.sesion.p['id'])
        j.mandar(dict(base, equipo=cp.equipo(pid), puntos=int(cp.puntos.get(pid, 0))))


def _portadores_nombres(cp):
    st = estado(cp)
    m = _mapa(cp)
    out = []
    for j in (m.jugadores() if m else []):
        t = st['portadores'].get(int(j.sesion.p['id']))
        if t:
            out.append([j.sesion.p['nombre'], t])
    return out


def _sumar(cp, s, regla, veces=1):
    pid = int(s.p['id'])
    cp.puntos[pid] = int(cp.puntos.get(pid, 0)) + int(cp.mundo.c.regla(regla)) * veces


# ---- los cristales
def _objeto_cristal(m, t):
    ev, tag = CRISTAL[t]
    for o in m.objetos_ev:
        if o.get('evento_orig', o.get('evento')) == ev and o.get('cristal_de', t) == t:
            o['cristal_de'] = t
            o.setdefault('evento_orig', ev)
            return o
    return None


def _reponer_cristal(m, t):
    o = _objeto_cristal(m, t)
    if o is not None:
        o['evento'] = o['evento_orig']
    m.cambiar_estatico(CRISTAL[t][1], OBJ_CRISTAL)


def _reponer_cristales(m):
    for t in (1, 2):
        _reponer_cristal(m, t)


def tiene_cristal(s):
    """53 BATTLE_CHECK_CRYSTAL."""
    cp = _cp(s.mundo)
    return int(s.p['id']) in estado(cp)['portadores']


def tomo_cristal(s):
    """90 BATTLE_GOT_CRYSTAL: el que lo toco se lleva el cristal de la otra legion."""
    cp = _cp(s.mundo)
    st = estado(cp)
    t = cp.equipo(s.p['id'])
    if t not in (1, 2) or cp.fase != 'combate':
        return
    enemigo = 2 if t == 1 else 1
    st['portadores'][int(s.p['id'])] = enemigo
    _sumar(cp, s, 'rb_puntos_robar')
    c = s.c
    cp.en_mapa(f"{s.p['nombre']}: {c.s(2612, _nombre(c, enemigo))}")
    marcador(cp)


def entrego_cristal(s):
    """86 BATTLE_GIVE_CRYSTAL: un punto para la legion; el cristal vuelve a su lugar."""
    cp = _cp(s.mundo)
    st = estado(cp)
    pid = int(s.p['id'])
    de_quien = st['portadores'].pop(pid, None)
    _sacar_estado(s)
    if not de_quien or cp.fase != 'combate':
        return
    t = cp.equipo(pid)
    st['cristales'][t] += 1
    _sumar(cp, s, 'rb_puntos_cristal')
    m = _mapa(cp)
    if m:
        _reponer_cristal(m, de_quien)
    c = s.c
    cp.en_mapa(c.s(2614, _nombre(c, de_quien), _nombre(c, t)))
    marcador(cp)
    if st['cristales'][t] >= META:
        terminar(cp, t)


def _sacar_estado(s):
    s.p['buffs'] = [b for b in s.p.get('buffs') or [] if int(b.get('hz') or 0) not in ESTADOS_CRISTAL]
    if s.j:
        s.j.recalcular()
        s.j._mandar_buffs()


def solto(s, motivo=''):
    """El que lleva un cristal muere o se va: el cristal vuelve a su campamento (h, 2614)."""
    cp = _cp(s.mundo)
    st = estado(cp)
    de_quien = st['portadores'].pop(int(s.p['id']), None)
    if not de_quien:
        return
    _sacar_estado(s)
    m = _mapa(cp)
    if m:
        _reponer_cristal(m, de_quien)
    c = s.c
    cp.en_mapa(c.s(2614, _nombre(c, de_quien), _nombre(c, de_quien)))
    marcador(cp)


# ---- las puertas
def puerta(cp, t, n):
    return estado(cp)['puertas'].get((int(t), int(n)))


def viva(s, t, n):
    d = puerta(_cp(s.mundo), t, n)
    return bool(d and d['viva'])


def falta(s, n):
    """57: cuantos materiales le faltan a la puerta n de la legion del jugador."""
    cp = _cp(s.mundo)
    d = puerta(cp, cp.equipo(s.p['id']), n)
    return d['falta'] if d else 0


def grupo_guardias(t, n):
    return (90 if t == 1 else 40) + int(n)


def poner_material(s, n):
    """89 BATTLE_INFUSION_MAT_WALL [n]: todos los materiales que tiene (hasta lo que falta) a la puerta n."""
    import items as _items
    cp = _cp(s.mundo)
    t = cp.equipo(s.p['id'])
    d = puerta(cp, t, n)
    if not d or d['viva'] or t not in (1, 2):
        return
    hay = _items.cuantos(s.p, MATERIAL)
    k = min(hay, d['falta'])
    if k <= 0:
        return s.aviso(s.c.msg(40028), 'malo')
    _items.quitar(s.c, s.p, MATERIAL, k)
    d['falta'] -= k
    _sumar(cp, s, 'rb_puntos_material', k)
    c = s.c
    s.mandar(_items.vista(c, s.p))
    if d['falta'] <= 0:
        d['viva'], d['falta'] = True, 0
        m = _mapa(cp)
        if m:
            m.despertar_grupo(grupo_guardias(t, n))
        cp.en_mapa(c.s(2621, s.p['nombre'], _nombre(c, t), n))
    else:
        cp.en_mapa(c.s(2620, s.p['nombre'], k, _nombre(c, t), f'#{n}'))
    marcador(cp)


def murio_monstruo(mapa, mo, asesino):
    """Un guardia de puerta muerto tira la puerta (h: basta uno, 40011) y se van los otros del grupo."""
    if mapa.id != MAPA:
        return
    cp = _cp(mapa.mundo)
    g = ((mo.s or {}).get('datos') or {}).get('grupo')
    for (t, n), d in estado(cp)['puertas'].items():
        if g == grupo_guardias(t, n) and d['viva']:
            d['viva'], d['falta'] = False, COSTO_PUERTA[n]
            for e in list(mapa.ents.values()):
                if e is not mo and ((getattr(e, 's', None) or {}).get('datos') or {}).get('grupo') == g:
                    e.muerto = True
                    mapa.quitar(e)
            c = mapa.mundo.c
            quien = getattr(asesino, 'nombre', '') or '?'
            cp.en_mapa(c.s(2619, quien, n, f' ({_nombre(c, t)})'), 'malo')
            s = getattr(asesino, 'sesion', None)
            if s is not None:
                _sumar(cp, s, 'rb_puntos_puerta')
            marcador(cp)
            return


# ---- el jugador
def al_entrar(s):
    cp = _cp(s.mundo)
    if s.j and s.j.mapa.id == MAPA:
        marcador(cp, s.j)
    pvp(s)


def al_salir(s):
    solto(s, 'salio')


def al_morir(s):
    """2626: a los tres segundos revive en la base de su legion; sin castigo. El que lo derribo suma puntos."""
    solto(s, 'murio')
    cp = _cp(s.mundo)
    k = getattr(s.j, 'asesino_j', None)
    if k is not None and getattr(k, 'sesion', None) is not None and cp.fase == 'combate' and enemigos(k, s.j):
        _sumar(cp, k.sesion, 'rb_puntos_muerte')
        import pase as _pase
        _pase.evento(k.sesion, 'pk')                   # 贏得PK類 (el pase de AL2 TW)
        marcador(cp, k)
    t = cp.equipo(s.p['id'])
    j = s.j

    def volver():
        if s.j is j and j.muerto and j.mapa.id == MAPA:
            pts = s.c.punto(MAPA, BASE.get(t, 100)) or []
            s.p['hp'] = max(1, j.d['hp_max'])
            s.p['mp'] = max(0, j.d['mp_max'])
            x, y = pts[len(pts) // 2] if pts else (None, None)
            s.entrar_mapa(MAPA, x, y)
            s.mandar({'t': 'revivio'})
    s.aviso(s.c.s(2626), 'sistema')
    s.mundo.programar(int(s.c.regla('rb_revivir_s')), volver)


INTENDENTES = (2016, 2022)                  # Resource Manager oeste (legion 1) / este (legion 2)


def al_despertar(mapa):
    """Al cargar el mapa 65: los cristales en su lugar y, con la regla, los dos Resource Managers con el dialogo de la
    legion de su lado (en la data estan cruzados: cada uno echa a la legion cuya base guarda)."""
    import world as W
    _reponer_cristales(mapa)
    if not mapa.mundo.c.regla('rb_intendentes_al_reves'):
        return
    npcs = {int(e.ref or 0): e for e in mapa.ents.values() if isinstance(e, W.Npc) and int(e.ref or 0) in INTENDENTES}
    if len(npcs) == 2:
        a, b = npcs[INTENDENTES[0]], npcs[INTENDENTES[1]]
        a.entrada, b.entrada = b.entrada, a.entrada


# ---- jugador contra jugador (world.hostiles)
def bando(j):
    """La legion del jugador si esta en el Holy Battlefield (para el nombre de color y el PvP del cliente)."""
    if j.mapa.id != MAPA:
        return None
    cp = j.mapa.mundo.__dict__.get('campos', {}).get(MAPA)
    return cp.equipo(j.sesion.p['id']) if cp else None


def enemigos(a, b):
    """Solo en el 65, con el combate andando y de legiones distintas (los espectadores, 0, no pelean)."""
    if a.mapa.id != MAPA:
        return False
    cp = a.mapa.mundo.__dict__.get('campos', {}).get(MAPA)
    if not cp or cp.fase != 'combate':
        return False
    ta, tb = cp.equipo(a.sesion.p['id']), cp.equipo(b.sesion.p['id'])
    return ta in (1, 2) and tb in (1, 2) and ta != tb


def pvp(s):
    """Al cliente: en que zona esta (el esEnemigo de scene.js)."""
    if s.j and s.j.mapa.id == MAPA:
        cp = _cp(s.mundo)
        if cp.fase == 'combate':
            return s.mandar({'t': 'pvp', 'zona': 'campo', 'bando': cp.equipo(s.p['id'])})
    s.mandar({'t': 'pvp', 'zona': None})


def _todos_pvp(cp):
    m = _mapa(cp)
    for j in (m.jugadores() if m else []):
        pvp(j.sesion)
        j.objetivo = None if isinstance(j.objetivo, type(j)) else j.objetivo
        j.mapa.difundir({'t': 'jugador_bando', 'id': j.id, 'bando': bando(j)})
