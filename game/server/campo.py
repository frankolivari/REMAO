"""Los campos de batalla con horario (戰場): el estado de cada uno, la inscripcion y los equipos.

Lo que dice la data (setting/eventdef.xml y los guiones; ver docs/research/BATTLEFIELDS.md):
- EVENT_COND_BATTLEFIELD_STATE 50 [mapa, estado]: 0 = 是否開始報名 (la inscripcion esta abierta), 1 = 是否開始競賽 (se esta
  peleando). EVENT_COND_MAP_PLAYER_NUM_FULL 61 [mapa]. EVENT_COND_TEAMID 52 [comparar, equipo] (el del jugador en este
  mapa) y EVENT_COND_BATTLE_TEAMID_MAP_OUTSIDE 58 [mapa, comparar, equipo] (el que tiene anotado en ese mapa, desde afuera).
- EVENT_ACT_GOTO_BATTLEFIELD 84 [mapa, TAG, equipo] (0 = espectador) y EVENT_ACT_GOTO_BATTLEFIELD_AUTO_TEAMID 97 [mapa,
  TAG del equipo 1, TAG del equipo 2]: "para que los dos lados tengan la misma fuerza" (msg 40052) el juego elige el equipo.
- El Holy Battlefield (65): viernes y domingo de 20:00 a 21:00 (msg 40062) y la inscripcion "dentro de los 15 minutos
  antes" (40050); los avisos 2603 / 2622-2624 / 2604 / 2605 / 2610 / 2625.
Lo que no dice (h, en REGLAS): el horario exacto de la inscripcion, el cupo (61), como se reparte el equipo (aca: el que
tiene menos gente y, si empatan, la menor suma de niveles), que devuelve 58 sin anotarse (-1).
"""
import logging
import time

import content as _contenido

log = logging.getLogger('campo')

REGLAS = {
    # mapa -> [[dia (0 domingo .. 6 sabado), abre la inscripcion, empieza, termina], ...] (h: las horas de los textos)
    # (h) el 65 de los textos 40050 / 40062; los de la guerra de ciudades de 40794 (miercoles y sabados de 20 a 22,
    # la inscripcion "dentro de las dos horas antes")
    'campo_horarios': {'65': [[5, '19:45', '20:00', '21:00'], [0, '19:45', '20:00', '21:00']],
                       '66': [[3, '18:00', '20:00', '22:00'], [6, '18:00', '20:00', '22:00']],
                       '67': [[3, '18:00', '20:00', '22:00'], [6, '18:00', '20:00', '22:00']],
                       '68': [[3, '18:00', '20:00', '22:00'], [6, '18:00', '20:00', '22:00']],
                       '69': [[3, '18:00', '20:00', '22:00'], [6, '18:00', '20:00', '22:00']]},  # (h) Dark Palace
    'campo_cupo': 300,                 # (h) EVENT_COND_MAP_PLAYER_NUM_FULL: jugadores por campo
    'campo_salida_s': 30,              # (h) "you will be teleported away in %s seconds" (2627)
}
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)

INSCRIPCION, COMBATE = 0, 1
NOMBRE_EQUIPO = {1: 2601, 2: 2602}     # Legion of Epimetheus / Legion of Prometheus


def _hm(t):
    h, m = str(t).split(':')
    return int(h) * 60 + int(m)


class Campo:
    def __init__(self, mundo, mid):
        self.mundo, self.id = mundo, int(mid)
        self.fase = None               # None cerrado, 'inscripcion', 'combate', 'fin'
        self.hasta = 0                 # time.time() en que termina la fase
        self.forzado = False           # puesto a mano (/campo): el horario no lo toca
        self.equipos = {}              # pid -> equipo (0 espectador, 1, 2); se borra al cerrar
        self.niveles = {}              # pid -> nivel al anotarse (para repartir)
        self.puntos = {}               # pid -> puntos personales (h)
        self.avisado = set()

    # ---- lo que leen los guiones
    def estado(self, k):
        return (k == INSCRIPCION and self.fase == 'inscripcion') or (k == COMBATE and self.fase == 'combate')

    def lleno(self):
        m = self.mundo.mapas.get(self.id)
        return bool(m) and len(m.jugadores()) >= int(self.mundo.c.regla('campo_cupo') or 300)

    def equipo(self, pid):
        return self.equipos.get(int(pid), -1)

    def asignar(self, p):
        """97: el equipo con menos gente; si empatan, el de menor suma de niveles (h)."""
        pid = int(p['id'])
        if pid in self.equipos and self.equipos[pid] in (1, 2):
            return self.equipos[pid]
        cuenta = {1: [0, 0], 2: [0, 0]}
        for q, t in self.equipos.items():
            if t in cuenta:
                cuenta[t][0] += 1
                cuenta[t][1] += self.niveles.get(q, 1)
        t = min((1, 2), key=lambda k: (cuenta[k][0], cuenta[k][1], k))
        self.equipos[pid] = t
        self.niveles[pid] = int(p.get('nivel') or 1)
        return t

    # ---- avisos
    def a_todos(self, t, tipo='sistema'):
        for j in self.mundo.jugadores():
            j.sesion.aviso(t, tipo)

    def en_mapa(self, t, tipo='sistema'):
        m = self.mundo.mapas.get(self.id)
        for j in (m.jugadores() if m else []):
            j.sesion.aviso(t, tipo)                 # (el aviso tambien queda en el chat)


