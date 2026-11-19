"""El gremio (社團 / guild, guild.l, ventanas 572 / 674 / 650 / 632 / 637 / 641 / 647 / 799). Ver docs/re/notas_gremio.md.

Crear: la accion NPC 34 (EVENT_ACT_OPEN_CREATE_GUILD, el "guild manager") abre la 674 (S->C 30 tipo 20); C->S 0x41
{nombre, logo} pide nivel > 20, 1 Magic Crystal (6828) y 50.000 de plata (msg 15441); S->C 83: 0 -> 686, otro -> +550.
Comandos C->S 0x43 {evento, a, b, texto}: 1 JOIN (b 1 acepta / 0 no), 2 KICK, 3 LEAVE, 4 PROMOTE, 5 DEMOTE,
6 ABDICATE, 7 DISMISS, 8 CHANGE_PERM (rango, mascara de los bits 1 retirar objetos / 2 retirar plata / 4 invitar),
9 SET_RANK_NAME, 10 UPDATE_BULLETIN (hasta 511 bytes: 1826), 11-13 GET_*, 17 UPDATE_LOGO (1..12). C->S 0x42 invitar
por nombre -> S->C 88 al invitado (aviso 650 con 643). S->C 84 eventos (672-679, 2481 / 2482 conectado, errores
100-114 -> 650-664, 117 -> 2460), 85 boletin, 86 datos, 87 miembros. 0x4B donar (guild_contrib: fama). Accion 77
sube de nivel con las condiciones 44 (reputacion), 45 (plata) y 46 (Magic Crystal x (nivel + 1)).

Rangos 0 presidente, 1 vicepresidente, 2 cuadro, 3 miembro (nombres por defecto 666-669). Miembros: (nivel + 1) x 5.
Lo que el cliente no dice y aca se decidio va marcado (h).
"""
import json
import time

PRESIDENTE, VICE, CUADRO, MIEMBRO = 0, 1, 2, 3
# permisos (guild.txt): los bits 1, 2 y 4 se editan en la ventana; los altos los pone el servidor por rango (h)
RETIRAR_ITEM, RETIRAR_ORO, INVITAR_BIT = 1, 2, 4
INVITE, KICK, PROMOTE, DEMOTE = 0x10000, 0x20000, 0x40000, 0x80000
ABDICATE, DISMISS, SET_RANK_NAME, CHANGE_PERM = 0x100000, 0x200000, 0x400000, 0x800000
UPDATE_BULLETIN, UPDATE_LOGO = 0x1000000, 0x2000000
ALTOS = {PRESIDENTE: KICK | PROMOTE | DEMOTE | ABDICATE | DISMISS | SET_RANK_NAME | CHANGE_PERM | UPDATE_BULLETIN | UPDATE_LOGO,
         VICE: KICK | PROMOTE | DEMOTE | UPDATE_BULLETIN,                 # (h)
         CUADRO: UPDATE_BULLETIN,                                         # (h)
         MIEMBRO: 0}
PERM_INICIAL = [7, 7, 5, 0]                                               # (h) bits editables por rango
CUPO = {VICE: 1, CUADRO: 3}                                               # (h) +1 / +2 con 6017 / 6018
NIVEL_MAX = 16
CREAR_NIVEL, CREAR_ORO, CRISTAL = 20, 50_000, 6828                        # msg 15441
# plata para subir del nivel n (FUN_005f8f00, indice = nivel; el 0 es lo de crear)
ORO_NIVEL = [50_000, 100_000, 200_000, 430_000, 870_000, 1_720_000, 3_300_000, 6_280_000, 11_550_000, 37_050_000,
             109_020_000, 294_430_000, 350_000_000, 500_000_000, 800_000_000, 1_100_000_000]
ESPERA = 86400                    # al salir o ser echado: 24 h sin poder entrar a otro (jugador+0x3b1c) (h)
LOGOS = 12
BOLETIN_MAX = 511

ESQUEMA = """
create table if not exists gremios(id integer primary key autoincrement, nombre text unique collate nocase, datos text);
"""


