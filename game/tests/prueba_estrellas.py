"""Los nucleos estelares (game/server/estrellas.py, ventana 70010): adivinar con plata (I) y la zona temporal, la
auto-adivinacion hasta llenarla (3949), convertir (poder y fragmentos), mover al almacen y al astrolabio (stats en la
ficha, casillas por nivel, 3968 el mismo nucleo), subir de nivel (升級所需 de la fila siguiente, 3967), el bingo por AG
y sus premios, la tirada extra IV y el canje (20 fragmentos -> Perfecto; dos Perfectos Lv5 -> un dios).

    python3 game/tests/prueba_estrellas.py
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
    puerto = 18117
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

        a, _ = entrar('estrellauno', 'Astrologo')
        a.drenar(1.0)
        e0 = list(a.todos('estrellas'))
        ok(e0 and e0[-1]['abiertas'] == 1 and e0[-1]['nivel'] == 1 and len(e0[-1]['temp']) == 20, 'al entrar llega el estado (S->C 395): 1 casilla abierta, nivel I')
        ult = {'e': e0[-1] if e0 else {}}

        def paso(msg, s=0.6):
            a.recibidos.clear()
            a.mandar(msg)
            a.drenar(s)
            r = {}
            for x in a.recibidos:
                r.setdefault(x['t'], []).append(x)
            if 'estrellas' in r:
                ult['e'] = r['estrellas'][-1]
            return r
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        gm = lambda t: paso({'t': 'chat', 'texto': t, 'canal': 'general'})
        E = lambda b: paso({'t': 'estrellas', 'b': b})
        mv = lambda ac, x, y: paso({'t': 'estrellas', 'mover': [ac, x, y]})
        r = paso({'t': 'estrellas', 'cat': 1}, 1.5)
        cat = r.get('estrellas_cat', [{}])[-1]
        ok(len(cat.get('cartas', {})) == 572 and len(cat['canje']['1']) == 15 and len(cat['canje']['2']) == 12,
           f"catalogo: {len(cat.get('cartas', {}))} nucleos, canje 15 + 12")
        c10801 = cat['cartas'].get('10801', {})
        ok(c10801.get('nombre') == 'Normal Strength' and c10801.get('turn') == 150 and c10801.get('sube') == 650,
           f"10801: {c10801}")
        gm('/oro 100000000')
        gm('/regla estrellas_falla_vuelve 1')
        oro0 = paso({'t': 'estrellas'})['estrellas'][-1]['oro']
        r = E(1)
        e = ult['e']
        primeros = [x for x in e['temp'] if x]
        ok(len(primeros) == 1 and primeros[0] // 10000 == 1 and e['oro'] == oro0 - 100000 and e['nivel'] in (1, 2),
           f"adivinar I: {primeros} (plata {e['oro']}, nivel {e['nivel']})")
        r = E(13)
        e = ult['e']
        ok(all(e['temp']) and e['auto'] == 0, f"auto: llena la zona temporal ({sum(1 for x in e['temp'] if x)} / 20)")
        r = E(e['nivel'])
        ok(any('temporary storage' in x for x in avisos(r)), f"lleno: 3949 {avisos(r)}")
        turn = sum(cat['cartas'][str(x)]['turn'] for x in e['temp'] if x != 99901)
        nf = sum(1 for x in e['temp'] if x == 99901)
        r = E(15)
        e = ult['e']
        ok(not any(e['temp']) and e['poder'] == turn and e['frag'] == nf, f"convertir: poder {e['poder']} == {turn}, fragmentos {e['frag']}")
        gm('/estrellas temp 99901')
        r = mv(1, 1, -1)
        ok(any('cannot be moved' in x for x in avisos(r)), 'el fragmento no se mueve: 3950')
        E(15)
        gm('/estrellas carta 10801')
        gm('/estrellas carta 30802')
        f0 = list(a.todos('ficha'))
        r = mv(3, 1, -1)
        e = ult['e']
        fi = r.get('ficha', [{}])[-1]
        ok(e['astro'][0] == 10801 and not e['alm'][0], 'almacen -> astrolabio')
        r2 = paso({'t': 'estrellas'})
        r = mv(3, 2, 2)
        ok(any('not high enough' in x for x in avisos(r)), 'la casilla 2 se abre en el nivel 20')
        gm('/nivel 20')
        e = paso({'t': 'estrellas'})['estrellas'][-1]
        ok(e['abiertas'] == 2, f"nivel 20: {e['abiertas']} casillas")
        r = mv(3, 2, 2)
        ok(any('same star core' in x for x in avisos(r)), 'Good Strength junto a Normal Strength: 3968')
        r = mv(6, 1, -1)
        ok(ult['e']['alm'][0] == 10801 and not ult['e']['astro'][0], 'astrolabio -> almacen (clic derecho)')
        r = mv(3, 2, 1)
        fa = r.get('ficha', [{}])[-1]
        r = mv(6, 1, -1)
        fb = r.get('ficha', [{}])[-1]
        at = lambda f: (f.get('stats') or {}).get('atk', 0)
        ok(at(fa) - at(fb) == 80, f"Good Strength Lv2 suma 80 de ataque: {at(fb)} -> {at(fa)}")
        # subir de nivel
        r = mv(4, 1, 1)
        ok(ult['e']['mejora'] == 10801, 'almacen -> casilla de mejora')
        p0 = ult['e']['poder']
        gm('/estrellas poder -%d' % p0)
        r = E(12)
        ok(any('Insufficient star power' in x for x in avisos(r)), 'sin poder: 3967')
        gm('/estrellas poder 1000')
        r = E(12)
        ok(ult['e']['mejora'] == 10802 and ult['e']['poder'] == 1000 - 650, f"sube a Lv2 por 650: poder {ult['e']['poder']}")
        r = mv(8, 1, -1)
        ok(not ult['e']['mejora'] and 10802 in ult['e']['alm'], 'mejora -> almacen')
        # bingo
        gm('/ag 100')
        r = E(17)
        ok(sum(ult['e']['bingo']['abiertas']) >= 1 and r.get('ag', [{}])[-1].get('ag') == 97, f"AG Bingo: 3 AG, {sum(ult['e']['bingo']['abiertas'])} abiertas")
        for _ in range(9):
            E(17)
        p0 = ult['e']['poder']
        ok(ult['e']['bingo']['lineas'] == 8, f"todo abierto: {ult['e']['bingo']['lineas']} lineas")
        r = E(16)
        ok(ult['e']['poder'] - p0 == 215 and ult['e']['extras'][3] == 3, f"premios: +{ult['e']['poder'] - p0} poder, IV extra {ult['e']['extras'][3]}")
        r = E(16)
        ok(ult['e']['poder'] - p0 == 215, 'no se cobran dos veces')
        E(18)
        ok(sum(ult['e']['bingo']['abiertas']) == 0 and not ult['e']['bingo']['cobradas'], 'Reset: tablero nuevo')
        # tirada extra IV
        nv = ult['e']['nivel']
        oro = ult['e']['oro']
        if nv != 4:
            r = E(4)
            x = [y for y in ult['e']['temp'] if y]
            ok(len(x) == 1 and ult['e']['extras'][3] == 2 and ult['e']['oro'] == oro - 400000 and ult['e']['nivel'] == nv,
               f"IV extra: {x}, quedan {ult['e']['extras'][3]}, sin cambiar el nivel")
        E(15)
        # canje
        gm('/estrellas frag 20')
        f0 = ult['e']['frag']
        r = paso({'t': 'estrellas', 'canje': [1, 1]})
        ok('Perfect' in str(r) or 'Rare Magician' in (r.get('estrellas', [{}])[-1].get('canje_texto') or ''), f"canje 1: {r.get('estrellas', [{}])[-1].get('canje_texto')}")
        E(20)
        ok(50101 in ult['e']['alm'] and ult['e']['frag'] == f0 - 20, f"20 fragmentos -> Rare Magician ({ult['e']['frag']})")
        gm('/estrellas carta 51505')
        gm('/estrellas carta 50807')
        r = paso({'t': 'estrellas', 'canje': [2, 1]})
        ok(ult['e'].get('canje') and len(ult['e']['canje']['usar']) == 2, f"canje dios 1 elige {ult['e'].get('canje')}")
        E(20)
        ok(71601 in ult['e']['alm'] and 51505 not in ult['e']['alm'] and 50807 not in ult['e']['alm'], 'Rare Fool Lv5 + Rare Strength Lv7 -> Legend Zeus')
        r = paso({'t': 'estrellas', 'canje': [2, 2]})
        ok(not ult['e'].get('canje') and any('Not enough' in x for x in avisos(r)), 'sin materiales no hay canje')
        a.s.close()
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
