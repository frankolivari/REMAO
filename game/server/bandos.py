"""Los NPC que pelean en los campos de batalla y de que lado estan.

En la data los soldados, guardias y torres de los campos de batalla son NPC de npc.xml (no monstruos) con la misma
fila que monster.xml (hp, atk_avg, accuracy, 攻擊法術1...): los guardias de las puertas del Holy Battlefield (2012-2021,
generadores 91-96 de la legion 1 y 41-46 de la 2) y en el asedio los de faction 城戰防守方 / 城戰進攻方 (101 / 102 en
sheet1.xml). Aca salen como monstruos con un bando: no atacan a los de su lado y los de su lado no les pegan.
(h) Los NPC con dialogo, los 機甲 (montables) y los que no tienen vida no pelean; los soldados no pelean entre ellos.
"""
import rojoblanco as _rb

GUARDIAS_RB = {**{90 + n: 1 for n in range(1, 7)}, **{40 + n: 2 for n in range(1, 7)}}
FACCION = {'城戰防守方': 3, '城戰進攻方': 4}
ASEDIO = set(range(66, 78))
NO_PELEAN = set(range(2946, 2952))          # los mechas (機甲物件): se montan, no son soldados


def de_spawn(mapa, s):
    """El bando de un generador de NPC si es un soldado del campo de batalla, o None."""
    if s.get('tipo') != 'npc' or s.get('origen') != 'mpc:gen' or int(s.get('ref') or 0) in NO_PELEAN:
        return None
    d = s.get('datos') or {}
    if d.get('entrada'):
        return None
    c = mapa.mundo.c
    if mapa.id in (_rb.MAPA, 447, 448):
        return GUARDIAS_RB.get(d.get('grupo'))
    if mapa.id in ASEDIO:
        m = c.monstruo_npc(s['ref'])
        if not m or m['hp'] <= 1:
            return None
        return FACCION.get(m.get('faccion'))
    if mapa.id == 154:                       # el DotA: los neutrales de la selva (怪物陣營) pelean contra los dos
        m = c.monstruo_npc(s['ref'])
        return 0 if m and m['hp'] > 1 else None
    return None


_cache = {}


def como_monstruo(s, bando):
    """El mismo generador como uno de monstruo (con su grupo, cantidad y tiempo), el NPC hecho monstruo."""
    k = (s.get('id'), bando)
    if k not in _cache:
        _cache[k] = dict(s, tipo='monstruo', npc=True, bando=bando)
    return _cache[k]


def lado_jugador(j):
    """El lado del jugador en el campo donde esta: 1 / 2 (Holy Battlefield), 3 / 4 / 999 (asedio) o None."""
    if j.mapa.id == _rb.MAPA:
        return _rb.bando(j)
    if j.mapa.id in ASEDIO:
        import asedio as _as
        return _as.lado(j.sesion, j.mapa.id) if _as.es_mapa(j.mapa.id) else None
    if getattr(j.mapa, 'dota', None) is not None:
        import dota as _dota
        return _dota.equipo_de(j)
    return None


def aliados(mo, j):
    """El soldado mo y el jugador j son del mismo lado (o j mira: espectador 0)."""
    b = getattr(mo, 'bando', None)
    if b is None:
        return False
    lj = lado_jugador(j)
    return lj is None or lj == 0 or lj == b


def cuantos(mapa, s):
    """Cuantos saca el generador: los guardias de las puertas del Holy Battlefield, uno por lado (40010: "two guards,
    one on each side"); los demas, la cantidad del generador."""
    if mapa.id in (_rb.MAPA, 447, 448):
        return 1
    return max(1, s.get('cantidad') or 1)
