"""Prueba de la IA de los monstruos (ia.py): 主動 (se tiran encima con el '!'),
los pasivos de la zona de principiantes, el "modo bobo" por niveles y
忽略呆呆模式, los guiones de simpleai.xml (Roditer dice su linea al entrar en
combate) con su 攻擊法術, y las Lucky balls que escapan.

    python3 game/tests/prueba_ia.py        # desde la raiz de REMAO
Levanta su propio servidor con datos temporales. Termina con FALLOS: 0.
"""
import os
import pathlib
import random
import re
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
PUERTO = 18098


def ok(cond, que):
    global fallos
    print(('  ok   ' if cond else '  FALLA ') + que, flush=True)
    if not cond:
        fallos += 1


def nuevo(nombre):
    c = Cliente(puerto=PUERTO)
    c.mandar({'t': 'entrar', 'usuario': f'i{random.randint(10000, 99999)}', 'clave': 'clave123', 'crear': True})
    c.esperar('login')
    c.esperar('personajes')
    c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': 'b', 'pelo': 1, 'color_pelo': 1, 'piel': 0, 'clase': 1})
    m = c.esperar('personajes', cond=lambda m: m['lista'])
    c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
    c.esperar('mapa', timeout=60)
    c.esperar('entidades', timeout=20)
    return c


def gm(c, txt, pausa=0.4):
    c.todos('aviso')
    c.mandar({'t': 'chat', 'texto': txt})
    c.drenar(pausa)


def aparecer(c, mid, cant=1, d=5):
    c.todos('aviso')
    c.mandar({'t': 'chat', 'texto': f'/monstruo {mid} {cant} {d}'})
    av = c.esperar('aviso', timeout=5, cond=lambda m: ' x' in m.get('texto', ''))
    return [int(x) for x in re.findall(r'\d+', av['texto'].split(':')[-1])] if av else []


def limpiar(c):
    gm(c, '/limpiar', 0.6)
    for t in ('emote', 'golpe', 'habla', 'lanza', 'mueve'):
        c.todos(t)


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
        else:
            raise SystemExit('el servidor no arranco')
        a = nuevo('Ia' + ''.join(random.choice('abcdefgh') for _ in range(6)))
        a.mandar({'t': 'chat', 'texto': '/pos'})
        pos = a.esperar('aviso', timeout=5, cond=lambda m: m.get('texto', '').startswith('Map '))
        print('  ', pos and pos['texto'])
        a.drenar(3.2)                                   # aggro_gracia_s
        # 1) Bouncing Rat (主動 12, nivel 9) contra un nivel 1: se tira encima
        ids = aparecer(a, 30)
        em = a.esperar('emote', timeout=5, cond=lambda m: m['id'] in ids and m['n'] == 47)
        gp = a.esperar('golpe', timeout=8, cond=lambda m: m['src'] in ids)
        ok(ids and em, f"Bouncing Rat (主動 12) ve al jugador y muestra el '!' ({ids})")
        ok(gp is not None, f"y le pega sin que nadie lo toque ({gp and gp.get('dano')})")
        limpiar(a)
        gm(a, '/nivel 1')
        # 2) la de la zona de principiantes (1366, sin 主動): pasiva
        ids = aparecer(a, 1366, 1, 3)
        em = a.esperar('emote', timeout=4, cond=lambda m: m['id'] in ids and m['n'] == 47)
        gp = a.esperar('golpe', timeout=1, cond=lambda m: m['src'] in ids)
        ok(ids and not em and not gp, f'Bouncing Rat de principiantes (sin 主動) no ataca primero ({ids})')
        limpiar(a)
        # 3) modo bobo: nivel 30 contra la rata 9 no; Playful Moon Rabbit (忽略呆呆模式, nivel 20) si
        gm(a, '/nivel 30')
        ids = aparecer(a, 30, 1, 4)
        em = a.esperar('emote', timeout=4, cond=lambda m: m['id'] in ids and m['n'] == 47)
        ok(ids and not em, 'la rata nivel 9 no se le tira encima a un nivel 30 (modo bobo, h)')
        ids2 = aparecer(a, 1430, 1, 5)
        em = a.esperar('emote', timeout=5, cond=lambda m: m['id'] in ids2 and m['n'] == 47)
        ok(ids2 and em, 'Playful Moon Rabbit (忽略呆呆模式) si')
        limpiar(a)
        # 4) Roditer (SimAI 4: 進入戰鬥 說話 100% el msg 5115) con sus 攻擊法術 5527 / 5528
        gm(a, '/nivel 25')
        a.todos('habla')
        ids = aparecer(a, 45, 1, 5)
        hb = a.esperar('habla', timeout=6, cond=lambda m: m['id'] in ids)
        ok(hb is not None, f"Roditer dice su linea al entrar en combate: {hb and hb['texto']!r}")
        gm(a, '/nivel 150')                             # ya peleando: que aguante sus golpes
        la = a.esperar('lanza', timeout=30, cond=lambda m: m['id'] in ids)
        ok(la is not None and la.get('hz') in (5527, 5528), f"y usa sus 攻擊法術 5527 / 5528 (lanza {la and la.get('hz')})")
        gs = a.esperar('golpe', timeout=6, cond=lambda m: m['src'] in ids and la and m.get('hz') == la.get('hz'))
        ok(gs is not None, f"el hechizo le hace dano al jugador ({gs and gs.get('dano')})")
        limpiar(a)
        gm(a, '/nivel 1')
        # 5) Lucky drops (AI 2, sin ataque, 140 de vida): le pegan y escapa
        ids = aparecer(a, 47, 1, 2)
        a.todos('mueve')
        a.mandar({'t': 'atacar', 'id': ids[0]} if ids else {'t': 'parar'})
        hu = None
        fin = time.time() + 8
        while time.time() < fin and not hu:
            hu = a.esperar('mueve', timeout=1, cond=lambda m: m['id'] in ids)
        gp = a.esperar('golpe', timeout=0.5, cond=lambda m: m['src'] in ids)
        ok(hu is not None and gp is None, f"Lucky drops escapa y no pega ({hu and hu.get('ruta')})")
        limpiar(a)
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
