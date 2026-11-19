"""La guerra de ciudades (城戰, BATTLEFIELD4): mapas 66 Battlefield of Athens, 67 of Glory City y 68 of Moonlit Land.

Lo que esta en la data (los guiones de 1 / 6 / 17 y de los mapas de guerra; docs/research/BATTLEFIELDS.md):
- Lady Justice inscribe al gremio como atacante (EVENT_ACT_BATTLEFIELD4_SIGN_GUILD 103 [mapa, 4]; en el 17 tambien
  neutral, 999) mientras la inscripcion esta abierta, si el rango alcanza (40800). El defensor es el gremio duenio de la
  ciudad (EVENT_COND_BF4_ISMAPOWNER 66); EVENT_COND_BF4_GULDSIGN 65 [mapa, lado]: -2 sin anotar, 3 defensor, 4 atacante.
- Puntos por lado (EVENT_ACT_BATTLEFIELD4_ADD_SCORE 104 [lado, n], 43 = el lado del que mata; EVENT_COND_BF4_SCORE 63):
  soldados +1, guardias / golems +15, maestros +40; con ellos se pagan los refuerzos (100 puntos + 30 insignias).
- Las veces que el gremio defendio la ciudad (EVENT_COND_GUILDWINNUM 64) dan el sueldo de los consules (5072 x1/x2/x3).
- Miercoles y sabados de 20:00 a 22:00; la inscripcion hasta dos horas antes (40794). Los textos 2669 / 2781 / 2673-2675
  / 2676 / 2764 / 2715 / 2782.
Lo que no esta (h, REGLAS): la "formacion defensiva" que el atacante tiene que romper no existe en la data (ningun NPC
ni objeto tiene esa vida): aca gana el lado con mas puntos al final; si gana el atacante, la ciudad pasa al gremio
atacante con mas puntos. Donde aparece cada lado (el guion manda al TAG 2, que el mapa no tiene): el defensor en su base
(TAG 102), el atacante en la suya (104), el neutral en el 101. Los neutrales pelean con todos.
"""
import logging

import content as _contenido

log = logging.getLogger('asedio')

CIUDAD = {66: 1, 67: 6, 68: 17}            # mapa de guerra -> ciudad (所屬主城)
DEF, ATA, NEU, SIN = 3, 4, 999, -2
NOMBRE_LADO = {DEF: 2721, ATA: 2720, NEU: 2722}
BASE = {DEF: 102, ATA: 104, NEU: 101}
_VAR = 900000                               # vars_mundo: (900000 + mapa, 0) duenio, (.., 1) defensas, (.., 1000 + gid) lado
REGLAS = {
    'as_entrada_tag': {'3': 102, '4': 104, '999': 101},   # (h) donde entra cada lado
    'as_puntos_jugador': 5,                 # (h) puntos al lado por derribar a un jugador enemigo
    'as_salida_s': 30,                      # (h) 2715: los atacantes se van a los N s
}
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)


def es_mapa(mid):
    return int(mid) in CIUDAD


def _pt(mundo):
    return mundo.partidas


def dueno(mundo, mid):
    return _pt(mundo).var_mundo(_VAR + int(mid), 0) or 0


def defensas(mundo, mid):
    return _pt(mundo).var_mundo(_VAR + int(mid), 1)


def _poner(mundo, mid, k, v):
    pt = _pt(mundo)
    pt.sumar_var_mundo(_VAR + int(mid), k, int(v) - pt.var_mundo(_VAR + int(mid), k))


def _gid(s):
    import gremio as _gr
    g = _gr.de(s)
    return g['id'] if g else 0


def lado_gremio(mundo, mid, gid):
    if not gid:
        return SIN
    if dueno(mundo, mid) == gid:
        return DEF
    return _pt(mundo).var_mundo(_VAR + int(mid), 1000 + int(gid)) or SIN


def lado(s, mid):
    """El lado del jugador en esa guerra: 3 defensor (su gremio es el duenio), 4 atacante, 999 neutral, -2 nada."""
    return lado_gremio(s.mundo, mid, _gid(s))


def _cp(mundo, mid):
    import campo as _campo
    return _campo.de(mundo, mid)