class Gremios:
    """Los gremios guardados en saves.db (uno por fila, en JSON) con una copia en memoria."""

    def __init__(self, pt):
        self.pt = pt
        with pt._lock:
            pt._db.executescript(ESQUEMA)
        self.g = {}
        for i, d in pt._q('select id, datos from gremios'):
            self.g[i] = dict(json.loads(d), id=i)

    def guardar(self, g):
        self.pt._q('update gremios set nombre=?, datos=? where id=?', (g['nombre'], json.dumps(g, ensure_ascii=False), g['id']))

    def crear(self, nombre, fundador, pid, logo, clase, nivel):
        g = {'nombre': nombre, 'fundador': fundador, 'logo': logo, 'nivel': 1, 'rep': 0, 'sp': 0, 'orbes': 0,
             'skills': {}, 'rangos': ['', '', '', ''], 'perm': list(PERM_INICIAL), 'boletin': '', 'creado': int(time.time()),
             'miembros': {str(pid): {'id': pid, 'nombre': fundador, 'rango': PRESIDENTE, 'contrib': 0, 'nivel': nivel,
                                      'clase': clase, 'ultima': int(time.time())}}}
        try:
            self.pt._q('insert into gremios(nombre, datos) values (?,?)', (nombre, json.dumps(g, ensure_ascii=False)))
        except Exception:
            return None
        i = self.pt._q('select id from gremios where nombre=?', (nombre,))[0][0]
        g['id'] = i
        self.g[i] = g
        return g

    def borrar(self, g):
        self.pt._q('delete from gremios where id=?', (g['id'],))
        self.g.pop(g['id'], None)

    def por_nombre(self, nombre):
        n = str(nombre or '').strip().lower()
        return next((g for g in self.g.values() if g['nombre'].lower() == n), None)


def _mundo_gremios(s):
    m = s.mundo
    if getattr(m, 'gremios', None) is None:
        m.gremios = Gremios(m.partidas)
    return m.gremios


def de(s):
    """El gremio del jugador de la sesion, o None (y se lo saca si ya no figura entre los miembros)."""
    gid = s.p.get('gremio') if s.p else None
    if not gid:
        return None
    g = _mundo_gremios(s).g.get(int(gid))
    if not g or str(s.p['id']) not in g['miembros']:
        s.p.pop('gremio', None)
        return None
    return g


def nombre_de(mundo, p):
    """El nombre del gremio para el cartel sobre la cabeza (S->C 4 / 68 tipo 6)."""
    gid = p.get('gremio')
    gs = getattr(mundo, 'gremios', None)
    g = gs.g.get(int(gid)) if gs and gid else None
    return g['nombre'] if g and str(p.get('id')) in g['miembros'] else ''


def logo_de(mundo, p):
    """El emblema junto al nombre del gremio (S->C 4 +0x300): 1..12 = icono 800 + logo; 'gid:v' el PNG propio."""
    gid = p.get('gremio')
    gs = getattr(mundo, 'gremios', None)
    g = gs.g.get(int(gid)) if gs and gid else None
    if not g or str(p.get('id')) not in g['miembros']:
        return None
    return int(g.get('logo') or 0) or f"{g['id']}:{g.get('logo_v', 0)}"


def max_miembros(g):
    return (g['nivel'] + 1) * 5


def rango_de(g, pid):
    m = g['miembros'].get(str(pid))
    return m['rango'] if m else None


def permisos(g, rango):
    """La mascara de 32 bits del rango: los bits editables (1/2/4, mas INVITE si tiene el 4) y los altos (h)."""
    if rango is None:
        return 0
    bajo = int(g['perm'][rango]) & 7
    return bajo | (INVITE if bajo & INVITAR_BIT else 0) | ALTOS.get(rango, 0) | (0x3FFFFFF if rango == PRESIDENTE else 0)


def puede(g, pid, bit):
    return bool(permisos(g, rango_de(g, pid)) & bit)


def nombre_rango(c, g, r):
    return g['rangos'][r] or c.s(666 + r)


def sesion_de(s, pid):
    for j in s.mundo.jugadores():
        if j.p.get('id') == int(pid) and getattr(j, 'sesion', None):
            return j.sesion
    return None


