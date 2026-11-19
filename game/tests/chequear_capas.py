"""Crea un personaje de cada clase en un servidor propio y pide los sprites de sus capas (wait): dice cuales no
cargan. Sirve para ver que el muneco (pelo, ropa, arma inicial) se dibuja entero.

    python3 game/tests/chequear_capas.py
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.request

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
from cliente_ws import Cliente  # noqa: E402


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18094
    env = dict(os.environ, MAO_DATOS=str(datos), MAO_PUERTO=str(puerto), MAO_DEBUG='1')
    srv = subprocess.Popen([sys.executable, str(RAIZ / 'game' / 'server' / 'main.py')], env=env,
                           stdout=open(datos / 'srv.log', 'w'), stderr=subprocess.STDOUT)
    fallos = 0
    try:
        for _ in range(60):
            try:
                c = Cliente(puerto=puerto)
                break
            except OSError:
                time.sleep(0.5)
        c.mandar({'t': 'entrar', 'usuario': 'capas', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        c.esperar('personajes')
        for clase in (1, 2, 3, 4, 13, 16):
            for gen in ('g', 'b'):
                c.mandar({'t': 'crear_pj', 'nombre': f'C{clase}{gen}x', 'genero': gen, 'pelo': 0, 'color_pelo': 0, 'piel': 0,
                          'clase': clase})
                m = c.esperar('personajes', cond=lambda m: any(p['nombre'] == f'C{clase}{gen}x' for p in m['lista']))
                p = next(p for p in m['lista'] if p['nombre'] == f'C{clase}{gen}x')
                malas = []
                for capa in p['capas']:
                    sid = capa['id'] if isinstance(capa, dict) else capa
                    try:
                        urllib.request.urlopen(f'http://127.0.0.1:{puerto}/api/sprite/{sid}/wait.json', timeout=30)
                    except Exception as e:
                        malas.append((sid, (capa.get('e') if isinstance(capa, dict) else ''), str(e)[:40]))
                print(f'clase {clase} {gen}: {len(p["capas"])} capas', 'MAL ' + str(malas) if malas else 'ok')
                fallos += bool(malas)
                c.mandar({'t': 'borrar_pj', 'id': p['id']})
                c.esperar('personajes')
    finally:
        srv.terminate()
    print('\nFALLOS:', fallos)


if __name__ == '__main__':
    main()
