"""Los atributos verdes (game/server/verdes.py): cuantos con adv_probk (en proceso), los rangos de adv.xml, el bono en la
ficha, el recast con el 3★ Hammer (853, serv_drop 1300: siempre de 1 a 5), el limite de nivel del martillo (2358), el
Green Purifier (6840, 使用公式 22) y la fusion (57703) de dos Ax azules (53).

    python3 game/tests/prueba_verdes.py
Termina con FALLOS: 0 si todo anduvo.
"""
import os
import pathlib
import subprocess
import sys
import tempfile
import time

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
from cliente_ws import Cliente  # noqa: E402

fallos = 0


def ok(cond, que):
    global fallos
    print(('  ok   ' if cond else '  FALLA ') + que, flush=True)
    if not cond:
        fallos += 1
    return cond


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18116
    env = dict(os.environ, MAO_DATOS=str(datos), MAO_PUERTO=str(puerto), MAO_DEBUG='1', PYTHONDONTWRITEBYTECODE='1')
    srv = subprocess.Popen([sys.executable, str(RAIZ / 'game' / 'server' / 'main.py')], env=env,
                           stdout=open(datos / 'srv.log', 'w'), stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            try:
                Cliente(puerto=puerto).s.close()
                break
            except OSError:
                time.sleep(0.5)

        def entrar(u, nombre):
            c = Cliente(puerto=puerto)
            c.mandar({'t': 'entrar', 'usuario': u, 'clave': 'clave123', 'crear': True})
            c.esperar('login')
            c.esperar('personajes')
            c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
            m = c.esperar('personajes', cond=lambda m: m['lista'])
            c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
            mp = c.esperar('mapa', timeout=60)
            c.esperar('bolsa')
            return c, mp

        # ---- en proceso: cuantos y rangos
        sys.path.insert(0, str(RAIZ / 'game' / 'server'))
        import content as _cont
        import verdes as _ver
        c = _cont.Contenido() if hasattr(_cont, 'Contenido') else None
        if c is not None:
            ok(all(_ver.cuantos({'adv_factor': 100, 'adv_prob1': 100}) == 1 for _ in range(50)), 'adv_prob1 = factor: siempre 1')
            ok(all(_ver.cuantos({'adv_factor': 100}) == 0 for _ in range(50)), 'sin probabilidades: ninguno')
            r = [_ver.cuantos({'adv_factor': 1000, 'adv_prob1': 100}, mult=2.0) for _ in range(4000)]
            ok(0.15 < r.count(1) / 4000 < 0.25, f"綠字率 +100 %: {r.count(1) / 4000:.3f} ~ 0.2")
            rg = _ver.rangos(c, 65, 5)            # FUN_00583eb0: indice parte*62 + nivel/5 + 1 -> nivel 5-9 = fila 10
            ok(rg.get(1) == (1, 22) and rg.get(3) == (1, 31) and rg.get(70) == (1, 5) and 8 not in rg, f"Uniform nivel 5 (衣輕 fila 10): {rg}")
            vs = _ver.para_drop(c, 65, 5, {'adv_factor': 10, 'adv_prob3': 10})
            ok(len(vs) == 3 and all(rg[t][0] <= v <= rg[t][1] for t, v in vs), f"un drop con 3: {vs}")
            import character as _pj
            pj = {'nombre': 'x', 'nivel': 10, 'clase': 1, 'exp': 0, 'bolsa': [], 'equipo': {'cuerpo': {'item': 65, 'cant': 1}}}
            d0 = _pj.derivados(c, pj)
            pj['equipo']['cuerpo']['verdes'] = [[1, 20], [1, 5], [71, 10], [15, 10]]
            d1 = _pj.derivados(c, pj)
            ok(d1['hp_max'] - d0['hp_max'] == 25, f"HP de dos verdes en la ficha: {d0['hp_max']} -> {d1['hp_max']}")
            ok(abs(d1['x_exp'] / d0['x_exp'] - 1.1) < 1e-6, f"EXP +10 %: {d0['x_exp']} -> {d1['x_exp']}")
            ok(d1['vel'] > d0['vel'], f"velocidad +10 %: {d0['vel']} -> {d1['vel']}")
            ok(_ver.para_drop(c, 1, 10, {'adv_factor': 10, 'adv_prob3': 10}) == [], 'un objeto que no es equipo no tiene')

        a, _ = entrar('verdeuno', 'Verdoso')
        ga = lambda t: a.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def paso(msg, s=0.6):
            a.recibidos.clear()
            a.mandar(msg)
            a.drenar(s)
            r = {}
            for x in a.recibidos:
                r.setdefault(x['t'], []).append(x)
            if 'bolsa' in r:
                ult['b'] = r['bolsa'][-1]
            return r
        ult = {}
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        donde = lambda b, i: next((k for k, x in enumerate(b) if x and x['id'] == i), None)
        bolsa = lambda: ult['b']
        ga('/nivel 20')
        for it in ('65 1', '53 2', '853 3', '6840 2', '731 1'):
            ga('/item ' + it)
        a.drenar(0.8)
        ult['b'] = list(a.todos('bolsa'))[-1]
        bol = bolsa()
        k65 = donde(bol['bolsa'], 65)
        ok(bol['bolsa'][donde(bol['bolsa'], 853)].get('cursor') == 'recast' and bol['bolsa'][donde(bol['bolsa'], 6840)].get('cursor') == 'quitar_verde',
           'martillo y Green Purifier marcados para el cursor')
        r = paso({'t': 'chat', 'texto': f'/verdes {k65} 5', 'canal': 'general'})
        u = r['bolsa'][-1]['bolsa'][k65]
        ok(len(u.get('verdes', [])) == 5 and all(v.get('nombre') for v in u['verdes']), f"cinco verdes con nombre: {u.get('verdes')}")
        hp = sum(v['valor'] for v in u['verdes'] if v['tipo'] == 1)
        hp0 = list(a.todos('yo'))[-1]['hp_max'] if list(a.todos('yo')) else None
        r = paso({'t': 'equipar', 'k': k65}, 1.0)
        yo = r.get('yo', [{}])[-1]
        if hp0 is not None and 'hp_max' in yo:
            ok(yo['hp_max'] - hp0 >= hp, f"HP de los verdes en la ficha: {hp0} -> {yo['hp_max']} (verdes {hp})")
        destino = {'cont': 'equipo', 'r': next(r for r, x in r['bolsa'][-1]['equipo'].items() if x and x['id'] == 65)}
        bol = r['bolsa'][-1]['bolsa']
        km = donde(bol, 853)
        r = paso({'t': 'recast_conf', 'k': km, 'destino': destino})
        rc = r.get('recast_conf', [{}])[-1]
        ok(any(f['nombre'] and f['max'] == 22 for f in rc.get('filas', [])), f"57600: filas {[(f['nombre'], f['actual'], f['max']) for f in rc.get('filas', [])][:4]}")
        antes = [(v['tipo'], v['valor']) for v in u['verdes']]
        r = paso({'t': 'recast', 'k': km, 'destino': destino})
        eq = r['bolsa'][-1]['equipo'][destino['r']]
        ok(1 <= len(eq.get('verdes', [])) <= 5 and r['bolsa'][-1]['bolsa'][km]['cant'] == 2, f"recast: {len(eq.get('verdes', []))} verdes (antes {len(antes)}), gasta el martillo")
        k731 = donde(r['bolsa'][-1]['bolsa'], 731)
        r = paso({'t': 'chat', 'texto': f'/verdes {k731} 2', 'canal': 'general'})
        r = paso({'t': 'recast', 'k': km, 'destino': {'cont': 'bolsa', 'k': k731}})
        ok(any('Insufficient level' in x for x in avisos(r)), 'martillo de nivel 30 en armadura de nivel 40: 2358')
        r = paso({'t': 'recast', 'k': km, 'destino': {'cont': 'bolsa', 'k': donde(bolsa()['bolsa'], 53)}})
        ok(any('cannot be strengthened' in x for x in avisos(r)), 'sin verdes: 2359')
        n = len(eq['verdes'])
        kq = donde(bolsa()['bolsa'], 6840)
        r = paso({'t': 'verde_lista', 'k': kq, 'destino': destino})
        ok(len(r.get('verdes_quitar', [{}])[-1].get('verdes', [])) == n, '57650 lista los verdes')
        r = paso({'t': 'verde_quitar', 'k': kq, 'destino': destino, 'i': 0})
        eq = r['bolsa'][-1]['equipo'][destino['r']]
        ok(len(eq.get('verdes', [])) == n - 1 and r['bolsa'][-1]['bolsa'][kq]['cant'] == 1, 'saca uno y gasta el Purifier')
        # ---- fusion
        bol = bolsa()['bolsa']
        k1, k2 = [k for k, x in enumerate(bol) if x and x['id'] == 53]
        paso({'t': 'chat', 'texto': f'/verdes {k1} 2', 'canal': 'general'})
        r = paso({'t': 'chat', 'texto': f'/verdes {k2} 4', 'canal': 'general'})
        bol = r['bolsa'][-1]['bolsa']
        v1 = [[v['tipo'], v['valor']] for v in bol[k1]['verdes']]
        v2 = [[v['tipo'], v['valor']] for v in bol[k2]['verdes']]
        r = paso({'t': 'descomp', 'accion': 'abrir'})
        ok(r.get('fusion', [{}])[-1].get('prin', 0) is None, 'abrir manda la pestana de fusion vacia')
        r = paso({'t': 'descomp', 'accion': 'fundir'})
        ok(any('main' in x.lower() for x in avisos(r)), f"sin principal: {avisos(r)}")
        paso({'t': 'descomp', 'accion': 'poner_f', 'k': k1, 'casilla': 'prin'})
        r = paso({'t': 'descomp', 'accion': 'poner_f', 'k': k2, 'casilla': 'sec'})
        f = r.get('fusion', [{}])[-1]
        ok(f.get('prin') and f.get('sec') and r['bolsa'][-1]['bolsa'][k1] is None, 'principal y secundario en sus casillas')
        r = paso({'t': 'descomp', 'accion': 'poner_f', 'k': donde(r['bolsa'][-1]['bolsa'], 6840), 'casilla': 'sec'})
        ok(any('blue' in x.lower() or 'yellow' in x.lower() for x in avisos(r)), f"lo que no es azul o amarillo: {avisos(r)}")
        r = paso({'t': 'descomp', 'accion': 'fundir'})
        f = r.get('fusion', [{}])[-1]
        esperado = _ver.fundir({'verdes': v1}, {'verdes': v2})
        got = [[v['tipo'], v['valor']] for v in (f.get('prod') or {}).get('verdes', [])]
        ok(f.get('prin') is None and f.get('sec') is None and got == esperado, f"producto {got} == {esperado}")
        r = paso({'t': 'descomp', 'accion': 'sacar_f', 'casilla': 'prod'})
        bol = r['bolsa'][-1]['bolsa']
        ok(sum(1 for x in bol if x and x['id'] == 53) == 1 and r['fusion'][-1]['prod'] is None, 'el producto vuelve a la mochila; el secundario se fue')
        a.s.close()
    finally:
        srv.terminate()
        log = (datos / 'srv.log').read_text(errors='replace')
        if 'Traceback' in log:
            print(log[log.index('Traceback'):][:2500])
            ok(False, 'el servidor no tiro excepciones')
    print('\nFALLOS:', fallos)
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
