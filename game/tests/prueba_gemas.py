"""Las gemas (game/server/gemas.py): Ruby Shard (1146, jeweleffect 1: 火傷 en el arma con su 火焰攻擊 40) en el hacha
puesta (sin color: 3 huecos), la confirmacion con 735 y la tabla del cliente (100 %), el bono, lleno (1607), una gema de
nivel minimo 20 en el hacha de nivel 1 (1610) y el Gem Remover (5195) que la saca.

    python3 game/tests/prueba_gemas.py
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
    puerto = 18114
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

        a, _ = entrar('gemauno', 'Joyero')
        ga = lambda t: a.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})

        def paso(msg, s=0.6):
            a.recibidos.clear()
            a.mandar(msg)
            a.drenar(s)
            r = {}
            for x in a.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        donde = lambda b, i: next((k for k, x in enumerate(b) if x and x['id'] == i), None)
        ga('/item 1146 4')
        ga('/item 1147 1')
        ga('/item 5195 1')
        a.drenar(0.8)
        bol = list(a.todos('bolsa'))[-1]
        kg = donde(bol['bolsa'], 1146)
        ok(bol['bolsa'][kg].get('cursor') == 'gema' and bol['bolsa'][donde(bol['bolsa'], 5195)].get('cursor') == 'quitar_gema', 'gema y Gem Remover marcados para el cursor')
        destino = {'cont': 'equipo', 'r': 'mano_der'}
        r = paso({'t': 'gema_tasa', 'k': kg, 'destino': destino})
        t = r.get('objeto_conf', [{}])[-1]
        ok('Success probability:100%' in t.get('texto', ''), f"735: {t.get('texto')}")
        for _ in range(3):
            r = paso({'t': 'gema', 'k': kg, 'destino': destino})
        eq = r['bolsa'][-1]['equipo']['mano_der']
        ok(len(eq.get('gemas', [])) == 3 and eq.get('huecos') == 3, f"tres gemas: {eq.get('gemas')}")
        ok(eq.get('gemas_bono') == {'el_fuego': 120}, f"火傷 en el arma: {eq.get('gemas_bono')}")
        r = paso({'t': 'gema_tasa', 'k': donde(r['bolsa'][-1]['bolsa'], 1146), 'destino': destino})
        ok(any('can no longer set gems' in x for x in avisos(r)), 'lleno: 1607')
        a.recibidos.clear()
        a.mandar({'t': 'chat', 'texto': '/item 1001 1', 'canal': 'general'})
        a.drenar(0.6)
        bol = list(a.todos('bolsa'))[-1]
        r = paso({'t': 'gema_lista', 'k': donde(bol['bolsa'], 5195), 'destino': destino})
        gq = r.get('gemas_quitar', [{}])[-1]
        ok(len(gq.get('gemas', [])) == 3, 'el Gem Remover lista las tres (59801)')
        r = paso({'t': 'gema_quitar', 'k': donde(bol['bolsa'], 5195), 'destino': destino, 'i': 0})
        eq = r['bolsa'][-1]['equipo']['mano_der']
        ok(len(eq.get('gemas', [])) == 2 and donde(r['bolsa'][-1]['bolsa'], 5195) is None, 'saca una (desaparece) y gasta el Gem Remover')
        r = paso({'t': 'gema_tasa', 'k': donde(r['bolsa'][-1]['bolsa'], 1147), 'destino': destino})
        ok(any('cannot withstand' in x for x in avisos(r)), 'nivel minimo 20 en un hacha de nivel 1: 1610')
        a.s.close()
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
