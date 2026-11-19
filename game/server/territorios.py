"""Los territorios de gremio (領地). Ver docs/re/notas_territorios.md.

Del cliente (bao.dat 7.7.8.4):
  - un territorio es uno de los 160 mapas de etapa con 領地最低積分 (minscore) != 0; 所屬主城 (belongto) es su ciudad;
  - lo que muestra: el dueno de cada uno (S->C 0x140), el top 3 de puntos por mapa (0x13F), los puntos del gremio propio
    (0x141), "To Capture: minscore" (2543) y "To Maintain: 維持獎勵" (2545); "Terras %d / 3" en la ventana del gremio;
  - renunciar: 629 -> 57800 -> C->S 0x43 evento 33 [mapa] (2499 "Abandoned territory [%s]." al gremio);
  - evento 32 (2531 "%s in [%s]: Added %d territory points!") y 14 (1756 "Territory-%s has been abandoned.");
  - el descuento en las tiendas de NPC dentro de un territorio propio: x0,90 el presidente, x0,95 el resto (0x561000);
  - msg 5449: el gremio ocupa territorios desde el nivel 5; el tutorial: "la reputacion del gremio sube mucho y los
    miembros que pelean en la mazmorra ganan mas EXP y mas botin", "con varios territorios el premio sube en cadena".
Lo que decidia el servidor y no se conoce (todo (h), en REGLAS):
  - los puntos: al terminar una etapa de un territorio, cada miembro de un gremio que estaba adentro suma su puntaje de
    la etapa (etapas.puntaje) x terr_pts_factor a su gremio en ese mapa;
  - la liquidacion semanal (terr_liquidar: dia y hora): en cada mapa, el gremio con mas puntos que llega al minimo
    (To Capture) lo ocupa, si tiene menos de terr_max; si nadie llega, el dueno lo conserva si junto el minimo para
    mantenerlo (To Maintain); si no, queda libre. Despues los puntos vuelven a 0;
  - el premio: en un territorio propio, EXP y botin + terr_bono_pct % por cada territorio que tenga el gremio, y la
    reputacion del gremio + terr_rep_dia por territorio cada dia.
"""
import json
import time

import gremio as _gremio

REGLAS = {
    'terr_nivel_gremio': 5,          # msg 5449
    'terr_max': 3,                   # "Terras %d / 3"
    'terr_pts_factor': 1.0,          # (h) puntos de territorio = puntaje de la etapa x esto
    'terr_liquidar': [1, 0],         # (h) lunes a las 00:00 (dia 0 = domingo)
    'terr_bono_pct': 5,              # (h) + % de EXP y botin en un territorio propio, por territorio del gremio
    'terr_rep_dia': 100,             # (h) reputacion por territorio y por dia
    'terr_descuento': [0.90, 0.95],  # 0x561000: presidente / el resto
}
ESQUEMA = """
create table if not exists territorios(mapa integer primary key, dueno integer default 0, puntos text default '{}',
    desde integer default 0);
create table if not exists territorios_estado(clave text primary key, valor text);
"""


def _r(c, k):
    v = c.regla(k)
    return REGLAS[k] if v is None else v


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def mapas(c):
    """{mapa: {minimo, mantener, ciudad}} de los territorios (minscore != 0; 188 Hall of Valor sin 所屬主城 no cuenta)."""
    def f():
        out = {}
        for r in c.q('select id from mapas'):
            d = c.datos_mapa(r['id'])
            mn, ciudad = _n(d.get('領地最低積分')), _n(d.get('所屬主城'))
            if mn and ciudad:
                out[int(r['id'])] = {'minimo': mn, 'mantener': _n(d.get('維持獎勵')), 'ciudad': ciudad}
        return out
    return c._c(('territorios',), f)


