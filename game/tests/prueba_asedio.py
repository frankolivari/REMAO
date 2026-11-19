"""La guerra de ciudades (game/server/asedio.py, mapa 66): el gremio se anota de atacante (103) y entra a su base; los
puntos por lado (104, 63); al final el atacante con mas puntos se queda con la ciudad (66, 2676) y la siguiente vez
defiende (65 = 3) y suma defensas (64); los lados se pelean entre ellos y los soldados no atacan a los suyos.

    python3 game/tests/prueba_asedio.py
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
    puerto = 18143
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

        def paso(c, msg, s=0.6):
            c.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            r = {}
            for x in c.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        gm = lambda c, t, s=0.6: paso(c, {'t': 'chat', 'texto': t, 'canal': 'general'}, s)
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]

        a, _ = entrar('asediouno', 'Sitiador')
        gm(a, '/regla as_formacion 0')                # esta prueba es la de los puntos (prueba_asedio2: la formacion)
        b, _ = entrar('asediodos', 'Defensor')
        for c, gn in ((a, 'Sitio'), (b, 'Muralla')):
            gm(c, '/nivel 60'); gm(c, '/oro 500000'); gm(c, '/item 6828 3')
            paso(c, {'t': 'gremio_crear', 'nombre': gn, 'logo': 2})
        r = gm(a, '/campo 66 inscripcion 5', 1)
        ok(any('is now open' in t for t in avisos(r)), f'abre la inscripcion (2669) {avisos(r)[:1]}')
        gm(a, '/accion 103 66 4')
        r = gm(a, '/campo 66 combate 30', 1)
        r = gm(a, '/accion 3 66 2', 3)
        ok(r.get('mapa') and r['mapa'][-1]['id'] == 66, 'el atacante entra al 66')
        mk = r.get('campo_marcador', [{}])[-1]
        ok(mk.get('tipo') == 'asedio' and mk.get('lado') == 4, f"es atacante (lado 4) {mk.get('lado')}")
        x, y = r['mapa'][-1].get('x'), r['mapa'][-1].get('y')
        r = gm(a, '/pos', 0.5)
        pos = avisos(r)[-1] if avisos(r) else ''
        ok('(4' in pos or '(5' in pos, f'aparece en la base atacante (TAG 104, x 479-513) {pos}')
        r = gm(a, '/accion 104 43 30', 0.6)
        mk = r.get('campo_marcador', [{}])[-1]
        ok(mk.get('puntos', {}).get('4') == 30, f"30 puntos al atacante {mk.get('puntos')}")
        r = gm(a, '/campo 66 fin', 1.5)
        ok(any('Sitio holds the city' in t for t in avisos(r)), f'el atacante se queda con la ciudad (2676) {avisos(r)[:2]}')
        a.drenar(31)
        # segunda vuelta: Sitio defiende, Muralla ataca
        gm(a, '/campo 66 inscripcion 5', 1)
        gm(b, '/accion 103 66 4')
        gm(a, '/campo 66 combate 30', 1)
        r = gm(a, '/accion 3 66 2', 3)
        mk = r.get('campo_marcador', [{}])[-1]
        ok(mk.get('lado') == 3 and mk.get('dueno') == 'Sitio', f"ahora defiende (lado 3) {mk.get('lado')} {mk.get('dueno')}")
        r = gm(b, '/accion 3 66 2', 3)
        ok(r.get('mapa') and r['mapa'][-1]['id'] == 66, 'el nuevo atacante entra')
        gm(b, '/ir 66 302 161', 2)
        b.recibidos.clear()
        gm(a, '/ir 66 300 160', 2)
        b.drenar(1)
        ents = [x['e'] for x in b.recibidos if x['t'] == 'aparece']
        rival = [e for e in ents if e.get('tipo') == 'jugador' and e.get('nombre') == 'Sitiador']
        ok(rival and rival[-1].get('bando') == 3, 'el defensor trae su lado (3)')
        if rival:
            r = paso(b, {'t': 'atacar', 'id': rival[-1]['id']}, 4)
            ok([x for x in r.get('golpe', []) if x.get('tgt') == rival[-1]['id']], 'el atacante le pega al defensor')
        gm(a, '/accion 104 43 10')
        r = gm(a, '/campo 66 fin', 1.5)
        ok(any('Sitio holds the city (defense #2)' in t for t in avisos(r)), f'el defensor aguanta: 2 defensas {avisos(r)[:2]}')
    finally:
        srv.terminate()
        srv.wait()
    print(f'\nFALLOS: {fallos}')


if __name__ == '__main__':
    main()