def _st(cp):
    st = cp.__dict__.get('asedio')
    if st is None:
        st = cp.asedio = {'puntos': {DEF: 0, ATA: 0, NEU: 0}, 'gremios': {}}
    return st


def _nombre_ciudad(c, mid):
    return (c.mapa(CIUDAD.get(int(mid), 1)) or {}).get('nombre', '')


def _nombre_gremio(mundo, gid):
    gs = getattr(mundo, 'gremios', None)
    if gs is None:
        import gremio as _gr
        gs = mundo.gremios = _gr.Gremios(mundo.partidas)
    g = gs.g.get(int(gid or 0))
    return g['nombre'] if g else ''


# ---- condiciones
def cond_firma(s, mid, que):
    """65 BF4_GULDSIGN [mapa, lado]."""
    return lado(s, mid) == int(que)


def cond_duenio(s, mid):
    """66 BF4_ISMAPOWNER [mapa]."""
    g = _gid(s)
    return bool(g) and dueno(s.mundo, mid) == g


def puntos(s, que):
    """63 BF4_SCORE [lado, ...]: -1 / 43 = el propio; 0 (map 66 D1000017, un error de la data) = defensor (h)."""
    mid = s.j.mapa.id if s.j else 0
    if not es_mapa(mid):
        return 0
    que = int(que)
    if que in (-1, 43):
        que = lado(s, mid)
    elif que == 0:
        que = DEF
    return _st(_cp(s.mundo, mid))['puntos'].get(que, 0)


# ---- acciones
def firmar(s, mid, que):
    """103 SIGN_GUILD [mapa, lado]: el gremio del jugador queda anotado (el guion ya miro rango y fechas)."""
    g = _gid(s)
    if not g or not es_mapa(mid):
        return
    if lado_gremio(s.mundo, mid, g) != SIN:
        return
    _poner(s.mundo, mid, 1000 + g, int(que))
    c = s.c
    s.aviso(f"{_nombre_gremio(s.mundo, g)}: {c.s(NOMBRE_LADO.get(int(que), 2720))} · {_nombre_ciudad(c, mid)}", 'sistema')


def sumar(s, que, n):
    """104 ADD_SCORE [lado, n]: 43 / -1 = el lado del que mato (o del que habla)."""
    mid = s.j.mapa.id if s.j else 0
    if not es_mapa(mid):
        return
    cp = _cp(s.mundo, mid)
    if cp.fase != 'combate':
        return
    que = int(que)
    if que in (-1, 43):
        que = lado(s, mid)
    if que not in (DEF, ATA, NEU):
        return
    st = _st(cp)
    st['puntos'][que] = st['puntos'].get(que, 0) + int(n)
    g = _gid(s)
    if g and int(n) > 0 and lado(s, mid) == que:
        st['gremios'][g] = st['gremios'].get(g, 0) + int(n)
    marcador(cp)


def entrada(s, mid):
    """Las casillas donde aparece el jugador segun su lado (el guion dice TAG 2, que no esta)."""
    t = (s.c.regla('as_entrada_tag') or {}).get(str(lado(s, mid)), 101)
    return s.c.punto(mid, t) or s.c.punto(mid, 101) or []


# ---- PvP y soldados (world.hostiles, bandos.py)
def enemigos(a, b):
    mid = a.mapa.id
    if not es_mapa(mid):
        return False
    cp = a.mapa.mundo.__dict__.get('campos', {}).get(mid)
    if not cp or cp.fase != 'combate':
        return False
    la, lb = lado(a.sesion, mid), lado(b.sesion, mid)
    return la in (DEF, ATA, NEU) and lb in (DEF, ATA, NEU) and la != lb


def bando(j):
    return lado(j.sesion, j.mapa.id) if es_mapa(j.mapa.id) else None


def al_morir(s):
    """Quien derriba a un jugador enemigo suma puntos a su lado (h)."""
    k = getattr(s.j, 'asesino_j', None)
    if k is not None and getattr(k, 'sesion', None) is not None and enemigos(k, s.j):
        sumar(k.sesion, 43, int(s.c.regla('as_puntos_jugador')))


