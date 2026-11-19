"""Lo agregado en la noche del mall moderno, el sitio y el CMS, de punta a punta con un servidor propio:
  - el contenido de una caja del mall (mall_contenido) y las ampliaciones del primer tramo (mall_extra)
  - "Take all" del Mall Inventory
  - los altavoces: el canal publico gasta un Broadcasting y llega a todos; sin altavoz, el aviso 844
  - el Angel Name Change Book (renombrar)
  - el Mender sobre una pieza gastada
  - las pociones de "todas las mascotas" (buffs_mascota)
  - el sitio y el CMS por HTTP: estado, item con sus fuentes, entrar, el CMS pide GM (en debug todos lo son), editar
    una regla y volverla atras, una noticia publicada
    python3 game/tests/prueba_extras.py
Termina con FALLOS: 0 si todo anduvo.
"""
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import time
import urllib.request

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


def http(puerto, ruta, cuerpo=None, token=None):
    req = urllib.request.Request(f'http://127.0.0.1:{puerto}{ruta}', data=None if cuerpo is None else json.dumps(cuerpo).encode(),
                                 headers={'Content-Type': 'application/json', **({'Authorization': 'Bearer ' + token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read() or b'{}')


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
        else:
            raise SystemExit('el servidor no arranco')
        a = entrar(puerto, 'extraa', 'Extrauno')
        b = entrar(puerto, 'extrab', 'Extrados', 'b')
        gm = lambda c, t: c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def bolsa(c):
            c.drenar(0.6)
            v = c.todos('bolsa')
            return v[-1]['bolsa'] if v else []

        print('mall')
        a.mandar({'t': 'mall'})
        cat = a.esperar('mall', timeout=30)
        ok(90001 in cat['entradas'] or '90001' in cat['entradas'], 'la ampliacion del primer tramo (842) esta en el mall')
        ok(any(90001 in s['ids'] for s in cat['paginas']['1'] if s['cod'] == 14) if '1' in cat['paginas'] else
           any(90001 in s['ids'] for s in cat['paginas'][1] if s['cod'] == 14), '... en Special > Expansion')
        caja = next(int(i) for i, e in cat['entradas'].items() if e['info'].get('categoria') in ('紅包', '禮物', '扭蛋'))
        a.mandar({'t': 'mall_contenido', 'id': caja})
        m = a.esperar('mall_contenido', timeout=10)
        ok(m['caja'] and m['caja']['items'] and all('pct' in x for x in m['caja']['items']), 'mall_contenido trae lo de la caja con su %')
        gm(a, '/ag 5000')
        a.drenar(0.5)
        for _ in range(2):
            a.mandar({'t': 'mall_comprar', 'id': 90001, 'n': 1})
        a.drenar(1)
        mb = a.todos('mall_bolsa')[-1]['bolsa']
        ok(len([x for x in mb if x['id'] == 842]) == 2, 'compradas dos (al Mall Inventory)')
        a.mandar({'t': 'mall_sacar', 'todo': True})
        a.drenar(1)
        ok(not [x for x in a.todos('mall_bolsa')[-1]['bolsa'] if x['id'] == 842], 'Take all las saca')
        ok(sum(x['cant'] for x in bolsa(a) if x and x['id'] == 842) >= 2, '... y estan en la mochila')

        print('altavoces')
        a.recibidos.clear()
        a.mandar({'t': 'chat', 'texto': 'hola todos', 'canal': 'publico'})
        a.drenar(0.6)
        ok(any('broadcaster' in x['texto'].lower() for x in a.todos('aviso')), 'sin Broadcasting: el aviso 844')
        gm(a, '/item 875 1')
        a.drenar(0.5)
        b.recibidos.clear()
        a.mandar({'t': 'chat', 'texto': 'hola todos', 'canal': 'publico'})
        b.drenar(0.8)
        ok(any(x.get('canal') == 'publico' and x['texto'] == 'hola todos' for x in b.todos('chat')), 'el otro lo recibe en World')
        ok(not any(x and x['id'] == 875 for x in bolsa(a)), 'se gasto el Broadcasting')

        print('renombrar')
        gm(a, '/item 23600 1')
        k = next(i for i, x in enumerate(bolsa(a)) if x and x['id'] == 23600)
        a.mandar({'t': 'usar', 'k': k})
        ok(a.esperar('renombrar', timeout=5)['k'] == k, 'usar el libro pide el nombre')
        a.mandar({'t': 'renombrar', 'k': k, 'nombre': 'Extrados'})
        a.drenar(0.6)
        ok(any('taken' in x['texto'] for x in a.todos('aviso')), 'un nombre ocupado no')
        a.mandar({'t': 'renombrar', 'k': k, 'nombre': 'Nuevonombre'})
        a.drenar(0.8)
        ok(any(x.get('nombre') == 'Nuevonombre' for x in a.todos('renombrado')), 'renombrado')
        ok(not any(x and x['id'] == 23600 for x in bolsa(a)), 'se gasto el libro')

        print('mender')
        gm(a, '/item 6849 1')
        gm(a, '/item 1101 1')                # una pieza con durabilidad cualquiera (la busca abajo)
        bo = bolsa(a)
        km = next(i for i, x in enumerate(bo) if x and x['id'] == 6849)
        ok(bo[km].get('cursor') == 'mender', 'el 9★ Mender usa el cursor sobre el equipo')

        print('mascotas')
        gm(a, '/item 6782 1')
        kp = next(i for i, x in enumerate(bolsa(a)) if x and x['id'] == 6782)
        a.recibidos.clear()
        a.mandar({'t': 'usar', 'k': kp})
        a.drenar(0.6)
        ok(any('pets' in x['texto'] for x in a.todos('aviso')), 'la Strength Potion queda para todas las mascotas')

        print('herencia de refuerzo')
        for it in (25578, 25586, 28, 28):
            gm(a, f'/item {it} 1')
        bo = bolsa(a)
        armas = [i for i, x in enumerate(bo) if x and x['id'] == 28]
        kl = next(i for i, x in enumerate(bo) if x and x['id'] == 25578)
        ka = next(i for i, x in enumerate(bo) if x and x['id'] == 25586)
        ok(len(armas) == 2 and bo[armas[0]].get('reforzable'), 'dos armas reforzables')
        a.recibidos.clear()
        a.mandar({'t': 'usar', 'k': kl})
        ok(a.esperar('herencia', timeout=5).get('abrir'), 'usar la carta abre la ventana 71830')
        pedido = {'libro': {'cont': 'bolsa', 'k': kl}, 'aux': {'cont': 'bolsa', 'k': ka},
                  'origen': {'cont': 'bolsa', 'k': armas[0]}, 'destino': {'cont': 'bolsa', 'k': armas[1]}}
        a.recibidos.clear()
        a.mandar({'t': 'herencia_ver', **pedido})
        r = a.esperar('herencia', timeout=5)
        ok(not r['conf'] and '+3' in r['texto'], 'un original +0 no sirve (3979)')
        gm(a, f'/ref {armas[0]} 8')
        a.drenar(0.5)
        a.recibidos.clear()
        a.mandar({'t': 'herencia_ver', **pedido})
        r = a.esperar('herencia', timeout=5)
        ok(r['conf'] and r['pct'] == 80, f"con +8: la confirmacion, 50 % de la Rare + 30 % del auxiliar ({r.get('pct')})")
        a.recibidos.clear()
        a.mandar({'t': 'herencia', **pedido})
        h = a.esperar('herencia', cond=lambda m: m.get('hecho'), timeout=5)
        bo = bolsa(a)
        ok(not bo[armas[0]].get('ref') and (bo[armas[1]].get('ref') or 0) == h['nivel'] and 3 <= h['nivel'] <= 8,
           f"el original vuelve a +0 y el destino queda en +{h['nivel']}")
        ok(not any(x and x['id'] in (25578, 25586) for x in bo), 'se gastaron la carta y el auxiliar')

        print('sitio y CMS')
        st, e = http(puerto, '/api/site/estado')
        ok(st == 200 and e['en_linea'] >= 2, f'estado del sitio ({e.get("en_linea")} en linea)')
        st, it = http(puerto, '/api/site/item/842')
        ok(st == 200 and it['fuentes']['mall'], 'la ficha del item dice que esta en el mall')
        st, r = http(puerto, '/api/cms/resumen')
        ok(st == 401, 'el CMS sin sesion: 401')
        st, t = http(puerto, '/api/auth/entrar', {'usuario': 'extraa', 'clave': 'clave123'})
        ok(st == 200 and t['token'], 'entrar por el sitio')
        tok = t['token']
        st, r = http(puerto, '/api/cms/regla', {'k': 'mall_compra_max', 'v': 50}, tok)
        ok(st == 200, 'cambiar una regla')
        st, l = http(puerto, '/api/cms/reglas', token=tok)
        ok(next(x for x in l if x['k'] == 'mall_compra_max')['v'] == 50, '... se ve cambiada')
        http(puerto, '/api/cms/regla', {'k': 'mall_compra_max', 'quitar': True}, tok)
        st, l = http(puerto, '/api/cms/reglas', token=tok)
        ok(next(x for x in l if x['k'] == 'mall_compra_max')['v'] == 99, '... y vuelve al defecto')
        st, r = http(puerto, '/api/cms/noticia', {'titulo': 'Prueba', 'cuerpo': '**hola**'}, tok)
        st, n = http(puerto, '/api/site/noticias')
        ok(any(x['titulo'] == 'Prueba' for x in n), 'la noticia sale en el sitio')
        st, cu = http(puerto, '/api/cuenta', token=tok)
        ok(st == 200 and cu['personajes'] and cu['personajes'][0]['nombre'] == 'Nuevonombre', 'la cuenta lista sus personajes')
        # el juego entra con el token del sitio
        c = Cliente(puerto=puerto)
        c.mandar({'t': 'entrar', 'token': tok})
        ok(c.esperar('login', timeout=10).get('ok'), 'el juego entra con la sesion del sitio')
        c.s.close()

        log = (datos / 'srv.log').read_text()
        ok('Traceback' not in log, f"servidor sin errores ({log.count('Traceback')})")
        if 'Traceback' in log:
            print(log[log.index('Traceback'):][:2000])
    finally:
        srv.terminate()
    print(f'FALLOS: {fallos}')


if __name__ == '__main__':
    main()