def en_linea(s, g):
    return [o for o in (sesion_de(s, pid) for pid in g['miembros']) if o]


# ---------------------------------------------------------------- vistas
def _n_territorios(s, g):
    import territorios as _terr
    return len(_terr.de_mundo(s.mundo).de_gremio(g['id']))


def vista(s, g):
    """S->C 86 (datos) + 85 (boletin) + lo que el cliente calcula con isallowguild (mi rango y mis permisos)."""
    c = s.c
    r = rango_de(g, s.p['id'])
    rep_sig = _rep_para(c, g['nivel'])
    return {'t': 'gremio', 'id': g['id'], 'nombre': g['nombre'], 'fundador': g['fundador'], 'logo': g['logo'], 'logo_v': g.get('logo_v', 0),
            'nivel': g['nivel'], 'rep': g['rep'], 'rep_sig': rep_sig, 'sp': g['sp'], 'orbes': g.get('orbes', 0),
            'skills': g['skills'], 'n': len(g['miembros']), 'max': max_miembros(g), 'territorios': _n_territorios(s, g),
            'rangos': [nombre_rango(c, g, i) for i in range(4)], 'perm': [int(x) & 7 for x in g['perm']],
            'boletin': g['boletin'], 'columnas': COLUMNAS,
            'presi_cd': {k: int(v) for k, v in (g.get('presi_cd') or {}).items() if float(v) > time.time()},
            **__import__('gremio_skills').mist_vista(c, g), 'skills_info': info_skills(c), 'yo': {'id': s.p['id'], 'rango': r, 'perm': permisos(g, r),
                                            'contrib': g['miembros'][str(s.p['id'])].get('contrib', 0)},
            'textos': {i: c.texto(i, 'string') for i in (643, 644, 645, 647, 648, 670, 671, 2159, 2160, 2161, 2162, 2471,
                                                         2472, 2473, 2474, 2475, 2476, 2477, 2478, 2479, 2480)}}


def miembros(s, g):
    """S->C 87: {id, nombre, nivel, clase, rango, en linea, contribucion, ultima conexion}."""
    vivos = {o.p['id']: o for o in en_linea(s, g)}
    out = []
    for k, m in g['miembros'].items():
        o = vivos.get(int(k))
        if o:                                       # los datos de los conectados se refrescan
            m['nivel'], m['clase'], m['nombre'] = o.p.get('nivel', 1), o.p.get('clase', 0), o.p['nombre']
        out.append({'id': int(k), 'nombre': m['nombre'], 'nivel': m.get('nivel', 1), 'clase': m.get('clase', 0),
                    'clase_nombre': _clase(s.c, m.get('clase', 0)), 'rango': m['rango'], 'en_linea': bool(o),
                    'contrib': m.get('contrib', 0), 'ultima': m.get('ultima', 0)})
    return {'t': 'gremio_miembros', 'lista': out}


def _clase(c, k):
    try:
        return next((x.get('nombre', '') for x in c.clases() if int(x.get('id', -1)) == int(k)), '')
    except Exception:
        return ''


def _rep_para(c, nivel):
    """La reputacion para pasar del nivel n al n+1: la columna 社團 de level.xml (fila n+1) (h)."""
    try:
        r = c.q1('select datos from niveles where nivel=?', (int(nivel) + 1,))
        return int(json.loads(r['datos']).get('社團') or 0) if r else 0
    except Exception:
        return 0


def refrescar(s, g, miembros_tambien=True):
    """Manda los datos (y la lista) a todos los conectados del gremio."""
    for o in en_linea(s, g):
        o.mandar(vista(o, g))
        if miembros_tambien:
            o.mandar(miembros(o, g))


def evento(s, g, texto, extra=None):
    """S->C 84: la linea en el canal de gremio para todos los conectados."""
    for o in en_linea(s, g):
        o.mandar({'t': 'chat', 'canal': 'gremio_sistema', 'texto': texto, **(extra or {})})


def error(s, codigo):
    """Los errores 100-114 (string codigo + 550) y 117 (2460)."""
    s.aviso(s.c.s(2460 if codigo == 117 else codigo + 550), 'malo')


