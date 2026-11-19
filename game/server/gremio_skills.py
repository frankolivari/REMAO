"""Las habilidades pasivas del gremio (pestana Skills, 51500): lo que hacen mientras los miembros estan conectados.

Los numeros salen de las descripciones de los hechizos 6011..6036 (los "[Community]" y "[Member]"):
- 6011 / 6012 Experience Sharing I / II: cada 10, 30 y 60 minutos, conectados x 5 / 10 / 15 (II: 10 / 20 / 30) x el
  "member reward ratio" % de experiencia.
- 6015 / 6016 Guild Prestige I / II: +2 % / +5 % a la reputacion del gremio que se gana.
- 6019 / 6020 Skills and Experience I / II: cada hora, conectados x 30 / 50 de experiencia de habilidad.
- 6027 / 6028 Weight Sharing I / II: despues de una hora conectado, mas carga segun los conectados y el ratio; tope
  +2500 / +5000.
- 6031 / 6032 Group Insurance I / II: despues de una hora conectado, chance de no sufrir el castigo de la muerte segun
  la proporcion de miembros conectados.
- 6035 / 6036 Exclusive Benefits I / II: despues de dos horas conectado, botin +100 % por 30 / 60 minutos.
Lo que no dicen (REGLAS, h): el "member reward ratio" (gremio_reparto_pct), cuanta carga da cada conectado
(gremio_carga_por_miembro), cuanto de la proporcion cubre el seguro I / II (gremio_seguro_pct) y que los ciclos se
repiten (cada 2 h de conexion vuelve el botin). El sueldo (6029 / 6030, "salary slip") no esta: no se sabe que objeto es.
Las del presidente (6043..6052, columna President): el presidente las usa (doble clic en la ventana clasica, "Use" en la
moderna). Cada una tiene su gemela 6059..6068 (公式 31, 對象 自己) cuyo 動態參數1 es el buff que les llega a los miembros del
gremio "across the map" (6075..6084): Full Recovery (hp 61 / 108 cada 1 s por 31 s), Whole Life Blessing (+200 / +400 de
vida maxima, 300 s), Full Light Shield (escudo 吸收盾 1700 / 3000, 300 s, 後置時間 60 s), Automatic Resurrection
(死亡觸發 80 / 100 %: revive con 50 %, 90 / 120 s), All Assault (atk +150 / +200 y 直接傷害 +100 / +150, 300 s).
(h): 技能等限 es el nivel del presidente; no gastan MP; cada una se puede volver a usar cuando su buff termina (o pasa su
後置時間, lo que sea mas largo); "across the map" = los miembros conectados y vivos en el mismo mapa (la misma copia).
"""
import time

import gremio as _gremio

INTERVALOS = ((600, 5, 10), (1800, 10, 20), (3600, 15, 30))   # (cada s, I, II)
REGLAS = {'gremio_misterios': []}       # las magias que pueden ser misterios del gremio (las elige un GM en el CMS)


def _r(c, k, d):
    v = c.regla(k)
    return d if v is None else v


def _nv(g, base):
    return int((g.get('skills') or {}).get(str(base), 0))


def _estado(s):
    st = getattr(s, '_gsk', None)
    if st is None:
        ahora = time.time()
        st = s._gsk = {'desde': ahora, 'prox': {cada: ahora + cada for cada, _, _ in INTERVALOS},
                       'prox_hab': ahora + 3600, 'prox_botin': ahora + 7200, 'botin_hasta': 0}
    return st


def conectados(s, g):
    return max(1, len(_gremio.en_linea(s, g)))


def tick(s, ahora):
    """Cada ~30 s por jugador conectado."""
    if not s.p or not s.j:
        return
    g = _gremio.de(s)
    st = _estado(s)
    _mist_aplicar(s, g)                         # los misterios del gremio (o nada si no tiene)
    if not g:
        s.p.pop('_g_carga', None)
        return
    c = s.c
    n = conectados(s, g)
    ratio = float(_r(c, 'gremio_reparto_pct', 100)) / 100
    nv = _nv(g, 6011)
    for cada, uno, dos in INTERVALOS:
        if ahora >= st['prox'][cada]:
            st['prox'][cada] = ahora + cada
            if nv:
                exp = int(n * (dos if nv >= 2 else uno) * ratio)
                if exp > 0:
                    s.dar_exp(exp)
    if ahora >= st['prox_hab']:
        st['prox_hab'] = ahora + 3600
        nv = _nv(g, 6019)
        if nv:
            import habilidades as _hab
            dado = _hab.ganar_exp(c, s.p, n * (50 if nv >= 2 else 30))
            if dado:
                s.aviso(f'Guild skill: +{dado} skill experience.', 'sistema')
                s.habilidad_cambio()
    nv = _nv(g, 6027)
    if nv and ahora - st['desde'] >= 3600:
        tope = 5000 if nv >= 2 else 2500
        s.p['_g_carga'] = int(min(tope, n * float(_r(c, 'gremio_carga_por_miembro', 100)) * ratio * nv))
    else:
        s.p.pop('_g_carga', None)
    if ahora >= st['prox_botin']:
        st['prox_botin'] = ahora + 7200
        nv = _nv(g, 6035)
        if nv:
            st['botin_hasta'] = ahora + (3600 if nv >= 2 else 1800)
            s.aviso('Guild skill Exclusive Benefits: treasure drop rate +100%.', 'sistema')


