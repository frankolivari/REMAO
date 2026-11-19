"""Prueba de los equipos (party, equipo.py): invitar (por nombre, con el modo), aceptar y rechazar,
el canal [Team], el reparto de la experiencia (Equal Split con el bono, Solo Mode), capitan y
expulsion, la copia de la etapa compartida por el equipo (隊伍或個人) y la salida del que deja el
equipo adentro (837), y la desconexion (el marco queda offline).

    python3 game/tests/prueba_equipo.py        # desde la raiz de REMAO
Levanta su propio servidor con datos temporales. Termina con FALLOS: 0.
"""
import os
import pathlib
import random
import re
import subprocess
import sys
import tempfile
import time

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
sys.path.insert(0, str(AQUI))
from cliente_ws import Cliente  # noqa: E402

fallos = 0
PUERTO = int(os.environ.get('PUERTO', 18097))
MONSTRUO = 42            # Wild Wolf


def ok(cond, que):
    global fallos
    print(('  ok   ' if cond else '  FALLA ') + que, flush=True)
    if not cond:
        fallos += 1


def nuevo(nombre):
    c = Cliente(puerto=PUERTO)
    c.mandar({'t': 'entrar', 'usuario': f'e{random.randint(10000, 99999)}', 'clave': 'clave123', 'crear': True})
    c.esperar('login')
    c.esperar('personajes')
    c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'b', 'pelo': 1, 'color_pelo': 1, 'piel': 0, 'clase': 1})
    m = c.esperar('personajes', cond=lambda m: m['lista'])
    c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
    c.nombre = nombre
    c.esperar('mapa', timeout=60)
    c.esperar('entidades', timeout=20)
    for t in ('/nivel 100', '/regla monstruos_agresivos 0', '/etapas'):
        gm(c, t)
    return c


def gm(c, t, pausa=0.3):
    c.mandar({'t': 'chat', 'texto': t})
    c.drenar(pausa)


def avisos(c, pausa=0.6):
    c.drenar(pausa)
    return [x['texto'] for x in c.todos('aviso')]


def exp_de(textos):
    """La experiencia de los avisos (string 501: "Gain %s experience points.")."""
    n = 0
    for t in textos:
        m = re.match(r'(?:Obtain (\d+) Exp|Gain (\d+) experience points|Gained (\d+) EXP)', t)
        if m:
            n += int(m.group(1) or m.group(2) or m.group(3))
    return n


def ultimo_equipo(c, pausa=0.8):
    c.drenar(pausa)
    eqs = c.todos('equipo')
    return eqs[-1] if eqs else None


