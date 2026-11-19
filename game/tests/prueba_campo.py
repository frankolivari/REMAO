"""El Holy Battlefield (game/server/campo.py y rojoblanco.py, mapa 65): la inscripcion con Lady Justice (64) gasta una
Mark of Hope y reparte las legiones (97); el robo del cristal enemigo (evento 2 / 52: 90 y el estado 5727 / 5792), la
entrega al general propio (evento 4 / 54: 53 + 86) suma uno; el estado 5792 vale como 5727 (mismo 高權位); morir con el
cristal lo devuelve; las puertas con Building Materials (89, 55 / 57); el fin reparte EXP y creditos.

    python3 game/tests/prueba_campo.py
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
    puerto = 18141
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

        a, _ = entrar('campouno', 'Rojo')
        b, _ = entrar('campodos', 'Blanco')
        for c in (a, b):
            gm(c, '/nivel 40')
            gm(c, '/item 2428 1')
            gm(c, '/ir 64', 2)
        r = gm(a, '/campo 65 inscripcion 5', 1)
        ok(any('Registration for Holy Battlefield begins' in t for t in avisos(r)), f'abre la inscripcion (2603) {avisos(r)[:2]}')

        # la inscripcion: el guion de Lady Justice (D1000006 -> D1000042: saca la 2428 y 97)
        r = gm(a, '/accion 9 2428 1', 0.5)
        r = gm(a, '/accion 97 65 51 1', 2)
        ok(r.get('mapa') and r['mapa'][-1]['id'] == 65, 'A entra al 65')
        ta = 1 if any('Epimetheus' in t for t in avisos(r)) else 2
        r = gm(b, '/accion 97 65 51 1', 2)
        tb = 1 if any('Epimetheus' in t for t in avisos(r)) else 2
        ok(ta != tb, f'legiones repartidas: A {ta}, B {tb}')
        mk = [x for x in r.get('campo_marcador', [])]
        ok(mk and mk[-1]['equipo'] == tb and mk[-1]['cristales'] == {'1': 0, '2': 0}, 'el marcador llega al entrar')

        r = gm(a, '/campo 65 combate 30', 1)
        ok(any('battle on the Holy Battlefield begins' in t for t in avisos(r)), 'empieza el combate (2605)')
        # el que esta en la legion 1 roba el cristal del 2 (evento 2) y lo entrega a Epimetheus (evento 54)
        uno, dos = (a, b) if ta == 1 else (b, a)
        r = gm(uno, '/evento 2 3', 1)
        mk = [x for x in r.get('campo_marcador', [])]
        ok(mk and mk[-1]['portadores'], f'roba el cristal (90) {mk[-1]["portadores"] if mk else None}')
        r = gm(uno, '/evento 54 3', 1)
        mk = [x for x in r.get('campo_marcador', [])]
        ok(mk and mk[-1]['cristales']['1'] == 1 and not mk[-1]['portadores'], 'lo entrega a Epimetheus: 1-0')
        # el de la legion 2 con el 5792: Prometheus (evento 4) pide 5727; es el mismo estado
        r = gm(dos, '/evento 52 3', 1)
        r = gm(dos, '/evento 4 3', 1)
        mk = [x for x in r.get('campo_marcador', [])]
        ok(mk and mk[-1]['cristales']['2'] == 1, 'el 5792 entrega en Prometheus: 1-1')
        # robar y morir: el cristal vuelve
        gm(uno, '/evento 2 3', 1)
        r = gm(uno, '/morir', 1.5)
        mk = [x for x in r.get('campo_marcador', [])]
        ok(mk and not mk[-1]['portadores'], 'al morir lo suelta (2614)')
        uno.drenar(4)
        ok(any(x['t'] == 'revivio' for x in uno.recibidos), 'revive solo a los 3 s (2626)')
        # las puertas: 20 materiales para la #1
        gm(uno, '/item 7416 12')
        r = gm(uno, '/accion 89 1', 1)
        mk = [x for x in r.get('campo_marcador', [])]
        ok(mk and mk[-1]['puertas']['%d:1' % 1]['falta'] == 8, 'pone 12 de 20 en la puerta 1')
        gm(uno, '/item 7416 10')
        r = gm(uno, '/accion 89 1', 1.5)
        mk = [x for x in r.get('campo_marcador', [])]
        ok(mk and mk[-1]['puertas']['1:1']['viva'], f'la puerta 1 queda en pie (2621) {avisos(r)[:1]}')
        guardias = [x['e'] for x in r.get('aparece', []) if x['e'].get('tipo') == 'monstruo']
        ok(len(guardias) == 2, f'salen sus dos guardias ({[g.get("nombre") for g in guardias]})')
        if guardias:
            r = gm(dos, f"/matar {guardias[0]['id']}", 1)
            mk = [x for x in r.get('campo_marcador', [])]
            ok(mk and not mk[-1]['puertas']['1:1']['viva'] and mk[-1]['puertas']['1:1']['falta'] == 20,
               f'un guardia muerto tira la puerta (2619) {avisos(r)[:1]}')
        # jugador contra jugador: las dos legiones se pegan en el combate
        gm(dos, '/ir 65 230 116', 2)
        dos.recibidos.clear()
        gm(uno, '/ir 65 228 115', 2)
        dos.drenar(1)
        ents = [x.get('e') or x for x in dos.recibidos if x['t'] in ('aparece', 'entidad')]
        e_uno = [e for e in ents if e.get('tipo') == 'jugador' and e.get('bando') == 1]
        ok(e_uno, 'los jugadores del 65 traen su legion (bando)')
        hp0 = None
        if e_uno:
            gm(dos, '/nivel 80')
            r = paso(dos, {'t': 'atacar', 'id': e_uno[-1]['id']}, 4)
            golpes = [x for x in r.get('golpe', []) if x.get('tgt') == e_uno[-1]['id']]
            ok(golpes, f'la legion 2 le pega a la 1 ({len(golpes)} golpes)')
        # el fin: gana nadie (1-1) -> empate, EXP y creditos
        r = gm(a, '/campo 65 fin', 1.5)
        fin = r.get('campo_fin', [{}])[-1]
        ok(fin.get('ganador') == 0 and len(fin.get('ranking', [])) == 2, f'termina empatado con su ranking {fin.get("ganador")}')
        ok(any('draw' in t.lower() for t in avisos(r)), 'avisa el empate (2607)')
    finally:
        srv.terminate()
        srv.wait()
    print(f'\nFALLOS: {fallos}')


if __name__ == '__main__':
    main()