def botin(s):
    """El factor de botin de Exclusive Benefits (2 mientras dura)."""
    st = getattr(s, '_gsk', None)
    return 2.0 if st and time.time() < st.get('botin_hasta', 0) else 1.0


def seguro(s):
    """Group Insurance: True si esta muerte no tiene castigo (durabilidad)."""
    import random
    g = _gremio.de(s) if s.p else None
    st = getattr(s, '_gsk', None)
    if not g or not st or time.time() - st['desde'] < 3600:
        return False
    nv = _nv(g, 6031)
    if not nv:
        return False
    prop = conectados(s, g) / max(1, len(g['miembros']))
    pct = (_r(s.c, 'gremio_seguro_pct', [50, 100]) or [50, 100])[min(nv, 2) - 1]
    return random.random() * 100 < prop * float(pct)


def prestigio(g, n):
    """Guild Prestige: la reputacion que se gana, +2 % / +5 %."""
    nv = _nv(g, 6015)
    if n > 0 and nv:
        return int(round(n * (1.05 if nv >= 2 else 1.02)))
    return n


def requisito(base):
    """La habilidad que hay que tener (nivel I) antes: la anterior de su columna ("requires ...")."""
    for col in _gremio.COLUMNAS:
        if base in col:
            i = col.index(base)
            return col[i - 1] if i else None
    return None


# ---------------------------------------------------------------- las del presidente
PRESI = (6043, 6045, 6047, 6049, 6051)


def buff_presi(c, hz):
    """6043..6052 -> la gemela 6059..6068 (公式 31) -> su 動態參數1 (el buff)."""
    gem = c.hechizo_datos(int(hz) + 16) or {}
    return int(gem.get('動態參數1') or 0)


def usar_presi(s, base):
    """c2s 'gremio_presi' {id: base}: el presidente lanza la habilidad a los miembros del mapa."""
    import character as _pj
    import habilidades as _hab
    c, p = s.c, s.p
    g = _gremio.de(s)
    try:
        base = int(base)
    except (TypeError, ValueError):
        return
    if not g or base not in PRESI or s.j is None:
        return
    if _gremio.rango_de(g, p['id']) != _gremio.PRESIDENTE:
        return s.aviso('Only the guild president can use this skill.', 'malo')
    nv = _nv(g, base)
    if not nv:
        return s.aviso('The guild has not learned that skill yet.', 'malo')
    hz = base + min(nv, 2) - 1
    d = c.hechizo_datos(hz) or {}
    if int(p.get('nivel') or 1) < _hab._n(d.get('技能等限')):
        return s.aviso(f"Level {_hab._n(d.get('技能等限'))} required.", 'malo')
    if s.j.muerto:
        return
    buff = buff_presi(c, hz)
    bd = c.hechizo_datos(buff) or {}
    if not bd:
        return
    cds = g.setdefault('presi_cd', {})
    ahora = time.time()
    if ahora < float(cds.get(str(base), 0)):
        falta = int(float(cds[str(base)]) - ahora)
        return s.aviso(f'That guild skill is still recovering ({falta // 60}:{falta % 60:02d}).', 'malo')
    cds[str(base)] = ahora + max(_hab._n(bd.get('持續時間')), _hab._n(bd.get('後置時間')) / 1000, 5)
    _gremio._mundo_gremios(s).guardar(g)
    mapa = s.j.mapa
    nombre = (c.hechizo(hz) or {}).get('nombre', '')
    efecto = _hab._n(bd.get('命中特效')) or (c.hechizo(buff) or {}).get('efecto') or 0
    n = 0
    for o in _gremio.en_linea(s, g):
        j = o.j
        if j is None or j.muerto or j.mapa is not mapa:
            continue
        _hab.poner_buff(c, o.p, buff, bd)
        j.recalcular()
        j.yo()
        o.mandar({'t': 'ficha', **_pj.ficha(c, o.p, j.d)})
        j._mandar_buffs()
        mapa.difundir({'t': 'efecto', 'id': j.id, 'src': s.j.id, 'efecto': efecto, 'hz': buff})
        if o is not s:
            o.aviso(f"{p['nombre']} used {nombre}.", 'sistema')
        n += 1
    s.aviso(f'{nombre}: {n} guild member{"s" if n != 1 else ""} blessed.', 'sistema')
    for o in _gremio.en_linea(s, g):
        o.mandar({'t': 'gremio_presi_cd', 'cd': {k: int(v) for k, v in cds.items() if float(v) > ahora}})


