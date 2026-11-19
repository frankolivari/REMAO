"""Las bolsas de ropa PD / PD 2 (game/server/items.py) por WebSocket: la ropa (紙娃娃) pasa de la mochila a PD, lo
que no es ropa no (2020), PD 2 esta cerrada hasta usar una llave PD Expansion (21682: tramo 0), ahi entra, ponerse
la ropa desde PD (lo puesto vuelve a esa casilla), y la vista trae las tres bolsas.

    python3 game/tests/prueba_pd.py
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
    puerto = 18109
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

        a, _ = entrar('pduno', 'Ropera')
        ga = lambda t: a.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def paso(msg, s=0.6):
            a.recibidos.clear()
            a.mandar(msg)
            a.drenar(s)
            r = {}
            for x in a.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        donde = lambda b, i: next((k for k, x in enumerate(b) if x and x['id'] == i), None)
        ga('/item 1224 1')
        ga('/item 1225 1')
        ga('/item 1001 1')
        ga('/item 21682 1')
        a.drenar(0.8)
        bol = list(a.todos('bolsa'))[-1]
        ok(len(bol.get('pd', [])) == 150 and len(bol.get('pd2', [])) == 100 and bol.get('pd2_abiertas') == [0, 0, 0, 0],
           'la vista trae PD (150) y PD 2 (100, cerrada)')
        r = paso({'t': 'mover_item', 'de': donde(bol['bolsa'], 1224), 'a': 0, 'cde': 'bolsa', 'ca': 'pd'})
        b = r.get('bolsa', [{}])[-1]
        ok(b.get('pd') and b['pd'][0] and b['pd'][0]['id'] == 1224 and donde(b['bolsa'], 1224) is None, 'el sombrero va a PD')
        r = paso({'t': 'mover_item', 'de': donde(b['bolsa'], 1001), 'a': 1, 'cde': 'bolsa', 'ca': 'pd'})
        ok(not r.get('bolsa') and any('paper doll' in t for t in avisos(r)), f'una pocion no: 2020 {avisos(r)}')
        r = paso({'t': 'mover_item', 'de': donde(b['bolsa'], 1225), 'a': 0, 'cde': 'bolsa', 'ca': 'pd2'})
        ok(not r.get('bolsa') and avisos(r), 'PD 2 cerrada')
        r = paso({'t': 'usar', 'k': donde(b['bolsa'], 21682)})
        b = r.get('bolsa', [{}])[-1]
        ok(b.get('pd2_abiertas') == [1, 0, 0, 0], f"la llave abre una casilla del tramo 0 {avisos(r)}")
        r = paso({'t': 'mover_item', 'de': donde(b['bolsa'], 1225), 'a': 0, 'cde': 'bolsa', 'ca': 'pd2'})
        b = r.get('bolsa', [{}])[-1]
        ok(b.get('pd2') and b['pd2'][0] and b['pd2'][0]['id'] == 1225, 'el traje entra en PD 2')
        r = paso({'t': 'mover_item', 'de': 0, 'a': 1, 'cde': 'pd2', 'ca': 'pd2'})
        ok(not r.get('bolsa'), 'la casilla 2 de PD 2 sigue cerrada')
        r = paso({'t': 'mover_item', 'de': 0, 'a': 5, 'cde': 'pd2', 'ca': 'pd'})
        b = r.get('bolsa', [{}])[-1]
        ok(b['pd'][5] and b['pd'][5]['id'] == 1225 and not b['pd2'][0], 'de PD 2 a PD')
        r = paso({'t': 'usar', 'k': 0, 'cont': 'pd'}, 0.8)
        b = r.get('bolsa', [{}])[-1]
        eq = b.get('equipo') or {}
        ok(any(x and x['id'] == 1224 for x in eq.values()) and not b['pd'][0], f'se pone el sombrero desde PD {avisos(r)}')
        ga('/item 1224 1')
        a.drenar(0.6)
        b = list(a.todos('bolsa'))[-1]
        r = paso({'t': 'mover_item', 'de': donde(b['bolsa'], 1224), 'a': 9, 'cde': 'bolsa', 'ca': 'pd'})
        r = paso({'t': 'usar', 'k': 9, 'cont': 'pd'}, 0.8)
        b = r.get('bolsa', [{}])[-1]
        ok(b['pd'][9] and b['pd'][9]['id'] == 1224, 'el que tenia puesto vuelve a la casilla de PD')
        r = paso({'t': 'tirar', 'k': 9, 'cont': 'pd'})
        ok(not r['bolsa'][-1]['pd'][9], 'tirar desde PD')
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
