"""Auditoria de todos los mapas y etapas, sin servidor (en el mismo proceso).

Por mapa: que cargue la grilla, que los portales lleven a un mapa y un punto que
existen y se pueden pisar, y que desde la entrada se llegue a los monstruos (con
las columnas de luz abiertas). Por etapa (關卡 / BOSS關卡 con 動態空間): tiempo base,
副本入口 y su TAG, 下一關1, el evento que termina la corrida (SHOW_SCORE_BOARD) y que
cada columna tenga el evento que la apaga. Tambien los destinos de mapselect.xml.

    python3 game/tests/auditar_mapas.py            # desde la raiz de REMAO
    python3 game/tests/auditar_mapas.py 2 3 4      # solo esos mapas
Escribe el detalle en game/tests/auditoria_mapas.json y un resumen por pantalla.
"""
import collections
import json
import logging
import pathlib
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'game' / 'server'))
logging.disable(logging.WARNING)
import mao  # noqa: E402,F401  deja `assets` apuntado al cliente de MAO
import content  # noqa: E402
import etapas  # noqa: E402
import world  # noqa: E402

c = content.Contenido()
mundo = world.Mundo(c, None)


def saltos(mapa):
    """{casilla: [destinos]} de lo que te lleva a otro lugar del mismo mapa: portales al
    mismo mapa y objetos con evento CHANGE_MAP (3) [este mapa, TAG] o GOTO_TAG (53) [TAG]."""
    out = {}
    for p in mapa.portales:
        if p['destino'] == mapa.id:
            out.setdefault((p['x'], p['y']), []).extend(c.punto(mapa.id, p['punto'] or 1))
    ev = c.eventos(mapa.id)
    for o in mapa.objetos_ev:
        e = ev.ev.get(o['evento']) if ev else None
        for _t, _o, _c, accs in (e or {}).get('disparadores', []):
            for cod, a in accs:
                dest = (c.punto(mapa.id, a[1]) if cod == 3 and a and a[0] in (0, mapa.id) and len(a) > 1
                        else c.punto(mapa.id, a[0]) if cod == 53 and a else [])     # CHANGE_MAP / GOTO_TAG
                if dest:
                    for i in (-1, 0, 1):
                        for j in (-1, 0, 1):
                            out.setdefault((o['x'] + i, o['y'] + j), []).extend(dest)
    return out


def alcanzables(mapa, desde, limite=400000):
    """Las casillas a las que se llega caminando desde `desde` (8 vecinos), sin las columnas,
    con los saltos dentro del mapa."""
    tapadas, mapa.bloqueadas = mapa.bloqueadas, set()
    sal = saltos(mapa)
    try:
        x0, y0 = desde
        if not mapa.libre(x0, y0):
            x0, y0 = mapa.libre_cerca(x0, y0, 6)
        vistos = {(x0, y0)}
        pila = [(x0, y0)]
        while pila and len(vistos) < limite:
            x, y = pila.pop()
            for q in sal.get((x, y), ()):
                q = tuple(q) if mapa.libre(*q) else mapa.libre_cerca(q[0], q[1], 4)
                if q not in vistos:
                    vistos.add(q)
                    pila.append(q)
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q not in vistos and mapa.libre(*q) and (not (dx and dy) or mapa.libre(x + dx, y) or mapa.libre(x, y + dy)):
                        vistos.add(q)
                        pila.append(q)
        return vistos
    finally:
        mapa.bloqueadas = tapadas


def cerca_de(vistos, x, y, r):
    return any((x + i, y + j) in vistos for i in range(-r, r + 1) for j in range(-r, r + 1))