def _cartel(s):
    """El nombre del gremio sobre la cabeza (S->C 68 tipo 6) a todo el mapa."""
    if s.j:
        s.j.mapa.difundir({'t': 'gremio_cartel', 'id': s.j.id, 'gremio': nombre_de(s.mundo, s.p)})


# ---------------------------------------------------------------- crear
def abrir_crear(s):
    """Accion 34: S->C 30 tipo 20 -> CreateRegisterGuildWnd (674)."""
    if de(s):
        return s.aviso(s.c.s(2344), 'malo')
    s.mandar({'t': 'gremio_crear', 'fundador': s.p['nombre']})


def crear(s, nombre, logo):
    """C->S 0x41. S->C 83 {codigo}: 0 hecho (686), 104 nombre, 105 repetido, 106 requisitos, 116 2399."""
    import items as _items
    c, p = s.c, s.p
    nombre = str(nombre or '').strip()
    if de(s):
        return s.aviso(c.s(2344), 'malo')
    # 654: sin espacios ni signos; el campo admite 12 (y el paquete 16 bytes)
    if not (1 <= len(nombre.encode('utf-8')) <= 16) or len(nombre) > 12 or not all(ch.isalnum() or ch == '_' for ch in nombre):
        return _creado(s, 104)
    gs = _mundo_gremios(s)
    if gs.por_nombre(nombre):
        return _creado(s, 105)
    if p.get('nivel', 1) <= CREAR_NIVEL or int(p.get('oro') or 0) < CREAR_ORO or _items.cuantos(p, CRISTAL) < 1:
        return _creado(s, 106)
    if p.get('gremio_espera', 0) > time.time():
        return _creado(s, 106)
    logo = int(logo) if 1 <= int(logo or 0) <= LOGOS else 1
    g = gs.crear(nombre, p['nombre'], p['id'], logo, p.get('clase', 0), p.get('nivel', 1))
    if not g:
        return _creado(s, 116)
    p['oro'] = int(p['oro']) - CREAR_ORO
    _items.quitar(c, p, CRISTAL, 1)
    p['gremio'] = g['id']
    s.mandar(_items.vista(c, p))
    _creado(s, 0)
    s.mandar(vista(s, g))
    s.mandar(miembros(s, g))
    _cartel(s)


def _creado(s, cod):
    s.mandar({'t': 'gremio_creado', 'codigo': cod})
    s.aviso(s.c.s(686 if cod == 0 else 2399 if cod == 116 else cod + 550), 'sistema' if cod == 0 else 'malo')


# ---------------------------------------------------------------- invitar / entrar
def invitar(s, nombre):
    """C->S 0x42: el invitado recibe S->C 88 (si tiene la opcion NoGuild, el cliente contesta que no)."""
    c = s.c
    g = de(s)
    if not g:
        return s.aviso(c.s(665), 'malo')
    if not puede(g, s.p['id'], INVITE):
        return error(s, 100)
    o = s._en_linea(nombre)
    if not o or not o.p:
        return error(s, 110)
    if o.p.get('gremio') and de(o):
        return error(s, 101)
    if len(g['miembros']) >= max_miembros(g):
        return error(s, 111)
    if o.p.get('gremio_espera', 0) > time.time():
        return error(s, 106)
    o.gremio_invitacion = (g['id'], s.p['id'], time.time())
    o.mandar({'t': 'gremio_invitacion', 'de': s.p['nombre'], 'gremio': g['nombre'],
              'texto': c.s(643, s.p['nombre'], g['nombre'])})


def responder(s, si):
    """0x43 JOIN: b = 1 acepta, 0 rechaza. La invitacion dura lo que el aviso (0x708 = 1800 ticks ~ 30 s) (h: 60 s)."""
    inv = getattr(s, 'gremio_invitacion', None)
    s.gremio_invitacion = None
    if not inv or time.time() - inv[2] > 60:
        return
    gs = _mundo_gremios(s)
    g = gs.g.get(inv[0])
    if not g:
        return error(s, 102)
    if not si:
        o = sesion_de(s, inv[1])
        if o:
            o.aviso(f"{s.p['nombre']} declined the guild invitation.", 'sistema')
        return
    if de(s):
        return error(s, 101)
    if len(g['miembros']) >= max_miembros(g):
        return error(s, 111)
    g['miembros'][str(s.p['id'])] = {'id': s.p['id'], 'nombre': s.p['nombre'], 'rango': MIEMBRO, 'contrib': 0,
                                      'nivel': s.p.get('nivel', 1), 'clase': s.p.get('clase', 0), 'ultima': int(time.time())}
    s.p['gremio'] = g['id']
    gs.guardar(g)
    evento(s, g, s.c.s(672, s.p['nombre']))
    refrescar(s, g)
    _cartel(s)


