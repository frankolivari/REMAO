"""Descomponer (game/server/descomponer.py): Small Horse (24, amarillo, 分解對應 4070 -> 12450 x18 / 36 / 54) en la casilla,
romper, los resultados y "Get them all"; un objeto sin 分解對應 no (2459) y romper sin objeto (2376).

    python3 game/tests/prueba_descomp.py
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
    puerto = 18115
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

        a, _ = entrar('descompuno', 'Desarmador')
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
        ga('/item 24 3')
        ga('/item 1001 1')
        a.drenar(0.8)
        bol = list(a.todos('bolsa'))[-1]
        r = paso({'t': 'descomp', 'accion': 'romper'})
        ok(any('disassembly position' in x for x in avisos(r)), 'sin objeto: 2376')
        r = paso({'t': 'descomp', 'accion': 'poner', 'k': donde(bol['bolsa'], 1001)})
        ok(any('cannot be broken down' in x for x in avisos(r)), 'una pocion no: 2459')
        sacados = 0
        for _ in range(3):
            bol = list(a.todos('bolsa'))[-1] if any(x['t'] == 'bolsa' for x in a.recibidos) else bol
            r = paso({'t': 'descomp', 'accion': 'poner', 'k': donde(bol['bolsa'], 24)})
            if r.get('bolsa'):
                bol = r['bolsa'][-1]
            ok(r.get('descomp') and r['descomp'][-1]['obj'] and r['descomp'][-1]['obj']['id'] == 24, 'el caballo en la casilla')
            r = paso({'t': 'descomp', 'accion': 'romper'})
            d = r['descomp'][-1]
            ok(not d['obj'] and all(x['id'] == 12450 and x['cant'] in (18, 36, 54) for x in d['res']), f"se rompe: {[(x['id'], x['cant']) for x in d['res']]}")
            sacados += sum(x['cant'] for x in d['res'])
            r = paso({'t': 'descomp', 'accion': 'tomar'})
            if r.get('bolsa'):
                bol = r['bolsa'][-1]
            ok(not r['descomp'][-1]['res'], 'Get them all')
        tiene = sum(x['cant'] for x in bol['bolsa'] if x and x['id'] == 12450)
        ok(tiene == sacados, f'en la mochila: {tiene} == {sacados}')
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
