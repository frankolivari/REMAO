"""Comercio entre jugadores (game/server/comercio.py) por WebSocket con un servidor propio: invitar y rechazar,
invitar y aceptar, poner objetos y plata, confirmar, sellar y que cada uno termine con lo del otro; un cambio
apaga las confirmaciones; cancelar.

    python3 game/tests/prueba_comercio.py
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


def entrar(puerto, usuario, nombre):
    c = Cliente(puerto=puerto)
    c.mandar({'t': 'entrar', 'usuario': usuario, 'clave': 'clave123', 'crear': True})
    c.esperar('login')
    c.esperar('personajes')
    c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
    m = c.esperar('personajes', cond=lambda m: m['lista'])
    c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
    c.esperar('mapa', timeout=60)
    c.esperar('bolsa')
    return c


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18098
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
        a = entrar(puerto, 'coma', 'Vendedora')
        b = entrar(puerto, 'comb', 'Compradora')
        gm = lambda c, t: c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def ultimo(c, t, s=0.8):
            c.drenar(s)
            xs = c.todos(t)
            return xs[-1] if xs else None

        def avisos(c, s=0.8):
            c.drenar(s)
            return [m['texto'] for m in c.todos('aviso')]

        gm(a, '/item 535 1')                   # Warrior Yellow Gift Box
        gm(a, '/oro 5000')
        gm(b, '/item 469 2')
        a.drenar(1)
        b.drenar(1)
        a.recibidos.clear()
        b.recibidos.clear()
        print('rechazar')
        a.mandar({'t': 'comercio_invitar', 'nombre': 'Compradora'})
        ped = b.esperar('comercio_pedido', timeout=5)
        ok(ped and 'Vendedora invites you to trade' in ped['texto'], f"le llega la invitacion: {ped and ped['texto']}")
        b.mandar({'t': 'comercio_responder', 'ok': False})
        av = avisos(a)
        ok(any('refuses' in x for x in av), f'rechazo: {av}')
        print('aceptar')
        a.recibidos.clear()
        a.mandar({'t': 'comercio_invitar', 'nombre': 'Compradora'})
        b.esperar('comercio_pedido', timeout=5)
        b.mandar({'t': 'comercio_responder', 'ok': True})
        ea, eb = ultimo(a, 'comercio'), ultimo(b, 'comercio')
        ok(ea and eb and ea['otro']['nombre'] == 'Compradora' and eb['otro']['nombre'] == 'Vendedora', 'abre en los dos')
        bol_a = ultimo(a, 'bolsa', 0.1) or None
        a.mandar({'t': 'bolsa'})
        ka = next(i for i, x in enumerate(a.todos('bolsa')[-1]['bolsa'] if a.todos('bolsa') else []) if x and x['id'] == 535) \
            if a.todos('bolsa') else None
        if ka is None:
            gm(a, '/item 535 0')
            m = a.esperar('bolsa', timeout=3)
            ka = next(i for i, x in enumerate(m['bolsa']) if x and x['id'] == 535)
        gm(b, '/item 469 0')
        mb = b.esperar('bolsa', timeout=3)
        kb = next(i for i, x in enumerate(mb['bolsa']) if x and x['id'] == 469)
        a.mandar({'t': 'comercio', 'accion': 'poner', 'k': ka})
        a.mandar({'t': 'comercio', 'accion': 'oro', 'n': 1200})
        b.mandar({'t': 'comercio', 'accion': 'poner', 'k': kb})
        eb = ultimo(b, 'comercio', 1.0)
        ok(eb and [x['id'] for x in eb['otro']['items']] == [535] and eb['otro']['oro'] == 1200, 'el otro ve lo puesto')
        a.mandar({'t': 'comercio', 'accion': 'listo'})
        b.mandar({'t': 'comercio', 'accion': 'listo'})
        ea = ultimo(a, 'comercio')
        ok(ea and ea['yo']['listo'] and ea['otro']['listo'], 'los dos confirman')
        b.mandar({'t': 'comercio', 'accion': 'oro', 'n': 0})        # un cambio apaga las confirmaciones
        ea = ultimo(a, 'comercio')
        ok(ea and not ea['yo']['listo'] and not ea['otro']['listo'], 'un cambio apaga las confirmaciones')
        a.mandar({'t': 'comercio', 'accion': 'sellar'})
        ea = ultimo(a, 'comercio')
        ok(ea is None or not ea['yo']['sellado'], 'sin confirmar no se sella')
        a.mandar({'t': 'comercio', 'accion': 'listo'})
        b.mandar({'t': 'comercio', 'accion': 'listo'})
        a.drenar(0.5)
        a.recibidos.clear()
        b.recibidos.clear()
        a.mandar({'t': 'comercio', 'accion': 'sellar'})
        b.mandar({'t': 'comercio', 'accion': 'sellar'})
        av = avisos(a, 1.5)
        ba = (list(a.todos('bolsa')) or [None])[-1]
        b.drenar(0.5)
        bb = (list(b.todos('bolsa')) or [None])[-1]
        ok(any('Transaction complete' in x for x in av), f'listo: {av}')
        cuantos = lambda bol, i: sum(x['cant'] for x in bol['bolsa'] if x and x['id'] == i)
        ok(ba and cuantos(ba, 535) == 0 and cuantos(ba, 469) == 2, 'Vendedora: dio la caja, tiene las bolsas')
        ok(bb and cuantos(bb, 469) == 0 and cuantos(bb, 535) == 1, 'Compradora: al reves')
        ok(ba and bb and ba['oro'] == 5000 + 100 - 1200 and bb['oro'] == 100 + 1200, f"la plata: {ba and ba['oro']} / {bb and bb['oro']}")
        print('cancelar')
        a.mandar({'t': 'comercio_invitar', 'nombre': 'Compradora'})
        b.esperar('comercio_pedido', timeout=5)
        b.mandar({'t': 'comercio_responder', 'ok': True})
        a.drenar(0.8)
        b.recibidos.clear()
        a.mandar({'t': 'comercio', 'accion': 'cerrar'})
        fin = b.esperar('comercio_fin', timeout=3)
        ok(fin is not None, 'el otro ve que se cerro')
        a.s.close()
        b.s.close()
    finally:
        srv.terminate()
        log = (datos / 'srv.log').read_text(errors='replace')
        if 'Traceback' in log:
            print(log[log.index('Traceback'):][:2000])
            ok(False, 'el servidor no tiro excepciones')
    print('\nFALLOS:', fallos)
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
