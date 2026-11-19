"""Canjes de fichas (game/server/canje.py, word.xml) por WebSocket con un servidor propio: el grupo 26
(任意可重複: 5 / 10 / 15 / 20 "Good Boy Medal"), el 16 (指定數量: 500 "Guild Pay Slip") y el 30 (指定: una
ficha 3253 -> 5 de 878); que el maximo diga cuantas veces se puede, que no deje canjear de mas, que gaste lo que
pide y de el premio, y que sin abrir el grupo no haga nada.

    python3 game/tests/prueba_canje.py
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
    puerto = 18100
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
        c.mandar({'t': 'entrar', 'usuario': 'canjes', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        c.esperar('personajes')
        c.mandar({'t': 'crear_pj', 'nombre': 'Canjera', 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
        m = c.esperar('personajes', cond=lambda m: m['lista'])
        c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        c.esperar('mapa', timeout=60)
        c.esperar('bolsa')
        gm = lambda t: c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def paso(msg, s=0.8):
            c.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            cs, bs = list(c.todos('canje')), list(c.todos('bolsa'))
            return (cs[-1] if cs else None), (bs[-1] if bs else None), [x['texto'] for x in c.todos('aviso')]
        cuantos = lambda b, i: sum(x['cant'] for x in b['bolsa'] if x and x['id'] == i)

        cj, _, _ = paso({'t': 'canje', 'filas': [{'id': 1, 'n': 1}]})
        ok(cj is None, 'sin abrir no hace nada')
        gm('/item 3106 12')                     # Good Boy Medal
        c.drenar(0.5)
        cj, _, _ = paso({'t': 'chat', 'texto': '/canje 26', 'canal': 'general'})
        mx = {f['id']: f['max'] for f in cj['filas']} if cj else {}
        ok(cj and mx == {1: 2, 2: 1, 3: 0, 4: 0}, f'grupo 26 con 12 medallas: {mx}')
        ok(cj and cj['filas'][0]['pide'].get('texto'), f"el tooltip trae el 說明: {cj and cj['filas'][0]['pide']}")
        cj, b, av = paso({'t': 'canje', 'filas': [{'id': 3, 'n': 1}]})
        ok(any('enough' in x for x in av), f'de mas no: {av}')
        premio = cj['filas'][0]['premio']['id']
        cj, b, av = paso({'t': 'canje', 'filas': [{'id': 1, 'n': 2}]})
        ok(b and cuantos(b, 3106) == 2 and cuantos(b, premio) == 2, f'2 veces el de 5: quedan 2 medallas ({av})')
        ok(cj and {f['id']: f['max'] for f in cj['filas']}[1] == 0, 'y ya no alcanza')
        print('grupo 16 (指定數量)')
        gm('/item 1176 1100')
        c.drenar(0.5)
        cj, _, _ = paso({'t': 'chat', 'texto': '/canje 16', 'canal': 'general'})
        f = cj['filas'][0]
        ok(f['max'] == 2 and 'Requires [' in f['pide']['texto'], f"500 de 1100: 2 ({f['pide']})")
        cj, b, _ = paso({'t': 'canje', 'filas': [{'id': f['id'], 'n': 1}]})
        ok(b and cuantos(b, 1176) == 600, 'gasta 500')
        print('grupo 30 (指定)')
        gm('/item 3253 1')
        c.drenar(0.5)
        cj, _, _ = paso({'t': 'chat', 'texto': '/canje 30', 'canal': 'general'})
        f = next(x for x in cj['filas'] if x['id'] == 30)
        ok(f['max'] == 1 and f['pide']['fichas'][0]['tiene'], f"la ficha 3253: {f['pide']}")
        cj, b, _ = paso({'t': 'canje', 'filas': [{'id': 30, 'n': 1}]})
        ok(b and cuantos(b, 3253) == 0 and cuantos(b, 878) == 5, 'da 5 de 878')
        c.s.close()
    finally:
        srv.terminate()
        log = (datos / 'srv.log').read_text(errors='replace')
        if 'Traceback' in log:
            print(log[log.index('Traceback'):][:2000])
            ok(False, 'el servidor no tiro excepciones')
    print('\nFALLOS:', fallos)
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
