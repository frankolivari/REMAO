"""Auditoria de la navegacion entre mapas, sin servidor.

Junta todas las maneras de ir de un mapa a otro y las revisa:
  - los objetos del .mpc con evento que viaja (3 CHANGE_MAP [mapa, TAG], 37 CHANGE_PARA_MAP
    [mapa, espacio, TAG], 66 OPEN_PARAMAP_SELECT [pagina], 82 PORTAL_ENTER, 39 TO_REBORN_POINT);
  - los NPC cuyo dialogo (guion del mapa, spmsg) viaja;
  - los destinos de mapselect.xml;
  - las salidas de las etapas (副本入口 / 副本入口tag, 下一關1).
Para cada salida: que el mapa destino exista y tenga grilla, que el TAG de llegada exista y
caiga en una casilla libre (o a 3), y que el objeto de salida se alcance caminando desde
alguna llegada al mapa. Despues arma el grafo y dice que mapas no se alcanzan desde
Celestial Athens (1).

    python3 game/tests/auditar_navegacion.py          # desde la raiz de REMAO
Escribe game/tests/auditoria_navegacion.json.
"""
import collections
import json
import logging
import pathlib
import re
import sys

RAIZ = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RAIZ / 'game' / 'server'))
logging.disable(logging.WARNING)
import mao  # noqa: E402,F401
import content  # noqa: E402
import etapas  # noqa: E402
import script  # noqa: E402
import world  # noqa: E402

c = content.Contenido()
mundo = world.Mundo(c, None)
VIAJES = (3, 37, 66, 82, 39)
_mapas = {}


def mapa(mid):
    if mid not in _mapas:
        try:
            m = world.Mapa(mundo, mid)
            _mapas[mid] = m if m.paso is not None else None
        except Exception:
            _mapas[mid] = None
    return _mapas[mid]


def acciones_viaje(accs):
    out = []
    for cod, a in accs:
        if cod == 3 and len(a) >= 2:
            out.append(('mapa', a[0], a[1]))
        elif cod == 37 and a:
            out.append(('mapa', a[0], a[2] if len(a) > 2 else 0))
        elif cod == 66 and a:
            out.append(('mundo', a[0], 0))
        elif cod == 82:
            out.append(('mundo', None, 0))
        elif cod == 39:
            out.append(('revivir', None, 0))
    return out


def salidas_objetos(mid):
    ev = c.eventos(mid)
    if not ev:
        return []
    out = []
    for r in c.q("select x, y, nombre, f, clase from mpc_objetos where mapa=? and clase in ('otro','marca','casa','npc')", (mid,)):
        f = json.loads(r['f'] or '[]')
        e = f[6] if len(f) > 6 else 0
        if not e or e not in ev.ev:
            continue
        for t, _o, conds, accs in ev.ev[e]['disparadores']:
            for tipo, dest, tag in acciones_viaje(accs):
                out.append({'via': f'objeto {r["nombre"]} ev{e}/t{t}', 'x': r['x'], 'y': r['y'], 'tipo': tipo,
                            'destino': dest, 'tag': tag, 'condicional': bool(conds)})
    return out


def salidas_dialogos(mid):
    """Los nodos del guion del mapa que viajan (no se sabe desde que NPC sin recorrerlo: se anota el mapa)."""
    out = []
    r = c.q1('select xml from guiones where mapa=?', (mid,))
    if not r:
        return out
    for m in re.finditer(r'<動作 編號="(3|37|66)">((?:\s*<參數 數值="-?\d+"/>)*)', r['xml']):
        vals = [int(v) for v in re.findall(r'數值="(-?\d+)"', m.group(2))]
        cod = int(m.group(1))
        for tipo, dest, tag in acciones_viaje([(cod, vals)]):
            out.append({'via': 'dialogo', 'tipo': tipo, 'destino': dest, 'tag': tag, 'x': None, 'y': None})
    return out


