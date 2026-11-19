"""Las runas (game/server/runas.py, la ventana 62000): sacrificar un equipo +3 o mas da una runa del tipo de su clase
(una espada -> Strength) con el nivel redondeado a 20 y la calidad del refuerzo; menos de +3 no (3529); la mejor de
cada nivel y tipo se queda; los trajes suben la energia runica y el cupo; poner (y el stat que suma), el cupo (3553),
sacar (3539 / 3540).

    python3 game/tests/prueba_runas.py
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
    puerto = 18151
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
        c = Cliente(puerto=puerto)
        c.mandar({'t': 'entrar', 'usuario': 'runero', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        c.esperar('personajes')
        c.mandar({'t': 'crear_pj', 'nombre': 'Runero', 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
        m = c.esperar('personajes', cond=lambda m: m['lista'])
        c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        c.esperar('mapa', timeout=60)
        c.esperar('bolsa')

        def paso(msg, s=0.7):
            c.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            r = {}
            for x in c.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        gm = lambda t, s=0.6: paso({'t': 'chat', 'texto': t, 'canal': 'general'}, s)
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        runas = lambda: paso({'t': 'runas', 'a': 'ver'}).get('runas', [{}])[-1]

        gm('/nivel 80')
        gm('/regla runa_exito {"blanco": 100, "azul": 100, "amarillo": 100}')
        r = gm('/item 492 1')
        b = r.get('bolsa', [{}])[-1].get('items') or r.get('bolsa', [{}])[-1].get('lista') or []
        w = runas()
        eq = [x for x in w.get('equipos', []) if x['item'] == 492]
        ok(eq and not eq[0]['ok'] and 'three or more' in eq[0]['motivo'], f"una espada +0 no sirve (3529) {eq and eq[0]['motivo']}")
        k = eq[0]['k'] if eq else 0
        r = paso({'t': 'runas', 'a': 'crear', 'k': k})
        ok(any('three or more' in t for t in avisos(r)), '3529 al intentarlo')
        gm(f'/ref {k} 7')
        w = runas()
        eq = [x for x in w.get('equipos', []) if x['k'] == k]
        ok(eq and eq[0]['ok'] and eq[0]['nivel'] == 40 and eq[0]['tipo'] == 1, f"+7, nivel 30 -> Lv40 Strength {eq}")
        r = paso({'t': 'runas', 'a': 'crear', 'k': k}, 1)
        ok(any('Lv40 Refined Runestone-Strength' in t for t in avisos(r)), f'3575: la runa {avisos(r)}')
        w = r.get('runas', [{}])[-1]
        t1 = [x for x in w.get('tengo', []) if x['clave'] == '40:1']
        ok(t1 and t1[0]['calidad'] == 1 and t1[0]['habs'], f"Lv40 Strength Refined con su habilidad {t1}")
        ok(not [x for x in w.get('equipos', []) if x['k'] == k], 'la espada se fue')
        # una Normal no pisa a la Refined
        gm('/item 492 1')
        w = runas()
        k2 = [x for x in w['equipos'] if x['item'] == 492][0]['k']
        gm(f'/ref {k2} 3')
        r = paso({'t': 'runas', 'a': 'crear', 'k': k2}, 1)
        w = r.get('runas', [{}])[-1]
        ok([x for x in w['tengo'] if x['clave'] == '40:1'][0]['calidad'] == 1, 'la Normal no reemplaza a la Refined (6202)')
        # ponerla: suma el ataque
        f0 = paso({'t': 'ficha'}).get('ficha', [{}])[-1]
        r = paso({'t': 'runas', 'a': 'poner', 'clave': '40:1'}, 1)
        fi = r.get('ficha', [{}])[-1]
        w = r.get('runas', [{}])[-1]
        ok('40:1' in w.get('puestas', []), 'puesta')
        atk = lambda f: (f.get('stats') or f).get('atk', 0)
        ok(fi and atk(fi) > atk(f0 or {}), f"el ataque sube {atk(f0 or {})} -> {atk(fi or {})}")
        ok(w.get('total'), f"el total de la ventana {w.get('total')}")
        # energia con un traje
        gm('/item 1225 1')
        w = runas()
        tr = [x for x in w.get('trajes', []) if x['item'] == 1225]
        ok(tr and tr[0]['pts'] == 3, f'un traje de cuerpo da 3 (msg 6191) {tr}')
        e0 = w['exp']
        r = paso({'t': 'runas', 'a': 'energia', 'k': tr[0]['k']}, 1)
        w = r.get('runas', [{}])[-1]
        ok(w.get('exp') == e0 + 3 or w.get('energia', 0) > 0, f"energia +3 ({w.get('exp')})")
        # el cupo
        gm('/regla runa_cupo_base 1')
        gm('/item 492 1')
        w = runas()
        k3 = [x for x in w['equipos'] if x['item'] == 492][0]['k']
        gm(f'/ref {k3} 9')
        gm('/nivel 120')
        r = paso({'t': 'runas', 'a': 'crear', 'k': k3}, 1)
        r = paso({'t': 'runas', 'a': 'poner', 'clave': '40:1'}, 1)       # la saca (ya estaba)
        ok('40:1' not in r.get('runas', [{}])[-1].get('puestas', []), 'clic otra vez: la saca')
        paso({'t': 'runas', 'a': 'poner', 'clave': '40:1'})
        w = runas()
        otra = [x['clave'] for x in w['tengo'] if x['clave'] != '40:1']
        if otra:
            r = paso({'t': 'runas', 'a': 'poner', 'clave': otra[0]})
            ok(any('exceeded' in t for t in avisos(r)), f'3553: el cupo {avisos(r)}')
        r = paso({'t': 'runas', 'a': 'quitar'})
        ok(any('All runestones have been removed' in t for t in avisos(r)) and not r.get('runas', [{}])[-1].get('puestas'), '3540: todas afuera')
    finally:
        srv.terminate()
        srv.wait()
    print(f'\nFALLOS: {fallos}')


if __name__ == '__main__':
    main()
