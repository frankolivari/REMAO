"""El refuerzo +N (game/server/refuerzo.py): la piedra 3★ Pestle (863) sobre el hacha inicial (Ax 5, nivel 1) puesta:
la tasa (736), +1..+3 sin fallar y el ataque que sube con la formula del cliente, la Stellar Pestle antes de +10 no (3833),
la 3★ con equipo de nivel 50 no (2166), y desde +4 con la tasa en 0 el equipo desaparece (1614).

    python3 game/tests/prueba_refuerzo.py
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
    puerto = 18113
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

        a, _ = entrar('refuerzouno', 'Herrero')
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
        ga('/item 863 6')
        ga('/item 12568 1')
        ga('/item 2099 1')
        a.drenar(0.8)
        bol = list(a.todos('bolsa'))[-1]
        ok(bol['equipo'].get('mano_der', {}).get('id') == 5, 'tiene el hacha puesta')
        ok(bol['bolsa'][donde(bol['bolsa'], 863)].get('refuerzo'), 'la piedra viene marcada para el cursor de refuerzo')
        kp = donde(bol['bolsa'], 863)
        destino = {'cont': 'equipo', 'r': 'mano_der'}
        r = paso({'t': 'refuerzo_tasa', 'k': kp, 'destino': destino})
        t = r.get('refuerzo_tasa', [{}])[-1]
        ok(t.get('mostrar') == 1 and t['nivel'] == 1 and t['tasa'] == 100 and 'Success rate: 100' in t['texto'], f"la tasa: {t.get('texto')}")
        atk0 = None
        for i in range(3):
            r = paso({'t': 'refuerzo', 'k': kp, 'destino': destino}, 0.6)
        b = r['bolsa'][-1]
        ok(b['equipo']['mano_der'].get('ref') == 3 and any('successfully' in x for x in avisos(r)), 'tres refuerzos seguros: +3')
        f = r.get('ficha', [{}])[-1]
        # L = 3, ilv = 1: f = 4 x 1 / 100 + 3 = 3.04; g = trunc(3.04 x 101 / 100 x 3) = 9; ataque += max(9, 3)
        ok(b['equipo']['mano_der'].get('ref_bono') == {'matk': 9, 'atk': 9, 'atk_var': 9}, f"el bono de la formula: {b['equipo']['mano_der'].get('ref_bono')}")
        ks = donde(b['bolsa'], 12568)
        r = paso({'t': 'refuerzo_tasa', 'k': ks, 'destino': destino})
        ok(any('below enhancement level 10' in x for x in avisos(r)), 'Stellar antes de +10 no: 3833')
        r = paso({'t': 'refuerzo_tasa', 'k': kp, 'destino': {'cont': 'bolsa', 'k': donde(b['bolsa'], 2099)}})
        ok(any('level is too low' in x for x in avisos(r)), 'la 3★ con equipo de nivel 50 no: 2166')
        ga('/regla refuerzo_prob 0')
        a.drenar(0.3)
        r = paso({'t': 'refuerzo', 'k': kp, 'destino': destino}, 0.8)
        b = r.get('bolsa', [{}])[-1]
        ok(any('Failed' in x for x in avisos(r)) and not b.get('equipo', {}).get('mano_der'), 'desde +4 puede fallar y el hacha desaparece (1614)')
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
