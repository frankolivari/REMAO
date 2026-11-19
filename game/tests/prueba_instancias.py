"""Prueba de la ventana Instance (30000): New Instance publica con dificultad, que otro la vea
en la lista y entre a la misma copia, Reset Instance (no con gente adentro: string 2252; si
no: 2251), Quick entry, y el tope de entradas (string 1929).

    python3 game/tests/prueba_instancias.py        # desde la raiz de REMAO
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
PUERTO = int(os.environ.get('PUERTO', 18096))


def ok(cond, que):
    global fallos
    print(('  ok   ' if cond else '  FALLA ') + que, flush=True)
    if not cond:
        fallos += 1


def nuevo(nombre):
    c = Cliente(puerto=PUERTO)
    c.mandar({'t': 'entrar', 'usuario': f'n{random.randint(10000, 99999)}', 'clave': 'clave123', 'crear': True})
    c.esperar('login')
    c.esperar('personajes')
    c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'b', 'pelo': 1, 'color_pelo': 1, 'piel': 0, 'clase': 1})
    m = c.esperar('personajes', cond=lambda m: m['lista'])
    c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
    c.esperar('mapa', timeout=60)
    c.esperar('entidades', timeout=20)
    for t in ('/nivel 100', '/regla monstruos_agresivos 0', '/etapas'):
        c.mandar({'t': 'chat', 'texto': t})
        c.drenar(0.3)
    return c


def ventana(c, pag=1):
    c.todos('mapselect')
    c.mandar({'t': 'chat', 'texto': f'/mapsel {pag}'})
    return c.esperar('mapselect', timeout=5)


def destino(ms, mid):
    return next((d for d in (ms or {}).get('destinos', []) if d['mapa'] == mid), None)


def avisos(c, pausa=0.6):
    c.drenar(pausa)
    return [x['texto'] for x in c.todos('aviso')]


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
        a = nuevo('Ina' + ''.join(random.choice('abcdefgh') for _ in range(5)))
        b = nuevo('Inb' + ''.join(random.choice('abcdefgh') for _ in range(5)))
        ms = ventana(a)
        d = destino(ms, 2)
        ok(d and d['etapa'] and not d['copias'], f"Celestial Yard en la ventana, sin copias ({d and d.get('entradas')} entradas)")
        a.todos('mapa'), a.todos('etapa')
        a.mandar({'t': 'instancia', 'accion': 'nueva', 'mapa': 2, 'dif': 1, 'publica': True})
        m = a.esperar('mapa', timeout=30)
        et = a.esperar('etapa', timeout=5, cond=lambda x: not x.get('nada'))
        ok(m and m['id'] == 2 and et and et.get('dificultad') == 1, f"New Instance Medium publica: {et and et.get('dificultad_nombre')}")
        ms = ventana(b)
        d = destino(ms, 2)
        copias = (d or {}).get('copias', [])
        ok(len(copias) == 1 and not copias[0]['mia'] and copias[0]['gente'] == 1,
           f"el otro la ve en la lista: {copias}")
        if copias:
            b.todos('mapa')
            b.mandar({'t': 'instancia', 'accion': 'entrar', 'mapa': 2, 'clave': copias[0]['clave']})
            mb = b.esperar('mapa', timeout=30)
            ap = a.esperar('aparece', timeout=5, cond=lambda x: x['e'].get('tipo') == 'jugador')
            ok(mb and mb['id'] == 2 and ap, 'entra a la misma copia (el primero lo ve aparecer)')
        # Reset con gente adentro
        a.mandar({'t': 'etapa_salir'})
        a.esperar('mapa', timeout=30)
        avisos(a, 0.4)
        a.mandar({'t': 'instancia', 'accion': 'reset', 'mapa': 2})
        av = avisos(a)
        ok(any('cannot be reset' in t for t in av), f'no se resetea con gente adentro: {av[-1:]}')
        b.mandar({'t': 'etapa_salir'})
        b.esperar('mapa', timeout=30)
        a.mandar({'t': 'instancia', 'accion': 'reset', 'mapa': 2})
        av = avisos(a)
        ok(any('has been reset' in t for t in av), f'Reset Instance: {av[-1:]}')
        d = destino(ventana(b), 2)
        ok(d is not None and not d['copias'], 'la copia ya no esta en la lista')
        # Quick entry crea una propia (Easy)
        a.todos('mapa'), a.todos('etapa')
        ventana(a)
        a.mandar({'t': 'instancia', 'accion': 'rapida', 'mapa': 2, 'dif': 0})
        m = a.esperar('mapa', timeout=30)
        et = a.esperar('etapa', timeout=5, cond=lambda x: not x.get('nada'))
        ok(m and m['id'] == 2 and et and et.get('dificultad') == 0, 'Quick entry sin copias: una nueva en Easy')
        a.mandar({'t': 'etapa_salir'})
        a.esperar('mapa', timeout=30)
        # tope de entradas
        a.mandar({'t': 'chat', 'texto': '/regla inst_entradas_max 2'})
        avisos(a, 0.3)
        a.mandar({'t': 'instancia', 'accion': 'reset', 'mapa': 2})
        avisos(a, 0.4)
        ventana(a)
        a.todos('mapa')
        a.mandar({'t': 'instancia', 'accion': 'nueva', 'mapa': 2, 'dif': 0})
        av = avisos(a, 1.0)
        ok(not a.todos('mapa') and any('more than' in t for t in av), f'tercera entrada en 2 h: {av[-1:]}')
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
            print(log[-3000:])
        shutil.rmtree(datos, ignore_errors=True)
    print(f'FALLOS: {fallos}')
    sys.exit(1 if fallos else 0)


if __name__ == '__main__':
    main()
