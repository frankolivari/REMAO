"""El Guardian de las Green Vine Ruins (game/server/guardian.py, server/battlefield5.xml): sin gremio no se entra
(57659); con gremio cada uno a su copia; el elfo esta; BF5_ACTION 114 empieza; sale la primera ola por su ruta; matar
la ola pasa a la siguiente; si muere el elfo se pierde (57670) y se vuelve al principio del jefe; morir ahi revive solo.

    python3 game/tests/prueba_guardian.py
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

        a, _ = entrar('guardauno', 'Guardia')
        ga = lambda t: a.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def paso(c, msg, s=0.6):
            c.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            r = {}
            for x in c.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        r = paso(a, {'t': 'chat', 'texto': '/ir 155', 'canal': 'general'}, 1.5)
        ok(not r.get('mapa') and any('guild' in t.lower() for t in avisos(r)), f'sin gremio no entra (57659) {avisos(r)[:1]}')
        ga('/nivel 60'); ga('/oro 500000'); ga('/item 6828 3')
        a.drenar(0.8)
        paso(a, {'t': 'gremio_crear', 'nombre': 'Verde', 'logo': 2})
        r = paso(a, {'t': 'chat', 'texto': '/ir 155', 'canal': 'general'}, 3)
        ok(r.get('mapa') and r['mapa'][-1]['id'] == 155, 'con gremio entra al 155')
        ents = []
        for x in r.get('entidades', []):
            ents += x['lista']
        elfo = [e for e in ents if e.get('nombre') == 'Green Vine Elf']
        a.drenar(1.5)
        if not elfo:
            elfo = [x['e'] for x in a.recibidos if x['t'] == 'aparece' and x['e'].get('nombre') == 'Green Vine Elf']
        ok(bool(elfo), 'el Green Vine Elf esta')
        r = paso(a, {'t': 'chat', 'texto': '/accion 114 1', 'canal': 'general'}, 3.5)
        nuevos = [x['e'] for x in r.get('aparece', []) if x['e'].get('tipo') == 'monstruo']
        ok(any('defence begins' in t for t in avisos(r)), f'114: empieza ({avisos(r)[:2]})')
        ok(len(nuevos) >= 3, f"sale la ola 1 ({sorted(set(e['nombre'] for e in nuevos))})")
        # matar la ola con el comando de pruebas
        a.mandar({'t': 'chat', 'texto': '/matar_todo', 'canal': 'general'})
        a.drenar(4)
        av = [x['texto'] for x in a.recibidos if x['t'] == 'aviso']
        ap = [x['e'] for x in a.recibidos if x['t'] == 'aparece' and x['e'].get('tipo') == 'monstruo']
        ok(len(ap) >= 3, f'sin la ola 1 sale la 2 ({len(ap)})')
        # matar al elfo: se pierde
        r = paso(a, {'t': 'chat', 'texto': '/matar_elfo', 'canal': 'general'}, 2.5)
        ok(any('failed' in t for t in avisos(r)), f'muere el elfo: 57670 ({avisos(r)[:2]})')
        r = paso(a, {'t': 'chat', 'texto': '/accion 114 1', 'canal': 'general'}, 3.5)
        ok(any('Wave 1 ' in t for t in avisos(r)), f'vuelve a la ola 1 del jefe ({avisos(r)[:1]})')
        err = open(datos / 'srv.log').read()
        ok('Traceback' not in err, 'servidor sin errores' + ('' if 'Traceback' not in err else err[err.index('Traceback'):][:600]))
    finally:
        srv.terminate()
    print(f'FALLOS: {fallos}')
    raise SystemExit(1 if fallos else 0)


if __name__ == '__main__':
    main()
