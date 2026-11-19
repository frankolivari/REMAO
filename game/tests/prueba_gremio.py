"""El gremio (game/server/gremio.py) por WebSocket con dos jugadores: crear sin los requisitos no (656), crear
(686, gasta 50.000 y el Magic Crystal), invitar y aceptar (672), la lista de miembros, ascender (cuadro, vice; a
presidente no: 653), el canal de gremio, el boletin, donar (reputacion), subir de nivel con la accion 77, salir
(673, con la espera de 24 h) y disolver (678).

    python3 game/tests/prueba_gremio.py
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
    puerto = 18110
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

        a, _ = entrar('gremiouno', 'Fundador')
        b, _ = entrar('gremiodos', 'Recluta')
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
        lineas = lambda r: [x['texto'] for x in r.get('chat', [])]
        r = paso(a, {'t': 'gremio_crear', 'nombre': 'Angeles', 'logo': 3})
        ok(r.get('gremio_creado') and r['gremio_creado'][0]['codigo'] == 106, f'sin nivel 21 no: 656 {avisos(r)}')
        ga('/nivel 25')
        ga('/oro 200000')
        ga('/item 6828 3')
        a.drenar(0.8)
        r = paso(a, {'t': 'gremio_crear', 'nombre': 'Mal Nombre', 'logo': 3})
        ok(r['gremio_creado'][0]['codigo'] == 104, 'con espacios no: 654')
        r = paso(a, {'t': 'gremio_crear', 'nombre': 'Angeles', 'logo': 3})
        ok(r.get('gremio_creado') and r['gremio_creado'][0]['codigo'] == 0 and any('created successfully' in t for t in avisos(r)), 'crea: 686')
        g = r.get('gremio', [{}])[-1]
        ok(g.get('nombre') == 'Angeles' and g.get('nivel') == 1 and g.get('max') == 10 and g['yo']['rango'] == 0, f'los datos (86) {g.get("nivel")} {g.get("max")}')
        ok(r['bolsa'][-1]['oro'] == 200100 - 50000, 'gasta 50.000')
        r = paso(b, {'t': 'gremio_crear', 'nombre': 'Angeles', 'logo': 1})
        r = paso(a, {'t': 'gremio_invitar', 'nombre': 'Recluta'})
        b.drenar(0.4)
        inv = [x for x in b.recibidos if x['t'] == 'gremio_invitacion']
        ok(inv and 'Angeles' in inv[-1]['texto'], 'el invitado recibe 643')
        a.recibidos.clear()
        r = paso(b, {'t': 'gremio', 'ev': 1, 'b': 1})
        a.drenar(0.3)
        ok(any('joined the guild' in t for t in lineas(r)), f'entra: 672 {lineas(r)}')
        mb = [x for x in a.recibidos if x['t'] == 'gremio_miembros']
        ok(mb and len(mb[-1]['lista']) == 2, 'la lista tiene a los dos')
        rid = next(x['id'] for x in mb[-1]['lista'] if x['nombre'] == 'Recluta')
        r = paso(a, {'t': 'gremio', 'ev': 4, 'a': rid})
        mb = r['gremio_miembros'][-1]['lista']
        ok(next(x['rango'] for x in mb if x['id'] == rid) == 2, 'ascender: cuadro')
        r = paso(a, {'t': 'gremio', 'ev': 4, 'a': rid})
        mb = r['gremio_miembros'][-1]['lista']
        ok(next(x['rango'] for x in mb if x['id'] == rid) == 1, 'ascender: vice')
        r = paso(a, {'t': 'gremio', 'ev': 4, 'a': rid})
        ok(any('president' in t for t in avisos(r)), 'a presidente no: 653')
        b.recibidos.clear()
        r = paso(a, {'t': 'chat', 'canal': 'gremio', 'texto': 'hola gremio'})
        b.drenar(0.3)
        ok(any(x['t'] == 'chat' and x['canal'] == 'gremio' and x['texto'] == 'hola gremio' for x in b.recibidos), 'el canal de gremio')
        r = paso(a, {'t': 'gremio', 'ev': 10, 'texto': 'Bienvenidos'})
        ok(r.get('gremio') and r['gremio'][-1]['boletin'] == 'Bienvenidos', 'el boletin')
        ga('/item 1041 120')
        a.drenar(0.5)
        r = paso(a, {'t': 'gremio_donar'})
        ok(len(r.get('gremio_donaciones', [{}])[-1].get('lista', [])) == 19, 'la tabla de donaciones (19)')
        r = paso(a, {'t': 'gremio_donar', 'lista': [{'id': 1, 'n': 5}]})
        g = r.get('gremio', [{}])[-1]
        ok(g.get('rep') == 20 and g['yo']['contrib'] == 20, f"dona 2 unidades: +20 de reputacion {g.get('rep')}")
        r = paso(a, {'t': 'chat', 'texto': '/accion 77', 'canal': 'general'})
        ok(r.get('gremio', [{}])[-1].get('nivel', 1) == 1, 'sin la reputacion no sube')
        ga('/accion 99 600')
        a.drenar(0.5)
        r = paso(a, {'t': 'chat', 'texto': '/accion 77', 'canal': 'general'})
        g = r.get('gremio', [{}])[-1]
        ok(g.get('nivel') == 2 and g.get('max') == 15 and g.get('rep') == 120 and g.get('sp') == 1, f"sube a 2 (500 de reputacion, 100.000, 2 cristales) {g.get('nivel')} {g.get('rep')}")
        r = paso(b, {'t': 'gremio', 'ev': 3})
        ok(any('left' in t for t in lineas(r)) and r.get('gremio') and r['gremio'][-1]['id'] == 0, 'sale: 673')
        r = paso(a, {'t': 'gremio_invitar', 'nombre': 'Recluta'})
        ok(any('Requirements not met' in t for t in avisos(r)), '24 h sin poder volver')
        r = paso(a, {'t': 'gremio', 'ev': 3})
        ok(any('leader' in t for t in avisos(r)), 'el presidente no sale: 658')
        r = paso(a, {'t': 'gremio', 'ev': 7})
        ok(any('disbanded' in t for t in lineas(r)) and r['gremio'][-1]['id'] == 0, 'disolver: 678')
        a.s.close()
        b.s.close()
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
