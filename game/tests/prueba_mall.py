"""El Item Mall (game/server/mall.py) de punta a punta por WebSocket con un servidor propio: las pestanas y
subpaginas del cliente, comprar con AG (al Mall Inventory, con los "1 Bonus Point" cada 100 AG), sin saldo, la
vidriera, sacar al bolso (casilla ocupada / libre), lo que vence (有效期限 + 立即計時), los puntos de bonus
(使用公式 44) y la pestana que se paga con ellos, favoritos, regalar (nivel 35, nombre que no existe, a un
personaje desconectado) y el probador.

    python3 game/tests/prueba_mall.py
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


def entrar(puerto, usuario, nombre, genero='g'):
    c = Cliente(puerto=puerto)
    c.mandar({'t': 'entrar', 'usuario': usuario, 'clave': 'clave123', 'crear': True})
    c.esperar('login')
    c.esperar('personajes')
    c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': genero, 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
    m = c.esperar('personajes', cond=lambda m: m['lista'])
    c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
    c.esperar('mapa', timeout=60)
    c.esperar('bolsa')
    return c


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18097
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
        else:
            raise SystemExit('el servidor no arranco')
        # el que recibe el regalo: se crea y se desconecta
        b = entrar(puerto, 'mallb', 'Receptor', 'b')
        b.s.close()
        time.sleep(0.5)
        c = entrar(puerto, 'malla', 'Comprador', 'g')
        gm = lambda t: c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def avisos(s=1.0):
            c.drenar(s)
            out = [m['texto'] for m in c.todos('aviso')]
            return out

        def ultimo(t):
            xs = c.todos(t)
            return xs[-1] if xs else None

        print('catalogo')
        c.recibidos.clear()
        c.mandar({'t': 'mall'})
        cat = c.esperar('mall', timeout=20)
        c.drenar(0.5)
        sal, mb = ultimo('ag'), ultimo('mall_bolsa')
        pags = cat['paginas']
        nombres = {k: [x['nombre'] for x in v] for k, v in pags.items()}
        print('     ', nombres)
        ok(nombres.get('0') == ['New!!', 'Hot Sale', 'Limited'], 'Recommended: New!! / Hot Sale / Limited (857 858 860)')
        ok(nombres.get('1') == ['Strengthen', 'Potion', 'Area', 'Equips', 'Expansion', 'Other'], 'Special: 6 subpaginas')
        ok(nombres.get('4') == ['Men', 'Women', 'Mecha'], 'Fashion: Men / Women / Mecha')
        es = cat['entradas']
        ok(all(len(x['ids']) for k in ('1', '2', '3', '4') for x in pags[k]), 'ninguna subpagina vacia')
        ok(pags['10'][0]['ids'] and all(es[str(i)]['cod'] == 100 for i in pags['10'][0]['ids']), 'la vidriera (100)')
        ok(sal and sal['ag'] == 0 and sal['bonus'] == 0 and mb and mb['bolsa'] == [], 'saldos en 0, Mall Inventory vacio')
        orden = [es[str(i)]['orden'] for i in pags['4'][0]['ids']]
        ok(orden == sorted(orden), 'ordenado por 排序')

        # Women (el personaje es chica): la primera que se pone (hay cajas 禮物 en la misma pestana)
        moda = next(es[str(i)] for i in pags['4'][1]['ids'] if es[str(i)]['info'].get('ranura'))
        print('comprar')
        c.recibidos.clear()
        c.mandar({'t': 'mall_comprar', 'id': moda['id'], 'n': 1})
        av = avisos()
        ok(any("enough Angel Gold" in a for a in av), f'sin AG: {av}')
        gm('/ag 20000')
        c.drenar(0.5)
        c.recibidos.clear()
        c.mandar({'t': 'mall_comprar', 'id': moda['id'], 'n': 2})
        av = avisos()
        sal, mb = ultimo('ag'), ultimo('mall_bolsa')
        p = moda['especial'] or moda['precio']
        ok(sal and sal['ag'] == 20000 - 2 * p, f"cobra 2 x {p}: {sal}")
        ok(mb and [x['id'] for x in mb['bolsa']].count(moda['item']) == 2, 'las 2 al Mall Inventory')
        pts = (2 * p) // 100
        ok(any(x['id'] == 18600 and x['cant'] == pts for x in mb['bolsa']), f'{pts} "1 Bonus Point" (18600)')
        # lo que vence: 有效期限 1440 + 立即計時
        vence = next(e for e in es.values() if e['minutos'] and e['ya'] and e['cod'] != 100)
        c.recibidos.clear()
        c.mandar({'t': 'mall_comprar', 'id': vence['id']})
        c.drenar(1.0)
        mb = ultimo('mall_bolsa')
        x = next((x for x in mb['bolsa'] if x['id'] == vence['item'] and x.get('vence')), None)
        ok(x and abs(x['vence'] - (time.time() + vence['minutos'] * 60)) < 30, f"vence en {vence['minutos']} min")
        print('vidriera')
        c.recibidos.clear()
        c.mandar({'t': 'mall_comprar', 'id': pags['10'][0]['ids'][0]})
        av = avisos()
        ok(any('does not exist' in a for a in av), f'la vidriera no se vende: {av}')

        print('sacar')
        bol = c.esperar('bolsa', timeout=0.1) or None
        c.recibidos.clear()
        c.mandar({'t': 'mall_sacar', 'k': 0, 'a': 0})                # la casilla 0 tiene el arma inicial (h)
        av = avisos()
        bs = ultimo('bolsa')
        if bs is None:
            ok(any('must be empty' in a for a in av), f'casilla ocupada: {av}')
        k = next(i for i, x in enumerate(mb['bolsa']) if x.get('vence'))   # el que vence
        c.recibidos.clear()
        c.mandar({'t': 'mall_sacar', 'k': k, 'a': 20})
        c.drenar(1.0)
        bs, mb2 = ultimo('bolsa'), ultimo('mall_bolsa')
        ok(bs and bs['bolsa'][20] and bs['bolsa'][20]['id'] == vence['item'] and bs['bolsa'][20].get('vence'),
           f"a la casilla 20, con su vencimiento: {bs and bs['bolsa'][18:22]}")
        ok(mb2 and len(mb2['bolsa']) == len(mb['bolsa']) - 1, 'sale del Mall Inventory')
        kp = next(i for i, x in enumerate(mb2['bolsa']) if x['id'] == 18600)
        c.recibidos.clear()
        c.mandar({'t': 'mall_sacar', 'k': kp})
        c.drenar(1.0)
        bs = ultimo('bolsa')
        kb = next((i for i, x in enumerate(bs['bolsa']) if x and x['id'] == 18600), None)
        ok(kb is not None, 'los Bonus Point a la primera libre')
        print('bonus')
        c.recibidos.clear()
        c.mandar({'t': 'usar', 'k': kb})
        av = avisos()
        sal = ultimo('ag')
        ok(sal and sal['bonus'] == 1 and any('bonus 1 points' in a for a in av), f'usar 18600: +1 ({av})')
        bon = es[str(pags['5'][0]['ids'][0])]
        c.recibidos.clear()
        c.mandar({'t': 'mall_comprar', 'id': bon['id']})
        av = avisos()
        ok(any('bonus points' in a for a in av), f'sin bonus: {av}')
        gm(f"/bonus {bon['precio'] * 2}")
        c.drenar(0.5)
        ag0 = ultimo('ag')['ag']
        c.recibidos.clear()
        c.mandar({'t': 'mall_comprar', 'id': bon['id']})
        c.drenar(1.0)
        sal, mb = ultimo('ag'), ultimo('mall_bolsa')
        ok(sal and sal['ag'] == ag0 and sal['bonus'] == 1 + bon['precio'], f'se paga con bonus: {sal}')
        ok(mb and mb['bolsa'][-1]['id'] == bon['item'], 'al Mall Inventory (sin Bonus Point)')

        print('favoritos')
        c.recibidos.clear()
        c.mandar({'t': 'mall_fav', 'id': moda['id']})
        c.mandar({'t': 'mall_fav', 'id': bon['id']})
        c.mandar({'t': 'mall_fav', 'id': moda['id'], 'quitar': True})
        c.drenar(1.0)
        ok(ultimo('mall_bolsa')['fav'] == [bon['id']], 'agregar dos y quitar uno')

        print('regalar')
        c.recibidos.clear()
        c.mandar({'t': 'mall_regalar', 'id': moda['id'], 'nombre': 'Receptor'})
        av = avisos()
        ok(any('less than 35' in a for a in av), f'nivel 35: {av}')
        gm('/nivel 40')
        c.drenar(1.0)
        c.recibidos.clear()
        c.mandar({'t': 'mall_regalar', 'id': moda['id'], 'nombre': 'Nadie123'})
        av = avisos()
        ok(any('not found' in a for a in av), f'nombre que no existe: {av}')
        ag0 = ultimo('ag') and ultimo('ag')['ag']
        c.recibidos.clear()
        c.mandar({'t': 'mall_regalar', 'id': vence['id'], 'nombre': 'receptor', 'n': 2})
        av = avisos()
        ok(any('Gift giving successful' in a for a in av), f'regalo: {av}')
        b = Cliente(puerto=puerto)
        b.mandar({'t': 'entrar', 'usuario': 'mallb', 'clave': 'clave123'})
        b.esperar('login')
        m = b.esperar('personajes')
        b.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        b.esperar('mapa', timeout=30)
        b.recibidos.clear()
        b.mandar({'t': 'mall'})
        b.esperar('mall', timeout=20)
        mbb = b.esperar('mall_bolsa', timeout=5)
        ok(mbb and [x.get('de') for x in mbb['bolsa']] == ['Comprador', 'Comprador'], f"le llegaron 2, de Comprador")
        b.s.close()

        print('probador')
        c.recibidos.clear()
        c.mandar({'t': 'mall_probar', 'items': []})
        sin = c.esperar('mall_probador', timeout=5)
        # (no todos los dibujos estan en una copia parcial del cliente: se prueban varias)
        con = None
        for i in [es[str(i)]['item'] for i in pags['4'][1]['ids'] if es[str(i)]['info'].get('ranura')][:25] + [1224]:
            c.mandar({'t': 'mall_probar', 'items': [i]})        # 1224 Pirate Hat (mujer): doll 1, 頭部 710
            con = c.esperar('mall_probador', timeout=5)
            if con and sin and con['capas'] != sin['capas']:
                break
        ok(sin and con and sin['capas'] != con['capas'], 'con la ropa puesta cambia el dibujo')
        hombre = next(es[str(i)] for i in pags['4'][0]['ids'] if es[str(i)]['info'].get('ranura'))
        c.mandar({'t': 'mall_probar', 'items': [hombre['item']]})
        h = c.esperar('mall_probador', timeout=5)
        ok(h and h['capas'] == sin['capas'], 'la de hombre no se prueba (mallfittingchecksex)')

        print('vencer')
        c.recibidos.clear()
        gm('/vence 1')
        av = avisos(7)
        bs = ultimo('bolsa')
        ok(any('has expired' in a for a in av) and not (bs and bs['bolsa'][20]), f'vencio y desaparecio: {av[-2:]}')
        c.s.close()
    finally:
        srv.terminate()
    print('\nFALLOS:', fallos)
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
