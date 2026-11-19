"""El deposito (game/server/banco.py) por WebSocket con un servidor propio: abrir (OPEN_BANK), 25 casillas al
principio, guardar en una casilla y en la primera libre (apilando), sacar, mover adentro y partir, la plata en
los dos sentidos, una casilla cerrada, la llave del tramo 0 (26 casillas) y la del tramo 1 (todavia no), que
quede guardado al volver a entrar.

    python3 game/tests/prueba_banco.py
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
    puerto = 18099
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

        def entrar(crear):
            c = Cliente(puerto=puerto)
            c.mandar({'t': 'entrar', 'usuario': 'banquera', 'clave': 'clave123', 'crear': crear})
            c.esperar('login')
            m = c.esperar('personajes')
            if crear:
                c.mandar({'t': 'crear_pj', 'nombre': 'Banquera', 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
                m = c.esperar('personajes', cond=lambda m: m['lista'])
            c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
            c.esperar('mapa', timeout=60)
            c.esperar('bolsa')
            return c
        c = entrar(True)
        gm = lambda t: c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def paso(m=None, s=0.8):
            c.recibidos.clear()
            if m:
                c.mandar(m)
            c.drenar(s)
            bs, bo = list(c.todos('banco')), list(c.todos('bolsa'))
            return (bs[-1] if bs else None), (bo[-1] if bo else None), [x['texto'] for x in c.todos('aviso')]

        b, _, _ = paso({'t': 'banco', 'accion': 'oro', 'n': 50})
        ok(b is None, 'cerrado no hace nada')
        gm('/item 469 3')
        gm('/item 535 1')
        gm('/oro 1000')
        c.drenar(1)
        b, bol, _ = paso({'t': 'chat', 'texto': '/banco', 'canal': 'general'})
        ok(b and len(b['items']) == 150 and b['abiertas'] == 25 and b['items'][25] == {'cerrada': 1}, 'abre: 150, 25 abiertas')
        k469 = next(i for i, x in enumerate(bol['bolsa']) if x and x['id'] == 469)
        k535 = next(i for i, x in enumerate(bol['bolsa']) if x and x['id'] == 535)
        b, bol, _ = paso({'t': 'banco', 'accion': 'guardar', 'k': k469, 'a': 7})
        ok(b and b['items'][7] and b['items'][7]['id'] == 469 and b['items'][7]['cant'] == 3 and not bol['bolsa'][k469],
           'a la casilla 7')
        b, bol, _ = paso({'t': 'banco', 'accion': 'guardar', 'k': k535})
        ok(b and b['items'][0] and b['items'][0]['id'] == 535, 'a la primera libre (0)')
        gm('/item 469 2')
        c.drenar(0.5)
        bol = list(c.todos('bolsa'))[-1]
        k = next(i for i, x in enumerate(bol['bolsa']) if x and x['id'] == 469)
        b, bol, _ = paso({'t': 'banco', 'accion': 'guardar', 'k': k})
        ok(b and b['items'][7]['cant'] == 5, 'apila con lo que habia')
        b, _, av = paso({'t': 'banco', 'accion': 'guardar', 'k': 0, 'a': 30})
        ok(any('not been opened' in x for x in av), f'casilla cerrada: {av}')
        b, _, _ = paso({'t': 'banco', 'accion': 'mover', 'de': 7, 'a': 8, 'n': 2})
        ok(b and b['items'][7]['cant'] == 3 and b['items'][8]['cant'] == 2, 'parte 2 a la 8')
        b, bol, _ = paso({'t': 'banco', 'accion': 'sacar', 'b': 8})
        ok(b and b['items'][8] is None and any(x and x['id'] == 469 and x['cant'] == 2 for x in bol['bolsa']), 'saca a la mochila')
        b, bol, _ = paso({'t': 'banco', 'accion': 'oro', 'n': 600})
        ok(b and b['oro'] == 600 and bol['oro'] == 500, f"guarda 600: {b and b['oro']} / {bol and bol['oro']}")
        b, bol, _ = paso({'t': 'banco', 'accion': 'oro', 'n': -1000})
        ok(b and b['oro'] == 0 and bol['oro'] == 1100, 'saca todo lo que hay (no mas)')
        gm('/item 845 1')                       # Bank Expansion (tramo 0)
        gm('/item 846 1')                       # (tramo 1: de 51 a 75)
        c.drenar(0.6)
        bol = list(c.todos('bolsa'))[-1]
        k = next(i for i, x in enumerate(bol['bolsa']) if x and x['id'] == 845)
        b, _, av = paso({'t': 'usar', 'k': k})
        ok(b and b['abiertas'] == 26 and b['items'][25] is None, f'llave del tramo 0: 26 ({av})')
        k = next(i for i, x in enumerate(bol['bolsa']) if x and x['id'] == 846)
        b, _, av = paso({'t': 'usar', 'k': k})
        ok(any('from 51' in x for x in av), f'la del tramo 1 todavia no: {av}')
        paso({'t': 'banco', 'accion': 'cerrar'})
        b, _, _ = paso({'t': 'banco', 'accion': 'oro', 'n': 10})
        ok(b is None, 'cerrado de nuevo')
        c.s.close()
        time.sleep(1)
        c = entrar(False)
        gm = lambda t: c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})
        b, _, _ = paso({'t': 'chat', 'texto': '/banco', 'canal': 'general'})
        ok(b and b['abiertas'] == 26 and b['items'][0]['id'] == 535 and b['items'][7]['cant'] == 3, 'queda guardado')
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
