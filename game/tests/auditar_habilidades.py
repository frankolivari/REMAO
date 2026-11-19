"""Lanza TODAS las habilidades activas de cada clase (las de la ventana: Universal, la clase y 2nd Job) contra un
monstruo de prueba y anota lo que hace cada una: si el servidor dice que su efecto no esta hecho ("its effect is
not implemented yet"), otro error (el arma que pide, etc.) o que anduvo (golpe, cura, buff, efecto).

    python3 game/tests/auditar_habilidades.py [--clases 1,2,3] [--salida audit.json]
Levanta un servidor propio. Termina con FALLOS: N = habilidades sin efecto hecho.
"""
import argparse
import json
import os
import pathlib
import re
import sqlite3
import subprocess
import sys
import tempfile
import time

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
from cliente_ws import Cliente  # noqa: E402

BASE = {1: 1, 2: 2, 3: 3, 4: 4, 5: 1, 6: 1, 7: 2, 8: 2, 9: 3, 10: 3, 11: 4, 12: 4, 13: 13, 14: 13, 15: 13, 16: 16,
        17: 16, 18: 16}
# un arma de nivel bajo por clase base, para las que piden arma (裝備限制): espada, arco, baston, baston, espada, punos
ARMA_CAT = {1: '劍', 2: '弓箭', 3: '杖', 4: '杖', 13: '劍', 16: '拳套'}


