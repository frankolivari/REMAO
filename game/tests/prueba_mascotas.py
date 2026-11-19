"""Las mascotas (game/server/mascotas.py) por WebSocket: sacar el huevo Goblin Eggs (2963 -> pet 3267) a la formacion
(la casilla 12 no), la entidad sigue al dueño, el modo (609), la EXP (no pasa el nivel del dueño: 2397) y el cambio de
forma a los 10 (Elf 3268), la saciedad (1832 sin comida; la comida del NPC 79), morir (604), revivir con el NPC 46 y
retirar.

    python3 game/tests/prueba_mascotas.py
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
    puerto = 18111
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

        a, _ = entrar('mascotauno', 'Domador')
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
        ga('/item 2963 1')
        ga('/oro 100000')
        a.drenar(0.8)
        bol = list(a.todos('bolsa'))[-1]
        k = donde(bol['bolsa'], 2963)
        r = paso({'t': 'mascota_sacar', 'k': k, 'pos': 12})
        ok(not r.get('mascotas') and avisos(r), 'la casilla 12 (el dueño) no')
        r = paso({'t': 'mascota_sacar', 'k': k, 'pos': 7}, 0.8)
        ms = r.get('mascotas', [{}])[-1]
        ok(ms.get('lista') and ms['lista'][0]['pid'] == 3267 and ms['max'] == 1, f"sale el huevo (3267) {avisos(r)}")
        ap = [x for x in r.get('aparece', []) if x['e'].get('mascota')]
        ok(ap and ap[0]['e']['sprite'] == 41155, 'aparece en el mapa con su dibujo (41155)')
        m0 = ms['lista'][0]
        uid = m0['uid']
        ok(m0['nivel'] == 1 and m0['sac'] == 100 and m0['hp'] == m0['hp_max'] > 0, f"nivel 1, saciedad 100, vida llena {m0['hp']}/{m0['hp_max']}")
        r = paso({'t': 'mascota', 'uid': uid, 'cmd': 1})
        ok(r['mascotas'][-1]['lista'][0]['ia'] == 15 and any('active' in t for t in avisos(r)), 'modo Aggro: 609')
        r = paso({'t': 'tirar', 'k': k})
        ok(any('in use' in t for t in avisos(r)), 'sacada no se tira: 615')
        r = paso({'t': 'chat', 'texto': '/mexp 100000', 'canal': 'general'})
        ok(any('higher than that of its owner' in t for t in avisos(r)), 'no pasa el nivel del dueño: 2397')
        ga('/nivel 30')
        a.drenar(0.5)
        r = paso({'t': 'chat', 'texto': '/mexp 3000', 'canal': 'general'}, 0.8)
        ml = r.get('mascotas', [{}])[-1].get('lista', [{}])[0]
        ok(ml.get('nivel', 1) >= 10 and ml.get('pid') == 3267, f"sube a 10 y sin el objeto no cambia de forma: nivel {ml.get('nivel')} forma {ml.get('pid')}")
        ga('/item 5587 1')                                   # 1st Growth (使用公式 3, d1 = 0 原型)
        a.drenar(0.5)
        bol = list(a.todos('bolsa'))[-1]
        r = paso({'t': 'usar', 'k': donde(bol['bolsa'], 5587), 'mascota': uid}, 0.8)
        ml = r.get('mascotas', [{}])[-1].get('lista', [{}])[0]
        ok(ml.get('pid') == 3268, f"con 1st Growth cambia de forma (Elf 3268): {ml.get('pid')} {avisos(r)}")
        ok(any(x['e'].get('mascota') and x['e']['sprite'] == 41036 for x in r.get('aparece', [])), 'con el dibujo nuevo (41036)')
        r = paso({'t': 'chat', 'texto': '/msac 0', 'canal': 'general'})
        r = paso({'t': 'chat', 'texto': '/mexp 100', 'canal': 'general'})
        ok(any('satiety is 0' in t for t in avisos(r)), 'sin saciedad no gana EXP: 1832')
        r = paso({'t': 'mascota_alimentar', 'uid': 0})
        ok(not r.get('mascotas'), 'sin la ventana del NPC no se alimenta')
        r = paso({'t': 'chat', 'texto': '/accion 79', 'canal': 'general'})
        ok(r.get('mascotas_comida') and r['mascotas_comida'][-1]['lista'][0]['costo'] > 0, 'el NPC abre la comida (58600)')
        r = paso({'t': 'mascota_alimentar', 'uid': 0})
        ok(r.get('mascotas') and r['mascotas'][-1]['lista'][0]['sac'] == 100, f'come: saciedad 100 {avisos(r)}')
        r = paso({'t': 'chat', 'texto': '/mmatar', 'canal': 'general'}, 0.8)
        ok(any('died' in t for t in avisos(r)) and not r['mascotas'][-1]['lista'], 'muere: 604')
        b = r['bolsa'][-1]
        ok(b['bolsa'][k].get('mascota') and b['bolsa'][k]['mascota']['hp'] == 0, 'queda muerta en la mochila')
        r = paso({'t': 'mascota_sacar', 'k': k, 'pos': 7})
        ok(any('died' in t for t in avisos(r)), 'muerta no sale')
        r = paso({'t': 'chat', 'texto': '/accion 46', 'canal': 'general'})
        mu = r.get('mascotas_muertas', [{}])[-1].get('lista', [])
        ok(mu and mu[0]['k'] == k and mu[0]['costo'] == [10, 20, 30, 90, 150, 400][(mu[0]['nivel'] - 1) // 5], f"el NPC lista las muertas con el precio por nivel {mu}")
        r = paso({'t': 'mascota_revivir', 'ks': [k]})
        b = r.get('bolsa', [{}])[-1]
        revivio = any('resurrected' in t for t in avisos(r))
        escapo = any('escaped' in t for t in avisos(r))
        ok(revivio or escapo, f'revive (961) o se escapa con intimidad < 40 (960) {avisos(r)}')
        if revivio:
            time.sleep(3)
            r = paso({'t': 'mascota_sacar', 'k': k, 'pos': 7}, 0.8)
            ok(r.get('mascotas') and r['mascotas'][-1]['lista'], 'sale otra vez')
            r = paso({'t': 'mascota', 'uid': 0, 'cmd': 7}, 0.8)
            ok(not r['mascotas'][-1]['lista'] and r.get('desaparece'), 'retirar (7)')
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