# ---- las fases (campo.py)
def marcador(cp, a=None):
    st = _st(cp)
    mundo, c = cp.mundo, cp.mundo.c
    m = mundo.mapas.get(cp.id)
    d = dueno(mundo, cp.id)
    base = {'t': 'campo_marcador', 'tipo': 'asedio', 'mapa': cp.id, 'fase': cp.fase, 'hasta': cp.hasta,
            'ciudad': _nombre_ciudad(c, cp.id), 'dueno': _nombre_gremio(mundo, d) if d else '', 'defensas': defensas(mundo, cp.id),
            'puntos': {str(k): v for k, v in st['puntos'].items()},
            'lados': {str(k): c.s(v) for k, v in NOMBRE_LADO.items()}}
    for j in ([a] if a is not None else (m.jugadores() if m else [])):
        j.mandar(dict(base, lado=lado(j.sesion, cp.id)))


def fase(cp, antes, nueva):
    """Lo que hace cada cambio de fase en una guerra de ciudades."""
    c, mundo = cp.mundo.c, cp.mundo
    ciudad = _nombre_ciudad(c, cp.id)
    if nueva == 'inscripcion':
        cp.asedio = None
        cp.__dict__.pop('asedio', None)
        pt = _pt(mundo)
        pt._q('delete from vars_mundo where nombre=? and indice >= 1000', (_VAR + cp.id,))
        cp.a_todos(c.s(2669, ciudad))
    elif nueva == 'combate':
        _st(cp)
        if antes == 'inscripcion':
            cp.a_todos(c.s(2781, ciudad))
        cp.a_todos(c.s(2765, ciudad))
        cp.en_mapa(c.s(2675))
        marcador(cp)
        _pvp_todos(cp)
    elif nueva is None and antes == 'combate':
        terminar(cp)


def terminar(cp):
    """(h) Gana el lado con mas puntos; si es el atacante, la ciudad es del gremio atacante que mas sumo."""
    st = _st(cp)
    mundo, c = cp.mundo, cp.mundo.c
    ciudad = _nombre_ciudad(c, cp.id)
    d = dueno(mundo, cp.id)
    p = st['puntos']
    nuevo = d
    if p.get(ATA, 0) > p.get(DEF, 0):
        atacantes = {g: n for g, n in st['gremios'].items() if lado_gremio(mundo, cp.id, g) == ATA}
        if atacantes:
            nuevo = max(atacantes, key=lambda g: (atacantes[g], -g))
    if nuevo and nuevo == d:
        _poner(mundo, cp.id, 1, defensas(mundo, cp.id) + 1)
    elif nuevo:
        _poner(mundo, cp.id, 0, nuevo)
        _poner(mundo, cp.id, 1, 1)
    if nuevo:
        cp.a_todos(c.s(2676, ciudad, _nombre_gremio(mundo, nuevo), defensas(mundo, cp.id)), 'nivel')
    else:
        cp.a_todos(c.s(2764, ciudad))
    cp.fase, cp.forzado = 'fin', False
    marcador(cp)
    _pvp_todos(cp)
    import campo as _campo
    _campo.avisar_todos(cp)
    seg = int(c.regla('as_salida_s'))
    cp.en_mapa(c.s(2715, seg))

    def fuera():
        m = mundo.mapas.get(cp.id)
        for j in (m.jugadores() if m else []):
            j.sesion.viajar(CIUDAD[cp.id], 2)
    mundo.programar(seg, fuera)
    log.info('asedio %s: puntos %s, duenio %s -> %s', cp.id, p, d, nuevo)


def _pvp_todos(cp):
    m = cp.mundo.mapas.get(cp.id)
    for j in (m.jugadores() if m else []):
        pvp(j.sesion)
        j.mapa.difundir({'t': 'jugador_bando', 'id': j.id, 'bando': bando(j)})


def pvp(s):
    if s.j and es_mapa(s.j.mapa.id):
        cp = _cp(s.mundo, s.j.mapa.id)
        if cp.fase == 'combate':
            return s.mandar({'t': 'pvp', 'zona': 'asedio', 'bando': lado(s, s.j.mapa.id)})
    s.mandar({'t': 'pvp', 'zona': None})


def al_entrar(s):
    cp = _cp(s.mundo, s.j.mapa.id)
    marcador(cp, s.j)
    pvp(s)