class Territorios:
    """Dueno y puntos de cada mapa, en saves.db."""

    def __init__(self, pt):
        self.pt = pt
        with pt._lock:
            pt._db.executescript(ESQUEMA)
        self.t = {}
        for mapa, dueno, puntos, desde in pt._q('select mapa, dueno, puntos, desde from territorios'):
            self.t[int(mapa)] = {'dueno': int(dueno or 0), 'puntos': {int(k): int(v) for k, v in json.loads(puntos or '{}').items()},
                                 'desde': int(desde or 0)}
        fila = pt._q("select valor from territorios_estado where clave='ultima'")
        self.ultima = int(fila[0][0]) if fila else 0

    def de(self, mapa):
        return self.t.setdefault(int(mapa), {'dueno': 0, 'puntos': {}, 'desde': 0})

    def guardar(self, mapa):
        x = self.de(mapa)
        self.pt._q('insert or replace into territorios(mapa, dueno, puntos, desde) values (?,?,?,?)',
                   (int(mapa), x['dueno'], json.dumps(x['puntos']), x['desde']))

    def marcar(self, t):
        self.ultima = int(t)
        self.pt._q("insert or replace into territorios_estado(clave, valor) values ('ultima', ?)", (str(self.ultima),))

    def de_gremio(self, gid):
        return [m for m, x in self.t.items() if x['dueno'] == int(gid)]


def de_mundo(mundo):
    if getattr(mundo, 'territorios', None) is None:
        mundo.territorios = Territorios(mundo.partidas)
    return mundo.territorios


def _gremios(mundo):
    if getattr(mundo, 'gremios', None) is None:
        mundo.gremios = _gremio.Gremios(mundo.partidas)
    return mundo.gremios


# ---------------------------------------------------------------- puntos
def sumar(mundo, mapa, filas, jugadores):
    """Al terminar una etapa (etapas.terminar): cada miembro de un gremio (nivel >= terr_nivel_gremio) suma su
    puntaje x terr_pts_factor a su gremio en ese mapa (evento 32, 2531 al gremio)."""
    c = mundo.c
    if int(mapa) not in mapas(c):
        return
    ts, gs = de_mundo(mundo), _gremios(mundo)
    x = ts.de(mapa)
    nombre = (c.mapa(mapa) or {}).get('nombre', '')
    cambio = False
    for j in jugadores:
        s = j.sesion
        g = _gremio.de(s) if s is not None and s.p else None
        if not g or int(g.get('nivel') or 1) < _r(c, 'terr_nivel_gremio'):
            continue
        fila = next((f for f in filas if f['nombre'] == j.nombre), None)
        n = int((fila or {}).get('puntaje', 0) * float(_r(c, 'terr_pts_factor')))
        if n <= 0:
            continue
        x['puntos'][g['id']] = x['puntos'].get(g['id'], 0) + n
        cambio = True
        texto = c.s(2531, j.nombre, nombre, n, defecto=f'{j.nombre} in [{nombre}]: Added {n} territory points!')
        for o in _gremio.en_linea(s, g):
            o.mandar({'t': 'chat', 'canal': 'gremio_sistema', 'texto': texto})
    if cambio:
        ts.guardar(mapa)


# ---------------------------------------------------------------- la liquidacion semanal
def proxima(c, ahora=None):
    """La proxima liquidacion (epoch) segun terr_liquidar [dia, hora]."""
    dia, hora = (_r(c, 'terr_liquidar') or [1, 0])[:2]
    ahora = ahora or time.time()
    lt = time.localtime(ahora)
    hoy = time.mktime(lt[:3] + (int(hora), 0, 0) + lt[6:8] + (-1,))
    delta = (int(dia) - (lt.tm_wday + 1) % 7) % 7
    t = hoy + delta * 86400
    return t if t > ahora else t + 7 * 86400


