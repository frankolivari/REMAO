"""El pase de temporada de AL2 TW (game/server/pase.py): sin la capa no hay pase; con ella, la temporada, las tareas
del dia y de la semana, matar suma a "Defeat %s-type monsters", la piedra sube un nivel, reclamar el premio libre (y no
dos veces), el pago pide el pase premium. Necesita los paks de AL2 TW (REMAO_AL2TW o ../_AL2_TW_Client); sin ellos
se saltea.

    python3 game/tests/prueba_pase.py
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
    puerto = 18157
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
        c.mandar({'t': 'entrar', 'usuario': 'pasero', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        c.esperar('personajes')
        c.mandar({'t': 'crear_pj', 'nombre': 'Pasero', 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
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

        gm('/nivel 100')
        r = paso({'t': 'pase', 'a': 'ver'})
        ok(r.get('pase', [{}])[-1].get('nada'), 'sin la capa AL2 TW no hay pase')
        gm('/regla al2tw_activo 1')
        gm('/regla pase_temporada 20')
        w = paso({'t': 'pase', 'a': 'ver'}).get('pase', [{}])[-1]
        ok(w.get('nombre') and w.get('niveles') and len(w['niveles']) == 30, f"temporada {w.get('nombre')} con {len(w.get('niveles') or [])} niveles")
        ok(len(w.get('diarias', [])) >= 4 and len(w.get('semanales', [])) >= 3, f"tareas: {len(w.get('diarias', []))} diarias, {len(w.get('semanales', []))} semanales")
        ok(w.get('nivel') == 0 and not w.get('premium'), 'arranca en 0, sin premium')
        caza = [t for t in w['diarias'] + w['semanales'] if 'type monsters' in t['texto']]
        if caza:
            raza = caza[0]['texto'].split(' ')[1].split('-')[0]
            print('     tarea de caza:', caza[0]['texto'])
        r = gm('/item 33449 2')
        r = paso({'t': 'pase', 'a': 'nivel'}, 1)
        w = r.get('pase', [{}])[-1]
        ok(w.get('nivel') == 1, f"la piedra sube un nivel ({w.get('nivel')})")
        r = paso({'t': 'pase', 'a': 'reclamar', 'nivel': 1}, 1)
        ok(any(t.startswith('Claimed') for t in avisos(r)), f'premio libre del nivel 1 {avisos(r)}')
        r = paso({'t': 'pase', 'a': 'reclamar', 'nivel': 1}, 1)
        ok(any('Already claimed' in t for t in avisos(r)), 'no dos veces')
        r = paso({'t': 'pase', 'a': 'reclamar', 'nivel': 1, 'pago': 1}, 1)
        ok(any('premium' in t for t in avisos(r)), 'el pago pide el premium')
        r = paso({'t': 'pase', 'a': 'reclamar', 'nivel': 5}, 1)
        ok(any('Reach that pass level' in t for t in avisos(r)), 'un nivel no alcanzado no')
        gm('/ag 5000')
        r = paso({'t': 'pase', 'a': 'premium'}, 1)
        w = r.get('pase', [{}])[-1]
        ok(w.get('premium'), 'premium con Angel Gold (sin el Premium Pass)')
        r = paso({'t': 'pase', 'a': 'reclamar', 'nivel': 1, 'pago': 1}, 1)
        ok(any(t.startswith('Claimed') for t in avisos(r)), f'ahora el pago {avisos(r)}')
        # la tarea de refuerzo / descomponer / matar: matar 20 de la raza de una tarea de caza
        import sqlite3
        db = sqlite3.connect(str(RAIZ / 'game' / 'content' / 'content.db'))
        tareas = [t for t in w['diarias'] + w['semanales'] if 'type monsters' in t['texto'] and not t['hecha']]
        if tareas:
            t0 = tareas[0]
            raza = t0['texto'].split('Defeat ')[1].split('-type')[0]
            zh = {'Humanoid': '人型', 'Animal': '動物', 'Plant': '植物', 'Giant': '巨人', 'Dragon': '龍', 'Insect': '昆蟲',
                  'Elemental': '元素', 'Undead': '死靈', 'Demon': '惡魔', 'Holy': '聖靈', 'Construct': '創造物'}[raza]
            mid = db.execute("select id from monstruos where elemento=? and id < 3000 limit 1", (zh,)).fetchone()[0]
            gm(f"/muerte {mid} {t0['meta']}", 1.5)
            w = paso({'t': 'pase', 'a': 'ver'}).get('pase', [{}])[-1]
            t1 = [t for t in w['diarias'] + w['semanales'] if t['id'] == t0['id']]
            ok(t1 and t1[0]['hecha'], f"matar {t0['meta']} {raza} completa la tarea {t1}")
    finally:
        srv.terminate()
        srv.wait()
    print(f'\nFALLOS: {fallos}')


if __name__ == '__main__':
    al2 = os.environ.get('REMAO_AL2TW') or str(RAIZ.parent / '_AL2_TW_Client')
    if not pathlib.Path(al2).is_dir():
        print('Sin los paks de AL2 TW: se saltea.\n\nFALLOS: 0')
    else:
        os.environ['REMAO_AL2TW'] = al2
        main()
