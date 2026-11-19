"""El puesto personal (game/server/puesto.py): Vendedora pone 5 Red Potion a 100 c/u y un Ax a 500 en venta y pide 3 Ax
a 50; ranuras (5 sin tarjeta, 625), 2582 / 2583, lo 不可交易, 396 sin plata para lo pedido, montar (cartel para los
demas, 376 / 895 / no camina), Compradora mira el puesto, compra 2 pociones y el Ax, le vende un Ax, precio cambiado
(378), cierre (341) y la tarjeta de oro (6538 -> 30 ranuras, 3 renglones).

    python3 game/tests/prueba_puesto.py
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
    puerto = 18118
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
        a = entrar(puerto, 'puestouno', 'Vendedora')
        b = entrar(puerto, 'puestodos', 'Compradora')
        ida = next(m for m in a.recibidos if m.get('t') == 'mapa')['yo'] if any(m.get('t') == 'mapa' for m in a.recibidos) else None
        ult = {}

        def paso(c, msg, s=0.6):
            c.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            r = {}
            for x in c.recibidos:
                r.setdefault(x['t'], []).append(x)
            if 'bolsa' in r:
                ult[id(c)] = r['bolsa'][-1]
            return r
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        gm = lambda c, t: paso(c, {'t': 'chat', 'texto': t, 'canal': 'general'})
        P = lambda c, **k: paso(c, {'t': 'puesto', **k})
        donde = lambda c, i: next((k for k, x in enumerate(ult[id(c)]['bolsa']) if x and x['id'] == i), None)
        for t in ('/item 1001 5', '/item 53 1', '/item 20782 1', '/item 535 1'):
            gm(a, t)
        gm(b, '/item 535 2')
        gm(b, '/oro 5000')
        r = P(a, accion='venta', k=donde(a, 1001), cant=5, precio=100)
        v = r.get('puesto', [{}])[-1]
        ok(v.get('ranuras') == 5 and len(v.get('venta', [])) == 1 and v['venta'][0]['precio'] == 100, f"en venta: {v.get('venta')}")
        k53 = donde(a, 53)
        P(a, accion='venta', k=k53, cant=1, precio=500)
        r = P(a, accion='compra', k=k53, cant=3, precio=50)
        ok(any('cannot be purchased at the same time' in x for x in avisos(r)), '2583: lo que vendo no lo pido')
        r = P(a, accion='compra', k=donde(a, 535), cant=3, precio=500)
        ok(len(r.get('puesto', [{}])[-1].get('compra', [])) == 1, 'pido 3 Gift Box a 500')
        r = P(a, accion='venta', k=donde(a, 535), cant=1, precio=500)
        ok(any('cannot be sold at the same time' in x for x in avisos(r)), '2582: lo que pido no lo vendo')
        r = P(a, accion='venta', k=donde(a, 20782), cant=1, precio=5)
        ok(len(r.get('puesto', [{}])[-1].get('venta', [1])) == 1 if r.get('puesto') else True, 'lo 不可交易 no se pone')
        r = P(a, accion='abrir')
        ok(any('purchase all items' in x for x in avisos(r)), f"396: {avisos(r)}")
        gm(a, '/oro 2000')
        oro_a = P(a)['puesto'][-1]['oro']
        P(a, accion='mensaje', texto='Cheap potions!')
        r = P(a, accion='abrir')
        ok(r.get('puesto', [{}])[-1].get('abierto') and any('Setting up a stall' in x for x in avisos(r)), 'montado (340)')
        rb = b.drenar(0.5) or [m for m in b.recibidos if m.get('t') == 'puesto_cartel']
        cart = [m for m in b.recibidos if m.get('t') == 'puesto_cartel']
        ok(cart and cart[-1]['cartel'] == {'tipo': 0, 'texto': 'Cheap potions!'}, f"la otra ve el cartel: {cart[-1] if cart else None}")
        ida = cart[-1]['id'] if cart else ida
        r = P(a, accion='quitar', lista='venta', i=0)
        ok(len(r.get('puesto', [{}])[-1].get('venta', [])) == 2, 'abierto no se toca la lista')
        r = paso(a, {'t': 'usar', 'k': donde(a, 1001)})
        ok(any('on display' in x for x in avisos(r)), '376: lo que esta en venta no se usa')
        r = paso(a, {'t': 'comercio_invitar', 'nombre': 'Compradora'})
        ok(any('No trading is allowed' in x for x in avisos(r)), '895')
        r = paso(a, {'t': 'mover', 'x': 50, 'y': 50})
        ok(any('Setting up a stall' in x for x in avisos(r)), '(h) no camina')
        r = P(b, accion='ver', id=ida)
        pv = r.get('puesto_ver', [{}])[-1]
        oro_b = pv['oro']
        ok(pv.get('nombre') == 'Vendedora' and len(pv.get('venta', [])) == 2 and pv['compra'][0].get('tengo') == 2, f"13551: {pv.get('nombre')} {len(pv.get('venta', []))} / {pv.get('compra')}")
        uid = pv['venta'][0]['uid']
        r = P(b, accion='comprar', id=ida, filas=[{'uid': uid, 'cant': 2, 'precio': 90}])
        ok(any('does not exist' in x for x in avisos(r)), 'precio distinto: 378')
        oro_a0 = None
        r = P(b, accion='comprar', id=ida, filas=[{'uid': uid, 'cant': 2, 'precio': 100}])
        bb = r.get('bolsa', [{}])[-1]
        ok(sum(x['cant'] for x in bb.get('bolsa', []) if x and x['id'] == 1001) == 2 and bb.get('oro') == oro_b - 200, f"compra 2 pociones: plata {bb.get('oro')}")
        a.drenar(0.5)
        pa = [m for m in a.recibidos if m.get('t') == 'puesto'][-1]
        ok(pa['venta'][0]['cant'] == 3, f"a la vendedora le quedan {pa['venta'][0]['cant']}")
        r = P(b, accion='vender', id=ida, filas=[{'item': 535, 'cant': 1, 'precio': 500}])
        bb = r.get('bolsa', [{}])[-1]
        ok(sum(x['cant'] for x in bb.get('bolsa', []) if x and x['id'] == 535) == 1 and bb.get('oro') == oro_b - 200 + 500, f"le vende una Gift Box: plata {bb.get('oro')}")
        a.drenar(0.5)
        pa = [m for m in a.recibidos if m.get('t') == 'puesto'][-1]
        ab = [m for m in a.recibidos if m.get('t') == 'bolsa'][-1]
        ok(pa['compra'][0]['cant'] == 2 and sum(x['cant'] for x in ab['bolsa'] if x and x['id'] == 535) == 2 and ab['oro'] == oro_a + 200 - 500,
           f"la vendedora: pide 2 mas, tiene 2 Gift Box, plata {ab['oro']}")
        r = P(b, accion='vender', id=ida, filas=[{'item': 535, 'cant': 3, 'precio': 500}])
        ok(any('does not exist' in x for x in avisos(r)), 'mas de lo pedido: 378')
        r = P(a, accion='cerrar')
        ok(not r.get('puesto', [{}])[-1].get('abierto') and any('stall setting is over' in x for x in avisos(r)), 'cerrado (341)')
        b.drenar(0.4)
        cart = [m for m in b.recibidos if m.get('t') == 'puesto_cartel']
        ok(cart and cart[-1]['cartel'] is None, 'el cartel se va')
        gm(a, '/item 6538 1')
        r = paso(a, {'t': 'usar', 'k': donde(a, 6538)})
        r = P(a)
        v = r.get('puesto', [{}])[-1]
        ok(v.get('ranuras') == 30 and v.get('renglones') == 3 and v.get('tarjeta') == 2, f"tarjeta de oro: {v.get('ranuras')} ranuras, {v.get('tarjeta_texto')}")
        gm(a, '/item 6530 1')
        r = paso(a, {'t': 'usar', 'k': donde(a, 6530)})
        r = P(a)
        ok(r.get('puesto', [{}])[-1].get('ranuras') == 30, 'la Puka no reemplaza a la de oro')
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
