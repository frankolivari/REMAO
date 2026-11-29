"""El mundo propio de punta a punta, sin nada del juego original: el servidor arranca con REMAO_MUNDO=propio, se crea
un personaje de cada clase, y uno juega las misiones de Brightwater, pelea, compra, usa pociones, aprende una habilidad
de un libro, cria la mascota y entra a la cripta del jefe.

    python3 game/tests/prueba_mundo_propio.py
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


class Jugador:
    def __init__(self, c):
        self.c = c
        self.ents = {}
        self.bolsa = None

    def chat(self, t):
        self.c.mandar({'t': 'chat', 'texto': t, 'canal': 'general'})
        time.sleep(0.15)

    def entrar_mapa(self, timeout=20):
        m = self.c.esperar('mapa', timeout=timeout)
        e = self.c.esperar('entidades', timeout=timeout)
        self.ents = {x['id']: x for x in e['lista']}
        return m

    def ir(self, mapa, x, y):
        self.chat(f'/ir {mapa} {x} {y}')
        return self.entrar_mapa()

    def npc(self, nombre):
        return next((e for e in self.ents.values() if e.get('nombre') == nombre), None)

    def hablar(self, nombre):
        n = self.npc(nombre)
        if not n:
            return None
        self.c.mandar({'t': 'hablar', 'id': n['id']})
        return self.c.esperar('dialogo', timeout=6)

    def elegir(self, dlg, texto):
        op = next((o for o in dlg['opciones'] if texto.lower() in o['texto'].lower()), None)
        if not op:
            return None
        self.c.mandar({'t': 'dialogo', 'npc': dlg['npc'], 'opcion': op['id']})
        if op['id'] == 'cerrar':
            return None
        return self.c.esperar('dialogo', timeout=4)

    def quests(self):
        """El ultimo estado de las misiones que mando el servidor (las manda cuando cambian)."""
        fin = time.time() + 1.0
        while time.time() < fin:
            try:
                self.c.recibir(0.2)
            except Exception:
                pass
        qs = [m for m in self.c.recibidos if m.get('t') == 'quests']
        if qs:
            self.ultima_q = qs[-1]
            self.c.recibidos = [m for m in self.c.recibidos if m.get('t') != 'quests']
        return getattr(self, 'ultima_q', {'lista': []})

    def limpiar(self, tipo):
        try:
            while True:
                self.c.recibir(0.15)
        except Exception:
            pass
        self.c.recibidos = [m for m in self.c.recibidos if m.get('t') != tipo]

    def estado_bolsa(self):
        self.limpiar('bolsa')
        self.chat('/item 1101 0')
        return self.c.esperar('bolsa', timeout=4)


def cuantos(bolsa, item):
    return sum((x or {}).get('cant', 1) for x in bolsa['bolsa'] if x and x.get('id') == item)


def main():
    datos = pathlib.Path(tempfile.mkdtemp())
    puerto = 18171
    env = dict(os.environ, REMAO_MUNDO='propio', MAO_DATOS=str(datos), MAO_PUERTO=str(puerto), MAO_DEBUG='1',
               PYTHONDONTWRITEBYTECODE='1')
    env.pop('MAO_CONTENIDO', None)
    srv = subprocess.Popen([sys.executable, str(RAIZ / 'game' / 'server' / 'main.py')], env=env,
                           stdout=open(datos / 'srv.log', 'w'), stderr=subprocess.STDOUT)
    try:
        for _ in range(60):
            try:
                Cliente(puerto=puerto).s.close()
                break
            except OSError:
                time.sleep(0.5)
        c = Cliente(puerto=puerto)
        J = Jugador(c)
        c.mandar({'t': 'entrar', 'usuario': 'propio', 'clave': 'clave123', 'crear': True})
        c.esperar('login')
        m = c.esperar('personajes')
        ok(sorted(int(k) for k in m.get('clases', {})) == [0, 1, 2, 3, 4, 13, 16], 'las seis clases del mundo propio')
        # un personaje de cada clase (tres por cuenta): todos entran a Brightwater con su equipo inicial
        for k, (clase, g) in enumerate(((1, 'b'), (3, 'g'), (16, 'b'))):
            c.mandar({'t': 'crear_pj', 'nombre': f'Prueba{k}', 'genero': g, 'pelo': k, 'color_pelo': k, 'piel': 1, 'clase': clase})
            m = c.esperar('personajes', cond=lambda m, k=k: len(m['lista']) == k + 1)
        ok(len(m['lista']) == 3, 'tres personajes creados')
        c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
        mapa = J.entrar_mapa()
        ok(mapa['id'] == 1 and mapa['nombre'] == 'Brightwater', 'entra a Brightwater')
        nombres = {e.get('nombre') for e in J.ents.values()}
        ok({'Elder Maren', 'Captain Rook', 'Tilda', 'Borin the Smith', 'Sage Ilsa', 'Pip'} <= nombres, 'los NPC del pueblo')
        ok(any(p['destino'] == 2 for p in mapa['portales']), 'la salida al Whisperwood')

        # --- mision 1 y 2
        d = J.hablar('Elder Maren')
        ok(d and 'Brightwater' in d['texto'], 'Elder Maren saluda')
        d = J.elegir(d, 'How can I help')
        ok(d and 'Captain Rook' in d['texto'], 'Maren manda a ver a Rook')
        q = J.quests()
        ok(any(x['id'] == 1 for x in q['lista']), 'mision 1 en curso')
        J.ir(1, 64, 32)
        d = J.hablar('Captain Rook')
        ok(d and 'Maren sent you' in d['texto'], 'Rook recibe al jugador')
        d = J.elegir(d, 'Next')
        ok(d and 'Moss Slime' in d['texto'], 'Rook ofrece Slime Trouble')
        d = J.elegir(d, 'Consider it done')
        q = J.quests()
        ok(any(x['id'] == 2 for x in q['lista']), 'mision 2 en curso')
        J.chat('/muerte 1 8')
        q = J.quests()
        q2 = next((x for x in q['lista'] if x['id'] == 2), None)
        ok(q2 and q2['pasos'][1]['actual'], 'ocho Moss Slime: la mision pasa a "volver con Rook"')
        b0 = J.estado_bolsa()
        d = J.hablar('Captain Rook')
        ok(d and 'Nice work' in d['texto'], 'Rook entrega la mision 2')
        b1 = J.estado_bolsa()
        ok(cuantos(b1, 1121) >= cuantos(b0, 1121) + 4, 'premio de la mision 2 (Trail Bread)')

        # --- pelea en el Whisperwood
        J.ir(2, 16, 36)
        slimes = [e for e in J.ents.values() if e.get('nombre') == 'Moss Slime']
        ok(len(slimes) >= 4, f'hay Moss Slimes en el Whisperwood ({len(slimes)})')
        if slimes:
            s = slimes[0]
            c.mandar({'t': 'atacar', 'id': s['id']})
            murio = c.esperar('muere', timeout=40, cond=lambda m: m['id'] == s['id'])
            ok(murio is not None, 'el guerrero mata un Moss Slime')

        # --- tienda y pociones
        J.ir(1, 36, 37)
        d = J.hablar('Tilda')
        d2 = J.elegir(d, 'Show me your goods') if d else None
        t = c.esperar('tienda', timeout=4)
        ok(t is not None and t['id'] == 1, 'la tienda de Tilda')
        b0 = J.estado_bolsa()
        J.limpiar('aviso')
        c.mandar({'t': 'comprar', 'item': 1102, 'cant': 2})
        b1 = c.esperar('bolsa', timeout=4)
        if not ok(b1 and cuantos(b1, 1102) == cuantos(b0, 1102) + 2, 'compra dos Healing Potion'):
            print('   ', [m for m in c.recibidos if m.get('t') == 'aviso'][:3])
        J.chat('/hp 20')
        k = next(i for i, x in enumerate(b1['bolsa']) if x and x['id'] == 1102)
        c.recibidos.clear()
        c.mandar({'t': 'usar', 'k': k})
        yo = c.esperar('yo', timeout=4, cond=lambda m: m.get('hp', 0) > 20)
        ok(yo is not None, 'la pocion cura')

        # --- libro de habilidad
        J.chat('/nivel 6')
        J.chat('/oro 2000')
        J.chat('/tienda 3')
        c.esperar('tienda', timeout=4)
        J.limpiar('bolsa')
        c.mandar({'t': 'comprar', 'item': 3001, 'cant': 1})
        b = c.esperar('bolsa', timeout=4)
        k = next((i for i, x in enumerate(b['bolsa']) if x and x['id'] == 3001), None)
        ok(k is not None, 'compra Skill Book: Shield Bash')
        if k is not None:
            c.mandar({'t': 'usar', 'k': k})
            h = c.esperar('habilidades', timeout=4)
            ok(h is not None and any((x or {}).get('grupo') == 1021 and x.get('nivel') == 1 for col in h.get('columnas', {}).values()
                                     for x in (col if isinstance(col, list) else [])) or b'Shield Bash' in str(h).encode(),
               'aprende Shield Bash')

        # --- la mascota
        J.ir(1, 55, 42)
        d = J.hablar('Pip')
        d = J.elegir(d, 'Sure') if d else None
        J.chat('/item 2005 5')
        d = J.hablar('Pip')
        ok(d and 'glowing' in d['texto'], 'Pip recibe el Glimmer Dust')
        b = J.estado_bolsa()
        ok(cuantos(b, 3101) == 1, 'Mosskit Egg en la mochila')

        # --- el huevo: sale la mascota
        b = J.estado_bolsa()
        k = next((i for i, x in enumerate(b['bolsa']) if x and x['id'] == 3101), None)
        if k is not None:
            J.limpiar('mascotas')
            c.mandar({'t': 'usar', 'k': k})
            mm = c.esperar('mascotas', timeout=4)
            ok(mm is not None and len(mm.get('lista') or []) >= 1, 'el Mosskit Egg da la mascota')

        # --- una habilidad contra un monstruo (Cleave, la de la clase)
        J.ir(2, 18, 54)
        slimes = [e for e in J.ents.values() if e.get('nombre') == 'Moss Slime']
        if slimes:
            J.limpiar('golpe')
            c.mandar({'t': 'lanzar', 'grupo': 1001, 'id': slimes[0]['id']})
            g = c.esperar('golpe', timeout=8) or c.esperar('hechizo', timeout=2)
            ok(g is not None, 'Cleave pega')

        # --- caminando sobre la salida se cambia de mapa (portal de Brightwater al Whisperwood)
        J.ir(1, 79, 32)
        c.mandar({'t': 'mover', 'ruta': [[80, 32], [81, 32], [82, 32]]})
        m = J.entrar_mapa(timeout=15)
        ok(m['id'] == 2, 'la salida del este lleva al Whisperwood')

        # --- la carta para Doran (mision 7, pide la 6 terminada)
        J.chat('/muerte 6 8')
        J.chat('/nivel 8')
        J.ir(1, 40, 28)
        J.quests()
        q = J.quests()
        d = J.hablar('Elder Maren')
        ok(d is not None, 'Elder Maren habla despues')
        # la 6 no esta terminada: Maren no ofrece la carta todavia
        ok(d and 'letter' not in d['texto'], 'sin la mision 6 no hay carta')

        # --- Wolves at the Edge (6): el premio depende de la clase (el set del guerrero)
        J.ir(2, 58, 46)
        d = J.hablar('Scout Lyra')
        d = J.elegir(d, "I'm ready") if d else None
        J.chat('/muerte 6 8')
        J.chat('/muerte 7 1')
        J.quests()
        d = J.hablar('Scout Lyra')
        ok(d and 'You actually did it' in d['texto'], 'Lyra entrega Wolves at the Edge')
        b = J.estado_bolsa()
        ok(cuantos(b, 1321) == 1 and cuantos(b, 1331) == 1, 'el set Vanguard (guerrero) de premio')
        J.ir(1, 40, 28)
        d = J.hablar('Elder Maren')
        ok(d and 'letter' in d['texto'], 'con la 6 hecha, Maren ofrece llevar la carta')

        # --- la cripta y el jefe
        m = J.ir(4, 36, 16)
        ok(m['nombre'] == 'Sunken Crypt', 'entra a la Sunken Crypt')
        ok(any(e.get('nombre') == 'The Hollow King' for e in J.ents.values()), 'The Hollow King en su sala')
        ok(J.npc('Crypt Warden') is not None, 'el Crypt Warden')
        rey = next((e for e in J.ents.values() if e.get('nombre') == 'The Hollow King'), None)
        if rey:
            J.limpiar('suelo')
            J.chat(f"/matar {rey['id']}")
            caido = c.esperar('muere', timeout=6, cond=lambda m: m['id'] == rey['id'])
            ok(caido is not None, 'The Hollow King cae')
        # --- logros y emotes
        J.limpiar('logros')
        c.mandar({'t': 'logros'})
        lg = c.esperar('logros', timeout=6)
        ok(lg is not None and len(lg.get('catalogo') or []) == 25, 'los 25 logros del mundo propio')
        if lg:
            ok(lg['prog'].get('6') == 100 or lg['prog'].get(6) == 100, 'logro A Fresh Start (lo da el dialogo de Rook)')
            ok(lg['prog'].get('7') == 100 or lg['prog'].get(7) == 100, 'logro Guardian of the Wood (Wolves at the Edge)')
        J.limpiar('emote')
        c.mandar({'t': 'emote', 'e': 2})
        em = c.esperar('emote', timeout=4)
        ok(em is not None and em.get('n') == 14 and em.get('sonido') == 19, 'el emote Love sobre la cabeza, con su sonido')
        import json
        import urllib.request
        for ruta in ('/api/emot/em014_1.png', '/api/ui/icono/4014/normal.png', '/api/ui/icono/60034/normal.png',
                     '/api/sonido/b019.wav', '/api/sonido/g019.wav'):
            try:
                cod = urllib.request.urlopen(f'http://127.0.0.1:{puerto}{ruta}').status
            except Exception as e:
                cod = getattr(e, 'code', e)
            ok(cod == 200, f'{ruta} existe')
        # todos los mapas tienen info, suelo y paso del tamano del mapa
        for mid in (1, 2, 3, 4):
            info = json.loads(urllib.request.urlopen(f'http://127.0.0.1:{puerto}/api/mapa/{mid}.json').read())
            suelo = urllib.request.urlopen(f'http://127.0.0.1:{puerto}/api/mapa/{mid}/suelo.bin').read()
            paso = urllib.request.urlopen(f'http://127.0.0.1:{puerto}/api/mapa/{mid}/paso.bin').read()
            ok(len(suelo) == info['ancho'] * info['alto'] * 2 and len(paso) == info['ancho'] * info['alto'],
               f"mapa {mid} {info['nombre']}: suelo y paso")
        log = (datos / 'srv.log').read_text()
        ok('Traceback' not in log, 'el servidor no tuvo errores')
        if 'Traceback' in log:
            print(log[log.index('Traceback') - 200:][:3000])
    finally:
        srv.terminate()
    print(f'FALLOS: {fallos}')


if __name__ == '__main__':
    main()
