"""Logros (game/server/logros.py) por WebSocket con un servidor propio: los de nivel (achievement 37 "Level 10",
38 "Level 20") se dan solos, el de matar 30 Pandora (250) al contar la muerte 30, el de un guion
(SETACHIEVEMENT) una sola vez, y los bonos 附加能力 suben la vida maxima.

    python3 game/tests/prueba_logros.py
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
    puerto = 18101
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
        c.mandar({'t': 'entrar', 'usuario': 'logrera', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        c.esperar('personajes')
        c.mandar({'t': 'crear_pj', 'nombre': 'Logrera', 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
        m = c.esperar('personajes', cond=lambda m: m['lista'])
        c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        c.esperar('mapa', timeout=60)
        c.esperar('bolsa')
        gm = lambda t: c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})
        c.drenar(1)
        c.recibidos.clear()
        gm('/nivel 25')
        c.drenar(2.5)
        ls = [x['id'] for x in c.todos('logro')]
        ok(37 in ls and 38 in ls, f'nivel 25: los de nivel 10 y 20 ({ls})')
        av = [x['texto'] for x in c.todos('aviso')]
        ok(any('completed the achievement: [Level 10]' in a for a in av), f'el aviso 2957: {av[:2]}')
        # el orden: la ficha recalculada por el nivel y despues la de cada logro con bonos
        seq = [('L' if x.get('t') == 'logro' else x.get('hp_max')) for x in c.recibidos if x.get('t') in ('yo', 'logro')]
        hps = [x for x in seq if x != 'L' and x]
        ok(len(hps) >= 2 and hps[-1] > hps[0], f'los bonos suben la vida maxima: {hps[:1]} -> {hps[-1:]}')
        c.recibidos.clear()
        gm('/muerte 24 29')
        c.drenar(1)
        ok(250 not in [x['id'] for x in c.todos('logro')], '29 Pandora: todavia no')
        gm('/muerte 24 1')
        c.drenar(1)
        ok(250 in [x['id'] for x in c.todos('logro')], '30 Pandora: el 250')
        c.recibidos.clear()
        gm('/logro 795')
        gm('/logro 795')
        c.drenar(1)
        ok([x['id'] for x in c.todos('logro')] == [795], 'el de un guion, una sola vez')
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
