"""Recorre de verdad cada etapa con el servidor andando: entra (GM, sin llave ni candado),
y por vueltas mata todo lo que hay (/vaciar, como si lo matara el jugador: corren los
eventos de muerte) y toca los objetos con evento (/tocar: pisos, cristales, palancas)
hasta que sale la ventana de resultados. Anota que etapas terminan, en cuantas vueltas,
y las que no (con las barreras que quedaron cerradas y los grupos vivos).

    python3 game/tests/recorrer_etapas.py               # todas
    python3 game/tests/recorrer_etapas.py 2 3 4 142     # esas
Escribe game/tests/recorrido_etapas.json. Levanta su propio servidor.
"""
import json
import os
import pathlib
import random
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
from cliente_ws import Cliente  # noqa: E402

PUERTO = 18099
VUELTAS = int(os.environ.get("VUELTAS", 20))
LIMITE_S = int(os.environ.get("LIMITE_S", 120))


def etapas():
    db = sqlite3.connect(f"file:{RAIZ / 'game' / 'content' / 'content.db'}?mode=ro", uri=True)
    out = []
    for mid, tipo, datos in db.execute("select id, tipo, datos from mapas where tipo in ('關卡','BOSS關卡') order by id"):
        d = json.loads(datos or '{}')
        if d.get('動態空間') == '是':
            out.append(mid)
    return out


def gm(c, t, pausa=0.25):
    c.mandar({'t': 'chat', 'texto': t})
    c.drenar(pausa)


def main():
    # --seguir: retoma (salta las que ya estan en recorrido_etapas.json) y corta a los LIMITE_S
    seguir = '--seguir' in sys.argv
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    ids = [int(a) for a in args] or etapas()
    previos = json.loads((AQUI / 'recorrido_etapas.json').read_text()) if seguir and (AQUI / 'recorrido_etapas.json').exists() else []
    hechos = {r['id'] for r in previos}
    ids = [i for i in ids if i not in hechos]
    t_ini = time.time()
    datos = pathlib.Path(tempfile.mkdtemp())
    env = dict(os.environ, MAO_DATOS=str(datos), MAO_PUERTO=str(PUERTO), MAO_DEBUG='1', PYTHONDONTWRITEBYTECODE='1')
    srv = subprocess.Popen([sys.executable, str(RAIZ / 'game' / 'server' / 'main.py'), '--puerto', str(PUERTO)], env=env,
                           stdout=open(datos / 'srv.log', 'w'), stderr=subprocess.STDOUT)
    res = list(previos)
    try:
        for _ in range(60):
            try:
                Cliente(puerto=PUERTO)
                break
            except OSError:
                time.sleep(0.5)
        c = Cliente(puerto=PUERTO)
        c.mandar({'t': 'entrar', 'usuario': f'r{random.randint(10000, 99999)}', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        c.esperar('personajes')
        c.mandar({'t': 'crear_pj', 'nombre': 'Rec' + ''.join(random.choice('abcdefgh') for _ in range(6)), 'genero': 'b',
                  'pelo': 1, 'color_pelo': 1, 'piel': 0, 'clase': 1})
        m = c.esperar('personajes', cond=lambda m: m['lista'])
        c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        c.esperar('mapa', timeout=60)
        gm(c, '/nivel 300')
        gm(c, '/regla monstruos_agresivos 0')
        gm(c, '/etapas')
        for mid in ids:
            if seguir and time.time() - t_ini > LIMITE_S:
                print('(sigue en la proxima)')
                break
            t0 = time.time()
            c.todos('mapa'), c.todos('etapa'), c.todos('etapa_fin'), c.todos('aviso')
            c.mandar({'t': 'chat', 'texto': f'/ir {mid}'})
            mp = c.esperar('mapa', timeout=40)
            et = c.esperar('etapa', timeout=8)
            r = {'id': mid, 'nombre': mp and mp.get('nombre'), 'barreras_ini': len((mp or {}).get('barreras', [])),
                 'total': (et or {}).get('total')}
            fin = None
            for v in range(1, VUELTAS + 1):
                gm(c, '/tocar', 0.25)            # primero tocar: hay palancas que piden la variable justa
                gm(c, '/vaciar', 0.35)
                gm(c, '/tocar', 0.35)
                gm(c, '/nivel 300', 0.1)
                fin = c.esperar('etapa_fin', timeout=0.6)
                if fin:
                    r['vueltas'] = v
                    break
            r['termina'] = bool(fin)
            if fin:
                r['jefes'] = (fin.get('filas') or [{}])[0].get('jefes')
            else:
                c.todos('aviso')
                gm(c, '/etapa', 0.5)
                av = [x['texto'] for x in c.todos('aviso')]
                r['estado'] = av[-1] if av else ''
            r['s'] = round(time.time() - t0, 1)
            res.append(r)
            print(('  ok   ' if r['termina'] else '  NO   ') + f"{mid:4} {r['nombre']} ({r.get('vueltas', '-')} vueltas, {r['s']} s) "
                  + ('' if r['termina'] else r.get('estado', ''))[:200], flush=True)
            c.mandar({'t': 'chat', 'texto': '/ir 1'})
            c.esperar('mapa', timeout=40)
    finally:
        srv.terminate()
        try:
            srv.wait(5)
        except Exception:
            srv.kill()
        log = (datos / 'srv.log').read_text()
        errores = [linea for linea in log.splitlines() if 'Traceback' in linea or 'ERROR' in linea]
        print(f'servidor: {len(errores)} errores')
        if errores:
            i = log.find('Traceback')
            print(log[i:i + 3000])
        (AQUI / 'recorrido_etapas.json').write_text(json.dumps(res, ensure_ascii=False, indent=1))
        shutil.rmtree(datos, ignore_errors=True)
    print(f"terminan {sum(1 for r in res if r['termina'])} de {len(res)} (faltan {len([i for i in etapas() if i not in {r['id'] for r in res}])})")


if __name__ == '__main__':
    main()
