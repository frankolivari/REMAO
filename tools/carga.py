"""Jugadores de prueba para medir el servidor: cada uno crea su cuenta y su personaje, va al mapa 2 (con monstruos) y se
queda ahi (los monstruos agresivos le pegan).

    python3 tools/carga.py <puerto> <jugadores> <segundos>
El servidor tiene que estar en modo debug (MAO_DEBUG=1) para el comando /ir.
"""
import pathlib
import random
import sys
import threading
import time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'game' / 'tests'))
from cliente_ws import Cliente  # noqa: E402

P, N, S = int(sys.argv[1]), int(sys.argv[2]), float(sys.argv[3])


def bot(i):
    c = Cliente(puerto=P)
    u = f'carga{i}_{random.randint(1000, 9999)}'
    c.mandar({'t': 'entrar', 'usuario': u, 'clave': 'clave123', 'crear': True})
    c.esperar('login')
    c.esperar('personajes')
    c.mandar({'t': 'crear_pj', 'nombre': 'Cg' + u[5:].replace('_', ''), 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0,
              'clase': 1})
    m = c.esperar('personajes', cond=lambda m: m['lista'])
    c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
    c.esperar('mapa', timeout=60)
    c.mandar({'t': 'chat', 'texto': '/ir 2', 'canal': 'general'})
    c.esperar('mapa', timeout=60)
    fin = time.time() + S
    while time.time() < fin:
        c.drenar(1.0)
        c.recibidos.clear()


for i in range(N):
    threading.Thread(target=bot, args=(i,), daemon=True).start()
    time.sleep(0.3)
time.sleep(S + 20)
