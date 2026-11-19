"""Prueba de las etapas (關卡): Celestial Yard como copia propia, las columnas
de luz que tapan el paso hasta limpiar cada zona, el cartel GO!!, que nada
reaparece, el fin con el jefe (la ventana de resultados y el premio), Next a la
etapa siguiente y Castle a la entrada; otro jugador tiene su propia copia.

    python3 game/tests/prueba_etapas.py        # desde la raiz de REMAO
Levanta su propio servidor con datos temporales. Termina con FALLOS: 0.
"""
import os
import pathlib
import random
import shutil
import subprocess
import sys
import tempfile
import time

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
from cliente_ws import Cliente  # noqa: E402

fallos = 0
PUERTO = 18097


def ok(cond, que):
    global fallos
    print(('  ok   ' if cond else '  FALLA ') + que, flush=True)
    if not cond:
        fallos += 1


def nuevo(nombre):
    c = Cliente(puerto=PUERTO)
    c.mandar({'t': 'entrar', 'usuario': f'e{random.randint(10000, 99999)}', 'clave': 'clave123', 'crear': True})
    c.esperar('login')
    c.esperar('personajes')
    c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'b', 'pelo': 1, 'color_pelo': 1, 'piel': 0, 'clase': 1})
    m = c.esperar('personajes', cond=lambda m: m['lista'])
    c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
    c.esperar('mapa', timeout=60)
    c.esperar('entidades', timeout=20)
    return c


def entrar_etapa(c):
    c.mandar({'t': 'chat', 'texto': '/ir 2'})
    mp = c.esperar('mapa', timeout=30)
    ents = c.esperar('entidades', timeout=20)
    et = c.esperar('etapa', timeout=5, cond=lambda m: not m.get('nada'))
    return mp, ents, et


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    env = dict(os.environ, MAO_DATOS=str(datos), MAO_PUERTO=str(PUERTO), MAO_DEBUG='1', PYTHONDONTWRITEBYTECODE='1')
    srv = subprocess.Popen([sys.executable, str(RAIZ / 'game' / 'server' / 'main.py'), '--puerto', str(PUERTO)], env=env,
                           stdout=open(datos / 'srv.log', 'w'), stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            try:
                Cliente(puerto=PUERTO)
                break
            except OSError:
                time.sleep(0.5)
        else:
            raise SystemExit('el servidor no arranco')
        a = nuevo('Etapa' + ''.join(random.choice('abcdefgh') for _ in range(5)))
        mp, ents, et = entrar_etapa(a)
        ok(et and et['nombre'] == 'Celestial Yard' and et['base_s'] == 180,
           f"entra a la corrida de Celestial Yard (tiempo base {et and et['base_s']} s, {et and et['total']} monstruos)")
        barreras = {tuple(x) for x in mp.get('barreras', [])}
        ok(len(barreras) > 10, f'las columnas de luz tapan {len(barreras)} casillas')
        # no se puede pasar por una columna cerrada
        bx, by = sorted(barreras)[len(barreras) // 2]
        a.mandar({'t': 'chat', 'texto': f'/ir 2 {bx} {by}'})
        a.esperar('mapa', timeout=20)
        m2 = a.esperar('entidades', timeout=20)
        yo = next((e for e in m2['lista'] if e['tipo'] == 'jugador'), None) if m2 else None
        ok(yo and (int(yo['x']), int(yo['y'])) not in barreras, f"no se para en una columna cerrada ({yo and (yo['x'], yo['y'])})")
        a.drenar(0.5)
        # otro jugador: su propia copia
        b = nuevo('Otro' + ''.join(random.choice('abcdefgh') for _ in range(5)))
        _, ents_b, et_b = entrar_etapa(b)
        b.mandar({'t': 'chat', 'texto': '/grupo 51'})
        b.drenar(1.0)
        a.todos('aviso')
        a.mandar({'t': 'chat', 'texto': '/etapa'})
        a.drenar(0.8)
        av = [x['texto'] for x in a.todos('aviso')]
        ok(any('(51,' in t for t in av), f'lo que mata el otro no toca esta copia: {av[-1:]}')
        a.todos('estatico')
        # limpiar la primera zona abre la columna 101 y sale el GO!!
        a.mandar({'t': 'chat', 'texto': '/grupo 51'})
        est = a.esperar('estatico', timeout=5)
        cartel = a.esperar('cartel', timeout=3)
        ok(est and est['tag'] == 101 and est['obj'] == 61000 and est['libres'],
           f"sin el grupo 51 la columna 101 se apaga ({est and len(est['libres'])} casillas libres)")
        ok(cartel and cartel['obj'] == 771, f"cartel GO!! (771): {cartel}")
        a.drenar(0.5)
        a.mandar({'t': 'chat', 'texto': '/etapa'})
        a.drenar(0.6)
        av = [x['texto'] for x in a.todos('aviso')]
        ok(av and '(51,' not in av[-1] and '101' not in av[-1].split('closed barriers')[-1],
           f"el grupo 51 no reaparece y la 101 queda abierta: {av[-1:]}")
        a.mandar({'t': 'chat', 'texto': '/grupo 52'})
        est = a.esperar('estatico', timeout=5)
        ok(est and est['tag'] == 102, f"sin el grupo 52 se abre la 102 ({est and est['tag']})")
        a.mandar({'t': 'chat', 'texto': '/grupo 53'})
        a.drenar(0.5)
        a.mandar({'t': 'chat', 'texto': '/grupo 54'})       # el jefe: Flame Element+
        fin = a.esperar('etapa_fin', timeout=5)
        fila = (fin or {}).get('filas', [{}])[0]
        ok(fin and fila.get('jefes') == 1 and fila.get('muertes', 0) > 50 and fila.get('nota') in 'SABCD',
           f"el jefe termina la etapa: {fila}")
        ok(fin and fin['premio']['exp'] == 800 and fin['premio']['oro'] == 320 and fin['siguiente'] == 3,
           f"premio de stage.xml (800 exp, 800 de habilidad, 320) y la siguiente: {fin and fin.get('siguiente_nombre')}")
        a.drenar(0.5)
        a.todos('mapa'), a.todos('etapa')
        a.mandar({'t': 'etapa_siguiente'})
        m3 = a.esperar('mapa', timeout=30)
        et3 = a.esperar('etapa', timeout=5, cond=lambda m: not m.get('nada'))
        ok(m3 and m3["id"] == 3 and et3 and et3["nombre"] == "Deep Into The Yard", f"Next lleva a {m3 and m3.get('nombre')} ({et3})")
        a.drenar(0.5)
        a.todos('mapa')
        # Castle desde la siguiente (todavia sin terminar no hay ventana, pero el boton de salida va igual)
        a.mandar({'t': 'etapa_salir'})
        m1 = a.esperar('mapa', timeout=30)
        ok(m1 and m1['id'] == 1, f"Castle vuelve a la entrada: {m1 and m1.get('nombre')}")
    finally:
        srv.terminate()
        try:
            srv.wait(5)
        except Exception:
            srv.kill()
        log = (datos / 'srv.log').read_text()
        errores = [linea for linea in log.splitlines() if 'Traceback' in linea or 'ERROR' in linea]
        ok(not errores, f'servidor sin errores ({len(errores)})')
        if errores:
            print(log[-4000:])
        shutil.rmtree(datos, ignore_errors=True)
    print(f'FALLOS: {fallos}')
    sys.exit(1 if fallos else 0)


if __name__ == '__main__':
    main()
