"""Prueba de punta a punta del servidor: levanta uno con datos temporales y
juega por WebSocket: cuenta, personaje (Warrior), entrar, caminar, hablar,
pelear, habilidades (lanzar, buff, experiencia de habilidad, subir, pasiva),
usar una pocion, portal y mapa del mundo.

    python3 game/tests/prueba_juego.py         # desde la raiz de REMAO
Termina con FALLOS: 0 si todo anduvo.
"""
import os
import pathlib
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


def casillas(m):
    """Todas las casillas del mensaje 'habilidades'."""
    if not m:
        return []
    a, p, s, sec = m.get('activa', {}), m.get('pasiva', {}), m.get('segunda') or {}, m.get('secretos', {})
    out = []
    for l in (a.get('universal'), a.get('clase'), a.get('misterios'), p.get('universal'), p.get('rama1'), p.get('rama2'),
              p.get('misterios'), s.get('activas'), s.get('pasivas'), sec.get('activos'), sec.get('pasivos')):
        out += [x for x in l or [] if x]
    return out


def elegir(c, d, texto):
    """Elige la opcion del dialogo d que contiene `texto` y espera el siguiente."""
    for _ in range(4):
        ops = (d or {}).get('opciones', [])
        op = next((o for o in ops if texto.lower() in o['texto'].lower()), None)
        if op:
            c.mandar({'t': 'dialogo', 'npc': d['npc'], 'opcion': op['id']})
            return c.esperar('dialogo', timeout=6)
        sig = next((o for o in ops if o['texto'] == 'Next'), None)       # pasar los "Next"
        if not sig:
            return None
        c.mandar({'t': 'dialogo', 'npc': d['npc'], 'opcion': sig['id']})
        d = c.esperar('dialogo', timeout=6)
    return None


