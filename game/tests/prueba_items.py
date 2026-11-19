"""Usar objetos (game/server/usar.py), de punta a punta por WebSocket con un servidor propio:
cajas (紅包 al azar, 禮物 con todo), llave de mochila, pocion, cristal con cargas, Angel Wings y pergamino de
ciudad (公式 16), tarjeta de 3x (計時道具), revivir (Revival Scroll y Phoenix Feathers, el de 24 h), Marker Stone
y Mark Teleport Scroll, Skill Orb, Reset Crystal, SP Energy Expansion, el pergamino de Burden Bash sobre un
monstruo, la peluqueria y lo que pide un sistema que no hay (la evolucion de mascotas con objeto).

    python3 game/tests/prueba_items.py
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


class Prueba:
    def __init__(self, c):
        self.c = c
        self.bolsa = None

    def gm(self, t):
        self.c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

    def item(self, i, n=1):
        """Da el objeto con /item y devuelve su casilla (la primera con ese id)."""
        self.gm(f'/item {i} {n}')
        m = self.c.esperar('bolsa', cond=lambda m: any(x and x['id'] == i for x in m['bolsa']))
        self.bolsa = m
        return next((k for k, x in enumerate(m['bolsa']) if x and x['id'] == i), None) if m else None

    def usar(self, k, **extra):
        self.c.drenar(0.1)
        bs = self.c.todos('bolsa')
        if bs:
            self.bolsa = bs[-1]
        self.c.recibidos.clear()
        self.c.mandar({'t': 'usar', 'k': k, **extra})

    def avisos(self, segundos=1.5):
        self.c.drenar(segundos)
        out = [m['texto'] for m in self.c.todos('aviso')]
        bs = self.c.todos('bolsa')
        if bs:
            self.bolsa = bs[-1]
        return out

    def cuantos(self, i):
        return sum(x['cant'] for x in (self.bolsa or {}).get('bolsa', []) if x and x['id'] == i)


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18096
    env = dict(os.environ, MAO_DATOS=str(datos), MAO_PUERTO=str(puerto), MAO_DEBUG='1', PYTHONDONTWRITEBYTECODE='1')
    srv = subprocess.Popen([sys.executable, str(RAIZ / 'game' / 'server' / 'main.py')], env=env,
                           stdout=open(datos / 'srv.log', 'w'), stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            try:
                c = Cliente(puerto=puerto)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise SystemExit('el servidor no arranco')
        c.mandar({'t': 'entrar', 'usuario': 'items', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        c.esperar('personajes')
        c.mandar({'t': 'crear_pj', 'nombre': 'Itemer', 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
        m = c.esperar('personajes', cond=lambda m: m['lista'])
        c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        mapa = c.esperar('mapa', timeout=60)
        bolsa = c.esperar('bolsa')
        P = Prueba(c)
        ok(bolsa and len(bolsa['bolsa']) == 25, f"la mochila arranca con 25 casillas (item 3901: \"25 base squares\"): "
                                              f"{bolsa and len(bolsa['bolsa'])}")
        print('cajas')
        P.gm('/nivel 15')                                       # las cajas de nivel 15
        c.esperar('habilidades', timeout=6)
        k = P.item(469)                                         # Huang Wu Lucky Bag: drop 1650, uno de 12
        caja = P.bolsa['bolsa'][k]
        ok(caja.get('caja') and not caja['caja']['todo'] and len(caja['caja']['items']) >= 10,
           f"la caja dice lo que trae: {caja.get('caja') and caja['caja']['items'][:2]}")
        antes = sum(1 for x in P.bolsa['bolsa'] if x)
        P.usar(k)
        av = P.avisos()
        print('     ', av)
        ok(P.cuantos(469) == 0 and sum(1 for x in P.bolsa['bolsa'] if x) == antes,
           'Huang Wu Lucky Bag: se gasta y deja UN objeto de su tabla')
        k = P.item(535)                                         # Warrior Yellow Gift Box: las 4 piezas
        P.usar(k)
        av = P.avisos()
        print('     ', av)
        ok(all(P.cuantos(i) for i in (248, 251, 254, 257)), 'Warrior Yellow Gift Box: trae las 4 piezas')
        print('mochila')
        k = P.item(842)
        P.usar(k)
        av = P.avisos()
        ok(len(P.bolsa['bolsa']) == 26, f'Bag Expansion: 26 casillas ({av})')
        k = P.item(843)                                         # la de 51 a 75: todavia no
        P.usar(k)
        av = P.avisos()
        ok(len(P.bolsa['bolsa']) == 26 and any('51' in a for a in av), f'la llave de 51..75 no sirve con 26: {av}')
        print('pociones y cristales')
        P.gm('/hp 20')
        c.esperar('yo', cond=lambda m: m['hp'] == 20)
        k = next(kk for kk, x in enumerate(P.bolsa['bolsa']) if x and x['id'] in (1001, 1002, 1003, 1004)) \
            if any(x and x['id'] in (1001, 1002, 1003, 1004) for x in P.bolsa['bolsa']) else P.item(1001)
        n0 = P.bolsa['bolsa'][k]['cant']
        P.usar(k)
        m = c.esperar('cura', timeout=4)
        ok(m and m['valor'] > 0, f"Red Potion cura ({m and m['valor']})")
        P.avisos(0.5)
        ok((P.bolsa['bolsa'][k] or {}).get('cant', 0) == n0 - 1, 'y se gasta una')
        k = P.item(10637)
        ok(P.bolsa['bolsa'][k].get('cargas') == 200, f"Weak Life Crystal: 200 usos ({P.bolsa['bolsa'][k].get('cargas')})")
        P.gm('/hp 20')
        c.esperar('yo', cond=lambda m: m['hp'] == 20)
        time.sleep(1.1)                                         # comparte el enfriamiento con la pocion
        P.usar(k)
        m = c.esperar('cura', timeout=4)
        P.avisos(0.5)
        ok(m and m['valor'] == 150 and P.bolsa['bolsa'][k].get('cargas') == 199,
           f"el cristal cura 150 y le quedan 199 ({m and m['valor']}, {P.bolsa['bolsa'][k].get('cargas')})")
        print('teletransporte')
        P.gm('/ir 2')
        m = c.esperar('mapa', timeout=20)
        k = P.item(878)                                         # Celestial Athens Scroll: 公式 16, mapa 1 punto 2
        P.usar(k)
        m = c.esperar('mapa', timeout=10)
        ok(m and m['id'] == 1, f"Celestial Athens Scroll: a Athens ({m and m.get('nombre')})")
        P.gm('/ir 2')
        c.esperar('mapa', timeout=20)
        k = P.item(877)                                         # Angel Wings: al punto de reaparicion
        P.usar(k)
        m = c.esperar('mapa', timeout=10)
        ok(m and m['id'] == 1, f"Angel Wings: al punto de reaparicion ({m and m.get('nombre')})")
        print('tarjeta de 3x')
        k = P.item(8764)
        P.usar(k)
        m = c.esperar('efectos', timeout=4, cond=lambda m: any(b['hz'] == 3431 for b in m['lista']))
        ok(m is not None and 500 <= next(b['resta'] for b in m['lista'] if b['hz'] == 3431) <= 600,
           'Card Pack With 3x Skill Experience: Prophetic Style I por 600 s')
        print('revivir')
        P.gm('/morir')
        c.esperar('muerte', timeout=4)
        k = P.item(6529)
        P.usar(k)
        m = c.esperar('revivio', timeout=8)
        y = c.esperar('yo', timeout=4, cond=lambda m: m['hp'] > 0)
        ok(m is not None and y is not None, 'Revival Scroll: revive donde cayo')
        P.gm('/morir')
        c.esperar('muerte', timeout=4)
        k = P.item(151)
        P.usar(k)
        ok(c.esperar('revivio', timeout=8) is not None, 'Phoenix Feathers revive')
        P.avisos(0.5)
        ok(P.cuantos(151) == 1, 'Phoenix Feathers no se gasta (使用不扣)')
        P.gm('/morir')
        c.esperar('muerte', timeout=4)
        P.usar(next(kk for kk, x in enumerate(P.bolsa['bolsa']) if x and x['id'] == 151))
        av = P.avisos(1.5)
        ok(any('24 hours' in a for a in av), f'y no otra vez antes de 24 h: {av}')
        P.gm('/item 6529')
        P.avisos(0.8)
        P.usar(next(kk for kk, x in enumerate(P.bolsa['bolsa']) if x and x['id'] == 6529))
        c.esperar('revivio', timeout=8)
        print('marca')
        P.gm('/ir 1 100 80')
        c.esperar('mapa', timeout=20)
        k = P.item(5403)
        P.usar(k)
        av = P.avisos()
        ok(any('recorded' in a for a in av), f'Marker Stone en Athens: {av}')
        P.gm('/ir 2')
        c.esperar('mapa', timeout=20)
        k = P.item(5404)
        P.usar(k)
        m = c.esperar('mapa', timeout=10)
        ok(m and m['id'] == 1, 'Mark Teleport Scroll: de vuelta a la marca')
        print('habilidades')
        P.gm('/nivel 20')
        c.esperar('habilidades', timeout=6)
        k = P.item(5420)
        P.usar(k)
        m = c.esperar('habilidades', timeout=4)
        p0 = m and m['puntos']
        P.avisos(0.4)
        k = P.item(5420)
        P.usar(k)
        av = P.avisos()
        ok(p0 and any('10 levels' in a for a in av), f'Skill Orb: +1 punto y uno cada 10 niveles ({p0}, {av})')
        m = c.esperar('habilidades', timeout=1) or m
        k = P.item(881)
        P.usar(k)
        y = c.esperar('yo', timeout=4, cond=lambda m: m['lamparas'] == 3)
        ok(y is not None, 'SP Energy Expansion Scroll: una lampara mas (3)')
        print('pergamino de secreto sobre un monstruo')
        import re
        import sqlite3
        con = sqlite3.connect(os.environ.get('MAO_CONTENIDO') or str(RAIZ / 'game' / 'content' / 'content.db'))
        mid = con.execute("select id from monstruos where nivel between 1 and 5 and hp > 50 and nombre != '' "
                          "order by id limit 1").fetchone()[0]
        P.gm(f'/monstruo {mid} 1 2')
        av = P.avisos(1.5)
        ids = [int(x) for a in av for x in re.findall(r'\[(\d+)', a)]
        e = {'id': ids[0], 'nombre': av} if ids else None
        if ok(e is not None, f"apareció un monstruo para probar ({e and e.get('nombre')})"):
            k = P.item(1937)                                    # Burden Bash (pergamino de guerrero): hechizo 14217
            P.gm('/sp 3000')
            time.sleep(0.3)
            P.usar(k, tgt=e['id'])
            g = c.esperar('golpe', timeout=5, cond=lambda m: m.get('hz') == 14217)
            if not g:
                print('     ', P.avisos(0.5))
            ok(g is not None, f'el pergamino lanza Burden Bash sobre el monstruo ({g and g.get("dano")})')
        print('peluqueria')
        k = P.item(5031)                                        # Miracle Hair Dye: el color del pelo
        P.usar(k)
        m = c.esperar('peluqueria', timeout=4)
        ok(m and m['campo'] == 'color_pelo', 'Miracle Hair Dye abre la ventana del color')
        P.usar(k, valor=3)
        ap = c.esperar('apariencia', timeout=4)
        ok(ap is not None, 'y cambia la apariencia')
        print('fashion y monturas')
        k = P.item(1224)                                        # Pirate Hat (mujer): doll 1, 頭部 710
        P.usar(k)
        ap = c.esperar('apariencia', timeout=4)
        b = c.esperar('bolsa', timeout=4)
        ok(b and (b['equipo'].get('moda_cabeza') or {}).get('id') == 1224, 'Pirate Hat va a Fashion head')
        ok(ap and any(isinstance(x, dict) and x.get('id') in (200710, 300710) and x.get('e') == '頭部' for x in ap['capas']),
           f"y se ve el sombrero de doll.xml (710): {ap and ap['capas']}")
        # Keel Horse: 原型外觀 52 de <騎乘> (la Small Horse, 2 -> 1102, no tiene dibujo en esta instalacion: de las 637
        # monturas de chardef solo 83 tienen sprite sin update3..18.pak)
        k = P.item(17204)
        P.usar(k)
        ap = c.esperar('apariencia', timeout=4)
        v = c.esperar('vel', timeout=3)
        ok(ap and any(isinstance(x, dict) and x.get('m') and x.get('e') == '騎乘' for x in ap['capas']),
           f"montado: la capa 騎乘 de chardef ({[x for x in (ap or {}).get('capas', []) if isinstance(x, dict) and x.get('m')]})")
        ok(v is not None, f"y va mas rapido (move_speed de la montura): {v}")
        print('sistemas que no hay')
        k = P.item(7031)
        P.usar(k)
        av = P.avisos()
        ok(any('No pet has been released' in a for a in av), f'1st Growth (mascota) sin mascota sacada: 2379 {av}')
        k = P.item(10957)
        P.usar(k)
        av = P.avisos()
        ok(any('fused secondary pet' in a for a in av), f'la evolucion de secundarias (50): pide la mascota principal {av}')
        P.gm('/hp 10')
    finally:
        srv.terminate()
        log = (datos / 'srv.log').read_text(errors='replace')
        if 'Traceback' in log:
            print(log[log.index('Traceback'):][:3000])
            ok(False, 'el servidor no tiro excepciones')
    print('\nFALLOS:', fallos)
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
