"""El deposito del gremio (game/server/almacen_gremio.py) con dos jugadores: sin nivel 3 no hay pestana, con nivel 3
si; guardar un objeto y plata; uno a la vez (682); un miembro sin el permiso "Bank" no saca; el presidente si; el
registro; Bank Expansion I suma 5 casillas.

    python3 game/tests/prueba_almacen.py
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
    puerto = 18131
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

        a, _ = entrar('almacenuno', 'Tesorero')
        b, _ = entrar('almacendos', 'Socio')
        ga = lambda t: a.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})
        gb = lambda t: b.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def paso(c, msg, s=0.6):
            c.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            r = {}
            for x in c.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        ga('/nivel 25'); ga('/oro 500000'); ga('/item 6828 3'); ga('/item 1101 1')
        a.drenar(0.8)
        paso(a, {'t': 'gremio_crear', 'nombre': 'Cofre', 'logo': 2})
        paso(a, {'t': 'gremio_invitar', 'nombre': 'Socio'})
        b.drenar(0.5)
        paso(b, {'t': 'gremio', 'ev': 1, 'b': 1})
        a.drenar(0.5)
        banco = lambda r: (r.get('banco') or [{}])[-1]
        r = paso(a, {'t': 'chat', 'texto': '/accion 22', 'canal': 'general'})
        ok(banco(r).get('pestanas') is False, f"nivel 1: el deposito sin pestana del gremio ({banco(r).get('pestanas')})")
        r = paso(a, {'t': 'banco', 'accion': 'pestana', 'gremio': True})
        ok(not r.get('banco') and avisos(r), f'nivel 1: no se abre ({avisos(r)})')
        ga('/gnivel 3 2')
        a.drenar(0.5)
        r = paso(a, {'t': 'chat', 'texto': '/accion 22', 'canal': 'general'})
        ok(banco(r).get('pestanas') is True, 'nivel 3: aparece la pestana Guild')
        r = paso(a, {'t': 'banco', 'accion': 'pestana', 'gremio': True})
        v = banco(r)
        ok(v.get('modo') == 'gremio' and v.get('abiertas') == 20 and 'Guild' in v.get('titulo', ''), f"el deposito del gremio (685, 20 casillas) {v.get('titulo')} {v.get('abiertas')}")
        bolsa = (a.recibidos and [x for x in a.recibidos if x['t'] == 'bolsa']) or []
        r = paso(a, {'t': 'chat', 'texto': '/pos', 'canal': 'general'})
        a.mandar({'t': 'chat', 'texto': '/item 1101 1', 'canal': 'general'})
        m = a.esperar('bolsa')
        k = next(i for i, x in enumerate(m['bolsa']) if x and x['id'] == 1101)
        r = paso(a, {'t': 'banco', 'accion': 'guardar', 'k': k})
        v = banco(r)
        ok(any(x and x.get('id') == 1101 for x in v.get('items', [])), 'guardar un objeto')
        r = paso(a, {'t': 'banco', 'accion': 'oro', 'n': 1000})
        ok(banco(r).get('oro') == 1000, f"guardar plata ({banco(r).get('oro')})")
        b.mandar({'t': 'chat', 'texto': '/accion 22', 'canal': 'general'})
        b.drenar(0.6)
        r = paso(b, {'t': 'banco', 'accion': 'pestana', 'gremio': True})
        ok(not r.get('banco') and any('Tesorero' in t for t in avisos(r)), f'uno a la vez: 682 ({avisos(r)})')
        paso(a, {'t': 'banco', 'accion': 'cerrar'})
        r = paso(b, {'t': 'banco', 'accion': 'pestana', 'gremio': True})
        v = banco(r)
        ok(v.get('modo') == 'gremio' and v.get('puede_items') is False, 'cerrado por el otro, el socio entra (sin permiso Bank)')
        j = next(i for i, x in enumerate(v.get('items', [])) if x and x.get('id') == 1101)
        r = paso(b, {'t': 'banco', 'accion': 'sacar', 'b': j})
        ok(not r.get('banco') and avisos(r), f'sin el permiso no saca ({avisos(r)})')
        r = paso(b, {'t': 'banco', 'accion': 'oro', 'n': -500})
        ok(not r.get('banco') and avisos(r), 'sin el permiso no saca plata')
        paso(b, {'t': 'banco', 'accion': 'cerrar'})
        a.mandar({'t': 'chat', 'texto': '/accion 22', 'canal': 'general'})
        a.drenar(0.6)
        paso(a, {'t': 'banco', 'accion': 'pestana', 'gremio': True})
        r = paso(a, {'t': 'banco', 'accion': 'sacar', 'b': j})
        v = banco(r)
        ok(not any(x and x.get('id') == 1101 for x in v.get('items', [])), 'el presidente saca')
        log = v.get('log', [])
        ok(len(log) >= 3 and log[0]['accion'] == 'guardo' and log[-1]['accion'] == 'saco', f"el registro ({[x['accion'] for x in log]})")
        r = paso(a, {'t': 'gremio_skill', 'id': 6013})
        ok(any('Requires' in t for t in avisos(r)), f'Bank Expansion pide Experience Sharing I antes ({avisos(r)})')
        paso(a, {'t': 'gremio_skill', 'id': 6011})
        r = paso(a, {'t': 'gremio_skill', 'id': 6013})
        paso(a, {'t': 'banco', 'accion': 'pestana', 'gremio': False})
        r = paso(a, {'t': 'banco', 'accion': 'pestana', 'gremio': True})
        ok(banco(r).get('abiertas') == 25, f"Bank Expansion I: 25 casillas ({banco(r).get('abiertas')})")
        err = open(datos / 'srv.log').read()
        ok('Traceback' not in err, 'servidor sin errores')
    finally:
        srv.terminate()
    print(f'FALLOS: {fallos}')
    raise SystemExit(1 if fallos else 0)


if __name__ == '__main__':
    main()