def de(mundo, mid):
    cs = mundo.__dict__.setdefault('campos', {})
    mid = int(mid)
    if mid not in cs:
        cs[mid] = Campo(mundo, mid)
    return cs[mid]


def mapas(c):
    return {int(k) for k in (c.regla('campo_horarios') or {})}


# ---- el horario
def instalar(mundo):
    def mirar():
        try:
            for mid in mapas(mundo.c):
                _mirar(mundo, de(mundo, mid))
        except Exception:
            log.exception('campo')
        finally:
            mundo.programar(10, mirar)
    mundo.programar(3, mirar)


def _ventana(c, mid, ahora=None):
    """(fase, desde, hasta) segun el horario: 'inscripcion' / 'combate' / None."""
    lt = time.localtime(ahora or time.time())
    dia = (lt.tm_wday + 1) % 7
    minuto = lt.tm_hour * 60 + lt.tm_min
    base = time.mktime(lt[:3] + (0, 0, 0) + lt[6:])
    for d, ins, ini, fin in (c.regla('campo_horarios') or {}).get(str(mid), []):
        if int(d) != dia:
            continue
        a, b, f = _hm(ins), _hm(ini), _hm(fin)
        if a <= minuto < b:
            return 'inscripcion', base + a * 60, base + b * 60
        if b <= minuto < f:
            return 'combate', base + b * 60, base + f * 60
    return None, 0, 0


def _mirar(mundo, cp):
    ahora = time.time()
    if cp.forzado:
        import asedio as _as
        if cp.fase == 'combate' and _as.es_mapa(cp.id):
            _as.mirar(cp)
        if cp.fase and ahora >= cp.hasta:
            pasar(cp, 'combate' if cp.fase == 'inscripcion' else None)
        _cuenta(cp, ahora)
        return
    if cp.fase == 'combate':
        import asedio as _as
        if _as.es_mapa(cp.id):
            _as.mirar(cp)                         # la defensa de 60 / 30 minutos (la formacion)
    fase, _desde, hasta = _ventana(mundo.c, cp.id)
    if cp.fase == 'fin':                          # ya termino (o alguien llego a la meta): espera a que pase la hora
        if fase is None:
            cp.fase = None
        return
    if fase != cp.fase:
        if fase is None and cp.fase == 'combate':
            pasar(cp, None)
        elif fase is not None:
            pasar(cp, fase, hasta)
    _cuenta(cp, ahora)


def _cuenta(cp, ahora):
    """Los avisos con cuenta regresiva (2623 3 min, 2622 1 min, 2624 menos de 1 min; 2625 los minutos que quedan)."""
    if not cp.fase or not cp.hasta:
        return
    resta = cp.hasta - ahora
    c = cp.mundo.c
    if cp.id != 65:
        return
    if cp.fase == 'inscripcion':
        for seg, sid in ((180, 2623), (60, 2622), (30, 2624)):
            if resta <= seg and (cp.fase, sid) not in cp.avisado:
                cp.avisado.add((cp.fase, sid))
                cp.a_todos(c.s(sid))
                break
    elif cp.fase == 'combate':
        for mins in (30, 10, 5, 1):
            if resta <= mins * 60 and (cp.fase, mins) not in cp.avisado:
                cp.avisado.add((cp.fase, mins))
                cp.en_mapa(c.s(2625, mins))
                break


def pasar(cp, fase, hasta=None, minutos=None):
    _pasar(cp, fase, hasta, minutos)
    avisar_todos(cp)


