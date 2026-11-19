"""Amigos, lista negra, susurros y correo (game/server/amigos.py) por WebSocket con un servidor propio.

    python3 game/tests/prueba_amigos.py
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


def entrar(puerto, usuario, nombre, crear=True):
    c = Cliente(puerto=puerto)
    c.mandar({'t': 'entrar', 'usuario': usuario, 'clave': 'clave123', 'crear': crear})
    c.esperar('login')
    m = c.esperar('personajes')
    if crear:
        c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'g', 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
        m = c.esperar('personajes', cond=lambda m: m['lista'])
    c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
    c.esperar('mapa', timeout=60)
    c.esperar('bolsa')
    return c


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18102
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
        a = entrar(puerto, 'amiga', 'Amiga')
        b = entrar(puerto, 'amigb', 'Bmiga')

        def paso(c, msg=None, s=0.8, otro=None):
            c.recibidos.clear()
            if otro:
                otro.recibidos.clear()
            if msg:
                c.mandar(msg)
            c.drenar(s)
            if otro:
                otro.drenar(0.2)

        def ult(c, t):                       # (todos() consume: se guarda el ultimo de cada tipo)
            xs = list(c.todos(t))
            if xs:
                c.ultimos = getattr(c, 'ultimos', {})
                c.ultimos[t] = xs[-1]
                return xs[-1]
            return None
        av = lambda c: [x['texto'] for x in c.todos('aviso')]

        print('amigos')
        paso(a, {'t': 'amigo_invitar', 'nombre': 'bmiga'}, otro=b)
        ped = ult(b, 'amigo_pedido')
        ok(ped and 'Amiga wants to add you to their friends list' in ped['texto'], f"invitacion: {ped and ped['texto']}")
        paso(b, {'t': 'amigo_responder', 'ok': True}, otro=a)
        la, lb = ult(a, 'amigos'), ult(b, 'amigos')
        ok(la and lb and [x['nombre'] for x in la['lista']] == ['Bmiga'] and [x['nombre'] for x in lb['lista']] == ['Amiga'],
           'los dos se tienen')
        ok(la and la['lista'][0]['estado'] == 0 and la['lista'][0]['nivel'] == 1, 'conectada, con su nivel')
        paso(b, {'t': 'amigo_estado', 'estado': 2}, otro=a)
        la = ult(a, 'amigos')
        ok(la and la['lista'][0]['estado'] == 2, 'el estado (afk) le llega a la amiga')
        paso(a, {'t': 'amigo_invitar', 'nombre': 'Bmiga'})
        ok(any('already in your friends' in x for x in av(a)), 'ya es amiga (223)')
        paso(a, {'t': 'negra', 'nombre': 'Bmiga'})
        ok(any('already in your friends' in x for x in av(a)), 'no se puede bloquear a una amiga')
        paso(a, {'t': 'amigo_borrar', 'id': la['lista'][0]['id']}, otro=b)
        ok(ult(a, 'amigos')['lista'] == [] and ult(b, 'amigos')['lista'] == [], 'borrar saca a las dos')
        print('susurro y lista negra')
        paso(a, {'t': 'chat', 'texto': 'hola', 'canal': 'susurro', 'a': 'Bmiga'}, otro=b)
        ok(any('You tell (Bmiga): hola' == x['texto'] for x in a.todos('chat')) and
           any('(Amiga) tells you: hola' == x['texto'] for x in b.todos('chat')), 'susurro')
        paso(b, {'t': 'negra', 'nombre': 'Amiga'})
        ok(ult(b, 'amigos')['negra'] == ['Amiga'], 'Bmiga bloquea a Amiga')
        paso(a, {'t': 'chat', 'texto': '/w Bmiga otra vez', 'canal': 'general'}, otro=b)
        ok(not list(b.todos('chat')), 'el susurro de la bloqueada no llega')
        paso(a, {'t': 'correo', 'accion': 'enviar', 'para': 'Bmiga', 'asunto': 'Hola', 'cuerpo': 'Que tal'})
        x = av(a)
        ok(any('blacklisted by Bmiga' in y for y in x), f'correo a quien la bloqueo: {x}')
        paso(b, {'t': 'negra', 'nombre': 'Amiga', 'quitar': True})
        print('correo')
        paso(a, {'t': 'correo', 'accion': 'enviar', 'para': 'Bmiga', 'asunto': 'Hola', 'cuerpo': 'Que tal', 'cc': ['Nadie99']},
             otro=b)
        res = [(x['codigo'], x['nombre']) for x in a.todos('correo_res')]
        ok(res == [(0, 'Bmiga'), (1, 'Nadie99')], f'enviado / no existe: {res}')
        cn = ult(b, 'correo_nuevo')
        ok(cn and cn['no_leidos'] == 1, 'le avisa el correo nuevo')
        paso(b, {'t': 'correo', 'accion': 'lista'})
        ls = ult(b, 'correos')['lista']
        ok(len(ls) == 1 and ls[0]['de'] == 'Amiga' and not ls[0]['leido'], 'la lista')
        paso(b, {'t': 'correo', 'accion': 'leer', 'id': ls[0]['id']})
        r = ult(b, 'correo')
        ok(r and r['cuerpo'] == 'Que tal', 'leer')
        paso(b, {'t': 'correo', 'accion': 'lista'})
        ok(ult(b, 'correos')['lista'][0]['leido'], 'queda leido')
        b.s.close()
        time.sleep(0.8)
        paso(a, {'t': 'correo', 'accion': 'enviar', 'para': 'Bmiga', 'asunto': 'Desconectada', 'cuerpo': 'Hola'})
        b = entrar(puerto, 'amigb', 'Bmiga', crear=False)
        b.drenar(1)
        ok(any(x.get('no_leidos') == 1 for x in b.todos('correo_nuevo')), 'al entrar ve el no leido')
        paso(b, {'t': 'correo', 'accion': 'lista'})
        ls = ult(b, 'correos')['lista']
        paso(b, {'t': 'correo', 'accion': 'borrar', 'id': ls[0]['id']})
        paso(b, {'t': 'correo', 'accion': 'lista'})
        ok(len(ult(b, 'correos')['lista']) == 1, 'borrar')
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