def liquidar(mundo, avisar=True):
    """Ocupa / conserva / libera cada territorio y vuelve los puntos a 0. Devuelve los cambios [(mapa, antes, despues)]."""
    c = mundo.c
    ts, gs = de_mundo(mundo), _gremios(mundo)
    tope = _r(c, 'terr_max')
    cambios = []
    tiene = {}
    for m, x in ts.t.items():
        if x['dueno']:
            tiene[x['dueno']] = tiene.get(x['dueno'], 0) + 1
    for mapa, info in sorted(mapas(c).items()):
        x = ts.de(mapa)
        antes = x['dueno']
        if antes and antes not in gs.g:
            antes = x['dueno'] = 0
        cand = sorted(((p, gid) for gid, p in x['puntos'].items() if p >= info['minimo'] and gid in gs.g
                       and int(gs.g[gid].get('nivel') or 1) >= _r(c, 'terr_nivel_gremio')), reverse=True)
        nuevo = antes
        for p, gid in cand:
            if gid == antes or tiene.get(gid, 0) < tope:
                nuevo = gid
                break
        if nuevo == antes and antes and x['puntos'].get(antes, 0) < info['mantener']:
            nuevo = 0                                  # no junto lo minimo para mantenerlo
        if nuevo != antes:
            if antes:
                tiene[antes] = tiene.get(antes, 1) - 1
            if nuevo:
                tiene[nuevo] = tiene.get(nuevo, 0) + 1
            x['dueno'], x['desde'] = nuevo, int(time.time())
            cambios.append((mapa, antes, nuevo))
        x['puntos'] = {}
        ts.guardar(mapa)
    ts.marcar(time.time())
    if avisar:
        for mapa, antes, nuevo in cambios:
            nombre = (c.mapa(mapa) or {}).get('nombre', '')
            if nuevo:
                texto = c.s(2456, gs.g[nuevo]['nombre'], nombre, defecto=f"[{gs.g[nuevo]['nombre']}] occupied the territory [{nombre}].")
            else:
                texto = c.s(1756, nombre, defecto=f'Territory-{nombre} has been abandoned.')
            for j in mundo.jugadores():
                j.mandar({'t': 'chat', 'canal': 'sistema', 'texto': texto})
    return cambios


def instalar(mundo):
    """Cada minuto: la liquidacion si toco y el premio diario de reputacion."""
    import logging
    log = logging.getLogger('territorios')

    def mirar():
        try:
            c = mundo.c
            ts = de_mundo(mundo)
            ahora = time.time()
            if ts.ultima and ahora >= proxima(c, ts.ultima):
                liquidar(mundo)
            elif not ts.ultima:
                ts.marcar(ahora)
            _rep_diaria(mundo, ahora)
        except Exception:
            log.exception('territorios')
        finally:
            mundo.programar(60, mirar)
    mundo.programar(5, mirar)


def _rep_diaria(mundo, ahora):
    c = mundo.c
    ts, gs = de_mundo(mundo), _gremios(mundo)
    hoy = time.strftime('%Y-%m-%d', time.localtime(ahora))
    fila = ts.pt._q("select valor from territorios_estado where clave='rep'")
    if fila and fila[0][0] == hoy:
        return
    ts.pt._q("insert or replace into territorios_estado(clave, valor) values ('rep', ?)", (hoy,))
    n = int(_r(c, 'terr_rep_dia') or 0)
    if not fila or not n:
        return                                         # el primer dia solo se anota
    for gid, g in gs.g.items():
        k = len(ts.de_gremio(gid))
        if k:
            g['rep'] = int(g.get('rep') or 0) + n * k
            gs.guardar(g)


# ---------------------------------------------------------------- lo que usa el juego
def dueno(mundo, mapa):
    x = de_mundo(mundo).t.get(int(mapa))
    return x['dueno'] if x else 0


def bono(s, mapa):
    """El factor de EXP y botin para un miembro en un territorio de su gremio (1.0 si no)."""
    if s is None or not s.p or int(mapa) not in mapas(s.c):
        return 1.0
    g = _gremio.de(s)
    if not g or dueno(s.mundo, mapa) != g['id']:
        return 1.0
    k = len(de_mundo(s.mundo).de_gremio(g['id']))
    return 1 + float(_r(s.c, 'terr_bono_pct')) * k / 100


