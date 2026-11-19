"""Recoleccion (game/server/recolectar.py) por WebSocket con un servidor propio: los nodos 物產 aparecen como
entidades 'recurso' con su dibujo, recolectar tarda 採集時間, da algo de la tabla (o nada), y el nodo se agota
despues de 開採上限 veces (Copper (M): 6).

    python3 game/tests/prueba_recolectar.py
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
    puerto = 18104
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
        c.mandar({'t': 'entrar', 'usuario': 'minera', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        c.esperar('personajes')
        c.mandar({'t': 'crear_pj', 'nombre': 'Minera', 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
        m = c.esperar('personajes', cond=lambda m: m['lista'])
        c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        c.esperar('mapa', timeout=60)
        c.esperar('bolsa')
        c.recibidos.clear()
        c.mandar({'t': 'chat', 'texto': '/regla monstruos_agresivos 0', 'canal': 'general'})
        c.mandar({'t': 'chat', 'texto': '/ir 4 37 81', 'canal': 'general'})
        mp = c.esperar('mapa', timeout=60)
        c.drenar(1.5)
        ents = [e for x in c.todos('entidades') for e in x['lista']]
        ents += [x['e'] for x in c.todos('aparece')]
        rec = [e for e in ents if e.get('tipo') == 'recurso']
        nodo = min(rec, key=lambda e: abs(e['x'] - 36) + abs(e['y'] - 81)) if rec else None
        ok(nodo and nodo['nombre'] == 'Copper (M)' and nodo.get('dibujo') == 61002, f"el nodo: {nodo}")
        if not nodo:
            return 1
        res = []
        for k in range(6):
            c.recibidos.clear()
            c.mandar({'t': 'recolectar', 'id': nodo['id']})
            c.drenar(2.2)
            tr = list(c.todos('trabaja'))
            av = [x['texto'] for x in c.todos('aviso')]
            res.append((bool(tr) and tr[0]['ms'] == 1000, av[-1:] if av else []))
            if k == 5:
                ok(any(x.get('id') == nodo['id'] for x in c.todos('desaparece')), 'a las 6 se agota')
        ok(all(r[0] for r in res), f'cada una tarda 1 s: {res}')
        ok(any('Obtain' in ''.join(r[1]) for r in res), 'da cobre (u otra cosa de la tabla)')
        c.recibidos.clear()
        c.mandar({'t': 'recolectar', 'id': nodo['id']})
        c.drenar(1.2)
        ok(not list(c.todos('trabaja')), 'agotado no se recolecta')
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