def casillas(m, segunda=True):
    a = m.get('activa', {})
    out = [x for l in (a.get('universal'), a.get('clase')) for x in l or [] if x]
    if segunda and m.get('segunda'):
        out += [x for x in m['segunda'].get('activas') or [] if x]
    return [x for x in out if not x['pasiva']]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--clases', default='1,2,3,4,13,16,5,6,7,8,9,10,11,12,14,15,17,18')
    ap.add_argument('--salida')
    a = ap.parse_args()
    db = os.environ.get('MAO_CONTENIDO') or str(RAIZ / 'game' / 'content' / 'content.db')
    con = sqlite3.connect(f'file:{db}?mode=ro', uri=True)
    blanco = con.execute("select id from monstruos where agresivo=0 and hp>=200000 and nombre!='' and nivel<=60 "
                         "order by hp limit 1").fetchone()[0]
    armas = {b: con.execute("select id from items where categoria=? and nivel_req<=1 and clases like ? order by id limit 1",
                            (cat, f'%{b}%')).fetchone() for b, cat in ARMA_CAT.items()}
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18093
    env = dict(os.environ, MAO_DATOS=str(datos), MAO_PUERTO=str(puerto), MAO_DEBUG='1')
    srv = subprocess.Popen([sys.executable, str(RAIZ / 'game' / 'server' / 'main.py')], env=env,
                           stdout=open(datos / 'srv.log', 'w'), stderr=subprocess.STDOUT)
    res = {}
    try:
        for _ in range(60):
            try:
                Cliente(puerto=puerto).s.close()
                break
            except OSError:
                time.sleep(0.5)
        for k in [int(x) for x in a.clases.split(',')]:
            c = Cliente(puerto=puerto)                # una conexion (y una cuenta) por clase
            c.mandar({'t': 'entrar', 'usuario': f'auditor{k}', 'clave': 'clave123', 'crear': True})
            c.esperar('login')
            c.esperar('personajes')
            gm = lambda t, c=c: c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})
            b = BASE[k]
            nombre = f'Aud{k}x'
            c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'g', 'pelo': 0, 'color_pelo': 0, 'piel': 0, 'clase': b})
            m = c.esperar('personajes', timeout=20, cond=lambda m: any(p['nombre'] == nombre for p in m['lista']))
            if not m:
                print('no se pudo crear', nombre, [x.get('texto') for x in c.todos('aviso')], flush=True)
                continue
            pid = next(p['id'] for p in m['lista'] if p['nombre'] == nombre)
            c.mandar({'t': 'jugar', 'id': pid})
            c.esperar('mapa', timeout=60)
            gm('/ir 2')                               # fuera de la ciudad
            c.esperar('mapa', timeout=30)
            gm('/nivel 300')
            if k != b:
                gm(f'/clase {k}')
            if armas.get(b):
                gm(f'/item {armas[b][0]}')
                bol = c.esperar('bolsa', cond=lambda m: any(x and x['id'] == armas[b][0] for x in m['bolsa']))
                kk = next(i for i, x in enumerate(bol['bolsa']) if x and x['id'] == armas[b][0])
                c.mandar({'t': 'equipar', 'k': kk})
            c.drenar(1.5)
            hab = None
            for mm in reversed(c.todos('habilidades')):
                hab = mm
                break
            if not hab:
                c.mandar({'t': 'habilidades'})
                hab = c.esperar('habilidades', timeout=5)
            # todas, tambien las pasivas (las que suben el tope de BP: Extreme pide 20)
            pas = [x for l in ((hab.get('pasiva') or {}).get('universal'), (hab.get('pasiva') or {}).get('rama1'),
                               (hab.get('pasiva') or {}).get('rama2'), (hab.get('segunda') or {}).get('pasivas'))
                   for x in l or [] if x]
            for x in casillas(hab) + pas:
                if not x['nivel']:
                    gm(f"/hab {x['hz']}")
            c.drenar(1.0)
            c.recibidos.clear()
            c.mandar({'t': 'habilidades'})
            hab = c.esperar('habilidades', timeout=5)
            def probar(x):
                gm('/hp 99999 99999')
                gm('/sp 99999')
                gm('/bp 999')
                gm(f'/monstruo {blanco} 1 2')
                c.drenar(0.6)
                ap = [mm['e'] for mm in c.todos('aparece') if mm['e'].get('tipo') == 'monstruo']
                c.recibidos.clear()
                mo = ap[-1] if ap else None
                mid = mo['id'] if mo else None
                c.mandar({'t': 'lanzar', 'grupo': x['grupo'], 'id': mid, 'x': mo and mo['x'], 'y': mo and mo['y']})
                c.drenar(2.2)
                av = [mm['texto'] for mm in c.todos('aviso')]
                tipos = {mm.get('t') for mm in c.recibidos}
                if any('not implemented' in t for t in av):
                    r = 'SIN EFECTO'
                elif 'lanza' in tipos and tipos & {'golpe', 'cura', 'efectos', 'efecto', 'efecto_suelo', 'pos', 'aparece'}:
                    r = 'ok'
                elif 'lanza' in tipos:
                    r = 'lanza sin resultado visible'
                else:
                    r = 'error: ' + ' | '.join(av[-2:])
                c.recibidos.clear()
                time.sleep(0.4)
                return r, av
            pendientes = []
            for x in casillas(hab):
                if not x['nivel']:
                    res[f"{k}:{x['grupo']}"] = {'clase': k, 'nombre': x['nombre'], 'r': 'no se pudo aprender'}
                    continue
                r, av = probar(x)
                res[f"{k}:{x['grupo']}"] = {'clase': k, 'nombre': x['nombre'], 'hz': x['hz'], 'r': r, 'avisos': av[-3:]}
                if 'Requires' in r:
                    pendientes.append(x)
            # las que piden otra arma o escudo ("Requires a shield.", "Requires a great sword or a big axe."): se
            # prueban con una pieza de la categoria que dice el mensaje (habilidades.ARMA al reves)
            sys.path.insert(0, str(RAIZ / 'game' / 'server'))
            import habilidades as _hab
            inv = {v: k for k, v in _hab.ARMA.items()}
            inv.update({'a melee weapon': '劍', 'a two-handed weapon': '大劍', 'two weapons': ARMA_CAT.get(b, '劍')})
            puestas = set()
            for x in pendientes:
                v = res[f"{k}:{x['grupo']}"]
                pide = re.findall(r'(a [a-z -]+?|an [a-z ]+?|two weapons|fist blades)(?: or |\.)', ' '.join(v.get('avisos') or []))
                for nombre_arma in pide:
                    cat = inv.get(nombre_arma.strip())
                    if not cat:
                        continue
                    if cat not in puestas:
                        fila = con.execute("select id from items where categoria=? and nivel_req<=200 and "
                                           "(clases='[]' or clases like ?) and datos like '%左手裝備%' order by nivel_req limit 1"
                                           if nombre_arma.strip() == 'two weapons' else
                                           "select id from items where categoria=? and nivel_req<=200 and "
                                           "(clases='[]' or clases like ?) order by nivel_req limit 1",
                                           (cat, f'%{b}%')).fetchone()
                        if not fila:
                            continue
                        gm(f'/item {fila[0]}')
                        bol = c.esperar('bolsa', cond=lambda m: any(y and y['id'] == fila[0] for y in m['bolsa']))
                        if not bol:
                            continue
                        c.mandar({'t': 'equipar', 'k': next(i for i, y in enumerate(bol['bolsa']) if y and y['id'] == fila[0])})
                        c.drenar(0.5)
                        if nombre_arma.strip() == 'two weapons':      # 雙持: otra igual a la izquierda
                            gm(f'/item {fila[0]}')
                            bol = c.esperar('bolsa', cond=lambda m: any(y and y['id'] == fila[0] for y in m['bolsa']))
                            c.mandar({'t': 'equipar', 'k': next(i for i, y in enumerate(bol['bolsa']) if y and y['id'] == fila[0])})
                            c.drenar(0.5)
                        c.recibidos.clear()
                        puestas = {cat}
                    r, av = probar(x)
                    if 'Requires' not in r:
                        v.update(r=r, avisos=av[-3:], arma=cat)
                        break
            c.s.close()
            r = [v['r'] for v in res.values() if v['clase'] == k]
            print(f"clase {k}: {len(r)} activas, ok {r.count('ok')}, sin efecto {r.count('SIN EFECTO')}, "
                  f"otros {len(r) - r.count('ok') - r.count('SIN EFECTO')}", flush=True)
    finally:
        srv.terminate()
    malos = {k: v for k, v in res.items() if v['r'] != 'ok'}
    for k, v in malos.items():
        print(' ', k, v['nombre'], '->', v['r'], v.get('avisos'))
    if a.salida:
        pathlib.Path(a.salida).write_text(json.dumps(res, ensure_ascii=False, indent=1))
    n = sum(1 for v in res.values() if v['r'] == 'SIN EFECTO')
    print('\nFALLOS:', n)
    return 1 if n else 0


if __name__ == '__main__':
    sys.exit(main())