# ---------------------------------------------------------------- comandos
def _miembro(g, a):
    return g['miembros'].get(str(int(a or 0)))


def _cupo(g, rango):
    n = CUPO.get(rango)
    if n is None:
        return 99
    sk = g['skills']
    return n + (2 if sk.get('6018') else 1 if sk.get('6017') else 0) * (1 if rango == VICE else 2)


def _sacar(s, g, pid, echado):
    """Saca al miembro pid (conectado o no): 24 h de espera (h)."""
    gs = _mundo_gremios(s)
    m = g['miembros'].pop(str(pid), None)
    if not m:
        return
    espera = time.time() + ESPERA

    def f(p):
        if p.get('gremio') == g['id']:
            p.pop('gremio', None)
        p['gremio_espera'] = espera
    o = sesion_de(s, pid)
    if o:
        f(o.p)
        o.mandar({'t': 'gremio', 'id': 0})
        _cartel(o)
    else:
        s.mundo.partidas.modificar(pid, f)
    gs.guardar(g)
    texto = s.c.s(674 if echado else 673, m['nombre'])
    evento(s, g, texto)
    if o:
        o.mandar({'t': 'chat', 'canal': 'gremio_sistema', 'texto': texto})


def comando(s, ev, a=0, b=0, texto=''):
    """C->S 0x43 {evento, a, b, texto}."""
    c = s.c
    ev = int(ev)
    if ev == 1:
        return responder(s, bool(int(b or 0)))
    g = de(s)
    if not g:
        return s.aviso(c.s(665), 'malo')
    yo = s.p['id']
    gs = _mundo_gremios(s)
    mi_r = rango_de(g, yo)
    if ev in (11, 12, 13):
        s.mandar(vista(s, g))
        if ev == 13 or ev == 12:
            s.mandar(miembros(s, g))
        return
    if ev == 2:                                     # KICK
        m = _miembro(g, a)
        if not puede(g, yo, KICK) or not m or m['id'] == yo or m['rango'] <= mi_r:
            return error(s, 100)
        _sacar(s, g, m['id'], True)
        return refrescar(s, g)
    if ev == 3:                                     # LEAVE
        if mi_r == PRESIDENTE:
            return error(s, 108)
        _sacar(s, g, yo, False)
        return refrescar(s, g)
    if ev in (4, 5):                                # PROMOTE / DEMOTE
        m = _miembro(g, a)
        if not m or m['id'] == yo or not puede(g, yo, PROMOTE if ev == 4 else DEMOTE) or m['rango'] <= mi_r:
            return error(s, 100)
        if ev == 4:
            nuevo = m['rango'] - 1
            if nuevo <= PRESIDENTE or m['rango'] < CUADRO:
                return error(s, 103)
            if sum(1 for x in g['miembros'].values() if x['rango'] == nuevo) >= _cupo(g, nuevo):
                return error(s, 117)
        else:
            if m['rango'] in (PRESIDENTE, MIEMBRO):
                return error(s, 112 if m['rango'] == MIEMBRO else 109)
            nuevo = m['rango'] + 1
        m['rango'] = nuevo
        gs.guardar(g)
        evento(s, g, c.s(675 if ev == 4 else 676, m['nombre']))
        return refrescar(s, g)
    if ev == 6:                                     # ABDICATE
        m = _miembro(g, a)
        if mi_r != PRESIDENTE or not m or m['id'] == yo:
            return error(s, 100)
        m['rango'] = PRESIDENTE
        g['miembros'][str(yo)]['rango'] = VICE
        gs.guardar(g)
        evento(s, g, c.s(677, m['nombre']))
        return refrescar(s, g)
    if ev == 7:                                     # DISMISS
        if not puede(g, yo, DISMISS):
            return error(s, 100)
        vivos = en_linea(s, g)
        texto = c.s(678)
        for pid in list(g['miembros']):
            o = sesion_de(s, pid)
            if o:
                o.p.pop('gremio', None)
                o.mandar({'t': 'gremio', 'id': 0})
                _cartel(o)
            else:
                s.mundo.partidas.modificar(int(pid), lambda p: p.pop('gremio', None))
        for o in vivos:
            o.mandar({'t': 'chat', 'canal': 'gremio_sistema', 'texto': texto})
        gs.borrar(g)
        return
    if ev == 8:                                     # CHANGE_PERM
        r = int(a or 0)
        if not puede(g, yo, CHANGE_PERM) or not 0 < r <= MIEMBRO:
            return error(s, 100)
        g['perm'][r] = int(b or 0) & 7
        gs.guardar(g)
        return refrescar(s, g, False)
    if ev == 9:                                     # SET_RANK_NAME
        r = int(a or 0)
        if not puede(g, yo, SET_RANK_NAME) or not 0 <= r <= MIEMBRO:
            return error(s, 100)
        t = str(texto or '').strip()[:12]
        g['rangos'][r] = t
        gs.guardar(g)
        evento(s, g, c.s(679, c.s(666 + r), t or c.s(666 + r)))
        return refrescar(s, g, False)
    if ev == 10:                                    # UPDATE_BULLETIN
        if not puede(g, yo, UPDATE_BULLETIN):
            return error(s, 100)
        t = str(texto or '')
        if len(t.encode('utf-8')) > BOLETIN_MAX:
            return s.aviso(c.s(1826), 'malo')
        g['boletin'] = t
        gs.guardar(g)
        s.aviso(c.s(663), 'sistema')
        return refrescar(s, g, False)
    if ev == 33:                                    # GIVEUP_OCCUPY [mapa] (57800; territorios.py)
        import territorios as _terr
        return _terr.renunciar(s, b)
    if ev == 17:                                    # UPDATE_LOGO
        if not puede(g, yo, UPDATE_LOGO) or not 1 <= int(b or 0) <= LOGOS:
            return error(s, 100)
        g['logo'] = int(b)
        gs.guardar(g)
        return refrescar(s, g, False)