# ---------------------------------------------------------------- los objetos de I+D (puntos del gremio)
# Research And Development Orb (5421 / 6555, 使用公式 19 d1 0): "every 2 levels ... +1 point" (el cliente: (nivel+1)/2
# orbes, evento 29); Wash Some Crystals (5424 / 6558, 使用公式 20 d1 0, 使用目標 技能): baja un nivel y devuelve el punto;
# Reset Crystal (5425 / 6559, d1 1): todo a 0 y devuelve los puntos (evento 30). (h): solo el presidente; el orbe suma
# un punto a los SP (el cliente habilita subir con SP + orbes); no se baja una habilidad que otra de su columna necesita.
def _presi(s):
    g = _gremio.de(s)
    if not g:
        s.aviso(s.c.s(665), 'malo')
        return None
    if _gremio.rango_de(g, s.p['id']) != _gremio.PRESIDENTE:
        s.aviso('Only the guild president can use this.', 'malo')
        return None
    return g


def orbe(s):
    g = _presi(s)
    if not g:
        return False
    tope = (int(g['nivel']) + 1) // 2
    if int(g.get('orbes') or 0) >= tope:
        s.aviso(f"The guild can use one Research And Development Orb every 2 levels ({tope} at level {g['nivel']}).", 'malo')
        return False
    g['orbes'] = int(g.get('orbes') or 0) + 1
    g['sp'] = int(g.get('sp') or 0) + 1
    _gremio._mundo_gremios(s).guardar(g)
    _gremio.refrescar(s, g, False)
    s.aviso('The guild gains 1 research and development point.', 'sistema')
    return True


def reset(s):
    g = _presi(s)
    if not g:
        return False
    vuelta = sum(int(g['skills'].get(str(b), 0)) for col in _gremio.COLUMNAS for b in col)
    if not vuelta:
        s.aviso('The guild has not learned any skill yet.', 'malo')
        return False
    for col in _gremio.COLUMNAS:
        for b in col:
            g['skills'].pop(str(b), None)
    g['sp'] = int(g.get('sp') or 0) + vuelta
    _gremio._mundo_gremios(s).guardar(g)
    _gremio.refrescar(s, g, False)
    s.aviso(f'All guild skills are reset: {vuelta} research and development points refunded.', 'sistema')
    return True


def bajar(s, k, base):
    """c2s 'gremio_bajar' {k: el cristal, id: la habilidad}."""
    import items as _items
    c, p = s.c, s.p
    try:
        k, base = int(k), int(base)
    except (TypeError, ValueError):
        return
    x = p['bolsa'][k] if 0 <= k < len(p['bolsa']) else None
    it = c.item(x['item']) if x else None
    d = _items.datos(it) if it else {}
    if not it or d.get('使用公式') != '20' or str(d.get('動態資料1') or '0') != '0':
        return
    g = _presi(s)
    if not g or not any(base in col for col in _gremio.COLUMNAS):
        return
    nv = int(g['skills'].get(str(base), 0))
    if not nv:
        return s.aviso('That guild skill has not been learned.', 'malo')
    if nv == 1:
        dep = next((b for col in _gremio.COLUMNAS for b in col if requisito(b) == base and int(g['skills'].get(str(b), 0))), None)
        if dep:
            return s.aviso(f"{(c.hechizo(dep) or {}).get('nombre', 'Another skill')} needs it: lower that one first.", 'malo')
    g['skills'][str(base)] = nv - 1
    if not g['skills'][str(base)]:
        del g['skills'][str(base)]
    g['sp'] = int(g.get('sp') or 0) + 1
    x['cant'] -= 1
    if x['cant'] <= 0:
        p['bolsa'][k] = None
    _gremio._mundo_gremios(s).guardar(g)
    _gremio.refrescar(s, g, False)
    s.mandar(_items.vista(c, p))
    s.aviso(f"{(c.hechizo(base + nv - 1) or {}).get('nombre', '')} lowered: 1 point refunded.", 'sistema')


# ---------------------------------------------------------------- los misterios del gremio (57900; docs/re/notas_gremio_misterios.md)
# El cliente solo muestra los ids que manda el servidor (skills[30..37] puestos, [40..79] la lista de 57900) y manda
# C->S 47 sub 0x3c [ranura][magia]. Que magias son no esta en ningun archivo: la lista la arma un GM en el CMS (regla
# gremio_misterios, vacia al empezar). Las casillas se abren con "Guild secrets: Level N Slot" (6831..6838, 使用公式 24,
# d1 3, d2 = casilla: 2400) y se vacian con el Remove Crystal 6830 (使用公式 25, d1 2). (h): solo el presidente; lo que
# hacen es la parte pasiva del hechizo (como una pasiva propia) para todos los miembros.
MIST_N = 8


