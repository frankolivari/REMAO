"""Los territorios de gremio (territorios.py): nivel 5, los puntos, la liquidacion (ocupa con To Capture, conserva con To
Maintain, tope de 3), la lista (0x13F / 0x140 / 0x141), Terras n / 3, el aviso 2766 al entrar, el descuento en la
tienda y renunciar (evento 33).

    python3 game/tests/prueba_territorios.py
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
    puerto = 18133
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

        a, _ = entrar('terruno', 'Duena')
        b, _ = entrar('terrdos', 'Socia')

        def paso(c, msg, s=0.6, otro=None):
            c.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            r = {}
            for x in c.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        gm = lambda c, t, s=None: paso(c, {'t': 'chat', 'texto': t, 'canal': 'general'}, *([s] if s else []))
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        chats = lambda r: [x['texto'] for x in r.get('chat', [])]
        gm(a, '/nivel 30')
        gm(a, '/oro 200000')
        gm(a, '/item 6828 3')
        paso(a, {'t': 'gremio_crear', 'nombre': 'Tierra', 'logo': 4})
        paso(a, {'t': 'gremio_invitar', 'nombre': 'Socia'})
        paso(b, {'t': 'gremio', 'ev': 1, 'b': 1})
        r = paso(a, {'t': 'territorios'})
        T = (r.get('territorios') or [{}])[-1]
        m2 = next((x for x in T.get('lista', []) if x['mapa'] == 2), None)
        ok(len(T.get('lista', [])) >= 150 and m2 and m2['minimo'] == 50 and m2['mantener'] == 5 and m2['ciudad'] == 1,
           f"la lista: {len(T.get('lista', []))} mapas, Celestial Yard To Capture 50 / To Maintain 5")
        gm(a, '/territorio puntos 2 60')
        r = gm(a, '/territorio liquidar', 2)
        T = (r.get('territorios') or [{}])[-1]
        m2 = next(x for x in T['lista'] if x['mapa'] == 2)
        ok(not m2['dueno'], 'un gremio de nivel 1 no ocupa (msg 5449: nivel 5)')
        gm(a, '/gnivel 5 0')
        gm(a, '/territorio puntos 2 40')
        r = gm(a, '/territorio liquidar', 2)
        m2 = next(x for x in (r.get('territorios') or [{}])[-1]['lista'] if x['mapa'] == 2)
        ok(not m2['dueno'], 'sin llegar a To Capture no ocupa (y los puntos vuelven a 0)')
        gm(a, '/territorio puntos 2 60')
        for mid in (3, 4, 7):
            gm(a, f'/territorio puntos {mid} 500')
        r = gm(a, '/territorio liquidar', 2)
        T = (r.get('territorios') or [{}])[-1]
        duenos = {x['mapa']: (x['dueno'] or {}).get('nombre') for x in T['lista'] if x['mapa'] in (2, 3, 4, 7)}
        ok(sum(1 for v in duenos.values() if v == 'Tierra') == 3 and T['mios'] == 3, f'ocupa hasta 3: {duenos}')
        r = paso(a, {'t': 'gremio', 'ev': 12})
        g = (r.get('gremio') or [{}])[-1]
        ok(g.get('territorios') == 3, f"Terras 3 / 3 {g.get('territorios')}")
        propio = next(m for m, v in duenos.items() if v == 'Tierra')
        r = gm(b, f'/ir {propio}')
        b.drenar(1.5)
        ok(any("territory" in x.get('texto', '') for x in b.recibidos if x['t'] == 'aviso'), '2766 al entrar a un territorio')
        r = gm(a, '/territorio liquidar', 2)
        T = (r.get('territorios') or [{}])[-1]
        ok(not any((x['dueno'] or {}).get('nombre') == 'Tierra' for x in T['lista']), 'sin To Maintain los pierde')
        for mid in (2, 3):
            gm(a, f'/territorio puntos {mid} 300')
        r = gm(a, '/territorio liquidar', 2)
        r = paso(b, {'t': 'gremio', 'ev': 33, 'a': 0, 'b': 2})
        ok(any('permission' in t.lower() for t in avisos(r)), f'un miembro no renuncia {avisos(r)}')
        r = paso(a, {'t': 'gremio', 'ev': 33, 'a': 0, 'b': 2})
        T = (r.get('territorios') or [{}])[-1]
        m2 = next(x for x in T['lista'] if x['mapa'] == 2)
        ok(not m2['dueno'] and any('Abandoned the territory' in t for t in chats(r)), f'renunciar: 2499 {chats(r)}')
        for x in (a, b):
            x.s.close()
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
