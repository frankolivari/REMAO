"""El DotA (game/server/dota.py) con dos jugadores por WebSocket: el maestro 2371 en el mapa 64 abre el lobby (A115);
crear una sala con clave, unirse (clave mala / buena), echar, cambiar de lado, empezar, elegir heroe (el mismo en
equipos distintos vale), entrar a la copia del mapa 154 con el heroe (vida de hero.xml), aprender una habilidad,
comprar en el mercader (oro de DotA), sintetizar con dotamake (10027 -> 10369), vender a la mitad, el oro por segundo,
matar un neutral de la selva (oro y EXP de heroe), morir y renacer en la base, abandonar (el otro equipo gana: dota_fin con los
premios), volver al 64 sin heroe y la espera de 1 h para la siguiente.

    python3 game/tests/prueba_dota.py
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
    puerto = 18163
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

        def nuevo(u, nombre):
            c = Cliente(puerto=puerto)
            c.mandar({'t': 'entrar', 'usuario': u, 'clave': 'clave123', 'crear': True})
            c.esperar('login')
            c.esperar('personajes')
            c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
            m = c.esperar('personajes', cond=lambda m: m['lista'])
            c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
            c.esperar('mapa', timeout=60)
            c.drenar(0.5)
            return c

        def chat(c, t, s=0.5):
            c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})
            c.drenar(s)

        def avisos(c):
            return [x.get('texto', '') for x in c.todos('aviso')]

        a = nuevo('dotaa', 'Dotero')
        b = nuevo('dotab', 'Rival')
        for c in (a, b):
            chat(c, '/nivel 30')
            c.recibidos.clear()
            chat(c, '/ir 64')
            c.esperar('mapa', timeout=30, cond=lambda m: m['id'] == 64)
        ents = a.esperar('entidades', timeout=10)
        maestro = [e for e in (ents or {}).get('lista', []) if e.get('ref') == 2371]
        ok(maestro and maestro[0]['nombre'] == 'DotA Master', f'el maestro 2371 esta en el mapa 64 {maestro[:1]}')
        a.mandar({'t': 'hablar', 'id': maestro[0]['id']})
        d = a.esperar('dialogo')
        ok(d and 'DotA' in ' '.join(o['texto'] for o in d['opciones']) or 'DOTA' in ' '.join(o['texto'] for o in d['opciones']),
           'su dialogo (msg 40922 / 40923)')
        a.mandar({'t': 'dialogo', 'npc': d['npc'], 'opcion': d['opciones'][0]['id']})
        lb = a.esperar('dota_lobby')
        ok(lb is not None and lb['salas'] == [], 'A115 abre el lobby vacio')
        chat(a, '/item 10490')
        bolsa = [m for m in a.todos('bolsa')][-1]['bolsa']
        k = next(i for i, x in enumerate(bolsa) if x and x['id'] == 10490)
        a.mandar({'t': 'usar', 'k': k})
        a.drenar(0.6)
        ok(any('Zeus permanently' in t for t in avisos(a)), 'la carta de heroe (使用公式 48): Zeus para siempre (3449)')

        # ---- la sala
        a.mandar({'t': 'dota', 'a': 'crear', 'nombre': 'Prueba', 'clave': 'abc', 'gente': 5, 'nivel': 10, 'repetir': False,
                  'modo': 1})
        lb = a.esperar('dota_lobby', cond=lambda m: m.get('mia'))
        ok(lb and lb['mia']['equipos']['1'][0]['nombre'] == 'Dotero' and lb['host'], 'crea la sala y es el host (equipo 1)')
        sala = lb['mia']['id']
        b.mandar({'t': 'dota', 'a': 'rapido'})
        b.drenar(0.6)
        ok(any('No open match' in t for t in avisos(b)), 'unirse rapido no entra a las salas con clave')
        b.mandar({'t': 'dota', 'a': 'unirse', 'sala': sala, 'clave': 'mal'})
        b.drenar(0.6)
        ok(any('Wrong password' in t for t in avisos(b)), '3347 clave mala')
        b.mandar({'t': 'dota', 'a': 'unirse', 'sala': sala, 'clave': 'abc'})
        lb = b.esperar('dota_lobby', cond=lambda m: m.get('mia'))
        ok(lb and [x['nombre'] for x in lb['mia']['equipos']['2']] == ['Rival'], 'con la clave entra al equipo 2')
        a.drenar(0.5)
        bpid = lb['mia']['equipos']['2'][0]['pid']
        b.mandar({'t': 'dota', 'a': 'empezar'})
        b.drenar(0.5)
        ok(any('host' in t for t in avisos(b)), 'solo el host empieza')
        a.mandar({'t': 'dota', 'a': 'echar', 'pid': bpid})
        b.drenar(0.6)
        ok(any('removed' in t for t in avisos(b)), '3370 el host lo echa')
        b.mandar({'t': 'dota', 'a': 'unirse', 'sala': sala, 'clave': 'abc'})
        b.esperar('dota_lobby', cond=lambda m: m.get('mia'))
        b.mandar({'t': 'dota', 'a': 'lado'})
        lb = b.esperar('dota_lobby', cond=lambda m: m.get('mia') and len(m['mia']['equipos']['1']) == 2)
        ok(lb is not None, 'cambia de lado (al equipo 1)')
        b.mandar({'t': 'dota', 'a': 'lado'})
        b.esperar('dota_lobby', cond=lambda m: m.get('mia') and len(m['mia']['equipos']['2']) == 1)
        a.drenar(0.3)
        a.recibidos.clear()
        b.recibidos.clear()

        # ---- elegir y entrar
        a.mandar({'t': 'dota', 'a': 'empezar'})
        ea = a.esperar('dota_elegir')
        eb = b.esperar('dota_elegir')
        ok(ea and eb and len(ea['heroes']) == 47, f"los dos eligen entre los 47 heroes ({len((ea or {}).get('heroes', []))})")
        a.mandar({'t': 'dota', 'a': 'heroe', 'heroe': 5006})
        b.mandar({'t': 'dota', 'a': 'heroe', 'heroe': 5006})
        ma = a.esperar('mapa', timeout=20, cond=lambda m: m['id'] == 154)
        mb = b.esperar('mapa', timeout=20, cond=lambda m: m['id'] == 154)
        ok(ma and mb, 'el mismo heroe en equipos distintos vale; los dos entran al mapa 154')
        ea = a.esperar('dota_estado', cond=lambda m: not m.get('nada'))
        eb = b.esperar('dota_estado', cond=lambda m: not m.get('nada'))
        ok(ea and ea['heroe']['nombre'] == 'Athena' and ea['equipo'] == 1 and eb['equipo'] == 2,
           f"Athena en los dos, equipos 1 y 2 ({ea and ea['heroe']}, {eb and eb['equipo']})")
        ok(ea['oro'] == 600 and ea['nivel'] == 1 and ea['puntos'] == 1, 'oro inicial 600, nivel 1, un punto de habilidad')
        a.drenar(1)
        yo = [m for m in a.todos('yo')][-1]
        ok(yo['hp_max'] == 150 + 26 * 100, f"vida del heroe: 150 + CON 26 x 100 = {yo['hp_max']}")
        ents = [m for m in a.todos('entidades')]
        lst = ents[-1]['lista'] if ents else []
        torres = [e for e in lst if e.get('dota') == 'torre']
        bases = [e for e in lst if e.get('dota') == 'base']
        ok(len(torres) == 48 and len(bases) == 2 and {e['bando'] for e in torres} == {1, 2},
           f'25 torres por lado (48 + las 2 fuentes), 2 bases, con su lado ({len(torres)}, {len(bases)})')
        heroe_b = [e for e in lst + [m['e'] for m in a.todos('aparece')] if e.get('tipo') == 'jugador' and e['nombre'] == 'Rival']
        ok(heroe_b and heroe_b[0].get('bando') == 2 and heroe_b[0].get('escala') == 0.8, 'el heroe del otro: bando 2, escala 0.8 (比例 800)')

        # ---- habilidades
        a.mandar({'t': 'dota', 'a': 'aprender', 'i': 3})
        a.drenar(0.5)
        ok(any('too low' in t for t in avisos(a)), 'la definitiva pide nivel 6 (3408)')
        a.mandar({'t': 'dota', 'a': 'aprender', 'i': 0})
        e = a.esperar('dota_estado', cond=lambda m: m.get('skills') and m['skills'][0]['nivel'] == 1)
        ok(e and e['puntos'] == 0, 'aprende la primera (gasta el punto)')

        # ---- la tienda y las recetas
        chat(a, '/dota oro 5000')
        chat(a, '/dota ir 31 375', 1.5)
        a.esperar('mapa', timeout=10, cond=lambda m: m['id'] == 154)
        lst = (a.esperar('entidades') or {}).get('lista', [])
        gema = [e for e in lst if e.get('ref') == 2396 and abs(e['x'] - 29) < 5]
        a.mandar({'t': 'hablar', 'id': gema[0]['id']})
        t = a.esperar('dota_tienda')
        ok(t and t['id'] == 50 and len(t['items']) == 15, f"el mercader de gemas abre la tienda 50 ({t and len(t['items'])})")
        a.recibidos.clear()
        a.mandar({'t': 'dota', 'a': 'comprar', 'item': 10027})
        e = a.esperar('dota_estado', cond=lambda m: m.get('items') and m['items'][0])
        ok(e and e['items'][0]['item'] == 10027 and any('bought' in t for t in avisos(a)), f"compra Warrior Hand Ax ({e and e['oro']})")
        sint = [x for x in lst if x.get('ref') == 2395 and abs(x['x'] - 28) < 5]
        a.mandar({'t': 'hablar', 'id': sint[0]['id']})
        t = a.esperar('dota_tienda')
        ok(t and t['id'] == 56, 'el mercader sintetico: tienda 56')
        a.mandar({'t': 'dota', 'a': 'sintetizar', 'item': 10369})
        e = a.esperar('dota_estado', cond=lambda m: m.get('items') and m['items'][0] and m['items'][0]['item'] == 10369)
        ok(e is not None, 'dotamake 5: Warrior Hand Ax + 1000 -> Berserker\'s Bracers')
        oro = e['oro']
        a.mandar({'t': 'dota', 'a': 'vender', 'k': 0})
        e = a.esperar('dota_estado', cond=lambda m: m.get('items') is not None and not m['items'][0])
        ok(e and e['oro'] - oro in range(1050, 1056), f"vende a la mitad (1050): +{e and e['oro'] - oro}")
        r = a.esperar('dota_reloj', timeout=3)
        ok(r is not None and 'cds' in r, 'el reloj por segundo (oro, KP, enfriamientos)')

        # ---- un creep
        chat(a, '/dota tiempo 89', 3)
        aps = [m['e'] for m in a.todos('aparece') if m['e'].get('dota') == 'creep' and m['e'].get('bando') == 2]
        ok(len(aps) >= 15, f'a los 90 s salen las olas (5 por carril y equipo): {len(aps)} del equipo 2')
        # un neutral de la selva (el lobo esmeralda 2382, botin 3263: 33 +- 2): quieto, lejos de las torres
        lobo = [e for e in lst if e.get('ref') == 2382]
        ok(bool(lobo), 'los neutrales de la selva estan (generadores del mapa 154 hechos monstruo)')
        a.recibidos.clear()
        chat(a, f"/dota tp {lobo[0]['id']}", 1.5)
        a.mandar({'t': 'atacar', 'id': lobo[0]['id']})
        muerto = a.esperar('muere', timeout=15, cond=lambda m: m['id'] == lobo[0]['id'])
        ok(muerto is not None, 'el heroe mata al lobo de la selva')
        a.drenar(1.2)
        ex = a.todos('dota_exp')
        ok(ex and ex[-1]['exp'] > 0, f"EXP de heroe por el neutral ({ex and ex[-1]['exp']})")
        og = a.todos('dota_oro')
        ok(og and 30 <= og[0]['n'] <= 36, f"oro del neutral (3263: 33 +- 2): {og and og[0]['n']}")

        # ---- modo moral (3332): 50 por lado al empezar; matar sube la del equipo y el dano de sus heroes
        est = [m for m in a.todos('dota_estado') if not m.get('nada')]
        ok(est and est[-1].get('moral') == [50, 50], f"modo moral: 50 por lado ({est and est[-1].get('moral')})")
        a.recibidos.clear()
        chat(a, '/dota moral 1 10', 0.8)
        est = [m for m in a.todos('dota_estado') if not m.get('nada')]
        ok(est and est[-1].get('moral') == [60, 50] and any('morale has risen to 60' in t for t in avisos(a)),
           f"3383: la moral sube a 60 ({est and est[-1].get('moral')}, {avisos(a)[-1:]})")

        # ---- morir y renacer
        a.recibidos.clear()
        chat(a, '/morir', 0.8)
        mu = a.esperar('muerte', timeout=3)
        ok(mu and mu.get('auto') and mu.get('cuenta'), f"cae: renace solo en la base ({mu and mu.get('texto')})")
        rv = a.esperar('revivio', timeout=(mu or {}).get('cuenta', 8) + 4)
        ok(rv is not None, 'renace')
        mp = a.esperar('mapa', timeout=3)
        a.drenar(0.5)
        yo = [m for m in a.todos('yo')]
        ok(yo and yo[-1]['hp'] == yo[-1]['hp_max'], 'con la vida llena')

        # ---- abandonar: el otro equipo gana
        chat(a, '/regla dota_volver_s 2')
        a.recibidos.clear()
        b.recibidos.clear()
        b.mandar({'t': 'dota', 'a': 'abandonar'})
        mb = b.esperar('mapa', timeout=8, cond=lambda m: m['id'] == 64)
        ok(mb is not None, 'el que abandona vuelve al mapa 64')
        fin = a.esperar('dota_fin', timeout=5)
        ok(fin and fin['resultado'] == 'win' and fin['premio'], f"el equipo que queda gana, con premios: {fin and fin['premio']}")
        ma = a.esperar('mapa', timeout=8, cond=lambda m: m['id'] == 64)
        ok(ma is not None, 'a los dota_volver_s todos al 64')
        a.drenar(0.6)
        ok(any(m.get('nada') for m in a.todos('dota_estado')), 'deja de ser heroe')
        a.mandar({'t': 'dota', 'a': 'crear', 'nombre': 'Otra'})
        a.drenar(0.5)
        ok(any('hour' in t for t in avisos(a)), '3394: una hora hasta la proxima')
        b.mandar({'t': 'dota', 'a': 'crear', 'nombre': 'Otra'})
        b.drenar(0.5)
        ok(any('hour' in t for t in avisos(b)), 'el que abandono tambien espera (2 h)')
        import json as _json
        import urllib.request
        rk = _json.loads(urllib.request.urlopen(f'http://127.0.0.1:{puerto}/api/site/ranking?tipo=dota', timeout=5).read())
        ok(rk and rk[0]['nombre'] == 'Dotero' and rk[0]['dota_v'] == 1 and rk[0]['dota_p'] == 1,
           f'el ranking de DotA (Hall of Fame): {rk[:2]}')
        log = (datos / 'srv.log').read_text()
        ok('Traceback' not in log, 'sin errores en el servidor')
        if 'Traceback' in log:
            print(log[log.index('Traceback'):][:1500])
    finally:
        srv.terminate()
    print(f'FALLOS: {fallos}')


if __name__ == '__main__':
    main()
