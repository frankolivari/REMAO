"""Equipos (party / "Team") de jugadores.

Lo que dice el cliente de MAO:
  - group.lua: MAX_PARTNER_NUM = 4 companeros (equipo de 5 con uno mismo); los marcos de la
    izquierda (ventana 35200: 35201..35204, cada uno con retrato 35305, nombre 35304, nivel 35306,
    barras de HP 35302 y MP 35303 y los estados 35500); el menu del companero (282: Leave the team,
    Captain substitution, Kicked off the team; los dos ultimos solo para el capitan); invitar por
    nombre (310); la invitacion recibida (304: Accept / Decline).
  - La ventana "Team" es la 59680 de wnd07.xml (__PARTY_FASCIA esta definido en bao.dat): tipo e
    instancia que se busca, dificultad (0..2), nivel (1..110 de a 5), cantidad (2..5), el modo de
    reparto (GROUP_DROPITEM_TYPE 0..3), clave y mensaje (para reclutar), y los botones Recruit, Send
    invitation, Invite team, Captain substitution, Kick out a player, Leave the team, Disband the team
    y Level reset (netcommand2 43, reiniciar las copias).
  - El modo (string 1959 / 1960 / 3344 / 3345): 0 Equal Split, 1 Solo Mode, 2 EXP Share (Loot Solo),
    3 Loot Share (EXP Solo). Al empezar, GROUP_DROPITEM_TYPE = 1 (Solo Mode).
  - Textos (string.xml): 194 "You invite %s to join the team.", 188 / 312 / 3378 / 3379 la invitacion
    segun el modo, 185 "%s already has a team!", 2979 "%s is already being invited by others.",
    2982 "The other party is not online.", 172 "%s declined your invitation.", 189 / 190 / 191 /
    192 / 193 altas, capitan, bajas, expulsiones y disolucion, 2378 "Haven't joined any team yet.",
    711 "Only players from the same map can be invited.", 2913 "When there is a team, only the
    leader can recruit.", 187 el canal [Team], 553 "Switched to [TEAM] chat.", 2509 "Form a team
    with %s, and your experience points and treasure drop rate will increase!", 837 "You are not in
    the team for this map! Will be transferred back to the respawn point in %s seconds."
  - El reclutamiento (__PARTY_FASCIA): Recruit (59710, OnOpenPartyFascia -> game.openfascia) pone
    sobre la cabeza del capitan (o de quien esta solo) un cartel (59651: el dibujo w091_03 de 131x37
    y dos renglones de texto, 59652); "Click to stop recruiting" (59653) para el suyo, y los demas
    lo cliquean para pedir entrar (OnPartyFasciaRequire -> netcommand2 75, 0, el cartel). Con clave
    sale la ventana 59669 "Please enter the customs clearance password" (game.sendgrouppwd). El
    capitan ve la 59655 (string 2912 "%s wants to join your team.") con Accept / Decline (netcommand2
    75, 1 / 2). Textos: 2902 "Team up for adventure", 2911 "%s has rejected your request to form a
    team.", 2913, 2914 (con puesto), 2916 "The team password is wrong.", 2923 la informacion del
    cartel (modo, dificultad, nivel esperado, mensaje), 2925, 2926, 2927.
  - eventdef.xml: condicion 39 GROUP [0 cuantos / 1 varones / 2 mujeres, comparar, n] y disparador 4
    死亡(隊伍) (la muerte cuenta para el equipo).
  - stage.xml 分配類型 隊伍或個人 (174 etapas): el equipo comparte la copia; solo, una propia.

Lo que no esta en los archivos (reglas `equipo_*`, editables) (h):
  equipo_radio 20 casillas: quien esta mas lejos o en otra copia no comparte la muerte;
  equipo_exp_bono_pct 10: % de experiencia de mas por cada companero que comparte (en los modos que
  reparten experiencia), dividido en partes iguales; equipo_botin_bono_pct 5: % mas de botin por
  companero cerca (2509 dice que sube); el oro se divide en partes iguales y cada objeto va a uno, por
  turno; la invitacion dura 60 s; una desconexion espera 120 s antes de sacarlo del equipo; quien
  queda fuera del equipo dentro de una copia del equipo sale a los 10 s (837).
"""
import itertools

