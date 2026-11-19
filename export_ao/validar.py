"""Valida un paquete `remao-instancias` (ver FORMATO.md): que todo lo que se nombra exista.

    python3 export_ao/validar.py export_ao/paquete
Sale con 1 si hay errores. Los avisos (cosas que el motor de destino tiene que resolver, como
mapas de salida que no estan en el paquete) no cuentan como error.
"""
import json
import pathlib
import sys


def cargar(p):
    return json.loads(p.read_text())


def validar(raiz):
    raiz = pathlib.Path(raiz)
    errores, avisos = [], []
    E, A = errores.append, avisos.append
    man = cargar(raiz / 'manifest.json')
    if man.get('formato') != 'remao-instancias':
        E(f"manifest: formato {man.get('formato')!r}")
    evd = cargar(raiz / 'eventdef.json')
    acc_ok = {v['id'] for v in evd['acciones'].values()}
    con_ok = {v['id'] for v in evd['condiciones'].values()}
    t = {k: cargar(raiz / 'tablas' / f'{k}.json') for k in ('monstruos', 'hechizos', 'items', 'botin', 'npcs', 'simpleai', 'textos')}
    msgs = set(t['textos'].get('msg', {}))
    mapas = {int(p.stem): cargar(p) for p in (raiz / 'mapas').glob('*.json')}
    insts = {int(p.stem): cargar(p) for p in (raiz / 'instancias').glob('*.json')}
    for iid, i in insts.items():
        donde = f'instancia {iid}'
        if i['mapa'] not in mapas:
            E(f'{donde}: el mapa {i["mapa"]} no esta en el paquete')
        if i.get('siguiente') and i['siguiente'] not in insts:
            A(f'{donde}: Next lleva a {i["siguiente"]}, que no esta en el paquete')
        if i.get('salida', {}).get('mapa') and i['salida']['mapa'] not in mapas:
            A(f'{donde}: Castle sale al mapa {i["salida"]["mapa"]} (fuera del paquete: lo resuelve el adaptador)')
        if i.get('llave') and str(i['llave']['item']) not in t['items']:
            E(f'{donde}: la llave {i["llave"]["item"]} no esta en tablas/items')
        for b in i['premio'].get('botin', []):
            if str(b) not in t['botin']:
                A(f'{donde}: la tabla de botin {b} no esta en el cliente (no tira nada)')
        m = mapas.get(i['mapa'])
        if m and not i['fin']['eventos_marcador'] and not i['fin']['jefes'] and not i['fin'].get('dialogo'):
            E(f'{donde}: no tiene como terminar (ni SHOW_SCORE_BOARD ni jefes)')
        if m and i.get('entrada', {}).get('x') is None:
            E(f'{donde}: sin casilla de entrada')
    for mid, m in mapas.items():
        donde = f'mapa {mid}'
        grupos = {g['grupo'] for g in m['generadores'] if g['grupo']}
        tags_obj = {o['tag'] for o in m['objetos'] if o['tag']}
        puntos = set(m['puntos'])
        evs = m['eventos']
        for g in m['generadores']:
            if g['tipo'] == 'recurso':
                continue                 # minerales / plantas (material de 物產): fuera de las instancias
            tabla = t['monstruos'] if g['tipo'] == 'monstruo' else t['npcs']
            if str(g['ref']) not in tabla:
                E(f'{donde}: generador {g["tipo"]} {g["ref"]} no esta en tablas')
            if g['evento'] and str(g['evento']) not in evs:
                A(f'{donde}: el generador de {g["ref"]} nombra el evento {g["evento"]}, que no esta')
        for o in m['objetos']:
            if o.get('evento') and str(o['evento']) not in evs:
                A(f'{donde}: objeto {o["nombre"]} en {o["x"], o["y"]} con evento {o["evento"]} inexistente')

        def revisar_acciones(lista, ctx):
            for x in lista:
                n, a = x['accion'], x['args']
                if n == '#0':
                    continue                     # accion vacia en el editor original
                if n not in acc_ok:
                    E(f'{ctx}: accion desconocida {n}')
                elif n in ('GENERATE', 'ENABLE_GENERATOR') and a and a[0] and a[0] not in grupos:
                    A(f'{ctx}: {n} del grupo {a[0]}, que ningun generador tiene')
                elif n == 'GOTO_TAG' and a and str(a[0]) not in puntos:
                    E(f'{ctx}: GOTO_TAG al TAG {a[0]}, que no existe')
                elif n == 'CHANGE_STATICOBJ' and a and a[0] not in tags_obj:
                    A(f'{ctx}: CHANGE_STATICOBJ del TAG {a[0]}, sin objetos')
                elif n == 'MAKE_NPC' and a and a[0] > 0 and str(a[0]) not in t['npcs'] and str(a[0]) not in t['monstruos']:
                    E(f'{ctx}: MAKE_NPC {a[0]} no esta ni en tablas/npcs ni en monstruos')
                elif n == 'CHANGE_MAP' and len(a) > 1 and a[0] in (0, mid) and str(a[1]) not in puntos:
                    E(f'{ctx}: salto al TAG {a[1]}, que no existe')

        def revisar_conds(lista, ctx):
            for x in lista:
                if x['cond'] not in con_ok:
                    E(f'{ctx}: condicion desconocida {x["cond"]}')
                elif x['cond'] == 'GENERATOR_ALIVE' and x['args'] and x['args'][0] not in grupos:
                    A(f'{ctx}: GENERATOR_ALIVE del grupo {x["args"][0]}, que ningun generador tiene')
        for eid, e in evs.items():
            for d in e['disparadores']:
                revisar_acciones(d['hacer'], f'{donde} evento {eid}')
                revisar_conds(d['si'], f'{donde} evento {eid}')
        for nid, n in m.get('guion', {}).items():
            if n['msg'] and str(n['msg']) not in msgs:
                A(f'{donde} dialogo {nid}: texto {n["msg"]} no esta')
            for p in n['pasos']:
                revisar_acciones(p.get('hacer', []), f'{donde} dialogo {nid}')
                revisar_conds(p.get('si', []), f'{donde} dialogo {nid}')
    for mid, mo in t['monstruos'].items():
        for k in ('SimAI', 'SimAI2', 'SimAI3'):
            r = mo['datos'].get(k)
            if r and int(float(r)) > 0 and str(int(float(r))) not in t['simpleai']:
                E(f'monstruo {mid}: {k} {r} no esta en tablas/simpleai')
    return errores, avisos


def main():
    raiz = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).resolve().parent / 'paquete')
    errores, avisos = validar(raiz)
    for x in errores[:200]:
        print('ERROR', x)
    print(f'{len(errores)} errores, {len(avisos)} avisos')
    if '-v' in sys.argv:
        for x in avisos[:400]:
            print('aviso', x)
    sys.exit(1 if errores else 0)


if __name__ == '__main__':
    main()
