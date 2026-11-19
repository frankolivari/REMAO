"""Corre el servidor del juego con cProfile durante N segundos y muestra lo que mas tiempo se lleva.

    python3 tools/perfil_servidor.py 70 &          # el servidor (MAO_PUERTO, MAO_DATOS como siempre)
    python3 tools/carga.py 8095 12 40              # 12 jugadores de prueba durante 40 s
Al terminar escribe <datos>/perfil.out y la tabla ordenada por tiempo propio.
"""
import cProfile
import os
import pathlib
import pstats
import sys
import threading

RAIZ = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / 'game' / 'server'))
SEG = float(sys.argv[1]) if len(sys.argv) > 1 else 60
sys.argv = ['main.py']
import main  # noqa: E402
from saves import DATOS  # noqa: E402

pr = cProfile.Profile()


def parar():
    pr.disable()
    salida = pathlib.Path(DATOS) / 'perfil.out'
    pr.dump_stats(salida)
    pstats.Stats(str(salida)).sort_stats('tottime').print_stats(30)
    os._exit(0)


threading.Timer(SEG, parar).start()
pr.enable()
main.main()
