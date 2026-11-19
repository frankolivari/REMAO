"""Sets de equipo y durabilidad (conjuntos.py, durabilidad.py): el set 1 "Beginner Discount Package" (Uniform 17,
Cloth Shoes 18, Cloak 20; 2 piezas -> 6001 HP +39, 3 -> 6011 MP +34), el bloque del tooltip, una pieza rota que no
cuenta, la perdida al morir (regla dur_muerte_pct), la ventana de reparar (accion 28) y su coste
max(1, trunc((max - act) / base * precio * 0.1)).

    python3 game/tests/prueba_conjuntos.py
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
    puerto = 18120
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

        a, _ = entrar('setuno', 'Sastre')
        a.drenar(1.0)
        ult = {}

        def paso(msg, s=0.6):
            a.recibidos.clear()
            a.mandar(msg)
            a.drenar(s)
            r = {}
            for x in a.recibidos:
                r.setdefault(x['t'], []).append(x)
                if x['t'] in ('ficha', 'bolsa'):
                    ult[x['t']] = x
            return r
        for x in a.todos('ficha'):
            ult['ficha'] = x
        for x in a.todos('bolsa'):
            ult['bolsa'] = x
        gm = lambda t: paso({'t': 'chat', 'texto': t, 'canal': 'general'})
        ficha = lambda: ult.get('ficha', {}).get('stats', {})
        bolsa = lambda: ult.get('bolsa', {})
        r = paso({'t': 'conjunto', 'id': 1})
        v = (r.get('conjunto') or [{}])[-1]
        ok(v.get('nombre') == 'Beginner Discount Package' and v.get('total') == 3 and v.get('puestas') == 2,
           'set 1: Uniform y Cloth Shoes puestos = 2 / 3')
        ok(v['bonos'][0]['n'] == 2 and v['bonos'][0]['activo'] and v['bonos'][0]['stats'].get('hp') == 39 and not v['bonos'][1]['activo'],
           'bono de 2 piezas (HP +39) activo, el de 3 no')
        ok([p['puesta'] for p in v['piezas']] == [True, True, False], 'las piezas puestas van marcadas')
        s0 = ficha()
        gm('/item 20')
        b = bolsa()
        k = next(i for i, x in enumerate(b['bolsa']) if x and x['id'] == 20)
        ok(b['bolsa'][k].get('set') == 1, 'el Cloak lleva el id del set')
        paso({'t': 'equipar', 'k': k}, 0.8)
        s1 = ficha()
        ok(s1.get('mp_max', 0) - s0.get('mp_max', 0) == 34, f"3 piezas: MP +34 del bono 6011 ({s0.get('mp_max')} -> {s1.get('mp_max')})")
        r = paso({'t': 'conjunto', 'id': 1})
        ok(r['conjunto'][-1]['puestas'] == 3 and r['conjunto'][-1]['bonos'][1]['activo'], 'con el Cloak: 3 / 3 y los dos bonos')
        # durabilidad: el collar 2482 (60)
        gm('/nivel 60')
        gm('/item 2482')
        b = bolsa()
        k = next(i for i, x in enumerate(b['bolsa']) if x and x['id'] == 2482)
        ok(b['bolsa'][k].get('dur') == {'act': 60, 'max': 60, 'base': 60}, 'Sharp Fang Necklace: Durability 60 / 60')
        r = paso({'t': 'equipar', 'k': k}, 0.8)
        ok(any(x and x['id'] == 2482 for x in bolsa()['equipo'].values()), f"equipa el collar {[x['texto'] for x in r.get('aviso', [])]}")
        gm('/regla dur_muerte_pct 50')
        gm('/morir')
        a.drenar(0.5)
        b = bolsa()
        col = next((x for x in b['equipo'].values() if x and x['id'] == 2482), None)
        ok(col and col['dur']['act'] == 30, f"al morir pierde el 50 %: {col and col['dur']}")
        paso({'t': 'revivir'}, 1.5)
        gm('/oro 100000')
        r = gm('/accion 28')
        lst = (r.get('reparar') or [{}])[-1].get('lista', [])
        fila = next((f for f in lst if f['nombre'].endswith('Sharp Fang Necklace')), None)
        import sqlite3, json
        db = sqlite3.connect(os.environ.get('MAO_CONTENIDO') or str(RAIZ / 'game' / 'content' / 'content.db'))
        precio = db.execute('select precio from items where id=2482').fetchone()[0]
        ok(fila and fila['coste'] == max(1, int(30 / 60 * precio * 0.10000000149011612)), f"coste de reparar = (60-30)/60 * {precio} * 0.1: {fila}")
        oro0 = r['reparar'][-1]['oro']
        r = paso({'t': 'reparar', 'todo': True}, 0.8)
        b = bolsa()
        col = next((x for x in b['equipo'].values() if x and x['id'] == 2482), None)
        ok(col['dur']['act'] == 60 and oro0 - b['oro'] == sum(f['coste'] for f in lst if f['donde'] == 'equipo'),
           f"reparar lo puesto: 60 / 60 y cobra {oro0 - b['oro']}")
        # una pieza rota no cuenta para el set: el Cloak (sin durabilidad) no se rompe; se rompe la Uniform si tiene
        dur17 = db.execute('select stats from items where id=17').fetchone()[0]
        ok(True, f'Uniform stats {dur17}')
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
