"""Los efectos de las habilidades (magic.so) con la maquina del juego (script_fx.js), sin navegador.

Toma los 特效編號 de magic.xml (todas las habilidades, o solo las de jugador con --pj) y los corre con
game/tests/sim_fx.mjs contra un servidor del juego con el cliente de MAO (necesita los .pak: corre en la
maquina con el cliente). Pide:
  - que magic.so y effect.so carguen;
  - ningun efecto con script que tire error o use una nativa / op que la maquina no hace;
  - que los efectos con script creen objetos;
y cuenta (sin fallar: la instalacion no trae update3..18.pak) los graficos que no estan.

    python3 game/tests/prueba_fx.py [--url http://127.0.0.1:8095] [--pj] [--parte k/N] [--n 0]
Sin --url levanta un servidor propio en el puerto 18097. Termina con FALLOS: N.
"""
import argparse
import json
import os
import pathlib
import sqlite3
import subprocess
import sys
import tempfile
import time
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parents[2]


def contenido():
    return os.environ.get('MAO_CONTENIDO') or str(RAIZ / 'game' / 'content' / 'content.db')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--url')
    ap.add_argument('--pj', action='store_true', help='solo las habilidades de jugador (con grupo)')
    ap.add_argument('--parte', default='1/1')
    ap.add_argument('--n', type=int, default=0, help='como mucho N efectos (0 = todos)')
    ap.add_argument('--salida', help='json con el detalle')
    ap.add_argument('--efectos', help='solo estos 特效編號 (coma); "effect.so" corre las effectNNN')
    a = ap.parse_args()
    con = sqlite3.connect(f'file:{contenido()}?mode=ro', uri=True)
    q = 'select distinct efecto from hechizos where efecto>0' + (' and grupo>0' if a.pj else '')
    efs = sorted(e for (e,) in con.execute(q) if e < 10000000)
    k, n = (int(x) for x in a.parte.split('/'))
    efs = efs[k - 1::n]
    if a.n:
        efs = efs[:a.n]
    if a.efectos:
        efs = [x if x == 'effect.so' else int(x) for x in a.efectos.split(',')]
    srv = None
    base = a.url
    if not base:
        datos = tempfile.mkdtemp()
        env = dict(os.environ, MAO_DATOS=datos, MAO_DEBUG='1')
        srv = subprocess.Popen([sys.executable, str(RAIZ / 'game' / 'server' / 'main.py'), '--puerto', '18097'], env=env,
                               stdout=open(pathlib.Path(datos) / 'srv.log', 'w'), stderr=subprocess.STDOUT)
        base = 'http://127.0.0.1:18097'
        for _ in range(60):
            try:
                urllib.request.urlopen(base + '/api/clases.json', timeout=2)
                break
            except OSError:
                time.sleep(0.5)
    fallos = 0

    def ok(c, txt):
        nonlocal fallos
        if not c:
            fallos += 1
        print(('ok  ' if c else 'MAL ') + txt)
        return c
    try:
        with tempfile.TemporaryDirectory() as tmp:
            fe, sal = pathlib.Path(tmp) / 'efs.json', pathlib.Path(tmp) / 'sal.json'
            fe.write_text(json.dumps(efs))
            p = subprocess.run(['node', str(RAIZ / 'game' / 'tests' / 'sim_fx.mjs'), base, str(fe), str(sal)],
                               capture_output=True, text=True, timeout=7200)
            if not ok(p.returncode == 0 and sal.exists(), f'sim_fx ({p.stdout.strip()} {p.stderr.strip()[-400:]})'):
                print('\nFALLOS:', fallos)
                return 1
            res = json.loads(sal.read_text())
        ok(res['listo'], 'magic.so carga en la maquina')
        r = res['efectos']
        con_script = {e: x for e, x in r.items() if x['script']}
        print(f'{len(efs)} efectos (parte {a.parte}); con script: {len(con_script)}')
        errores = {e: x['err'] for e, x in r.items() if x['err']}
        ok(not errores, f'sin errores de la maquina: {dict(list(errores.items())[:4])}')
        faltan = {}
        for e, x in r.items():
            for f in x['faltan']:
                faltan.setdefault(f, []).append(e)
        ok(not faltan, f'sin nativas / ops sin hacer: {dict((f, v[:5]) for f, v in list(faltan.items())[:10])}')
        # las effectNNN que no crean nada (effect016, 217..222) son ayudantes que esperan un objeto del efecto o al
        # personaje sentado (217: 'Sit', los cojines): no se cuentan
        vacios = [e for e, x in con_script.items() if not x['creados'] and not str(e).startswith('effect')]
        ok(len(vacios) <= len(con_script) * 0.05,
           f'los efectos con script crean objetos (sin objetos: {len(vacios)}, p. ej. {vacios[:10]})')
        pedidas = sum(x['pedidas'] for x in r.values())
        malas = sum(x['n_malas'] for x in r.values())
        sin_graf = [e for e, x in con_script.items() if x['pedidas'] and x['n_malas'] >= x['pedidas']]
        print(f'graficos: {pedidas} pedidos, {malas} no estan; efectos sin ningun grafico: {len(sin_graf)} {sin_graf[:12]}')
        if a.salida:
            pathlib.Path(a.salida).write_text(json.dumps(res, ensure_ascii=False))
    finally:
        if srv:
            srv.terminate()
    print('\nFALLOS:', fallos)
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