def ok(cond, que):
    global fallos
    print(('  ok   ' if cond else '  FALLA ') + que, flush=True)
    if not cond:
        fallos += 1


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18095
    env = dict(os.environ, MAO_DATOS=str(datos), MAO_PUERTO=str(puerto), MAO_DEBUG='1', PYTHONDONTWRITEBYTECODE='1')
    srv = subprocess.Popen([sys.executable, str(RAIZ / 'game' / 'server' / 'main.py')], env=env,
                           stdout=open(datos / 'srv.log', 'w'), stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            try:
                c = Cliente(puerto=puerto)
                break
            except OSError:
                time.sleep(0.5)
        else:
            print(open(datos / 'srv.log').read()[-3000:])
            raise SystemExit('el servidor no arranco')
        c.mandar({'t': 'entrar', 'usuario': 'prueba', 'clave': 'clave123', 'crear': True})
        m = c.esperar('login')
        ok(m and m['ok'], f'crear cuenta ({m and m.get("texto")})')
        m = c.esperar('personajes')
        ok(m and [x['id'] for x in m.get('iniciales', [])] == [1, 2, 3, 4, 13, 16],
           f"las 6 clases de la creacion: {[x['nombre'] for x in (m or {}).get('iniciales', [])]}")
        c.mandar({'t': 'crear_pj', 'nombre': 'Sinclase', 'genero': 'g', 'pelo': 2, 'color_pelo': 3, 'piel': 0})
        m = c.esperar('aviso')
        ok(m and 'class' in m['texto'].lower(), f"sin clase no se crea ({m and m['texto']})")
        c.mandar({'t': 'crear_pj', 'nombre': 'Tester', 'genero': 'g', 'pelo': 2, 'color_pelo': 3, 'piel': 0, 'clase': 1})
        m = c.esperar('personajes', cond=lambda m: m['lista'])
        ok(m and m['lista'] and m['lista'][0]['nombre'] == 'Tester', 'crear personaje')
        ok(m and m['lista'][0]['capas'], f"capas del personaje: {m and m['lista'][0]['capas']}")
        pid = m['lista'][0]['id']
        c.mandar({'t': 'jugar', 'id': pid})
        mapa = c.esperar('mapa', timeout=60)
        ok(mapa and mapa['id'] == 1, f"entra a Celestial Athens ({mapa and mapa.get('nombre')})")
        ents = c.esperar('entidades', timeout=20)
        ok(ents and len(ents['lista']) > 20, f"entidades del mapa: {ents and len(ents['lista'])}")
        yo = next(e for e in ents['lista'] if e['id'] == mapa['yo'])
        print('   yo en', yo['x'], yo['y'], 'capas', yo['capas'])
        npcs = [e for e in ents['lista'] if e['tipo'] == 'npc' and not e.get('oculto')]
        ok(len(npcs) >= 20, f'NPC: {len(npcs)} ({", ".join(sorted({n["nombre"] for n in npcs})[:12])}...)')
        b = c.esperar('bolsa')
        ok(b, 'bolsa')
        arma = ((b or {}).get('equipo') or {}).get('mano_der') or {}
        ok(arma.get('nombre') == 'Ax', f"el Warrior arranca con el Ax puesto ({arma.get('nombre')})")
        hab = c.esperar('habilidades')
        nombres = {x['grupo']: x['nombre'] for x in casillas(hab) if x['nivel']}
        ok(hab and [x and x['nombre'] for x in hab['activa']['clase'][:3]] == ['Mighty Slash', 'Deadly Chop', 'Skybreak']
           and hab['pasiva']['titulos'] == ['Universal', 'Onslaught', 'Guard'],
           f"la ventana como la del cliente: Warrior {[x and x['nombre'] for x in (hab or {}).get('activa', {}).get('clase', [])[:3]]}, "
           f"pasivas {(hab or {}).get('pasiva', {}).get('titulos')}")
        ok(hab and [nombres.get(g) for g in hab['barra'][:3]] == ['Mighty Slash', 'Defense', 'Rush'],
           f"las 3 habilidades del Warrior en la barra: {[nombres.get(g) for g in (hab or {}).get('barra', [])[:3]]}")
        # caminar 3 casillas
        x, y = int(yo['x']), int(yo['y'])
        c.mandar({'t': 'mover', 'ruta': [[x + 3, y]]})
        m = c.esperar('mueve', cond=lambda m: m['id'] == mapa['yo'])
        ok(m is not None, 'caminar')
        # hablar con Cupid (o el NPC con guion mas cercano)
        cupid = next((n for n in npcs if n['nombre'] == 'Cupid'), npcs[0])
        c.mandar({'t': 'mensaje'})
        c.mandar({'t': 'chat', 'texto': f'/ir 1 {int(cupid["x"]) + 1} {int(cupid["y"]) + 1}'})
        c.esperar('mapa', timeout=20)
        ents = c.esperar('entidades', timeout=20)
        cupid = next((e for e in ents['lista'] if e.get('nombre') == cupid['nombre']), None)
        c.mandar({'t': 'hablar', 'id': cupid['id']})
        d = c.esperar('dialogo', timeout=10)
        ok(d is not None and d.get('texto'), f"dialogo de {cupid['nombre']}: {(d or {}).get('texto', '')[:80]!r}")
        if d:
            print('   opciones:', [o['texto'][:40] for o in d['opciones']])
        ok(any(str(cp.get('id', '')).startswith('200') for cp in yo['capas']), 'la ropa inicial esta puesta')
        # el NPC Portal abre el mapa del mundo (evento con EVENT_ACT_PORTAL_ENTER, 82)
        # hay dos "Portal": uno decorativo (guion vacio) y el de la entrada, con el evento 8
        portales = [e for e in ents['lista'] if e.get('nombre') == 'Portal']
        portal = min(portales, key=lambda e: abs(e['x'] - 101) + abs(e['y'] - 59)) if portales else None
        if portal:
            c.mandar({'t': 'chat', 'texto': f'/ir 1 {int(portal["x"]) + 1} {int(portal["y"]) + 1}'})
            c.esperar('mapa', timeout=20)
            ents = c.esperar('entidades', timeout=20)
            portal = next((e for e in ents['lista'] if e.get('nombre') == 'Portal'
                           and abs(e['x'] - portal['x']) + abs(e['y'] - portal['y']) < 1), portal)
            c.mandar({'t': 'hablar', 'id': portal['id']})
            ms = c.esperar('mapselect', timeout=10)
            ok(ms and ms.get('destinos'), f"el NPC Portal abre el mapa del mundo ({len((ms or {}).get('destinos', []))} destinos)")
        else:
            ok(False, 'hay un NPC Portal en Celestial Athens')
        # ir al patio (mapa 2) con monstruos y pelear
        c.mandar({'t': 'chat', 'texto': '/ir 2'})
        mapa2 = c.esperar('mapa', timeout=30)
        ok(mapa2 and mapa2['id'] == 2, f"viaja a {mapa2 and mapa2.get('nombre')}")
        ents = c.esperar('entidades', timeout=20)
        mons = [e for e in ents['lista'] if e['tipo'] == 'monstruo']
        ok(len(mons) > 3, f'monstruos: {len(mons)} ({", ".join(sorted({m["nombre"] for m in mons}))})')
        yo = next(e for e in ents['lista'] if e['id'] == mapa2['yo'])
        mons.sort(key=lambda m: abs(m['x'] - yo['x']) + abs(m['y'] - yo['y']))
        if mons:
            objetivo = mons[0]
            # Defense I: buff propio (def +50 por 30 min)
            c.mandar({'t': 'lanzar', 'grupo': 1011})
            m = c.esperar('efectos', timeout=5, cond=lambda m: m['id'] == mapa2['yo'] and m['lista'])
            ok(m and m['lista'][0]['nombre'] == 'Defense I', f"Defense I queda puesto ({m and m['lista']})")
            c.drenar(0.6)
            # Mighty Slash I contra el monstruo mas cercano (camina hasta quedar a tiro)
            c.mandar({'t': 'lanzar', 'grupo': 1001, 'id': objetivo['id']})
            m = c.esperar('golpe', timeout=15, cond=lambda m: m.get('hz') == 1001)
            ok(m is not None, f"Mighty Slash I pega ({m and m.get('dano')} de dano)")
            pego_hab = m is not None
            ok(c.esperar('cd', timeout=2) is not None, 'la habilidad queda enfriandose')
            c.mandar({'t': 'atacar', 'id': objetivo['id']})
            fin = time.time() + 40
            murio = golpes = 0
            while time.time() < fin and not murio:
                try:
                    lote = c.recibir(2)
                except Exception:
                    continue
                for m in lote:
                    if m.get('t') == 'golpe' and m['src'] == mapa2['yo']:
                        golpes += 1
                    if m.get('t') == 'muere' and m['id'] == objetivo['id']:
                        murio = 1
                    if m.get('t') == 'desaparece' and m['id'] == objetivo['id']:
                        murio = 1
            ok(golpes > 0 or pego_hab, f'pega ({golpes} golpes normales a {objetivo["nombre"]}, mas la habilidad)')
            ok(murio, f'mata a {objetivo["nombre"]}')
            c.drenar(1.5)       # los avisos llegan en el lote siguiente al de la muerte
            av = [m['texto'] for m in c.todos('aviso')]
            ok(any('exp' in t.lower() for t in av), f'gana experiencia: {[t for t in av if "exp" in t.lower()][:2]}')
            ok(any('skill experience' in t.lower() for t in av), f"gana experiencia de habilidad: {[t for t in av if 'skill' in t.lower()][:1]}")
            # subir: nivel 2 (un punto de habilidad), Mighty Slash II (25 de exp de habilidad) y una pasiva
            c.mandar({'t': 'chat', 'texto': '/nivel 2'})
            c.drenar(0.8)
            c.todos('habilidades'), c.todos('ficha')        # los de antes de subir
            c.mandar({'t': 'subir_hab', 'grupo': 1301})
            m = c.esperar('habilidades', timeout=5)
            ws = next((x for x in casillas(m) if x['grupo'] == 1301), {})
            ok(ws.get('nivel') == 1, f"Weapon Specialization I con el punto del nivel 2 (nivel {ws.get('nivel')}, puntos {m and m['puntos']})")
            f = c.esperar('ficha', timeout=3)
            ok(f and f['stats']['atk'] >= 60, f"la pasiva suma ataque ({f and f['stats']['atk']})")
        # pocion
        b = c.esperar('bolsa', timeout=2) or {}
        c.mandar({'t': 'usar', 'k': 0})
        m = c.esperar('bolsa', timeout=5)
        ok(m is not None, 'usar pocion')
        # portal: Celestial Yard -> Celestial Athens (el piso de la salida)
        por = mapa2.get('portales') or []
        ok(por, f'portales del mapa 2: {por[:3]}')
        if por:
            p = por[0]
            c.mandar({'t': 'chat', 'texto': f"/ir 2 {p['x'] + 2} {p['y'] + 2}"})
            c.esperar('mapa', timeout=20)
            c.esperar('entidades', timeout=20)
            c.mandar({'t': 'mover', 'ruta': [[p['x'], p['y']]]})
            m = c.esperar('mapa', timeout=15)
            ok(m and m['id'] == p['destino'], f"el portal lleva a {m and m.get('nombre')} ({p['destino']})")
        # el piso del mapa del mundo en Celestial Athens
        c.mandar({'t': 'chat', 'texto': '/ir 1 178 119'})
        m1 = c.esperar('mapa', timeout=20)
        c.esperar('entidades', timeout=20)
        ev = (m1 or {}).get('objetos_ev') or []
        ok(ev, f'objetos con evento en el mapa 1: {ev}')
        c.mandar({'t': 'mover', 'ruta': [[180, 119]]})
        ms = c.esperar('mapselect', timeout=10)
        ok(ms and ms['destinos'], f"mapa del mundo: {[d['nombre'] for d in (ms or {}).get('destinos', [])]}")
        if ms:
            c.mandar({'t': 'mapselect', 'k': 1})
            m = c.esperar('mapa', timeout=20)
            ok(m and m['id'] == ms['destinos'][1]['mapa'], f"viaja por el mapa del mundo a {m and m.get('nombre')}")
        # ---- secretos: el pergamino de Burden Bash (1809) va a Mysteries y se puede usar
        c.mandar({'t': 'chat', 'texto': '/item 1809 1'})
        b = c.esperar('bolsa', timeout=5)
        k = next((i for i, x in enumerate((b or {}).get('bolsa', [])) if x and x['id'] == 1809), None)
        c.todos('habilidades')
        if k is not None:
            c.mandar({'t': 'usar', 'k': k})
        m = c.esperar('habilidades', timeout=5)
        ok(m and (m['activa']['misterios'][0] or {}).get('nombre') == 'Burden Bash',
           f"el secreto Burden Bash queda en Mysteries ({m and [x and x['nombre'] for x in m['activa']['misterios'][:2]]})")
        # ---- cambio de clase: Warrior -> Berserker en Eye of the Sky (Ares, mision 470)
        c.mandar({'t': 'chat', 'texto': '/nivel 80'})
        c.drenar(0.5)
        c.drenar(0.5)
        c.todos('mapa'), c.todos('entidades')
        c.mandar({'t': 'chat', 'texto': '/ir 121 104 47'})
        c.esperar('mapa', timeout=30, cond=lambda m: m['id'] == 121)
        ents = c.esperar('entidades', timeout=20)
        ares = next((e for e in (ents or {}).get('lista', []) if e.get('nombre') == 'Ares'), None)
        ok(ares is not None, 'Ares en Eye of the Sky')
        if ares:
            c.mandar({'t': 'hablar', 'id': ares['id']})
            d = c.esperar('dialogo', timeout=10)
            d = elegir(c, d, 'I want to be a berserker')
            d = elegir(c, d, 'what do i do')
            d = elegir(c, d, 'accept quest')
            q = c.esperar('quests', timeout=5, cond=lambda m: any(x['id'] == 470 for x in m['lista']))
            ok(q is not None, "acepta la mision 470 Trial of the Berserker")
            c.mandar({'t': 'dialogo', 'npc': ares['id'], 'opcion': 'cerrar'})
            c.mandar({'t': 'chat', 'texto': '/muerte 551 30'})        # 30 Revengeful Warrior Brute
            q = c.esperar('quests', timeout=5, cond=lambda m: any(x['id'] == 470 and x['pasos'][0].get('hecho') for x in m['lista']))
            ok(q is not None, 'las 30 muertes cumplen el primer paso (%7891% / 30)')
            c.mandar({'t': 'hablar', 'id': ares['id']})
            d = c.esperar('dialogo', timeout=10)
            d = elegir(c, d, 'piece of cake')
            for _ in range(3):
                if d and d.get('opciones') and d['opciones'][0]['id'] != 'cerrar':
                    c.mandar({'t': 'dialogo', 'npc': ares['id'], 'opcion': d['opciones'][0]['id']})
                    d = c.esperar('dialogo', timeout=6)
            f = c.esperar('ficha', timeout=5, cond=lambda m: m.get('clase') == 5)
            ok(f is not None, f"ahora es Berserker ({f and f.get('clase_nombre')})")
            m = c.esperar('habilidades', timeout=5, cond=lambda m: m.get('segunda'))
            seg = [x['nombre'] for x in ((m or {}).get('segunda') or {}).get('activas', []) if x and x['nivel']]
            ok(m and 'Addiction' in seg, f"las habilidades de 2nd Job del nivel 80: {seg}")
    finally:
        srv.terminate()
        try:
            srv.wait(5)
        except Exception:
            srv.kill()
        log = (datos / 'srv.log').read_text()
        errores = [l for l in log.splitlines() if 'Traceback' in l or 'ERROR' in l]
        ok(not errores, f'servidor sin errores ({len(errores)})')
        if errores:
            print(log[-4000:])
        shutil.rmtree(datos, ignore_errors=True)
    print(f'FALLOS: {fallos}')
    sys.exit(1 if fallos else 0)


if __name__ == '__main__':
    main()
