"""Cherubian Academy (game/server/preguntas.py): opcion multiple (unirse, la ruleta y la pregunta, responder bien con la
plata, la funcion dos opciones, se acaba el tiempo, premios, Add points y cobrar EXP) y el Verdadero / Falso
(inscripcion con /tf, 10.000 de plata, al mapa 173, dos preguntas, el cierre con la nota y cobrar).

    python3 game/tests/prueba_preguntas.py
Termina con FALLOS: 0 si todo anduvo.
"""
import json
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


def entrar(puerto, usuario, nombre):
    c = Cliente(puerto=puerto)
    c.mandar({'t': 'entrar', 'usuario': usuario, 'clave': 'clave123', 'crear': True})
    c.esperar('login')
    c.esperar('personajes')
    c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
    m = c.esperar('personajes', cond=lambda m: m['lista'])
    c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
    c.esperar('mapa', timeout=60)
    c.esperar('bolsa')
    return c


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18119
    env = dict(os.environ, MAO_DATOS=str(datos), MAO_PUERTO=str(puerto), MAO_DEBUG='1', PYTHONDONTWRITEBYTECODE='1')
    srv = subprocess.Popen([sys.executable, str(RAIZ / 'game' / 'server' / 'main.py')], env=env,
                           stdout=open(datos / 'srv.log', 'w'), stderr=subprocess.STDOUT)
    import sqlite3
    db = sqlite3.connect(os.environ.get('MAO_CONTENIDO') or str(RAIZ / 'game' / 'content' / 'content.db'))
    tabla = {(t, i): json.loads(d) for t, i, d in db.execute('select tipo, id, datos from preguntas')}
    try:
        for _ in range(60):
            try:
                Cliente(puerto=puerto).s.close()
                break
            except OSError:
                time.sleep(0.5)
        a = entrar(puerto, 'preguntauno', 'Sabia')
        gm = lambda t: a.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})
        gm('/oro 50000')
        gm('/ag 300')
        gm('/nivel 30')
        a.drenar(0.6)
        a.recibidos.clear()
        a.mandar({'t': 'qa', 'accion': 'unirse'})
        q = a.esperar('qa', timeout=3)
        ok(q.get('abrir') and q.get('modo') == 2, 'unirse: la ventana 61230 en Normal mode')
        r = a.esperar('qa_ronda', timeout=5)
        p = a.esperar('qa_pregunta', timeout=5)
        ok(0 <= r['hasta'] < 16 and len(p['op']) == 4 and p['segs'] == 10, f"ruleta {r['desde']} -> {r['hasta']}, pregunta {p['qid']}")
        d = tabla[('qa', p['qid'])]
        bien = p['op'].index(d['op'][d['resp'] - 1]) + 1
        oro0 = q['oro']
        a.recibidos.clear()
        a.mandar({'t': 'qa', 'accion': 'responder', 'qid': p['qid'], 'b': bien})
        res = a.esperar('qa_resultado', timeout=3)
        ok(res['bien'] and res['correcta'] == bien and res['racha'] == 1 and res['oro'] == oro0 - 100 and res['pts'] >= 1,
           f"acierto: +{res['pts']} puntos, racha {res['racha']}, plata {oro0} -> {res['oro']}")
        p = a.esperar('qa_pregunta', timeout=8)
        a.recibidos.clear()
        a.mandar({'t': 'qa', 'accion': 'funcion', 'f': 2})
        f = a.esperar('qa_funcion', timeout=3)
        d = tabla[('qa', p['qid'])]
        bien = p['op'].index(d['op'][d['resp'] - 1]) + 1
        ok(len(f.get('quitar', [])) == 2 and bien not in f['quitar'], f"dos opciones: saca {f.get('quitar')} (la buena es {bien})")
        res = a.esperar('qa_resultado', timeout=14)
        ok(not res['bien'] and res['racha'] == 0, 'sin responder: a los 10 s cuenta como mal (100)')
        a.recibidos.clear()
        a.mandar({'t': 'qa', 'accion': 'premios'})
        pr = a.esperar('qa_premios', timeout=3)
        ok(pr['puntos'] > 0 and pr['exp'] > 0, f"premios: {pr['puntos']} puntos -> {pr['exp']} EXP / {pr['exp_hab']} de habilidad")
        a.mandar({'t': 'qa', 'accion': 'sumar'})
        pr2 = a.esperar('qa_premios', timeout=3, cond=lambda m: m.get('sumado'))
        ok(pr2['total'] == pr['puntos'] + pr['puntos'] * 20 // 100, f"Add points (100 AG): {pr2['total']}")
        a.recibidos.clear()
        a.mandar({'t': 'qa', 'accion': 'cobrar', 'cual': 1})
        a.esperar('qa_premios_fin', timeout=3)
        ok(any(('Gained' in x.get('texto', '') or 'Obtain' in x.get('texto', '')) for x in a.todos('aviso')), 'cobra la EXP')
        a.mandar({'t': 'qa', 'accion': 'salir'})
        a.esperar('qa_cerrar', timeout=3)
        # ---- T/F
        gm('/regla tf_preguntas 2')
        a.recibidos.clear()
        gm('/tf 0.15')
        av = a.esperar('tf_aviso', timeout=4)
        ok(av['a'] == 1, 'el aviso de la inscripcion (61352)')
        a.recibidos.clear()
        a.mandar({'t': 'tf', 'a': 0})
        mp = a.esperar('mapa', timeout=20)
        ok(mp['id'] == 173, f"inscripta: al mapa {mp['id']}")
        a.mandar({'t': 'tf', 'a': 0})
        ok(a.esperar('aviso', timeout=3, cond=lambda m: 'already registered' in m['texto']), '3582: no dos veces')
        for k in range(2):
            pq = a.esperar('tf_pregunta', timeout=30)
            resp = tabla[('tf', pq['qid'])]['resp']
            a.mandar({'t': 'tf', 'a': 1 if resp else 2})
            el = a.esperar('tf_elegida', timeout=3)
            rs = a.esperar('tf_resultado', timeout=15)
            ok(rs['bien'] and el['sel'] == (0 if resp else 1), f"pregunta {pq['n']}: bien")
        fin = a.esperar('tf_fin', timeout=10)
        ok(fin['aciertos'] == 2 and fin['racha_max'] == 2 and fin['exp'] > 0, f"liquidacion: {fin}")
        a.recibidos.clear()
        a.mandar({'t': 'tf', 'a': 6})
        a.esperar('tf_cerrar', timeout=3)
        ok(any(('Gained' in x.get('texto', '') or 'Obtain' in x.get('texto', '')) for x in a.todos('aviso')), 'cobra el T/F')
        a.s.close()
    finally:
        srv.terminate()
        log = (datos / 'srv.log').read_text(errors='replace')
        if 'Traceback' in log:
            print(log[log.index("Traceback"):][:2500])
            ok(False, 'el servidor no tiro excepciones')
    print('\nFALLOS:', fallos)
    return 1 if fallos else 0


if __name__ == '__main__':
    sys.exit(main())