def descuento(s):
    """0x561000: en un territorio propio, x0,90 el presidente y x0,95 el resto (1.0 si no)."""
    if s is None or s.j is None:
        return 1.0
    g = _gremio.de(s)
    if not g or dueno(s.mundo, s.j.mapa.id) != g['id']:
        return 1.0
    pres, resto = (_r(s.c, 'terr_descuento') or [0.9, 0.95])[:2]
    return float(pres if _gremio.rango_de(g, s.p['id']) == _gremio.PRESIDENTE else resto)


def al_entrar(s, mapa):
    """2766 "Entering territory of %s." al entrar a un territorio con dueno."""
    gid = dueno(s.mundo, mapa)
    g = _gremios(s.mundo).g.get(gid) if gid else None
    if g:
        s.aviso(s.c.s(2766, g['nombre'], defecto=f"Entering territory of {g['nombre']}."), 'sistema')


def renunciar(s, mapa):
    """Evento 33 GIVEUP_OCCUPY [mapa] (629 / 57800): solo con el permiso DISMISS (el presidente)."""
    c = s.c
    g = _gremio.de(s)
    try:
        mapa = int(mapa)
    except (TypeError, ValueError):
        return
    if not g:
        return s.aviso(c.s(665), 'malo')
    if not _gremio.puede(g, s.p['id'], _gremio.DISMISS):
        return _gremio.error(s, 100)
    ts = de_mundo(s.mundo)
    x = ts.t.get(mapa)
    if not x or x['dueno'] != g['id']:
        return s.aviso('That map is not one of your territories.', 'malo')
    x['dueno'], x['desde'] = 0, int(time.time())
    ts.guardar(mapa)
    nombre = (c.mapa(mapa) or {}).get('nombre', '')
    texto = c.s(2499, nombre, defecto=f'Abandoned territory [{nombre}].')
    for o in _gremio.en_linea(s, g):
        o.mandar({'t': 'chat', 'canal': 'gremio_sistema', 'texto': texto})
    for j in s.mundo.jugadores():
        j.mandar({'t': 'chat', 'canal': 'sistema', 'texto': c.s(2498, g['nombre'], nombre,
                                                              defecto=f"[{g['nombre']}] gave up territory [{nombre}].")})
    mandar(s)


def _logo(g):
    return int(g.get('logo') or 0) or f"{g['id']}:{g.get('logo_v', 0)}"


def vista(s):
    """S->C 0x13F / 0x140 / 0x141 juntos: cada territorio con su ciudad, dueno, top 3, mis puntos y los minimos."""
    c = s.c
    ts, gs = de_mundo(s.mundo), _gremios(s.mundo)
    g = _gremio.de(s) if s.p else None
    out = []
    for mapa, info in sorted(mapas(c).items(), key=lambda kv: (kv[1]['ciudad'], kv[1]['minimo'])):
        x = ts.de(mapa)
        d = gs.g.get(x['dueno']) if x['dueno'] else None
        top = sorted(((p, gid) for gid, p in x['puntos'].items() if gid in gs.g), reverse=True)[:3]
        out.append({'mapa': mapa, 'nombre': (c.mapa(mapa) or {}).get('nombre', ''), 'ciudad': info['ciudad'],
                    'ciudad_nombre': (c.mapa(info['ciudad']) or {}).get('nombre', ''),
                    'minimo': info['minimo'], 'mantener': info['mantener'],
                    'dueno': {'id': d['id'], 'nombre': d['nombre'], 'logo': _logo(d)} if d else None,
                    'top': [{'id': gid, 'nombre': gs.g[gid]['nombre'], 'logo': _logo(gs.g[gid]), 'pts': p} for p, gid in top],
                    'mios': x['puntos'].get(g['id'], 0) if g else 0})
    return {'t': 'territorios', 'lista': out, 'prox': int(proxima(c)), 'max': _r(c, 'terr_max'),
            'nivel': _r(c, 'terr_nivel_gremio'), 'mios': len(ts.de_gremio(g['id'])) if g else 0,
            'bono_pct': _r(c, 'terr_bono_pct')}


def mandar(s):
    s.mandar(vista(s))


import content as _contenido
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)