def auditar(mid):
    info = c.mapa(mid) or {}
    r = {'id': mid, 'nombre': info.get('nombre'), 'tipo': info.get('tipo'), 'problemas': [], 'avisos': []}
    P, A = r['problemas'].append, r['avisos'].append
    est_ = etapas.es_etapa(c, mid)
    try:
        mapa = world.Mapa(mundo, mid)
    except Exception as e:
        P(f'no carga: {e!r}')
        return r
    if mapa.paso is None:
        (A if not est_ or (info.get('nombre') or '').lower().startswith('test') else P)('sin grilla de paso (el .mpc no esta en este cliente)')
        return r
    # portales
    for p in mapa.portales:
        dm = c.mapa(p['destino'])
        if not dm:
            P(f"portal ({p['x']},{p['y']}) -> mapa {p['destino']} que no existe")
            continue
        pts = c.punto(p['destino'], p['punto']) if p.get('punto') else None
        if p.get('punto') and not pts:
            A(f"portal ({p['x']},{p['y']}) -> {p['destino']} TAG {p['punto']} sin punto (usa el 1)")
    # entrada
    est = etapas.es_etapa(c, mid)
    r['etapa'] = est
    if est:
        ex, ey = etapas.entrada(c, mid)
    else:
        pt = c.punto(mid, 1) or c.punto(mid, 2)
        ex, ey = pt[0] if pt else (None, None)
        if ex is None and mapa.portales:
            ex, ey = mapa.portales[0]['x'], mapa.portales[0]['y']
    if ex is None:
        A('sin punto de entrada (TAG 1/2, portal)')
        return r
    r['entrada'] = (ex, ey)
    if (ex, ey) in mapa.bloqueadas:
        A(f'la entrada {ex, ey} cae en una barrera cerrada (se aparece al lado)')
    vistos = alcanzables(mapa, (int(ex), int(ey)))
    r['casillas'] = len(vistos)
    mons = [e for e in mapa.ents.values() if isinstance(e, world.Monstruo)]
    lejos = [e for e in mons if not cerca_de(vistos, int(e.x), int(e.y), max(1, min(12, e.m['rango_atk'] or 1)) + 1)]
    r['monstruos'] = len(mons)
    if lejos:
        grupos = collections.Counter(((e.s.get('datos') or {}).get('grupo'), e.m['nombre']) for e in lejos)
        (P if est else A)(f'{len(lejos)}/{len(mons)} monstruos fuera de alcance desde la entrada: {dict(grupos)}')
    if not est:
        return r
    # la etapa
    d = etapas.datos(c, mid)
    if not etapas._n(d.get('副本基本時間')):
        A('sin 副本基本時間')
    ent = etapas._n(d.get('副本入口'))
    if not c.mapa(ent):
        P(f'副本入口 {ent} no existe')
    elif d.get('副本入口tag') and not c.punto(ent, etapas._n(d.get('副本入口tag'))):
        A(f"副本入口 {ent} sin el TAG {d.get('副本入口tag')}")
    sig = etapas._n(d.get('下一關1'))
    if sig and not c.mapa(sig):
        P(f'下一關1 {sig} no existe')
    jefes = etapas.eventos_jefe(c, mid)
    r['eventos_jefe'] = sorted(jefes)
    reyes = etapas.reyes(c, mid)
    r['reyes'] = sorted({(c.monstruo(s['ref']) or {}).get('nombre') for s in reyes})
    if not jefes and not reyes:
        P('sin SHOW_SCORE_BOARD (68) ni 王 en los generadores fijos: la corrida no termina')
    elif not jefes:
        lejos_rey = [s for s in reyes if not cerca_de(vistos, int(s['x']), int(s['y']), 4)]
        if lejos_rey:
            P(f"termina con el ultimo 王 pero no se llega a {[(c.monstruo(s['ref']) or {}).get('nombre') for s in lejos_rey]}")
    else:
        con_jefe = [e for e in mons if (e.s.get('datos') or {}).get('evento') in jefes]
        por_ev = [s for s in c.spawns(mid) if (s.get('datos') or {}).get('por_evento') and (s.get('datos') or {}).get('evento') in jefes]
        r['jefes'] = sorted({e.m['nombre'] for e in con_jefe} | {(c.monstruo(s['ref']) or {}).get('nombre') for s in por_ev})
        if not con_jefe and not por_ev:
            P(f'ningun monstruo dispara los eventos de fin {sorted(jefes)}')
    cambia = etapas.tags_cambiados(c, mid)
    r['barreras'] = sorted(mapa.barreras)
    todos = etapas.cambios(c, mid)
    con_evento = {(o['x'], o['y']) for o in mapa.objetos_ev}
    pos_tag = {}
    for _s, _nm, x, y, t in etapas.objetos_tag(c, mid):
        pos_tag.setdefault(t, []).append((x, y))
    for tag in mapa.barreras:
        if all(q in con_evento for q in pos_tag.get(tag, [])):
            continue                     # pisos / cristales con evento: se tocan (碰撞) y hacen algo
        if not any(not etapas.bloquea(o) for o in todos.get(tag, ())):
            P(f'la barrera {tag} no tiene evento que la abra')
    for tag, o in cambia.items():
        if o == etapas.NULLSHP and tag not in mapa.barreras and not any(t == tag for *_x, t in etapas.objetos_tag(c, mid)):
            A(f'un evento apaga el TAG {tag} pero no hay objeto con ese TAG')
    if d.get('進入需求物品') and not c.item(etapas._n(d.get('進入需求物品'))):
        P(f"la llave {d.get('進入需求物品')} no existe en item.xml")
    return r


def main():
    ids = [int(a) for a in sys.argv[1:]] or [m['id'] for m in c.q('select id from mapas order by id')]
    salida = []
    for mid in ids:
        r = auditar(mid)
        salida.append(r)
        if r['problemas']:
            print(f"{mid:4} {r['nombre']} [{r['tipo']}]")
            for p in r['problemas']:
                print('       -', p)
    # mapselect
    for ms in c.q('select id, destinos from mapselect'):
        for k, d in enumerate(json.loads(ms['destinos'])):
            if not c.mapa(d['mapa']):
                print(f"mapselect {ms['id']} #{k}: mapa {d['mapa']} no existe")
    n_et = sum(1 for r in salida if r.get('etapa'))
    malos = [r for r in salida if r['problemas']]
    print(f"\n{len(salida)} mapas ({n_et} etapas): {len(malos)} con problemas, "
          f"{sum(1 for r in salida if r['avisos'])} con avisos")
    (RAIZ / 'game' / 'tests' / 'auditoria_mapas.json').write_text(json.dumps(salida, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