def _pasar(cp, fase, hasta=None, minutos=None):
    """Cambia la fase y avisa; el juego de cada mapa (rojoblanco) hace lo suyo."""
    import rojoblanco as _rb
    import asedio as _as
    c = cp.mundo.c
    antes = cp.fase
    cp.fase = fase
    cp.avisado = set()
    if minutos is not None:
        cp.hasta = time.time() + minutos * 60
    elif hasta:
        cp.hasta = hasta
    if _as.es_mapa(cp.id):                         # la guerra de ciudades (asedio.py) avisa lo suyo
        if fase is None and antes == 'inscripcion':
            cp.fase = 'fin'
        _as.fase(cp, antes, fase)
        log.info('campo %s: %s -> %s', cp.id, antes, fase)
        return
    if fase == 'inscripcion':
        cp.equipos, cp.niveles, cp.puntos = {}, {}, {}
        cp.a_todos(c.s(2603))
        if cp.id == _rb.MAPA:
            _rb.preparar(cp)
    elif fase == 'combate':
        if antes == 'inscripcion':
            cp.a_todos(c.s(2604))
        cp.en_mapa(c.s(2605))
        if cp.id == _rb.MAPA:
            _rb.empezar(cp)
    elif fase is None and antes in ('combate', 'inscripcion'):
        cp.forzado = False
        if cp.id == _rb.MAPA and antes == 'combate':
            _rb.terminar(cp)                      # deja la fase en 'fin' y echa a todos
        else:
            cp.fase = 'fin'
            echar(cp)
    log.info('campo %s: %s -> %s', cp.id, antes, fase)


def echar(cp, segundos=None):
    """Al terminar: todos afuera (al frente de batalla, 64 TAG 2) a los N s (2627)."""
    seg = int(cp.mundo.c.regla('campo_salida_s') if segundos is None else segundos)
    m = cp.mundo.mapas.get(cp.id)
    for j in (m.jugadores() if m else []):
        j.sesion.aviso(cp.mundo.c.s(2627, seg), 'sistema')

    def fuera():
        mm = cp.mundo.mapas.get(cp.id)
        for j in (mm.jugadores() if mm else []):
            j.sesion.viajar(64, 2)
        cp.equipos, cp.niveles = {}, {}
    cp.mundo.programar(seg, fuera)


# ---- acciones
def ir(s, mid, tag, equipo):
    """84 [mapa, TAG, equipo]."""
    cp = de(s.mundo, mid)
    cp.equipos[int(s.p['id'])] = int(equipo)
    cp.niveles[int(s.p['id'])] = int(s.p.get('nivel') or 1)
    if equipo in NOMBRE_EQUIPO:
        s.aviso(s.c.s(2613, s.c.s(NOMBRE_EQUIPO[equipo])), 'sistema')
    return s.viajar(mid, tag)


def ir_auto(s, mid, tag1, tag2):
    """97 [mapa, TAG equipo 1, TAG equipo 2]."""
    cp = de(s.mundo, mid)
    t = cp.asignar(s.p)
    s.aviso(s.c.s(2613, s.c.s(NOMBRE_EQUIPO[t])), 'sistema')
    cp.en_mapa(s.c.s(2596, s.p['nombre'], s.c.s(NOMBRE_EQUIPO[t])))
    return s.viajar(mid, tag1 if t == 1 else tag2)


def equipo_aqui(s):
    """El equipo del jugador en el campo donde esta (52); -1 si no es un campo o no se anoto."""
    cs = getattr(s.mundo, 'campos', {})
    cp = cs.get(s.j.mapa.id) if s.j else None
    return cp.equipo(s.p['id']) if cp else -1


# ---- el aviso del HUD: que campo esta abierto, hasta cuando y a quien hablarle (Lady Justice)
def _evento(cp):
    import asedio as _as
    c = cp.mundo.c
    if _as.es_mapa(cp.id):
        ciudad = (c.mapa(_as.CIUDAD[cp.id]) or {}).get('nombre', '')
        nombre, lugar = f'City war · {ciudad}', ciudad
    else:
        # (la Lady Justice de la capital lleva al frente de batalla, 64, donde esta la del Holy Battlefield)
        nombre, lugar = (c.mapa(cp.id) or {}).get('nombre', ''), (c.mapa(1) or {}).get('nombre', '')
    return {'t': 'campo_evento', 'mapa': cp.id, 'nombre': nombre, 'fase': cp.fase if cp.fase in ('inscripcion', 'combate') else None,
            'hasta': cp.hasta, 'npc': 'Lady Justice', 'lugar': lugar}


def avisar_todos(cp):
    m = _evento(cp)
    for j in cp.mundo.jugadores():
        j.mandar(m)


def avisar_activos(s):
    for cp in getattr(s.mundo, 'campos', {}).values():
        if cp.fase in ('inscripcion', 'combate'):
            s.mandar(_evento(cp))