def matar(c):
    """Un Wild Wolf al lado (GM /monstruo) y /vaciar: lo mata el jugador c."""
    gm(c, f'/monstruo {MONSTRUO} 1 1', 0.4)
    gm(c, '/vaciar', 0.8)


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
        suf = ''.join(random.choice('abcdefgh') for _ in range(4))
        a, b, c = nuevo('Eqa' + suf), nuevo('Eqb' + suf), nuevo('Eqc' + suf)
        for x in (a, b, c):
            x.drenar(0.3)
            x.todos('aviso')

        print('1. invitar y aceptar')
        a.mandar({'t': 'equipo_invitar', 'nombre': b.nombre, 'modo': 0})
        inv = b.esperar('invitacion_equipo', timeout=5)
        ok(inv and inv['modo'] == 0 and 'Equal Split' in inv['texto'] and a.nombre in inv['texto'],
           f"B recibe la invitacion (string 188): {inv and inv['texto']!r}")
        ok(any(b.nombre in t and 'invite' in t for t in avisos(a)), 'A: "You invite %s to join the team." (194)')
        b.mandar({'t': 'equipo_responder', 'de': a.nombre, 'si': True})
        ea, eb = ultimo_equipo(a), ultimo_equipo(b)
        ok(ea and len(ea['miembros']) == 2 and ea['soy_lider'] and ea['modo'] == 0, f"A: equipo de 2, capitan, Equal Split")
        ok(eb and not eb['soy_lider'] and eb['lider'] == a.nombre and any(m['nombre'] == a.nombre and m['aqui'] for m in eb['miembros']),
           'B: el marco de A (mismo mapa)')
        ok(any('has joined the party' in t for t in avisos(a, 0.2)), 'aviso 189 "joins the team"')

        print('2. reglas de la invitacion')
        b.mandar({'t': 'equipo_invitar', 'nombre': c.nombre})
        ok(any('only the leader' in t for t in avisos(b)), 'B no es capitan: 2913')
        a.mandar({'t': 'equipo_invitar', 'nombre': c.nombre, 'modo': 1})
        inv = c.esperar('invitacion_equipo', timeout=5)
        ok(inv and inv['modo'] == 0, 'con el equipo armado la invitacion lleva el modo del equipo (Equal Split)')
        c.mandar({'t': 'equipo_responder', 'de': a.nombre, 'si': False})
        ok(any('declined your invitation' in t for t in avisos(a)), 'C rechaza: 172 a A')
        c.todos('equipo')
        a.mandar({'t': 'equipo_invitar', 'nombre': 'NadieConEseNombre'})
        ok(any('not online' in t for t in avisos(a)), 'nombre que no esta: 2982')

        print('3. canal [Team]')
        for x in (a, b, c):
            x.todos('chat')
        a.mandar({'t': 'chat', 'texto': 'hola equipo', 'canal': 'equipo'})
        b.drenar(0.5)
        c.drenar(0.3)
        cb, cc = b.todos('chat'), c.todos('chat')
        ok(any(m.get('canal') == 'equipo' and m.get('texto') == 'hola equipo' for m in cb), 'B lo recibe en [Team]')
        ok(not any(m.get('canal') == 'equipo' for m in cc), 'C (fuera del equipo) no')
        a.mandar({'t': 'chat', 'texto': '/t por atajo'})
        b.drenar(0.5)
        ok(any(m.get('texto') == 'por atajo' and m.get('canal') == 'equipo' for m in b.todos('chat')), '/t texto va al equipo')

        print('4. reparto de la experiencia')
        for x in (a, b, c):
            x.todos('aviso')
        matar(c)
        solo = exp_de(avisos(c))
        ok(solo > 0, f'C solo: {solo} exp')
        for x in (a, b):
            x.todos('aviso')
        matar(a)
        xa, xb = exp_de(avisos(a)), exp_de(avisos(b))
        esperado = -(-int(solo * 1.1) // 2)
        ok(xa == xb == esperado, f'Equal Split: A {xa}, B {xb} (la mitad de {solo} con el 10% de bono: {esperado})')
        a.mandar({'t': 'equipo_modo', 'modo': 1})
        eb = ultimo_equipo(b)
        ok(eb and eb['modo'] == 1, 'el capitan pasa a Solo Mode')
        for x in (a, b):
            x.todos('aviso')
        matar(a)
        xa, xb = exp_de(avisos(a)), exp_de(avisos(b))
        ok(xa == solo and xb == 0, f'Solo Mode: A {xa}, B {xb}')

        print('5. capitan y expulsion')
        a.mandar({'t': 'equipo_lider', 'nombre': b.nombre})
        eb = ultimo_equipo(b)
        ok(eb and eb['soy_lider'], 'B pasa a capitan (190)')
        b.mandar({'t': 'equipo_echar', 'nombre': a.nombre})
        ea = ultimo_equipo(a)
        txt = avisos(a, 0.2) + avisos(b, 0.2)
        ok(ea is not None and not ea['miembros'], 'A queda sin equipo')
        ok(any('removed from the party' in t for t in txt) and any('disbanded' in t for t in txt), 'avisos 192 y 193 (quedo uno solo)')

        print('6. la copia de la etapa es del equipo')
        a.mandar({'t': 'equipo_invitar', 'nombre': b.nombre, 'modo': 0})
        b.esperar('invitacion_equipo', timeout=5)
        b.mandar({'t': 'equipo_responder', 'de': a.nombre, 'si': True})
        ultimo_equipo(a)
        a.todos('mapa')
        a.mandar({'t': 'instancia', 'accion': 'nueva', 'mapa': 2, 'dif': 0})
        ma = a.esperar('mapa', timeout=30)
        b.todos('mapa')
        b.mandar({'t': 'instancia', 'accion': 'rapida', 'mapa': 2})
        mb = b.esperar('mapa', timeout=30)
        time.sleep(0.5)
        ea = ultimo_equipo(a)
        claves = {m['nombre']: m['copia'] for m in (ea or {}).get('miembros', [])}
        ok(ma and mb and ma['id'] == mb['id'] == 2 and len(set(claves.values())) == 1 and None not in claves.values(),
           f'A abre la copia y B (Quick entry) entra a la misma: {claves}')
        ok(all(m['aqui'] for m in ea['miembros']), 'los dos se ven "aqui" en los marcos')
        gm(b, '/regla equipo_fuera_s 1')
        b.todos('mapa')
        b.mandar({'t': 'equipo_salir'})
        ok(any('not in the party this map belongs to' in t for t in avisos(b, 0.3)), 'B deja el equipo adentro: 837')
        fuera = b.esperar('mapa', timeout=8)
        ok(fuera and fuera['id'] != 2, f"y sale de la copia al rato (a {fuera and fuera.get('nombre')})")

        print('7. desconexion')
        a.mandar({'t': 'chat', 'texto': '/ir 1'})
        a.esperar('mapa', timeout=20)
        b.todos('mapa')
        a.mandar({'t': 'equipo_invitar', 'nombre': b.nombre, 'modo': 0})
        b.esperar('invitacion_equipo', timeout=5)
        b.mandar({'t': 'equipo_responder', 'de': a.nombre, 'si': True})
        ultimo_equipo(b)
        a.s.close()
        time.sleep(1.2)
        eb = ultimo_equipo(b)
        ma = next((m for m in (eb or {}).get('miembros', []) if m['nombre'] == a.nombre), None)
        ok(ma is not None and not ma['conectado'], 'A se desconecta: sigue en el equipo, offline (espera 120 s)')

        print('8. el cartel de reclutamiento')
        d = nuevo('Eqd' + suf)
        d.drenar(0.3)
        for x in (c, d):
            x.todos('reclutar'), x.todos('aviso')
        c.mandar({'t': 'reclutar', 'si': True, 'modo': 0, 'dificultad': 1, 'nivel': 50, 'personas': 2,
                  'clave': 'abc', 'mensaje': 'Yard run'})
        d.drenar(0.6)
        rc = [m for m in d.todos('reclutar') if m.get('cartel')]
        cart = rc[-1]['cartel'] if rc else {}
        ok(cart.get('texto') == 'Yard run' and cart.get('clave') and 'Equal Split' in cart.get('info', '')
           and '50' in cart.get('info', ''), f"D ve el cartel de C (2923): {cart}")
        idc = rc[-1]['id'] if rc else 0
        d.mandar({'t': 'reclutar_pedir', 'id': idc})
        ok(any('Incorrect party password' in t for t in avisos(d)), 'sin la clave: 2916')
        d.mandar({'t': 'reclutar_pedir', 'id': idc, 'clave': 'abc'})
        pd = c.esperar('pedido_equipo', timeout=5)
        ok(pd and pd['de'] == d.nombre and 'wants to join' in pd['texto'], 'C recibe el pedido (2912)')
        c.mandar({'t': 'reclutar_responder', 'de': d.nombre, 'si': False})
        ok(any('declined your party request' in t for t in avisos(d)), 'C lo rechaza: 2911')
        d.mandar({'t': 'reclutar_pedir', 'id': idc, 'clave': 'abc'})
        c.esperar('pedido_equipo', timeout=5)
        d.todos('reclutar')
        c.mandar({'t': 'reclutar_responder', 'de': d.nombre, 'si': True})
        ec, ed = ultimo_equipo(c), ultimo_equipo(d)
        ok(ec and ec['soy_lider'] and len(ec['miembros']) == 2 and ec['modo'] == 0 and ec['ajustes']['dificultad'] == 1,
           'C acepta: equipo con los ajustes del cartel (Equal Split, Medium)')
        quitado = [m for m in d.todos('reclutar') if m.get('id') == idc and m.get('cartel') is None]
        ok(bool(quitado), 'el equipo llego a Party Size (2): el cartel se saca solo')

        log = (datos / 'srv.log').read_text()
        errores = [x for x in log.splitlines() if 'Traceback' in x or 'ERROR' in x]
        ok(not errores, f'servidor sin errores ({len(errores)})')
        if errores:
            print(log[log.find('Traceback'):][:3000])
    finally:
        srv.terminate()
        try:
            srv.wait(5)
        except Exception:
            srv.kill()
    print(f'FALLOS: {fallos}')
    sys.exit(1 if fallos else 0)


if __name__ == '__main__':
    main()