def llegada(dest, tag):
    m = mapa(dest)
    if m is None:
        return None, 'sin grilla'
    pts = c.punto(dest, tag) if tag else []
    if tag and not pts:
        pts = c.punto(dest, 1)
        if not pts:
            return None, f'TAG {tag} no existe (ni el 1)'
        nota = f'TAG {tag} no existe: va al 1'
    elif not tag:
        pts = c.punto(dest, 1) or [(m.ancho // 2, m.alto // 2)]
        nota = ''
    else:
        nota = ''
    x, y = pts[0]
    if not m.libre(x, y):
        q = m.libre_cerca(x, y, 3)
        if not m.libre(*q):
            return None, f'llegada {x, y} bloqueada'
        x, y = q
    return (x, y), nota


def main():
    ids = [r['id'] for r in c.q('select id from mapas order by id')]
    salidas = {}
    for mid in ids:
        ss = salidas_objetos(mid) + salidas_dialogos(mid)
        d = etapas.datos(c, mid)
        if etapas.es_etapa(c, mid):
            ss.append({'via': 'etapa Castle (副本入口)', 'tipo': 'mapa', 'destino': etapas._n(d.get('副本入口')),
                       'tag': etapas._n(d.get('副本入口tag')), 'x': None, 'y': None})
            if etapas._n(d.get('下一關1')):
                ss.append({'via': 'etapa Next (下一關1)', 'tipo': 'mapa', 'destino': etapas._n(d.get('下一關1')),
                           'tag': None, 'x': None, 'y': None})
        salidas[mid] = ss
    paginas = {r['id']: json.loads(r['destinos']) for r in c.q('select id, destinos from mapselect')}
    pagina_de = {}
    for pid, ds in paginas.items():
        for d in ds:
            pagina_de.setdefault(d['mapa'], pid)
    # las ciudades que no estan en ninguna pagina: la que mas etapas tiene que salen ahi (como session.py)
    for pid, ds in paginas.items():
        for d in ds:
            ent = etapas._n(etapas.datos(c, d['mapa']).get('副本入口'))
            if ent and ent not in pagina_de:
                cuenta = {p2: sum(1 for x in d2 if etapas._n(etapas.datos(c, x['mapa']).get('副本入口')) == ent)
                          for p2, d2 in paginas.items()}
                pagina_de[ent] = max(cuenta, key=cuenta.get)
    problemas = collections.defaultdict(list)
    aristas = collections.defaultdict(set)
    llegadas = collections.defaultdict(list)          # mapa -> casillas por donde se llega
    for mid, ss in salidas.items():
        for s in ss:
            if s['tipo'] == 'mundo':
                pag = s['destino'] or pagina_de.get(mid)
                for d in paginas.get(pag, []):
                    aristas[mid].add(d['mapa'])
                if not pag:
                    problemas[mid].append(f"{s['via']}: abre el mapa del mundo pero el mapa no esta en ninguna pagina")
                continue
            if s['tipo'] != 'mapa':
                continue
            dest, tag = s['destino'], s['tag']
            if dest == 0:
                dest = mid
            if not c.mapa(dest):
                problemas[mid].append(f"{s['via']}: destino {dest} no existe")
                continue
            if etapas.es_etapa(c, dest) and s['via'].startswith('etapa Next'):
                q, nota = llegada(dest, etapas.entrada(c, dest) and None)
                q = etapas.entrada(c, dest)
                nota = '' if q[0] is not None else 'sin entrada'
            else:
                q, nota = llegada(dest, tag)
            if q is None:
                problemas[mid].append(f"{s['via']} -> {dest} TAG {tag}: {nota}")
                continue
            if nota:
                problemas[mid].append(f"(aviso) {s['via']} -> {dest}: {nota}")
            aristas[mid].add(dest)
            llegadas[dest].append(q)
    for pid, ds in paginas.items():
        for d in ds:
            q, nota = llegada(d['mapa'], d.get('punto') or 0)
            if q is None:
                problemas[d['mapa']].append(f'mapselect {pid}: {nota}')
            else:
                llegadas[d['mapa']].append(q)
    # salidas que no se alcanzan caminando desde ninguna llegada
    for mid, ss in salidas.items():
        m = mapa(mid)
        objs = [s for s in ss if s['x'] is not None and s['tipo'] in ('mapa', 'mundo')]
        if m is None or not objs or not llegadas.get(mid):
            continue
        import auditar_mapas as _am          # el recorrido con los saltos de adentro del mapa
        al = set()
        for q in set(llegadas[mid]):
            if q not in al:
                al |= _am.alcanzables(m, q)
        for s in objs:
            if not any((s['x'] + i, s['y'] + k) in al for i in range(-2, 3) for k in range(-2, 3)):
                problemas[mid].append(f"{s['via']} en {s['x'], s['y']} -> {s['destino']}: no se llega caminando desde las llegadas")
    # grafo desde Celestial Athens
    vistos, pila = {1}, [1]
    while pila:
        x = pila.pop()
        for y in aristas.get(x, ()):
            if y not in vistos:
                vistos.add(y)
                pila.append(y)
    sueltos = [mid for mid in ids if mid not in vistos and mapa(mid) is not None]
    reales = {k: [p for p in v if not p.startswith('(aviso)')] for k, v in problemas.items()}
    for mid in ids:
        if reales.get(mid):
            print(f"{mid:4} {(c.mapa(mid) or {}).get('nombre')} [{(c.mapa(mid) or {}).get('tipo')}]")
            for p in reales[mid][:8]:
                print('       -', p)
    print(f"\n{len(ids)} mapas; {sum(len(v) for v in salidas.values())} salidas; "
          f"{sum(1 for v in reales.values() if v)} mapas con problemas; "
          f"{len(vistos)} alcanzables desde Celestial Athens; sin camino: {sueltos}")
    (RAIZ / 'game' / 'tests' / 'auditoria_navegacion.json').write_text(json.dumps(
        {'problemas': problemas, 'sin_camino': sueltos, 'aristas': {k: sorted(v) for k, v in aristas.items()}},
        ensure_ascii=False, indent=1, default=list))


if __name__ == '__main__':
    main()
