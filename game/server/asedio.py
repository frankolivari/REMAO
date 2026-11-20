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
- Las fortificaciones estan en npc.xml: 2520-2529 "Lv1 main camp" .. "Lv10 headquarters" (la formacion defensiva,
  防守主陣, de 594 000 a 1 080 000 de vida) y 2500-2509 "Lv1 city gate" .. "Lv10" (los muros, de 453 600 a 696 600).
  Los nombres por mapa: 2860-2863 (la formacion) y 2804-2859 (8 por mapa); los textos de mejorar / reparar / construir
  2741-2756 y 2768-2779; la ventana 46000 (netcommand2 68 / 70-74).
- Como se gana (40795 / 40796): el atacante rompe la formacion; el gremio que la rompe pasa a defender, los demas vuelven
  a su base, las fortificaciones se reponen y empieza una defensa de 30 minutos; el defensor gana si aguanta 60.
Lo que no esta (h, REGLAS): donde esta la formacion (TAG 20, al lado de la base del defensor) y los muros (las puertas
del mpc: TAG 41 / 44 / 50), los sprites (42502 y 60127 no estan en el cliente: el cristal 43337 y el 43357), lo que
cuesta mejorar / reparar / construir (en insignias 6902, que dan puntos de energia), cuanto protegen los muros y cuantos
puntos da romper cada cosa. Donde aparece cada lado (el guion manda al TAG 2, que el mapa no tiene): el defensor en su
base (TAG 102), el atacante en la suya (104), el neutral en el 101. Los neutrales pelean con todos.
"""
import logging

import content as _contenido

log = logging.getLogger('asedio')

CIUDAD = {66: 1, 67: 6, 68: 17, 69: 44}    # mapa de guerra -> ciudad (所屬主城); el 69 con la data del 68 (parches.PRESTADOS)
DEF, ATA, NEU, SIN = 3, 4, 999, -2
NOMBRE_LADO = {DEF: 2721, ATA: 2720, NEU: 2722}
BASE = {DEF: 102, ATA: 104, NEU: 101}
_VAR = 900000                               # vars_mundo: (900000 + mapa, 0) duenio, (.., 1) defensas, (.., 1000 + gid) lado
# (.., 2) nivel de la formacion, (.., 3) su energia de mejora; (.., 10 + i) nivel del muro i, (.., 20 + i) su energia
NIVEL_MAX = 10
NPC_FORMACION, NPC_MURO = 2519, 2499         # + nivel: 2520-2529 main camp / headquarters, 2500-2509 city gate
REGLAS = {
    'as_entrada_tag': {'3': 102, '4': 104, '999': 101},   # (h) donde entra cada lado
    'as_puntos_jugador': 5,                 # (h) puntos al lado por derribar a un jugador enemigo
    'as_salida_s': 30,                      # (h) 2715: los atacantes se van a los N s
    # ---- la formacion defensiva y los muros (h: la data trae los NPC y la ventana, no donde ni cuanto cuestan)
    'as_formacion': True,                   # False: gana el lado con mas puntos (como antes)
    'as_formacion_tag': {'66': 20, '67': 20, '68': 20, '69': 20},
    'as_muros_tag': {'66': [41, 44, 50], '67': [41, 44, 50], '68': [41, 44, 47], '69': [41, 44, 47]},
    'as_dark_palace': True,                 # (h) la guerra de Dark Palace (69): la data es la del 68 (parches.PRESTADOS)
    'as_sprite_formacion': 43337,           # 0 = el de la data (42502, que el cliente no tiene)
    'as_sprite_muro': 43357,                # 0 = el de la data (60127)
    'as_combate_min': 60,                   # 40796: el defensor gana si aguanta 60 minutos
    'as_defensa_min': 30,                   # 40795: despues de romper la formacion, 30 minutos de defensa
    'as_volver_s': 5,                       # 2716: los que no la rompieron vuelven a su base a los N s
    'as_material': 6902,                    # Soldier's Badge: lo que se entrega para mejorar / reparar / construir
    'as_material_pts': 10,                  # puntos de energia por cada uno (2770)
    'as_mejora_pts': 100,                   # nivel L -> L+1 cuesta L x esto (los muros); la formacion, x2
    'as_mejora_formacion_mult': 2,
    'as_repara_pts': 100,                   # cada vez que se llena repara este % de la vida
    'as_repara_pct': 25,
    'as_construir_pts': 150,                # volver a levantar un muro roto (durante la batalla)
    'as_muro_escudo_pct': 20,               # cada muro en pie le saca este % del dano a la formacion (tope 80)
    'as_puntos_muro': 50,                   # al lado que rompe un muro
    'as_puntos_formacion': 200,             # al lado que rompe la formacion
    'as_alerta_s': 30,                      # 2883 / 2895: cada cuanto avisa que le estan pegando
}
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)


def es_mapa(mid):
    return int(mid) in CIUDAD and (int(mid) != 69 or _contenido.REGLAS.get('as_dark_palace', True) is not False)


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
        import pase as _pase
        _pase.evento(k.sesion, 'pk')                   # 贏得PK類 (el pase de AL2 TW)


# ---- las fases (campo.py)
def marcador(cp, a=None):
    st = _st(cp)
    mundo, c = cp.mundo, cp.mundo.c
    m = mundo.mapas.get(cp.id)
    d = dueno(mundo, cp.id)
    base = {'t': 'campo_marcador', 'tipo': 'asedio', 'mapa': cp.id, 'fase': cp.fase, 'hasta': cp.hasta,
            'ciudad': _nombre_ciudad(c, cp.id), 'dueno': _nombre_gremio(mundo, d) if d else '', 'defensas': defensas(mundo, cp.id),
            'puntos': {str(k): v for k, v in st['puntos'].items()},
            'lados': {str(k): c.s(v) for k, v in NOMBRE_LADO.items()},
            'limite': st.get('limite'), 'caidas': st.get('caidas', 0), 'fort': fort_vista(cp)}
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
        st = _st(cp)
        if antes == 'inscripcion':
            cp.a_todos(c.s(2781, ciudad))
        cp.a_todos(c.s(2765, ciudad))
        cp.en_mapa(c.s(2675))
        if c.regla('as_formacion'):
            import time
            st['dueno_ini'] = dueno(mundo, cp.id)
            st['limite'] = time.time() + float(c.regla('as_combate_min')) * 60
            cp.en_mapa(c.s(2782, f"{float(c.regla('as_combate_min')):g} min"))
            reponer(cp)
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
    _quitar_fort(cp)
    if 'limite' in st:
        # con la formacion: la ciudad es del que la tiene al final; si es el mismo del principio, suma una defensa
        d = st.get('dueno_ini') or 0
        nuevo = dueno(mundo, cp.id)
    elif p.get(ATA, 0) > p.get(DEF, 0):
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
    if cp.fase == 'combate' and 'limite' in _st(cp):
        reponer(cp, solo_faltan=True)              # el mapa recien se armo: saca las fortificaciones que falten
    marcador(cp, s.j)
    pvp(s)


# ---- la formacion defensiva y los muros (h; ver el comienzo del archivo)
def _k(mid):
    return {66: 0, 67: 1, 68: 2, 69: 3}.get(int(mid), 0)


def tags_muros(c, mid):
    return [int(x) for x in (c.regla('as_muros_tag') or {}).get(str(mid), [])][:10]


def nivel(mundo, mid, que):
    """El nivel de la formacion ('f') o del muro i (1..10; los muros arrancan en 1: las puertas de la ciudad)."""
    i = 2 if que == 'f' else 10 + int(que)
    return max(1, min(NIVEL_MAX, _pt(mundo).var_mundo(_VAR + int(mid), i) or 1))


def _energia(mundo, mid, que):
    return _pt(mundo).var_mundo(_VAR + int(mid), 3 if que == 'f' else 20 + int(que)) or 0


def nombre_fort(c, mid, que):
    if que == 'f':
        return c.s(2860 + _k(mid))
    return c.s(2804 + 8 * _k(mid) + int(que))


def costo_mejora(c, que, nv):
    n = int(c.regla('as_mejora_pts')) * int(nv)
    return n * int(c.regla('as_mejora_formacion_mult')) if que == 'f' else n


def _datos_npc(c, mid, que, nv):
    """La fila del NPC (2520+ / 2500+) con el sprite que el cliente tiene y el nombre del mapa."""
    m = c.monstruo_npc((NPC_FORMACION if que == 'f' else NPC_MURO) + nv)
    if not m:
        return None
    spr = int(c.regla('as_sprite_formacion' if que == 'f' else 'as_sprite_muro') or 0)
    return dict(m, sprite=spr or m['sprite'], nombre=f"{nombre_fort(c, mid, que)} Lv{nv}")


def _fort(cp):
    st = _st(cp)
    return st.setdefault('fort', {})            # clave ('f' / i) -> la entidad


def _sacar(cp, que, pct=100):
    mundo, c = cp.mundo, cp.mundo.c
    mapa = mundo.mapas.get(cp.id)
    if mapa is None:
        return None
    tag = (c.regla('as_formacion_tag') or {}).get(str(cp.id), 20) if que == 'f' else tags_muros(c, cp.id)[int(que)]
    pts = c.punto(cp.id, tag) or (c.punto(cp.id, BASE[DEF]) if que == 'f' else [])
    m = _datos_npc(c, cp.id, que, nivel(mundo, cp.id, que))
    if not pts or not m:
        return None
    import world as _w
    x, y = pts[0]
    s = {'datos': {'suelto': True}, 'ref': m['id'], 'npc': True, 'bando': DEF, 'radio': 0, 'asedio': que}
    e = _w.Fortificacion(mapa, s, m, x, y)
    e.mapa_guerra = cp.id
    if pct < 100:
        e.hp = max(1, e.hp_max * pct // 100)
    vieja = _fort(cp).get(que)
    if vieja is not None and not vieja.muerto:
        mapa.quitar(vieja)
    _fort(cp)[que] = e
    mapa.poner(e)
    return e


def reponer(cp, solo_faltan=False):
    """Saca la formacion y los muros (al empezar, al romperse la formacion, o al armarse el mapa)."""
    st = _st(cp)
    if not solo_faltan:
        st['rotos'] = set()
    f = _fort(cp)
    for que in ['f'] + list(range(len(tags_muros(cp.mundo.c, cp.id)))):
        e = f.get(que)
        if solo_faltan and ((e is not None and not e.muerto and e.mapa.ents.get(e.id) is e) or que in st.get('rotos', ())):
            continue
        _sacar(cp, que)


def _quitar_fort(cp):
    mapa = cp.mundo.mapas.get(cp.id)
    for e in list(_fort(cp).values()):
        if mapa is not None and not e.muerto:
            mapa.quitar(e)
    _fort(cp).clear()


def fort_vista(cp):
    """La formacion y los muros para el marcador y la ventana 46000."""
    mundo, c = cp.mundo, cp.mundo.c
    st = _st(cp)
    f = st.get('fort') or {}
    batalla = cp.fase == 'combate' and 'limite' in st

    def uno(que):
        nv = nivel(mundo, cp.id, que)
        e = f.get(que)
        m = _datos_npc(c, cp.id, que, nv) or {'hp': 0}
        vivo = batalla and e is not None and not e.muerto
        d = {'que': que, 'nombre': nombre_fort(c, cp.id, que), 'nivel': nv, 'max': NIVEL_MAX,
             'energia': _energia(mundo, cp.id, que), 'costo': costo_mejora(c, que, nv) if nv < NIVEL_MAX else 0,
             'hp': (e.hp if vivo else (0 if batalla else m['hp'])), 'hp_max': (e.hp_max if vivo else m['hp']),
             'roto': bool(batalla and not vivo), 'id': e.id if vivo else None}
        if batalla:
            d['repara'] = st.get('repara', {}).get(str(que), 0)
            d['construye'] = st.get('construye', {}).get(str(que), 0) if que != 'f' else 0
        return d
    return {'formacion': uno('f'), 'muros': [uno(i) for i in range(len(tags_muros(c, cp.id)))], 'batalla': batalla,
            'repara_costo': int(c.regla('as_repara_pts')), 'construir_costo': int(c.regla('as_construir_pts')),
            'repara_pct': int(c.regla('as_repara_pct'))}


def _marcador_pronto(cp):
    """El marcador con la vida de las fortificaciones, como mucho cada 2 s mientras les pegan."""
    import time
    st = _st(cp)
    if st.get('_marc'):
        return
    st['_marc'] = True

    def ir():
        st['_marc'] = False
        marcador(cp)
    cp.mundo.programar(2, ir)
    st['_marc_t'] = time.time()


def golpe(e, atacante, dano):
    """Fortificacion.recibir: los muros en pie protegen a la formacion; avisa al defensor que le estan pegando."""
    cp = _cp(e.mapa.mundo, e.mapa_guerra)
    c = cp.mundo.c
    st = _st(cp)
    if e.s.get('asedio') == 'f':
        vivos = sum(1 for k, x in (st.get('fort') or {}).items() if k != 'f' and not x.muerto)
        red = min(80, vivos * int(c.regla('as_muro_escudo_pct')))
        dano = max(1, int(dano * (100 - red) / 100))
    import time
    ahora = time.time()
    al = st.setdefault('alertas', {})
    que = e.s.get('asedio')
    if ahora - al.get(que, 0) >= int(c.regla('as_alerta_s')):
        al[que] = ahora
        t = c.s(2883) if que == 'f' else c.s(2895, nombre_fort(c, cp.id, que))
        for j in e.mapa.jugadores():
            if lado(j.sesion, cp.id) == DEF:
                j.sesion.aviso(t, 'malo')
    _marcador_pronto(cp)
    return dano


def murio(mapa, e, asesino):
    """Se rompio un muro o la formacion (Fortificacion.morir)."""
    cp = _cp(mapa.mundo, e.mapa_guerra)
    c, mundo = cp.mundo.c, cp.mundo
    st = _st(cp)
    que = e.s.get('asedio')
    if (st.get('fort') or {}).get(que) is not e or cp.fase != 'combate':
        return
    s = getattr(asesino, 'sesion', None)
    g = _gid(s) if s is not None else 0
    gnom = _nombre_gremio(mundo, g) if g else (getattr(asesino, 'nombre', '') or '?')
    if que != 'f':
        st.setdefault('rotos', set()).add(que)
        cp.en_mapa(c.s(2718, nombre_fort(c, cp.id, que), gnom))
        if s is not None:
            sumar(s, 43, int(c.regla('as_puntos_muro')))
        marcador(cp)
        return
    if s is None or not g or lado(s, cp.id) not in (ATA, NEU):
        mundo.programar(3, lambda: (_sacar(cp, 'f'), marcador(cp)))     # (h) nadie la puede tomar: vuelve
        return
    sumar(s, 43, int(c.regla('as_puntos_formacion')))
    capturar(cp, g)


def capturar(cp, g):
    """40795: el gremio que rompio la formacion pasa a defender; los demas vuelven a su base; todo se repone y
    empiezan los 30 minutos de defensa."""
    import time
    mundo, c = cp.mundo, cp.mundo.c
    st = _st(cp)
    viejo = dueno(mundo, cp.id)
    _poner(mundo, cp.id, 0, g)
    if viejo and viejo != g:
        _poner(mundo, cp.id, 1000 + viejo, ATA)     # el que defendia ahora ataca
    st['caidas'] = st.get('caidas', 0) + 1
    st['limite'] = time.time() + float(c.regla('as_defensa_min')) * 60
    st['repara'], st['construye'] = {}, {}
    seg = int(c.regla('as_volver_s'))
    gnom = _nombre_gremio(mundo, g)
    cp.a_todos(f"{gnom} broke through the {nombre_fort(c, cp.id, 'f')} and now defends {_nombre_ciudad(c, cp.id)}!", 'nivel')
    m = mundo.mapas.get(cp.id)
    for j in (m.jugadores() if m else []):
        if _gid(j.sesion) == g:
            j.sesion.aviso(c.s(2757), 'nivel')
        else:
            j.sesion.aviso(c.s(2716, seg), 'malo')
    cp.en_mapa(c.s(2782, f"{float(c.regla('as_defensa_min')):g} min"))
    _quitar_fort(cp)
    _pvp_todos(cp)
    marcador(cp)

    def volver():
        if cp.fase != 'combate':
            return
        mm = mundo.mapas.get(cp.id)
        for j in (mm.jugadores() if mm else []):
            if _gid(j.sesion) != g and not j.muerto:
                j.sesion.viajar(cp.id)               # a su base (entrada)
        reponer(cp)
        marcador(cp)
    mundo.programar(seg, volver)
    log.info('asedio %s: la formacion cae ante el gremio %s (antes %s)', cp.id, g, viejo)


def mirar(cp):
    """Cada 10 s (campo.instalar): si se acabo el tiempo de la defensa, gana el que tiene la formacion."""
    import time
    st = _st(cp)
    if cp.fase == 'combate' and st.get('limite') and time.time() >= st['limite']:
        terminar(cp)


# ---- la ventana 46000 (netcommand2 68 / 70-74): mejorar, reparar y construir con insignias
def _mapa_de(s, mid=None):
    """El mapa de guerra: el pedido, el que pisa, o el de la ciudad de su gremio."""
    if mid and es_mapa(mid):
        return int(mid)
    if s.j and es_mapa(s.j.mapa.id):
        return s.j.mapa.id
    g = _gid(s)
    for m in CIUDAD:
        if g and dueno(s.mundo, m) == g:
            return m
    return 66


def ventana(s, mid=None):
    mid = _mapa_de(s, mid)
    cp = _cp(s.mundo, mid)
    c = s.c
    mat = int(c.regla('as_material'))
    import items as _items
    d = dueno(s.mundo, mid)
    s.mandar({'t': 'asedio_info', 'mapa': mid, 'ciudad': _nombre_ciudad(c, mid), 'dueno': _nombre_gremio(s.mundo, d) if d else '',
              'mio': bool(d) and _gid(s) == d, 'fase': cp.fase, 'limite': _st(cp).get('limite'),
              'caidas': _st(cp).get('caidas', 0), 'defensas': defensas(s.mundo, mid),
              'puntos': {str(k): v for k, v in _st(cp)['puntos'].items()},
              'material': {'id': mat, 'nombre': (c.item(mat) or {}).get('nombre', ''), 'pts': int(c.regla('as_material_pts')),
                           'tengo': _items.cuantos(s.p, mat)},
              **fort_vista(cp)})


def _pagar(s, n):
    """Saca n insignias; devuelve los puntos de energia o None (2743)."""
    import items as _items
    c = s.c
    mat = int(c.regla('as_material'))
    n = max(1, min(9999, int(n or 1)))
    if _items.cuantos(s.p, mat) < n:
        s.aviso(c.s(2743, n, (c.item(mat) or {}).get('nombre', '')), 'malo')
        return None
    _items.quitar(c, s.p, mat, n)
    s.mandar(_items.vista(c, s.p))
    return n * int(c.regla('as_material_pts'))


def accion(s, que_hace, que, n=1, mid=None):
    """70 / 71 mejorar, 72 / 73 reparar, 74 construir. que: 'f' o el muro (0..)."""
    mid = _mapa_de(s, mid)
    c, mundo = s.c, s.mundo
    cp = _cp(mundo, mid)
    st = _st(cp)
    g = _gid(s)
    if not g or dueno(mundo, mid) != g:
        return s.aviso('Only the guild that holds the city can work on its fortifications.', 'malo')
    muros = tags_muros(c, mid)
    if que != 'f':
        try:
            que = int(que)
        except (TypeError, ValueError):
            return
        if not 0 <= que < len(muros):
            return
    batalla = cp.fase == 'combate' and 'limite' in st
    e = (st.get('fort') or {}).get(que)
    vivo = batalla and e is not None and not e.muerto
    roto = batalla and not vivo
    nom = nombre_fort(c, mid, que)
    if que_hace == 'mejorar':
        nv = nivel(mundo, mid, que)
        if nv >= NIVEL_MAX:
            return s.aviso(c.s(2751 if que == 'f' else 2742), 'malo')
        if roto:
            return s.aviso(c.s(2748) if que == 'f' else c.s(2741), 'malo')
        pts = _pagar(s, n)
        if pts is None:
            return
        idx = 3 if que == 'f' else 20 + que
        acc = _energia(mundo, mid, que) + pts
        subio = False
        while nv < NIVEL_MAX and acc >= costo_mejora(c, que, nv):
            acc -= costo_mejora(c, que, nv)
            nv += 1
            subio = True
        if nv >= NIVEL_MAX:
            acc = 0
        _poner(mundo, mid, idx, acc)
        _poner(mundo, mid, 2 if que == 'f' else 10 + que, nv)
        falta = f"{acc}/{costo_mejora(c, que, nv)}" if nv < NIVEL_MAX else 'MAX'
        s.aviso(c.s(2752 if que == 'f' else 2744, pts, falta), 'sistema')
        if subio:
            s.aviso(c.s(2753 if que == 'f' else 2745, f"{nom} Lv{nv}"), 'nivel')
            if vivo:
                _subir_vivo(cp, e, que, nv)
    elif que_hace == 'reparar':
        if not batalla:
            return s.aviso('Fortifications can only be repaired during the city battle.', 'malo')
        if roto:
            return s.aviso(c.s(2748) if que == 'f' else c.s(2746), 'malo')
        if e.hp >= e.hp_max:
            return s.aviso(f'{nom} is not damaged.', 'malo')
        pts = _pagar(s, n)
        if pts is None:
            return
        rp = st.setdefault('repara', {})
        acc = rp.get(str(que), 0) + pts
        costo = int(c.regla('as_repara_pts'))
        veces = acc // costo
        rp[str(que)] = acc % costo
        s.aviso(c.s(2754 if que == 'f' else 2749, pts, f"{rp[str(que)]}/{costo}"), 'sistema')
        if veces:
            e.hp = min(e.hp_max, e.hp + veces * e.hp_max * int(c.regla('as_repara_pct')) // 100)
            e.mapa.difundir({'t': 'vida', 'id': e.id, 'hp': round(100 * e.hp / e.hp_max)})
            cp.en_mapa(c.s(2756) if que == 'f' else c.s(2750, nom))
    elif que_hace == 'construir':
        if que == 'f':
            return
        if not roto:
            return s.aviso(f'{nom} is standing.' if batalla else 'Walls are rebuilt during the city battle, once broken.', 'malo')
        pts = _pagar(s, n)
        if pts is None:
            return
        cs = st.setdefault('construye', {})
        acc = cs.get(str(que), 0) + pts
        costo = int(c.regla('as_construir_pts'))
        s.aviso(f"{nom}: +{pts} ({min(acc, costo)}/{costo})", 'sistema')
        if acc >= costo:
            cs[str(que)] = 0
            st.setdefault('rotos', set()).discard(que)
            _sacar(cp, que)
            cp.en_mapa(f"{nom}: {c.s(2747)}")
        else:
            cs[str(que)] = acc
    else:
        return
    marcador(cp)
    ventana(s, mid)


def _subir_vivo(cp, e, que, nv):
    """Mejorado en plena batalla: la misma entidad con la vida del nivel nuevo (gana la diferencia)."""
    m = _datos_npc(cp.mundo.c, cp.id, que, nv)
    if not m:
        return
    dif = m['hp'] - e.hp_max
    e.m = m
    e.nombre = m['nombre']
    e.hp_max = m['hp']
    e.hp = max(1, min(e.hp_max, e.hp + max(0, dif)))
    e.mapa.difundir({'t': 'aparece', 'e': e.vista()})
