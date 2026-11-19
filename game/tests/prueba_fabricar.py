"""Fabricacion (game/server/fabricar.py) por WebSocket con un servidor propio: aprender una receta con su objeto
配方 (1530 -> make 1), la receta 29 (10 Red Potion 1001 con 1081 + 10 de 1500 + 10 de 1566), sin materiales no,
dos unidades seguidas (un 0x36 por unidad), la de 參考掉寶 (1: sale de la tabla 1711), parar al moverse.

    python3 game/tests/prueba_fabricar.py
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
    puerto = 18103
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
        c = Cliente(puerto=puerto)
        c.mandar({'t': 'entrar', 'usuario': 'fabricante', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        c.esperar('personajes')
        c.mandar({'t': 'crear_pj', 'nombre': 'Fabricante', 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
        m = c.esperar('personajes', cond=lambda m: m['lista'])
        c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        c.esperar('mapa', timeout=60)
        c.esperar('bolsa')
        gm = lambda t: c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def paso(msg, s=0.8):
            c.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            r = {}
            for x in c.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        cuantos = lambda b, i: sum(x['cant'] for x in b['bolsa'] if x and x['id'] == i)

        gm('/nivel 12')
        gm('/item 1530 1')
        c.drenar(1)
        bol = list(c.todos('bolsa'))[-1]
        k = next(i for i, x in enumerate(bol['bolsa']) if x and x['id'] == 1530)
        r = paso({'t': 'usar', 'k': k})
        rec = r.get('recetas', [{}])[-1]
        ok(rec.get('lista') and rec['lista'][0]['id'] == 1, f"aprende la receta 1 ({[x['texto'] for x in r.get('aviso', [])]})")
        ok(cuantos(r['bolsa'][-1], 1530) == 0, 'gasta el 配方')
        r = paso({'t': 'usar', 'k': k})
        gm('/receta 29')
        c.drenar(0.5)
        r = paso({'t': 'fabricar', 'accion': 'empezar', 'id': 29})
        ok(any('materials' in x['texto'] for x in r.get('aviso', [])), 'sin materiales no')
        gm('/item 1081 2')
        gm('/item 1500 20')
        gm('/item 1566 20')
        c.drenar(0.6)
        r = paso({'t': 'fabricar', 'accion': 'empezar', 'id': 29}, 0.3)
        ok(r.get('fabricando') and r['fabricando'][0]['ms'] == 1000, 'empieza: 1 s')
        c.drenar(1.2)
        fab = list(c.todos('fabricado'))
        b = list(c.todos('bolsa'))[-1]
        ok(fab and fab[-1]['ok'] and cuantos(b, 1001) >= 10 and cuantos(b, 1500) == 10, 'una unidad: 10 Red Potion')
        r = paso({'t': 'fabricar', 'accion': 'empezar', 'id': 29}, 1.5)
        b = r['bolsa'][-1]
        ok(cuantos(b, 1081) == 0 and cuantos(b, 1500) == 0, 'la segunda gasta el resto')
        gm('/item 1041 10')
        gm('/item 1508 5')
        c.drenar(0.5)
        r = paso({'t': 'fabricar', 'accion': 'empezar', 'id': 1}, 1.6)
        b = r['bolsa'][-1]
        ok(cuantos(b, 1041) == 0 and r.get('fabricado') and r['fabricado'][-1]['ok'], '參考掉寶: sale algo de la tabla')
        gm('/item 1041 10')
        gm('/item 1508 5')
        c.drenar(0.5)
        c.mandar({'t': 'fabricar', 'accion': 'empezar', 'id': 1})
        c.drenar(0.2)
        r = paso({'t': 'fabricar', 'accion': 'parar'}, 1.5)
        b = list(c.todos('bolsa'))
        ok(any('interrupted' in x['texto'] for x in r.get('aviso', [])), 'parar')
        c.s.close()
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
