"""Emotes (game/server/emotes.py) por WebSocket con dos jugadores en el mismo mapa: el emote gratis 0 (Help: em012,
sonido 17) le llega al otro, uno no comprado no sale, la tarjeta 1719 suma el 12 (921; otra vez 920) que sale como
em020, la de Mao Gu 18854 (i 22) sale como phiz 001, y la barra rapida pone / borra.

    python3 game/tests/prueba_emotes.py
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
    puerto = 18107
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

        a, ma = entrar('emoteuno', 'Emotero')
        ev = a.esperar('emotes')
        ok(len(ev['lista']) == 12 and ev['lista'][0]['icono'] == 4012 and ev['lista'][0]['em'] == 12, 'los 12 gratis (Help: icono 4012, em012)')
        ok(ev['barra'] == [-1] * 10, 'la barra vacia')
        b, mb = entrar('emotedos', 'Mirador')
        a.drenar(0.5)
        b.drenar(0.5)
        yo = ma.get('yo') or ma.get('id')
        b.recibidos.clear()
        a.mandar({'t': 'emote', 'e': 0})
        b.drenar(0.6)
        em = [x for x in b.recibidos if x['t'] == 'emote']
        ok(em and em[-1].get('n') == 12 and em[-1].get('sonido') == 17, f'el otro ve Help (em012, sonido 17) {em[-1:] }')
        time.sleep(0.6)
        b.recibidos.clear()
        a.mandar({'t': 'emote', 'e': 12})
        b.drenar(0.6)
        ok(not [x for x in b.recibidos if x['t'] == 'emote'], 'el 12 sin comprar no sale')
        gm = lambda t: a.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})
        gm('/item 1719 2')
        gm('/item 18854 1')
        a.drenar(0.8)
        bol = list(a.todos('bolsa'))[-1]
        k = next(i for i, x in enumerate(bol['bolsa']) if x and x['id'] == 1719)
        a.recibidos.clear()
        a.mandar({'t': 'usar', 'k': k})
        a.drenar(0.6)
        ev = [x for x in a.recibidos if x['t'] == 'emotes']
        av = [x['texto'] for x in a.recibidos if x['t'] == 'aviso']
        ok(ev and any(x['e'] == 12 for x in ev[-1]['lista']) and any('successfully' in t for t in av), f'la tarjeta suma el 12 {av}')
        bol = [x for x in a.recibidos if x['t'] == 'bolsa'][-1]
        k = next(i for i, x in enumerate(bol['bolsa']) if x and x['id'] == 1719)
        a.recibidos.clear()
        a.mandar({'t': 'usar', 'k': k})
        a.drenar(0.6)
        av = [x['texto'] for x in a.recibidos if x['t'] == 'aviso']
        ok(any('Already' in t for t in av), f'otra vez: 920 {av}')
        b.recibidos.clear()
        a.mandar({'t': 'emote', 'e': 12})
        b.drenar(0.6)
        em = [x for x in b.recibidos if x['t'] == 'emote']
        ok(em and em[-1].get('n') == 20, f'el 12 sale como em020 {em[-1:]}')
        k = next((i for i, x in enumerate(bol['bolsa']) if x and x['id'] == 18854), None)
        a.recibidos.clear()
        a.mandar({'t': 'usar', 'k': k})
        a.drenar(0.6)
        ev = [x for x in a.recibidos if x['t'] == 'emotes']
        mao = ev and next((x for x in ev[-1]['lista'] if x['e'] == 34), None)
        ok(mao and mao.get('ph') == 1 and mao['icono'] == 4046, f'Mao Gu: emote 34, phiz 001, icono 4046 {mao}')
        time.sleep(0.6)
        b.recibidos.clear()
        a.mandar({'t': 'emote', 'e': 34})
        b.drenar(0.6)
        em = [x for x in b.recibidos if x['t'] == 'emote']
        ok(em and em[-1].get('ph') == 1 and not em[-1].get('sonido'), 'sale como phiz 001, sin sonido')
        a.recibidos.clear()
        a.mandar({'t': 'emote_barra', 'k': 3, 'e': 12})
        a.drenar(0.4)
        ev = [x for x in a.recibidos if x['t'] == 'emotes']
        ok(ev and ev[-1]['barra'][3] == 12, 'la barra pone el 12 en la casilla 4')
        a.recibidos.clear()
        a.mandar({'t': 'emote_barra', 'k': 3, 'e': 0xFFFF})
        a.drenar(0.4)
        ev = [x for x in a.recibidos if x['t'] == 'emotes']
        ok(ev and ev[-1]['barra'][3] == -1, 'y la borra (0xFFFF)')
        a.recibidos.clear()
        a.mandar({'t': 'emote_barra', 'k': 1, 'e': 50})
        a.drenar(0.4)
        ok(not [x for x in a.recibidos if x['t'] == 'emotes'], 'uno que no tiene no se pone')
        a.s.close()
        b.s.close()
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
