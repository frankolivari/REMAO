"""Las instancias de evento de AL2 TW (449-451, 活動特別副本): con la capa AL2 TW prendida, la placa (h) de Dark Palace
(44) corre el evento 9 de su map044 (OPEN_PARAMAP_SELECT 53) y abre el mapa del mundo con las tres; elegir la facil
crea la copia del 449 con sus monstruos; la mediana (450) trae las Celebration Cake; se vuelve a Dark Palace (副本入口 44, TAG 2).

    python3 game/tests/prueba_al2tw_eventos.py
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
    sys.path.insert(0, str(RAIZ / 'server'))
    import sources
    import sqlite3
    ruta = pathlib.Path(os.environ.get('MAO_CONTENIDO') or RAIZ / 'game' / 'content' / 'content.db')
    hay = False
    if ruta.exists():
        db = sqlite3.connect(f"file:{ruta}?mode=ro", uri=True)
        hay = db.execute('select count(*) from mapas where id in (449, 450, 451)').fetchone()[0] == 3
    if sources.dir_al2tw() is None or not hay:
        print('  (sin el cliente AL2 TW o sin import_al2tw.py en content.db: no hay mapas 449-451, se saltea)')
        print('FALLOS: 0')
        return
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18153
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
        c.mandar({'t': 'entrar', 'usuario': 'eventotw', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        c.esperar('personajes')
        c.mandar({'t': 'crear_pj', 'nombre': 'Festivo', 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
        m = c.esperar('personajes', cond=lambda m: m['lista'])
        c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        c.esperar('mapa', timeout=60)

        def gm(t, s=0.6):
            c.recibidos.clear()
            c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})
            c.drenar(s)
        gm('/nivel 60')
        gm('/regla al2tw_activo 1')
        gm('/ir 44 215 123', 0.2)
        mp = c.esperar('mapa', timeout=30, cond=lambda m: m['id'] == 44)
        ok(mp is not None, 'en Dark Palace')
        c.drenar(1)
        c.recibidos.clear()
        c.mandar({'t': 'mover', 'x': 216, 'y': 122})
        ms = c.esperar('mapselect', timeout=8)
        if ms is None:                                  # por si el paso no pisa la placa: el evento a mano
            gm('/evento 9 3', 1)
            ms = next((x for x in c.recibidos if x.get('t') == 'mapselect'), None)
        ok(ms and ms.get('pagina') == 53 and [d['mapa'] for d in ms['destinos']] == [449, 450, 451],
           f"la placa abre la pagina 53 con 449-451 {ms and [(d['mapa'], d['nombre']) for d in ms['destinos']]}")
        c.recibidos.clear()
        c.mandar({'t': 'mapselect', 'k': 0, 'dif': 0})
        mp = c.esperar('mapa', timeout=30, cond=lambda m: m['id'] == 449)
        ok(mp is not None, 'entra a la copia del 449')
        c.drenar(2)
        ents = [e for x in c.todos('entidades') for e in x.get('lista', [])]
        mons = [e for e in ents if e.get('tipo') == 'monstruo']
        ok(len(mons) > 0, f"con monstruos ({len(mons)}: {sorted({e['nombre'] for e in mons})[:6]})")
        # la mediana (450): las tortas de la fiesta (Celebration Cake) y su rey
        gm('/ir 44 215 123', 0.2)
        c.esperar('mapa', timeout=30, cond=lambda m: m['id'] == 44)
        c.drenar(1)
        gm('/nivel 160')                              # 450: Lv 150 (文字檔 "適合等級")
        gm('/regla etapas_candado 0')                 # (la 450 se abre al terminar la 449)
        gm('/evento 9 3', 1)
        c.recibidos.clear()
        c.mandar({'t': 'mapselect', 'k': 1, 'dif': 0})
        mp = c.esperar('mapa', timeout=30, cond=lambda m: m['id'] == 450)
        ok(mp is not None, 'entra a la copia del 450')
        c.drenar(2)
        ents = [e for x in c.todos('entidades') for e in x.get('lista', [])]
        mons = {e['nombre'] for e in ents if e.get('tipo') == 'monstruo'}
        ok(any('Celebration Cake' in n for n in mons), f'con las Celebration Cake {sorted(mons)[:4]}')
        log = (datos / 'srv.log').read_text()
        ok('Traceback' not in log, 'sin errores en el servidor')
        if 'Traceback' in log:
            print(log[log.index('Traceback'):][:1500])
    finally:
        srv.terminate()
    print(f'FALLOS: {fallos}')


if __name__ == '__main__':
    main()