# ---------------------------------------------------------------- el logo propio (logo 0)
# El cliente: logo 0 = el PNG "save\\pic\\NN_<gremio>_logo.png" que baja de la web (FUN_00464060); `uploadguildlogo`
# abre un dialogo de archivo y C->S 0x3F manda el nombre; `defaultguildlogo` lo quita (vuelve a un emblema). Aca el
# PNG viaja en el mensaje y se guarda en data/logos/<gremio>.png. (h) hasta 64 x 64 y 24 KB.
LOGO_MAX_LADO, LOGO_MAX_BYTES = 64, 24 * 1024


def _logo_ruta(gid):
    import saves as _saves
    return _saves.DATOS / 'logos' / f'{int(gid)}.png'


def logo_png(gid):
    try:
        return _logo_ruta(gid).read_bytes()
    except OSError:
        return None


def subir_logo(s, datos):
    """c2s 'gremio_logo': {png: 'data:image/png;base64,...'} o {quitar: true} (vuelve al emblema 1)."""
    import base64
    import struct
    g = de(s)
    if not g:
        return s.aviso(s.c.s(665), 'malo')
    if not puede(g, s.p['id'], UPDATE_LOGO):
        return error(s, 100)
    if datos is None:
        try:
            _logo_ruta(g['id']).unlink()
        except OSError:
            pass
        g['logo'] = 1
    else:
        try:
            crudo = base64.b64decode(str(datos).split(',', 1)[-1], validate=True)
        except (ValueError, TypeError):
            return s.aviso('That file is not a PNG image.', 'malo')
        if len(crudo) > LOGO_MAX_BYTES or crudo[:8] != b'\x89PNG\r\n\x1a\n' or crudo[12:16] != b'IHDR':
            return s.aviso(f'The logo must be a PNG of at most {LOGO_MAX_BYTES // 1024} KB.', 'malo')
        ancho, alto = struct.unpack('>II', crudo[16:24])
        if not (8 <= ancho <= LOGO_MAX_LADO and 8 <= alto <= LOGO_MAX_LADO):
            return s.aviso(f'The logo must be between 8 x 8 and {LOGO_MAX_LADO} x {LOGO_MAX_LADO} pixels.', 'malo')
        r = _logo_ruta(g['id'])
        r.parent.mkdir(parents=True, exist_ok=True)
        r.write_bytes(crudo)
        g['logo'] = 0
    g['logo_v'] = int(time.time())
    _mundo_gremios(s).guardar(g)
    refrescar(s, g, False)
    s.aviso('The guild logo has been changed.', 'sistema')