def _mist(g):
    m = g.setdefault('mist', [0] * MIST_N)
    a = g.setdefault('mist_abierta', [False] * MIST_N)
    return m, a


def mist_lista(c):
    out = []
    for hz in c.regla('gremio_misterios') or []:
        h = c.hechizo(_n_int(hz)) or {}
        if h:
            out.append({'hz': int(hz), 'nombre': h.get('nombre', ''), 'icono': h.get('icono') or 0, 'texto': h.get('descripcion') or ''})
    return out


def _n_int(v):
    try:
        return int(v)
    except (TypeError, ValueError):
        return 0


def mist_vista(c, g):
    m, a = _mist(g)
    return {'misterios': [({'hz': hz, 'nombre': (c.hechizo(hz) or {}).get('nombre', ''), 'icono': (c.hechizo(hz) or {}).get('icono') or 0,
                            'texto': (c.hechizo(hz) or {}).get('descripcion') or ''} if hz else None) for hz in m],
            'mist_abiertas': list(a), 'mist_lista': mist_lista(c)}


def _mist_cambio(s, g):
    _gremio._mundo_gremios(s).guardar(g)
    _gremio.refrescar(s, g, False)
    for o in _gremio.en_linea(s, g):
        _mist_aplicar(o, g)


def _mist_aplicar(o, g):
    """Lo que suman los misterios del gremio al miembro (habilidades.mods lee p['_g_mist'])."""
    nuevos = [hz for hz in _mist(g)[0] if hz] if g else []
    if o.p.get('_g_mist', []) != nuevos:
        if nuevos:
            o.p['_g_mist'] = nuevos
        else:
            o.p.pop('_g_mist', None)
        if o.j is not None:
            o.j.recalcular()
            o.j.yo()


def mist_abrir(s, k, x, slot):
    """Guild secrets: Level N Slot (d2 = casilla)."""
    import items as _items
    g = _presi(s)
    if not g:
        return False
    m, a = _mist(g)
    if not 0 <= slot < MIST_N:
        return False
    if a[slot]:
        s.aviso('That guild Mystery slot is already open.', 'malo')
        return False
    a[slot] = True
    x['cant'] -= 1
    if x['cant'] <= 0:
        s.p['bolsa'][k] = None
    s.mandar(_items.vista(s.c, s.p))
    texto = s.c.s(2400, defecto='The guild mystery slot has been opened.')
    for o in _gremio.en_linea(s, g):
        o.mandar({'t': 'chat', 'canal': 'gremio_sistema', 'texto': texto})
    _mist_cambio(s, g)
    return True


def mist_poner(s, slot, hz):
    """C->S 47 sub 0x3c [ranura][magia]: solo una de la lista del CMS, en una casilla abierta y vacia."""
    g = _presi(s)
    if not g:
        return
    m, a = _mist(g)
    slot, hz = _n_int(slot), _n_int(hz)
    if not 0 <= slot < MIST_N or not a[slot]:
        return s.aviso('Open that guild Mystery slot first.', 'malo')
    if hz not in [x['hz'] for x in mist_lista(s.c)]:
        return s.aviso('That skill cannot be a guild Mystery.', 'malo')
    if m[slot]:
        return s.aviso('That slot is taken: empty it with a Remove Crystal first.', 'malo')
    if hz in m:
        return s.aviso('The guild already has that Mystery.', 'malo')
    m[slot] = hz
    _mist_cambio(s, g)


def mist_quitar(s, k, slot):
    """Remove Crystal 6830 (使用公式 25, d1 2) sobre una casilla."""
    import items as _items
    c, p = s.c, s.p
    k, slot = _n_int(k), _n_int(slot)
    x = p['bolsa'][k] if 0 <= k < len(p['bolsa']) else None
    it = c.item(x['item']) if x else None
    d = _items.datos(it) if it else {}
    if not it or d.get('使用公式') != '25' or str(d.get('動態資料1')) != '2':
        return
    g = _presi(s)
    if not g:
        return
    m, a = _mist(g)
    if not 0 <= slot < MIST_N or not m[slot]:
        return s.aviso('That guild Mystery slot is empty.', 'malo')
    m[slot] = 0
    x['cant'] -= 1
    if x['cant'] <= 0:
        p['bolsa'][k] = None
    s.mandar(_items.vista(c, p))
    _mist_cambio(s, g)


import content as _contenido
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)
