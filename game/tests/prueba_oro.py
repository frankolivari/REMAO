"""El Gold coin exchange (game/server/oro.py) por WebSocket con dos jugadores: publicar plata por AG (fuera de rango
3110 / 3111), la ven en el mercado, el dueño no puede comprarla (3124), el otro la compra con el AG de la cuenta
(3082; al vendedor le llega 3112), cada uno saca de la boveda con el 2 % de almacenaje, retirar una venta (3126) la
manda a la boveda como plata, y el tope de 10 entre ventas y boveda (3116).

    python3 game/tests/prueba_oro.py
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
    puerto = 18108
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

        a, _ = entrar('orouno', 'Vendedor')
        b, _ = entrar('orodos', 'Comprador')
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
        ga('/oro 30000000')
        gb('/ag 500')
        a.drenar(0.5)
        b.drenar(0.5)
        r = paso(a, {'t': 'oro', 'a': 1, 'b': 50000, 'c': 100})
        ok(any('between' in t for t in avisos(r)), f'menos de 100.000 de plata: 3110 {avisos(r)}')
        r = paso(a, {'t': 'oro', 'a': 1, 'b': 1000000, 'c': 20000})
        ok(any('between' in t for t in avisos(r)), 'mas de 10.000 AG: 3111')
        r = paso(a, {'t': 'oro', 'a': 1, 'b': 1000000, 'c': 100})
        mias = r.get('oro_lista', [{}])[-1]
        ok(mias.get('tipo') == 3 and len(mias['lista']) == 1 and mias['lista'][0]['plata'] == 1000000, 'publica: mis ventas')
        ok(r.get('bolsa') and r['bolsa'][-1]['oro'] % 1000000 == 100 and r['bolsa'][-1]['oro'] // 1000000 == 29, 'la plata sale de la mochila')
        orden = mias['lista'][0]['id']
        r = paso(b, {'t': 'oro', 'a': 8, 'b': 0})
        mer = r.get('oro_lista', [{}])[-1]
        ok(mer.get('tipo') == 1 and mer['total'] == 1 and mer['lista'][0]['id'] == orden, 'el otro la ve en el mercado')
        ok(r.get('ag') and r['ag'][-1]['ag'] == 500, 'y su saldo de AG')
        r = paso(a, {'t': 'oro', 'a': 10, 'b': orden})
        ok(any('own' in t for t in avisos(r)), 'el dueño no la compra: 3124')
        a.recibidos.clear()
        r = paso(b, {'t': 'oro', 'a': 10, 'b': orden})
        ok(r.get('oro_hecho') and any('successful' in t for t in avisos(r)), f'la compra: 3082 {avisos(r)}')
        ok(r['ag'][-1]['ag'] == 400, 'paga 100 AG')
        a.drenar(0.4)
        ok(any(x['t'] == 'aviso' and 'sold' in x['texto'] for x in a.recibidos), 'al vendedor le llega 3112')
        r = paso(b, {'t': 'oro', 'a': 3, 'b': 0})
        bov = r['oro_lista'][-1]
        ok(bov['tipo'] == 2 and len(bov['lista']) == 1 and bov['lista'][0]['plata'] == 1000000 and bov['lista'][0]['tipo'] == 2,
           'la plata comprada en su boveda')
        r = paso(b, {'t': 'oro', 'a': 12, 'b': bov['lista'][0]['id']})
        ok(r.get('bolsa') and r['bolsa'][-1]['oro'] - 100 == 980000, f"saca 980.000 (2 %) {r.get('bolsa', [{}])[-1].get('oro')}")
        ok(not r['oro_lista'][-1]['lista'], 'la boveda queda vacia')
        r = paso(a, {'t': 'oro', 'a': 3, 'b': 0})
        bov = r['oro_lista'][-1]
        ok(bov['lista'] and bov['lista'][0]['ag'] == 100, 'el AG cobrado en la boveda del vendedor')
        r = paso(a, {'t': 'oro', 'a': 12, 'b': bov['lista'][0]['id']})
        ok(r['ag'][-1]['ag'] == 98, f"saca 98 AG {r['ag'][-1]}")
        r = paso(a, {'t': 'oro', 'a': 1, 'b': 2000000, 'c': 300})
        orden = r['oro_lista'][-1]['lista'][0]['id']
        r = paso(a, {'t': 'oro', 'a': 11, 'b': orden})
        ok(r.get('oro_hecho') and any('canceled' in t for t in avisos(r)), 'retirar: 3126')
        r = paso(a, {'t': 'oro', 'a': 3, 'b': 0})
        ok(r['oro_lista'][-1]['lista'][0]['tipo'] == 1 and r['oro_lista'][-1]['lista'][0]['plata'] == 2000000, 'vuelve a la boveda como plata')
        for _ in range(9):
            a.mandar({'t': 'oro', 'a': 1, 'b': 100000, 'c': 50})
        a.drenar(1)
        r = paso(a, {'t': 'oro', 'a': 1, 'b': 100000, 'c': 50})
        ok(any('upper limit' in t for t in avisos(r)), f'el tope de 10: 3116 {avisos(r)}')
        ok(r['oro_lista'][-1]['libres'] == 0 if r.get('oro_lista') else True, 'no quedan lugares')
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