# ---------------------------------------------------------------- reputacion, donaciones y nivel
def sumar_rep(s, g, n, quien=None):
    """Evento 19: reputacion del gremio += n, contribucion del miembro += n (1761)."""
    import gremio_skills as _gsk
    n = _gsk.prestigio(g, int(n))                 # Guild Prestige +2 % / +5 %
    g['rep'] = max(0, int(g['rep']) + int(n))
    if quien is not None:
        m = g['miembros'].get(str(quien.p['id']))
        if m:
            m['contrib'] = max(0, int(m.get('contrib', 0)) + int(n))
        evento(s, g, s.c.s(1761, quien.p['nombre'], nombre_rango(s.c, g, rango_de(g, quien.p['id']) or 3), int(n)))
    _mundo_gremios(s).guardar(g)
    refrescar(s, g, False)


def donaciones(c):
    """guild_contrib: [{id, item, cant, fama}]."""
    import items as _items
    try:
        filas = [dict(r) for r in c.q('select id, item, cant, fama from gremio_donaciones order by id')]
    except Exception:
        return []
    for d in filas:
        i = _items.info(c, d['item']) or {}
        d['nombre'], d['icono'] = i.get('nombre', ''), i.get('icono', 0)
    return filas


def donar(s, lista):
    """C->S 0x4B {n x (id, unidades)}: cada unidad gasta cant del objeto y da fama de reputacion."""
    import items as _items
    g = de(s)
    if not g:
        return s.aviso(s.c.s(665), 'malo')
    tabla = {d['id']: d for d in donaciones(s.c)}
    total = 0
    for x in (lista or [])[:100]:
        d = tabla.get(int(x.get('id', 0)))
        u = int(x.get('n', 0))
        if not d or u <= 0:
            continue
        u = min(u, _items.cuantos(s.p, d['item']) // max(1, d['cant']))
        if u <= 0:
            continue
        _items.quitar(s.c, s.p, d['item'], u * d['cant'])
        total += u * d['fama']
    if not total:
        return s.aviso('You have nothing to donate.', 'malo')
    s.mandar(_items.vista(s.c, s.p))
    sumar_rep(s, g, total, s)


def puede_subir(s, que):
    """Condiciones 44 (reputacion), 45 (plata del jugador) y 46 (Magic Crystal x (nivel + 1))."""
    import items as _items
    g = de(s)
    if not g or g['nivel'] >= NIVEL_MAX:
        return False
    n = g['nivel']
    if que == 44:
        return g['rep'] >= _rep_para(s.c, n)
    if que == 45:
        return int(s.p.get('oro') or 0) >= ORO_NIVEL[min(n, len(ORO_NIVEL) - 1)]
    if que == 46:
        return _items.cuantos(s.p, CRISTAL) >= n + 1
    return False


def subir(s):
    """Accion 77 (las condiciones ya se miraron en el guion): gasta todo y sube (evento 20); +1 SP (h)."""
    import items as _items
    g = de(s)
    if not g or not all(puede_subir(s, k) for k in (44, 45, 46)):
        return False
    n = g['nivel']
    g['rep'] -= _rep_para(s.c, n)
    s.p['oro'] = int(s.p['oro']) - ORO_NIVEL[min(n, len(ORO_NIVEL) - 1)]
    _items.quitar(s.c, s.p, CRISTAL, n + 1)
    g['nivel'] = n + 1
    g['sp'] = int(g.get('sp', 0)) + 1
    _mundo_gremios(s).guardar(g)
    s.mandar(_items.vista(s.c, s.p))
    refrescar(s, g)
    return True


# ---------------------------------------------------------------- habilidades (pestana Skills, 51500)
# Columnas Community / Member / President: cada una de 5 habilidades de 2 niveles (id e id+1). Se suben con SP del
# gremio (C->S 47 sub 0x30, evento 26 skills[b] = c). Quien las sube y cuanto cuestan no lo dice el cliente: lo hace el
# presidente y cuesta 1 SP por nivel (h); el gremio gana 1 SP por nivel (h).
COLUMNAS = [[6011, 6013, 6015, 6017, 6019], [6027, 6029, 6031, 6033, 6035], [6043, 6045, 6047, 6049, 6051]]


def info_skills(c):
    out = {}
    for col in COLUMNAS:
        for base in col:
            for i in (base, base + 1):
                h = c.hechizo(i) or {}
                out[i] = {'nombre': h.get('nombre', ''), 'icono': h.get('icono') or 0, 'texto': h.get('descripcion') or ''}
    return out


def subir_skill(s, base):
    g = de(s)
    if not g:
        return s.aviso(s.c.s(665), 'malo')
    base = int(base)
    if not any(base in col for col in COLUMNAS) or rango_de(g, s.p['id']) != PRESIDENTE:
        return error(s, 100)
    nv = int(g['skills'].get(str(base), 0))
    import gremio_skills as _gsk
    req = _gsk.requisito(base)
    if req and not nv and int(g['skills'].get(str(req), 0)) < 1:     # "requires [...] I" (la anterior de la columna)
        nom = (s.c.hechizo(req) or {}).get('nombre', '')
        return s.aviso(f'Requires {nom}.', 'malo')
    if nv >= 2:
        return s.aviso('That guild skill is already at its highest level.', 'malo')
    if int(g.get('sp', 0)) < 1:
        return s.aviso('The guild has no skill points.', 'malo')
    g['sp'] = int(g['sp']) - 1
    g['skills'][str(base)] = nv + 1
    _mundo_gremios(s).guardar(g)
    refrescar(s, g, False)


def descuento_npc(s):
    """6033 / 6034 Misc. Expenses Subsidy: el multiplicador de precio en las tiendas (FUN_00561000: de 0,997 a 0,90
    segun el nivel del gremio) (h: interpolado entre los niveles 1 y 16; el II el doble que el I)."""
    g = de(s) if s.p else None
    nv = int(g['skills'].get('6033', 0)) if g else 0
    if not nv:
        return 1.0
    f = 0.003 + (0.05 - 0.003) * (g['nivel'] - 1) / (NIVEL_MAX - 1)
    return round(1 - f * nv, 4)


# ---------------------------------------------------------------- conexion y chat
def conectado(s, si):
    """Eventos 34 / 35 (2481 / 2482) a los demas, y la ultima conexion."""
    g = de(s)
    if not g:
        return
    m = g['miembros'].get(str(s.p['id']))
    if m:
        m['ultima'] = int(time.time())
        m['nivel'], m['clase'] = s.p.get('nivel', 1), s.p.get('clase', 0)
        _mundo_gremios(s).guardar(g)
    texto = s.c.s(2481 if si else 2482, s.p['nombre'])
    for o in en_linea(s, g):
        if o is not s:
            o.mandar({'t': 'chat', 'canal': 'gremio_sistema', 'texto': texto})
            o.mandar(miembros(o, g))
    if si:
        s.mandar(vista(s, g))
        s.mandar(miembros(s, g))


def chat(s, texto):
    """El canal de gremio (string 199 "[Guild]%s>%s")."""
    g = de(s)
    if not g:
        return s.aviso(s.c.s(665), 'malo')
    for o in en_linea(s, g):
        o.mandar({'t': 'chat', 'canal': 'gremio', 'de': s.p['nombre'], 'id': s.j.id if s.j else 0, 'texto': texto})
