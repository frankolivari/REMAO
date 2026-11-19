"""La formacion defensiva y los muros de la guerra de ciudades (game/server/asedio.py, mapa 66): salen al empezar,
los muros en pie protegen a la formacion, el gremio que la rompe pasa a defender (40795) y la ciudad es del que la
tiene cuando se acaba el tiempo (40796); la ventana 46000: mejorar, reparar y construir con insignias (6902).

    python3 game/tests/prueba_asedio2.py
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
    puerto = 18147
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

        def paso(c, msg, s=0.6):
            c.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            r = {}
            for x in c.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        gm = lambda c, t, s=0.6: paso(c, {'t': 'chat', 'texto': t, 'canal': 'general'}, s)
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]

        a, _ = entrar('asedioa2', 'Rompedor')
        b, _ = entrar('asediob2', 'Guardian')
        for c, gn in ((a, 'Ariete'), (b, 'Bastion')):
            gm(c, '/nivel 60'); gm(c, '/oro 500000'); gm(c, '/item 6828 3'); gm(c, '/item 6902 200')
            paso(c, {'t': 'gremio_crear', 'nombre': gn, 'logo': 2})
        gm(a, '/regla as_volver_s 1')
        info = lambda c: paso(c, {'t': 'asedio', 'a': 'ver', 'mapa': 66}, 0.8).get('asedio_info', [{}])[-1]
        i = info(a)
        ok(i.get('formacion', {}).get('nivel') == 1 and len(i.get('muros', [])) == 3, f"fuera de la batalla: formacion Lv1 y 3 muros {i.get('formacion')}")
        ok(i['formacion'].get('hp_max') == 594000, f"la vida de Lv1 main camp (2520) {i['formacion'].get('hp_max')}")
        r = paso(a, {'t': 'asedio', 'a': 'mejorar', 'que': 'f', 'n': 5}, 0.8)
        ok(any('Only the guild that holds' in t for t in avisos(r)), 'sin la ciudad no se mejora')
        # primera vuelta: nadie tiene la ciudad; Ariete ataca
        gm(a, '/campo 66 inscripcion 5', 1)
        gm(a, '/accion 103 66 4')
        gm(a, '/campo 66 combate 30', 1)
        r = gm(a, '/accion 3 66 2', 3)
        ok(r.get('mapa') and r['mapa'][-1]['id'] == 66, 'el atacante entra al 66')
        mk = r.get('campo_marcador', [{}])[-1]
        f = (mk.get('fort') or {})
        ok(f.get('batalla') and f['formacion'].get('id') and all(m.get('id') for m in f['muros']), f"la formacion y los muros estan en pie {f.get('formacion')}")
        fid = f['formacion']['id']
        mids = [m['id'] for m in f['muros']]
        hp0 = f['formacion']['hp']
        gm(a, f'/matar {fid}', 0.5)
        i = info(a)
        ok(i['formacion'].get('id') == fid and 0 < i['formacion']['hp'] < hp0, f"con 3 muros (60%) la formacion aguanta un golpe de toda su vida {i['formacion'].get('hp')}")
        r = gm(a, f'/matar {mids[0]}', 1)
        ok(any('was broken by Ariete' in t for t in avisos(r)), f'2718 al romper un muro {avisos(r)[:2]}')
        mk = (r.get('campo_marcador') or [{}])[-1]
        ok(mk.get('fort', {}).get('muros', [{}])[0].get('roto'), 'el muro queda roto')
        ok(mk.get('puntos', {}).get('4', 0) >= 50, f"50 puntos por el muro {mk.get('puntos')}")
        gm(a, f'/matar {mids[1]}', 0.3); gm(a, f'/matar {mids[2]}', 0.3)
        r = gm(a, f'/matar {fid}', 1.5)
        ok(any('ours now' in t for t in avisos(r)), f'2757: la formacion es nuestra {avisos(r)[:3]}')
        r = paso(a, {'t': 'asedio', 'a': 'ver', 'mapa': 66}, 2)
        mk = (r.get('campo_marcador') or [{}])[-1]
        i = r.get('asedio_info', [{}])[-1]
        ok(i.get('dueno') == 'Ariete' and i.get('mio') and i.get('caidas') == 1, f"Ariete defiende ahora {i.get('dueno')} {i.get('caidas')}")
        ok(i['formacion'].get('id') and i['formacion']['hp'] == i['formacion']['hp_max'] and all(m.get('id') for m in i['muros']),
           'todo se repone (formacion y muros enteros)')
        ok(i.get('limite') and 1700 < i['limite'] - time.time() < 1810, 'empiezan los 30 minutos de defensa')
        # la ventana 46000 (el gremio que la tiene)
        r = paso(a, {'t': 'asedio', 'a': 'mejorar', 'que': 'f', 'n': 20}, 1)
        i = r.get('asedio_info', [{}])[-1]
        ok(i['formacion'].get('nivel') == 2 and i['formacion'].get('hp_max') == 648000, f"20 insignias = 200 puntos: formacion Lv2 (2521) {i['formacion'].get('nivel')} {i['formacion'].get('hp_max')}")
        ok(any('level has increased' in t for t in avisos(r)), f'2753 {avisos(r)}')
        ok(i.get('material', {}).get('tengo') == 180, f"se llevaron 20 insignias {i.get('material')}")
        r = paso(a, {'t': 'asedio', 'a': 'mejorar', 'que': 0, 'n': 5}, 1)
        i = r.get('asedio_info', [{}])[-1]
        ok(i['muros'][0].get('nivel') == 1 and i['muros'][0].get('energia') == 50, f"5 insignias al muro: 50/100 {i['muros'][0]}")
        r = paso(a, {'t': 'asedio', 'a': 'reparar', 'que': 'f', 'n': 10}, 1)
        ok(any('not damaged' in t for t in avisos(r)), 'no se repara lo que esta entero')
        gm(a, f"/matar {i['formacion']['id']}", 0.5)
        hp1 = info(a)['formacion']['hp']
        r = paso(a, {'t': 'asedio', 'a': 'reparar', 'que': 'f', 'n': 10}, 1)
        i = r.get('asedio_info', [{}])[-1]
        ok(i['formacion']['hp'] > hp1, f"10 insignias reparan un 25% {hp1} -> {i['formacion']['hp']}")
        gm(a, f"/matar {i['muros'][2]['id']}", 0.5)
        r = paso(a, {'t': 'asedio', 'a': 'construir', 'que': 2, 'n': 15}, 1)
        i = r.get('asedio_info', [{}])[-1]
        ok(i['muros'][2].get('id') and not i['muros'][2].get('roto'), f"15 insignias levantan el muro roto {i['muros'][2]}")
        r = gm(a, '/campo 66 fin', 1.5)
        ok(any('Ariete holds the city (defense #1)' in t for t in avisos(r)), f'Ariete se queda con la ciudad {avisos(r)[:2]}')
        a.drenar(31)
        # segunda vuelta: Bastion ataca con mas puntos pero no rompe la formacion; a los N minutos gana Ariete
        gm(a, '/campo 66 inscripcion 5', 1)
        gm(b, '/accion 103 66 4')
        gm(a, '/regla as_combate_min 0.1')
        gm(a, '/campo 66 combate 30', 1)
        gm(b, '/accion 3 66 2', 3)
        gm(b, '/accion 104 43 500')
        a.recibidos.clear()
        a.drenar(18)
        t = [x['texto'] for x in a.recibidos if x['t'] == 'aviso']
        ok(any('Ariete holds the city (defense #2)' in x for x in t), f'el defensor aguanta el tiempo (aunque tenga menos puntos) {t[-3:]}')
        i = info(a)
        ok(i['formacion'].get('nivel') == 2 and not i.get('formacion', {}).get('roto'), 'las mejoras quedan para la proxima')
    finally:
        srv.terminate()
        srv.wait()
    print(f'\nFALLOS: {fallos}')


if __name__ == '__main__':
    main()
