"""Prueba de las mecanicas de habilidades: lamparas de SP (Fury Attack),
invocar (Call to Valor), transformarse (Killing Wolf, secreto del Hunter),
la postura del Fighter y su BP, dano de fuego (Fireball), aturdir (Dizziness
de Fury Attack sobre un monstruo) y empujar.

    python3 game/tests/prueba_habilidades.py      # desde la raiz de REMAO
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
PUERTO = 18096


def ok(cond, que):
    global fallos
    print(('  ok   ' if cond else '  FALLA ') + que, flush=True)
    if not cond:
        fallos += 1


def nuevo(clase, nombre):
    """Cuenta y personaje nuevos de la clase; devuelve el cliente ya en el juego."""
    c = Cliente(puerto=PUERTO)
    c.mandar({'t': 'entrar', 'usuario': f'h{random.randint(10000, 99999)}', 'clave': 'clave123', 'crear': True})
    c.esperar('login')
    c.esperar('personajes')
    c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'b', 'pelo': 1, 'color_pelo': 1, 'piel': 0, 'clase': clase})
    m = c.esperar('personajes', cond=lambda m: m['lista'])
    c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
    c.esperar('mapa', timeout=60)
    c.esperar('entidades', timeout=20)
    return c


def cmd(c, t, espera=0.5):
    c.mandar({'t': 'chat', 'texto': t})
    c.drenar(espera)


def ir(c, mid, x=None, y=None):
    """Viaja (el id del personaje cambia con el mapa) y devuelve (yo, monstruos por cercania)."""
    c.mandar({'t': 'chat', 'texto': f'/ir {mid}' + (f' {int(x)} {int(y)}' if x is not None else '')})
    m = c.esperar('mapa', timeout=30)
    ents = c.esperar('entidades', timeout=20)
    yo = next(e for e in ents['lista'] if e['id'] == m['yo'])
    mons = sorted([e for e in ents['lista'] if e['tipo'] == 'monstruo'],
                  key=lambda e: abs(e['x'] - yo['x']) + abs(e['y'] - yo['y']))
    return yo, mons


def ultimo(c, t, cond=None):
    lista = [m for m in c.todos(t) if not cond or cond(m)]
    return lista[-1] if lista else None


def warrior():
    c = nuevo(1, 'Valor')
    cmd(c, '/nivel 120')
    cmd(c, '/regla monstruos_agresivos 0')   # que los monstruos de la etapa no se metan (ia.py)
    cmd(c, '/hab 111')         # Fury Attack I (universal, 消耗SP燈 100 = una lampara, 10% de HP)
    cmd(c, '/hab 1161')        # Call to Valor I (召喚型: Loire 45 s)
    yo, mons = ir(c, 2)
    c.drenar(0.5)
    c.mandar({'t': 'lanzar', 'grupo': 111})
    m = c.esperar('aviso', timeout=3, cond=lambda m: m.get('tipo') == 'malo')
    ok(m and 'SP' in m['texto'], f"Fury Attack sin lamparas no sale ({m and m['texto']})")
    cmd(c, '/sp 5000')
    y = ultimo(c, 'yo')
    ok(y and y['sp'] == 2000 and y['lamparas'] == 2, f"dos lamparas llenas: {y and (y['sp'], y['lamparas'])}")
    mo = mons[0]
    yo, _ = ir(c, 2, mo['x'], mo['y'] + 1)
    c.drenar(0.5)
    hp0 = (ultimo(c, 'yo') or {}).get('hp')
    c.mandar({'t': 'lanzar', 'grupo': 111})
    c.drenar(1.5)
    golpes = [g for g in c.todos('golpe') if g.get('hz') == 3961]
    y = ultimo(c, 'yo')
    ok(golpes, f"Fury Attack pega alrededor: {[g['dano'] for g in golpes]}")
    ok(y and y['sp'] == 1000, f"gasta una lampara ({y and y['sp']})")
    ok(y and hp0 and y['hp'] < hp0, f"y el 10% de la vida ({hp0} -> {y and y['hp']})")
    # invocar al lado de otro monstruo, de lejos, y mandarlo a pelear
    mo = mons[3]
    yo, _ = ir(c, 2, mo['x'], mo['y'] + 9)
    c.mandar({'t': 'lanzar', 'grupo': 1161, 'x': mo['x'], 'y': mo['y'] + 1})
    inv = c.esperar('aparece', timeout=6, cond=lambda m: m['e'].get('tipo') == 'invocacion')
    ok(inv and inv['e'].get('dueno') == yo['id'], f"Call to Valor invoca: {inv and inv['e']['nombre']}")
    if inv:
        c.mandar({'t': 'atacar', 'id': mo['id']})
        g = c.esperar('golpe', timeout=12, cond=lambda m: m['src'] == inv['e']['id'])
        ok(g, f"la invocacion pelea con su magia: {g and (g.get('hz'), g.get('dano'))}")


def aturdir():
    c = nuevo(1, 'Carga')
    cmd(c, '/nivel 30')
    cmd(c, '/hab 1051')        # Charge I (公式 14): se lanza al blanco y lo aturde (Dizziness 2 sec, 魔法狀態 1,2,3)
    for mid, ref, aturde in ((20, 97, True), (15, 197, False)):      # Caveman; Jackson the Great Stone (免疫暈)
        _, mons = ir(c, mid)
        m0 = next((m for m in mons if m['ref'] == ref), None)
        ok(m0, f'monstruo {ref} en el mapa {mid}')
        if not m0:
            continue
        yo, mons = ir(c, mid, m0['x'] + 7, m0['y'])
        m0 = min((m for m in mons if m['ref'] == ref), key=lambda m: abs(m['x'] - yo['x']) + abs(m['y'] - yo['y']))
        c.drenar(2.5)
        c.mandar({'t': 'lanzar', 'grupo': 1051, 'id': m0['id']})
        g = c.esperar('golpe', timeout=6, cond=lambda m: m.get('hz') == 1051)
        c.drenar(0.3)
        pos = ultimo(c, 'pos', lambda m: m['id'] == yo['id'])
        ef = ultimo(c, 'efectos', lambda m: m['id'] == m0['id'])
        inm = ultimo(c, 'inmune', lambda m: m['id'] == m0['id'])
        c.todos('golpe')
        c.drenar(1.4)
        pega = [m for m in c.todos('golpe') if m['src'] == m0['id']]
        if aturde:
            ok(pos and abs(pos['x'] - m0['x']) <= 2, f"Charge lo lleva al lado del blanco ({yo['x']} -> {pos and pos['x']}, blanco {m0['x']})")
            ok(g, f"Charge pega: {g and g.get('dano')}")
            ok(ef and any(b['nombre'].startswith('Dizziness') and b.get('estado') == 'aturdido' for b in ef['lista']),
               f"queda aturdido (con las estrellas sobre la cabeza): {ef and ef['lista']}")
            ok(not pega, f"aturdido no pega ({len(pega)} golpes)")
        else:
            ok(inm and not (ef and ef['lista']), f"el jefe es inmune (免疫暈): {inm}")
        c.mandar({'t': 'parar'})


def hunter():
    c = nuevo(2, 'Lobo')
    cmd(c, '/nivel 120')
    cmd(c, '/hab 3321', 1)     # Killing Wolf I: secreto 6 estrellas, 消耗SP燈 200, 變身型
    h = ultimo(c, 'habilidades')
    ok(h and (h['activa']['misterios'][0] or {}).get('nombre') == 'Killing Wolf',
       f"Killing Wolf va a Mysteries ({h and [x and x['nombre'] for x in h['activa']['misterios'][:2]]})")
    cmd(c, '/sp 5000')
    _, mons = ir(c, 2)
    yo, _ = ir(c, 2, mons[0]['x'], mons[0]['y'] + 1)
    c.drenar(0.5)
    c.mandar({'t': 'lanzar', 'grupo': 3321})
    m = c.esperar('aviso', timeout=3, cond=lambda m: m.get('tipo') == 'malo')
    ok(m and 'melee' in m['texto'], f"con arco no (裝備限制1 近戰): {m and m['texto']}")
    c.mandar({'t': 'desequipar', 'r': 'mano_der'})
    c.drenar(0.5)
    c.mandar({'t': 'lanzar', 'grupo': 3321})
    c.drenar(3)
    ef = ultimo(c, 'efectos', lambda m: m['id'] == yo['id'])
    ap = ultimo(c, 'apariencia', lambda m: m['id'] == yo['id'])
    gs = [g for g in c.todos('golpe') if g.get('hz') == 11261]
    ok(ef and any(b['nombre'].startswith('Killing Wolf') for b in ef['lista']), f"buff: {ef and ef['lista']}")
    ok(ap and ap['capas'] == [43703], f"se transforma en lobo (sprite 43703): {ap and ap['capas']}")
    ok(gs, f"Deadly Claw cada segundo alrededor: {[g['dano'] for g in gs][:6]}")


def fighter():
    c = nuevo(16, 'Postura')
    c.drenar(0.5)
    c.mandar({'t': 'lanzar', 'grupo': 30011})      # Change Stance (公式 43, BP 10)
    c.drenar(1.5)
    y = ultimo(c, 'yo')
    ef = c.todos('efectos')
    ok(y and y.get('bp_max') == 10 and y.get('bp') == 10, f"BP del Fighter: {y and (y.get('bp'), y.get('bp_max'))}")
    ok(ef and [b['nombre'] for b in ef[-1]['lista']] == ['Tiger Posture'], f"postura: {ef and ef[-1]['lista']}")
    c.drenar(3.2)
    c.mandar({'t': 'lanzar', 'grupo': 30011})
    c.drenar(1.5)
    ef = c.todos('efectos')
    ok(ef and [b['nombre'] for b in ef[-1]['lista']] == ['Crane Posture'], f"cambia de postura: {ef and ef[-1]['lista']}")


def mage():
    c = nuevo(3, 'Fuego')
    cmd(c, '/nivel 30')
    cmd(c, '/hab 2041')        # Fireball I: 火焰攻擊 108
    _, mons = ir(c, 2)
    c.mandar({'t': 'lanzar', 'grupo': 2041, 'id': mons[0]['id']})
    g = c.esperar('golpe', timeout=15, cond=lambda m: m.get('hz') == 2041)
    ok(g and g['dano'] > 108, f"Fireball pega (con su fuego): {g and g.get('dano')}")


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    env = dict(os.environ, MAO_DATOS=str(datos), MAO_PUERTO=str(PUERTO), MAO_DEBUG='1', PYTHONDONTWRITEBYTECODE='1')
    for k in ('AO_CACHE_FUENTES', 'MAO_CONTENIDO', 'MAO_CLIENTE'):
        if os.environ.get(k):
            env[k] = os.environ[k]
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
            print(open(datos / 'srv.log').read()[-3000:])
            raise SystemExit('el servidor no arranco')
        for f in (warrior, aturdir, hunter, fighter, mage):
            print(f'-- {f.__name__}', flush=True)
            f()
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
