"""El libro de BOSS (game/server/jefes.py): el catalogo (los 王 de monster.xml con sus tres tablas de botin), las
muertes por dificultad (S->C 322), que se guardan, y el premio de 9 / 99 / 999 muertes (string 2455).

    python3 game/tests/prueba_jefes.py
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
    puerto = 18112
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

        a, _ = entrar('jefeuno', 'Cazador')

        def paso(msg, s=0.6):
            a.recibidos.clear()
            a.mandar(msg)
            a.drenar(s)
            r = {}
            for x in a.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        a.mandar({'t': 'jefes'})
        cat = a.esperar('jefes_catalogo', timeout=30).get('lista', [])     # la primera vez se arma (2 s en la Mac)
        pan = next((j for j in cat if j['id'] == 24), None)
        ok(len(cat) > 600 and pan and pan['nombre'] == 'Pandora' and pan['nivel'] == 12, f'el catalogo: {len(cat)} jefes, Pandora Lv12')
        ok(pan and len(pan['botin']) == 3 and pan['botin'][0] and pan['botin'][0][0]['id'] == 114, 'sus tres tablas (Easy: Giant Ax 114 primero)')
        r = paso({'t': 'chat', 'texto': '/jefe 24 8 0', 'canal': 'general'})
        ok(r.get('jefes') and r['jefes'][-1]['muertes']['24'] == [8, 0, 0], 'cuenta en Normal')
        r = paso({'t': 'chat', 'texto': '/jefe 24 2 2', 'canal': 'general'})
        ok(r['jefes'][-1]['muertes']['24'] == [8, 0, 2], 'y en Excellent')
        import importlib
        sys.path.insert(0, str(RAIZ / 'game' / 'server'))
        jf = importlib.import_module('jefes')
        p = {'jefes': {'24': [8, 0, 0]}}
        ok(jf.bono(p, 24) == 0, '8 muertes: sin premio')
        p['jefes']['24'] = [8, 0, 2]
        ok(jf.bono(p, 24) == 5, '10: 5 %')
        p['jefes']['24'] = [99, 0, 0]
        ok(jf.bono(p, 24) == 10, '99: 10 %')
        p['jefes']['24'] = [500, 500, 0]
        ok(jf.bono(p, 24) == 15, '1000: 15 %')
        a.s.close()
        a2, _ = None, None
        c = Cliente(puerto=puerto)
        c.mandar({'t': 'entrar', 'usuario': 'jefeuno', 'clave': 'clave123'})
        c.esperar('login')
        m = c.esperar('personajes', cond=lambda m: m['lista'])
        c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        j = c.esperar('jefes', timeout=60)
        ok(j.get('todo') and j['muertes'].get('24') == [8, 0, 2], 'al volver a entrar llegan las muertes guardadas')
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
