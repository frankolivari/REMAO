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
Las del presidente (6043..6052) son hechizos de formula 31 con parametros que no se entienden todavia.
"""
import time

import gremio as _gremio

INTERVALOS = ((600, 5, 10), (1800, 10, 20), (3600, 15, 30))   # (cada s, I, II)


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