MAX_MIEMBROS = 5                  # group.lua MAX_PARTNER_NUM = 4 + uno mismo
MODOS = {0: 1959, 1: 1960, 2: 3344, 3: 3345}
MODO_DEFECTO = 1                  # group.lua GROUP_DROPITEM_TYPE = 1
TEXTO_INVITACION = {0: 188, 1: 312, 2: 3378, 3: 3379}
NOMBRE_MODO = {0: 'Equal Split', 1: 'Solo Mode', 2: 'EXP Share (Loot Solo)', 3: 'Loot Share (EXP Solo)'}
REPARTE_EXP = {0, 2}
REPARTE_BOTIN = {0, 3}

REGLAS = {
    'equipo_radio': 20,
    'equipo_exp_bono_pct': 10,
    'equipo_botin_bono_pct': 5,
    'equipo_invitacion_s': 60,
    'equipo_desconexion_s': 120,
    'equipo_fuera_s': 10,
}

_ids = itertools.count(1)


def equipos(mundo):
    return mundo.__dict__.setdefault('equipos', {})


def de(sesion):
    return getattr(sesion, 'equipo', None)


class Equipo:
    def __init__(self, mundo, lider, modo=MODO_DEFECTO):
        self.id = next(_ids)
        self.mundo = mundo
        self.miembros = [lider]             # sesiones; la primera es el capitan
        self.modo = modo if modo in MODOS else MODO_DEFECTO
        # lo de la ventana 59680 (para reclutar): tipo, instancia, dificultad, nivel, personas, clave, mensaje
        self.ajustes = {'dificultad': 0, 'nivel': 1, 'personas': 2, 'clave': '', 'mensaje': '', 'abierto': True}
        self.turno = 0                      # a quien le toca el proximo objeto (Equal Split / Loot Share)
        self._ultimo = None
        equipos(mundo)[self.id] = self
        lider.equipo = self

    # ---------------------------------------------------------------- basicos
    @property
    def lider(self):
        return self.miembros[0]

    @staticmethod
    def nombre(s):
        return (s.p or {}).get('nombre') or s.usuario or '?'

    def s(self, k, *a, defecto=''):
        return self.mundo.c.s(k, *a, defecto=defecto)

    def aviso(self, texto, excepto=None):
        for x in self.miembros:
            if x is not excepto and x.j:
                x.aviso(texto, 'equipo')

    def a_todos(self, msg, excepto=None):
        for x in self.miembros:
            if x is not excepto and x.j:
                x.mandar(msg)

    # ---------------------------------------------------------------- altas y bajas
    def entrar(self, sesion):
        self.miembros.append(sesion)
        sesion.equipo = self
        self.aviso(self.s(189, self.nombre(sesion), defecto='%s joins the team.'))
        sacar_cartel(sesion)
        self.difundir(forzar=True)
        revisar_cartel(self)

    def salir(self, sesion, echado=False):
        if sesion not in self.miembros:
            return
        era_lider = sesion is self.lider
        txt = (self.s(192, self.nombre(sesion), defecto='%s has been kicked out of the team.') if echado
               else self.s(191, self.nombre(sesion), defecto='%s leaves the team.'))
        self.aviso(txt)
        self.miembros.remove(sesion)
        sesion.equipo = None
        sesion.mandar({'t': 'equipo', 'miembros': []})
        fuera_de_copia(sesion, self)
        if len(self.miembros) <= 1:
            return self.disolver()
        if era_lider:
            self.aviso(self.s(190, self.nombre(self.lider), defecto='%s becomes captain.'))
        self.difundir(forzar=True)
        revisar_cartel(self)

    def disolver(self):
        for x in list(self.miembros):
            sacar_cartel(x)
            x.equipo = None
            if x.j:
                x.mandar({'t': 'equipo', 'miembros': []})
                x.aviso(self.s(193, defecto='The team disbanded.'), 'equipo')
            fuera_de_copia(x, self)
        self.miembros = []
        equipos(self.mundo).pop(self.id, None)

    def ascender(self, sesion):
        if sesion not in self.miembros or sesion is self.lider:
            return
        self.miembros.remove(sesion)
        self.miembros.insert(0, sesion)
        self.aviso(self.s(190, self.nombre(sesion), defecto='%s becomes captain.'))
        self.difundir(forzar=True)
        revisar_cartel(self)

    # ---------------------------------------------------------------- lo que ve cada uno
    def estado(self):
        out = []
        for x in self.miembros:
            j, p = x.j, x.p or {}
            d = j.d if j else {}
            out.append({'nombre': self.nombre(x), 'id': j.id if j else 0, 'nivel': p.get('nivel', 1),
                        'clase': p.get('clase', 0), 'genero': p.get('genero'),
                        'hp': p.get('hp', 0), 'hp_max': d.get('hp_max', 1) or 1,
                        'mp': p.get('mp', 0), 'mp_max': d.get('mp_max', 1) or 1,
                        'muerto': bool(j and j.muerto), 'conectado': j is not None,
                        'mapa': j.mapa.id if j else 0, 'copia': j.mapa.clave if j else None,
                        'mapa_nombre': j.mapa.info.get('nombre', '') if j else '',
                        'x': int(j.x) if j else 0, 'y': int(j.y) if j else 0,
                        'capas': getattr(j, 'capas', None) if j else None})
        return out

    def difundir(self, forzar=False):
        est = self.estado()
        clave = repr([(m['nombre'], m['hp'], m['hp_max'], m['mp'], m['mp_max'], m['muerto'], m['conectado'],
                       m['copia'], m['nivel'], m['x'] // 4, m['y'] // 4) for m in est]) + str(self.modo)
        if not forzar and clave == self._ultimo:
            return
        self._ultimo = clave
        for i, x in enumerate(self.miembros):
            if x.j is None:
                continue
            aqui = x.j.mapa.clave
            x.mandar({'t': 'equipo', 'id': self.id, 'lider': self.nombre(self.lider), 'soy_lider': x is self.lider,
                      'modo': self.modo, 'modo_nombre': self.s(MODOS[self.modo], defecto=NOMBRE_MODO[self.modo]),
                      'ajustes': self.ajustes, 'max': MAX_MIEMBROS,
                      'miembros': [dict(m, yo=k == i, aqui=m['conectado'] and m['copia'] == aqui)
                                   for k, m in enumerate(est)]})

    # ---------------------------------------------------------------- reparto de una muerte
    def cerca(self, j, m):
        """Los Jugador del equipo (con j) vivos, en la misma copia y a equipo_radio del monstruo."""
        r = self.mundo.c.regla('equipo_radio')
        out = []
        for x in self.miembros:
            o = x.j
            if o is None or o.muerto or o.mapa is not j.mapa:
                continue
            if o is j or max(abs(o.x - m.x), abs(o.y - m.y)) <= r:
                out.append(o)
        if j not in out:
            out.insert(0, j)
        return out

    def siguiente(self, lista):
        """Por turno: a quien le toca el proximo objeto."""
        self.turno += 1
        return lista[self.turno % len(lista)]


def invitacion_texto(c, lider, modo):
    return c.s(TEXTO_INVITACION.get(modo, 312), lider,
               defecto=f'Captain: /c$2%s/c*\\nMode: {NOMBRE_MODO.get(modo, "")}\\nInvites you to join his team')


def fuera_de_copia(sesion, eq):
    """837: quien deja el equipo estando en una copia (etapa) del equipo vuelve al rato."""
    j = sesion.j
    m = j.mapa if j else None
    if m is None or not m.etapa or getattr(m, 'equipo', None) != eq.id:
        return
    if m.clave == f"{m.id}#{(sesion.p or {}).get('id')}":
        return                              # la copia es suya: se queda (h)
    s_ = eq.mundo.c.regla('equipo_fuera_s')
    sesion.aviso(eq.mundo.c.s(837, s_, defecto='You are not in the team for this map! Will be transferred back to the '
                                                'respawn point in %s seconds.'), 'malo')

    def echar():
        if sesion.j is None or sesion.j.mapa is not m or (de(sesion) and de(sesion).id == eq.id):
            return
        sesion.salir_de_etapa()
    eq.mundo.programar(s_, echar)


# ---------------------------------------------------------------- reclutamiento (el cartel)
def cartel(sesion):
    """Lo que se ve del cartel de reclutamiento de `sesion` (None si no recluta)."""
    r = getattr(sesion, 'reclutando', None)
    if not r:
        return None
    c = sesion.c
    eq = de(sesion)
    a = eq.ajustes if eq else r
    modo = eq.modo if eq else r.get('modo', MODO_DEFECTO)
    import etapas as _et
    nombre_modo = c.s(MODOS[modo], defecto=NOMBRE_MODO[modo])
    msg = a.get('mensaje') or ''
    info = c.s(2923, nombre_modo, _et.nombre_dif(c, a.get('dificultad', 0)), a.get('nivel', 1), msg or '-',
               defecto='Recruitment information:\\nTeam mode: %s\\nCopy difficulty: %s\\nHope level: %d or above\\nMessage: %s')
    return {'texto': msg or c.s(2902, defecto='Team up for adventure'), 'info': info,
            'clave': bool(a.get('clave')), 'gente': len(eq.miembros) if eq else 1,
            'personas': a.get('personas', 2)}


def poner_cartel(sesion, ajustes=None):
    """Empieza (o actualiza) el cartel: lo ve todo el mapa."""
    if ajustes is not None:
        sesion.reclutando = dict(ajustes)
    if sesion.j is not None:
        sesion.j.mapa.difundir({'t': 'reclutar', 'id': sesion.j.id, 'cartel': cartel(sesion)})


def sacar_cartel(sesion):
    if getattr(sesion, 'reclutando', None) is None:
        return
    sesion.reclutando = None
    if sesion.j is not None:
        sesion.j.mapa.difundir({'t': 'reclutar', 'id': sesion.j.id, 'cartel': None})
        sesion.mandar({'t': 'reclutando', 'si': False})


def revisar_cartel(eq):
    """El cartel es del capitan: se saca si el equipo se lleno (lo que se pidio en Party Size, o 5)
    o si quien lo puso ya no es el capitan (h)."""
    for x in list(eq.miembros):
        if getattr(x, 'reclutando', None) is None:
            continue
        lleno = len(eq.miembros) >= min(MAX_MIEMBROS, int(eq.ajustes.get('personas') or MAX_MIEMBROS))
        if x is not eq.lider or lleno:
            sacar_cartel(x)
            if lleno and x is eq.lider:
                x.aviso('Your team is complete: recruiting stopped.', 'equipo')
        else:
            poner_cartel(x)


def reconectar(sesion):
    """Al volver a entrar (otra sesion, el mismo personaje) ocupa su lugar en el equipo."""
    pid = (sesion.p or {}).get('id')
    for eq in list(equipos(sesion.mundo).values()):
        for i, x in enumerate(eq.miembros):
            if x is not sesion and x.j is None and (x.p or {}).get('id') == pid:
                eq.miembros[i] = sesion
                sesion.equipo = eq
                x.equipo = None
                return eq
    return None


def bonos(c, n):
    """(factor de experiencia, factor de botin) con n jugadores que comparten (h)."""
    k = max(0, n - 1)
    return 1 + c.regla('equipo_exp_bono_pct') * k / 100, 1 + c.regla('equipo_botin_bono_pct') * k / 100


def cuantos(sesion, que=0):
    """Condicion 39 GROUP: 0 integrantes, 1 varones, 2 mujeres (solo, uno mismo)."""
    eq = de(sesion)
    ms = eq.miembros if eq else [sesion]
    if que == 1:
        return sum(1 for x in ms if (x.p or {}).get('genero') == 'b')
    if que == 2:
        return sum(1 for x in ms if (x.p or {}).get('genero') != 'b')
    return len(ms)


def tick(mundo):
    """Los marcos de los companeros al dia (solo se manda lo que cambio)."""
    for e in list(equipos(mundo).values()):
        try:
            e.difundir()
        except Exception:
            pass
    mundo.programar(0.5, lambda: tick(mundo))


def instalar(mundo):
    for k, v in REGLAS.items():
        mundo.c.reglas.setdefault(k, v)              # un Contenido creado antes de importar este modulo
    if not mundo.__dict__.get('_equipo_tick'):
        mundo._equipo_tick = True
        mundo.programar(0.5, lambda: tick(mundo))



import content as _contenido
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)
