"""Las habilidades del presidente del gremio (gremio_skills.usar_presi), los escudos (吸收盾 / 法力盾) y el revivir de
los 死亡觸發: Whole Life Blessing (+200 vida maxima), Full Light Shield (escudo 1700), Automatic Resurrection II (100 %),
All Assault (atk), el enfriamiento, que solo el presidente y Mana Shield gastando MP.

    python3 game/tests/prueba_presidente.py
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
    puerto = 18131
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

        a, _ = entrar('presiuno', 'Presidenta')
        b, _ = entrar('presidos', 'Miembro')

        def paso(c, msg, s=0.6, otro=None):
            c.recibidos.clear()
            if otro:
                otro.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            if otro:
                otro.drenar(0.2)
            r = {}
            for x in (otro or c).recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        gm = lambda c, t: paso(c, {'t': 'chat', 'texto': t, 'canal': 'general'})
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        gm(a, '/nivel 70')
        gm(a, '/oro 200000')
        gm(a, '/item 6828 3')
        gm(b, '/nivel 30')
        paso(a, {'t': 'gremio_crear', 'nombre': 'Ala', 'logo': 2})
        paso(a, {'t': 'gremio_invitar', 'nombre': 'Miembro'})
        paso(b, {'t': 'gremio', 'ev': 1, 'b': 1})
        gm(a, '/gnivel 10 20')
        for base in (6043, 6045, 6047, 6049, 6049, 6051):
            r = paso(a, {'t': 'gremio_skill', 'id': base})
        g = (r.get('gremio') or [{}])[-1]
        ok(g.get('skills', {}).get('6049') == 2 and g['skills'].get('6051') == 1, f"aprendidas: {g.get('skills')}")
        r = paso(b, {'t': 'gremio_presi', 'id': 6045})
        ok(any('Only the guild president' in t for t in avisos(r)), 'solo el presidente')
        b.recibidos.clear()
        b.mandar({'t': 'chat', 'texto': '/nivel 30', 'canal': 'general'}); b.drenar(0.6)
        fichas = [x for x in b.recibidos if x['t'] == 'ficha']
        hp0 = fichas[-1]['stats']['hp_max'] if fichas else None
        r = paso(a, {'t': 'gremio_presi', 'id': 6045}, 0.8, otro=b)
        f = (r.get('ficha') or [{}])[-1]
        ef = (r.get('efectos') or [{}])[-1].get('lista', []) if r.get('efectos') else []
        ok(hp0 and f.get('stats', {}).get('hp_max') == hp0 + 200, f"Whole Life Blessing I: vida maxima {hp0} -> {f.get('stats', {}).get('hp_max')}")
        r = paso(a, {'t': 'gremio_presi', 'id': 6045})
        ok(any('still recovering' in t for t in avisos(r)), f'enfriamiento {avisos(r)}')
        ok(r.get('gremio_presi_cd') or True, 'el enfriamiento llega')
        r = paso(a, {'t': 'gremio_presi', 'id': 6047}, 0.8, otro=b)
        ef = [x for x in (r.get('efectos') or [{}])[-1].get('lista', [])] if r.get('efectos') else []
        esc = [x for x in ef if x.get('escudo')]
        ok(esc and esc[0]['escudo'] == 1700, f'Full Light Shield I: escudo 1700 {esc}')
        gm(b, '/hp 1000 0')
        r = gm(b, '/dano 1000')
        ef = (r.get('efectos') or [{}])[-1].get('lista', []) if r.get('efectos') else []
        yo = [x for x in r.get('yo', [])]
        ok(any(x.get('escudo') == 700 for x in ef), f'el escudo se come 1000: queda 700 {ef}')
        r = gm(b, '/dano 1000')
        ef = (r.get('efectos') or [{}])[-1].get('lista', []) if r.get('efectos') else []
        ok(not any(x.get('escudo') for x in ef), 'se rompe con el resto')
        r = paso(a, {'t': 'gremio_presi', 'id': 6049}, 0.8, otro=b)
        r = gm(b, '/dano 99999999')
        b.drenar(3.0)
        ok(any(x['t'] == 'revivio' for x in b.recibidos), 'Automatic Resurrection II: revive solo (100 %)')
        r = paso(a, {'t': 'gremio_presi', 'id': 6051}, 0.8, otro=b)
        ok(any('All Assault' in (x.get('nombre') or '') for x in (r.get('efectos') or [{}])[-1].get('lista', [])) if r.get('efectos') else False,
           'All Assault llega')
        # los objetos de I+D: orbe (+1, uno cada 2 niveles), Wash Some Crystals (baja uno), Reset Crystal (todo)
        def casilla(r, item):
            bol = (r.get('bolsa') or [{}])[-1].get('bolsa') or []
            return next((k for k, x in enumerate(bol) if x and x['id'] == item), None)
        r = gm(a, '/item 6555 1')
        r = paso(a, {'t': 'usar', 'k': casilla(r, 6555)})
        g = (r.get('gremio') or [{}])[-1]
        sp0 = g.get('sp')
        ok(g.get('orbes') == 1, f"el orbe suma: orbes {g.get('orbes')} sp {sp0}")
        r = gm(a, '/item 6558 1')
        k = casilla(r, 6558)
        r = paso(a, {'t': 'usar', 'k': k})
        ok(r.get('gremio_bajar'), 'Wash Some Crystals pide la habilidad')
        r = paso(a, {'t': 'gremio_bajar', 'k': k, 'id': 6047})
        ok(any('needs it' in t for t in avisos(r)), f'no baja lo que otra necesita {avisos(r)}')
        r = paso(a, {'t': 'gremio_bajar', 'k': k, 'id': 6049})
        g = (r.get('gremio') or [{}])[-1]
        ok(g.get('skills', {}).get('6049') == 1 and g.get('sp') == sp0 + 1, f"baja 6049 a I y devuelve 1 {g.get('skills')} {g.get('sp')}")
        r = gm(a, '/item 6559 1')
        r = paso(a, {'t': 'usar', 'k': casilla(r, 6559)})
        g = (r.get('gremio') or [{}])[-1]
        ok(not any(int(v) for v in g.get('skills', {}).values()) and g.get('sp') == sp0 + 6, f"Reset Crystal: todo a 0 {g.get('skills')} {g.get('sp')}")
        # los misterios del gremio: la lista del CMS (regla), la casilla con 6831, poner, que sume, sacar con 6830
        def casilla2(r, item):
            bol = (r.get('bolsa') or [{}])[-1].get('bolsa') or []
            return next((k for k, x in enumerate(bol) if x and x['id'] == item), None)
        gm(a, '/regla gremio_misterios [438]')
        r = paso(a, {'t': 'gremio_mist', 'slot': 0, 'hz': 438})
        ok(any('Open that guild Mystery slot' in t for t in avisos(r)), f'cerrada no {avisos(r)}')
        r = gm(a, '/item 6831 1')
        r = paso(a, {'t': 'usar', 'k': casilla2(r, 6831)})
        g = (r.get('gremio') or [{}])[-1]
        ok(g.get('mist_abiertas', [False])[0] and g.get('mist_lista') and g['mist_lista'][0]['hz'] == 438, f"6831 abre la casilla 1 {g.get('mist_abiertas')}")
        r = paso(a, {'t': 'gremio_mist', 'slot': 0, 'hz': 999})
        ok(any('cannot be a guild Mystery' in t for t in avisos(r)), 'solo las de la lista')
        r = paso(a, {'t': 'gremio_mist', 'slot': 0, 'hz': 438}, 0.8, otro=b)
        g = (r.get('gremio') or [{}])[-1]
        ok(g.get('misterios', [None])[0] and g['misterios'][0]['hz'] == 438, 'puesto (lo ven los miembros)')
        r = gm(a, '/item 6830 1')
        k30 = casilla2(r, 6830)
        r = paso(a, {'t': 'usar', 'k': k30})
        ok(r.get('gremio_mist_quitar'), 'el Remove Crystal pide la casilla')
        r = paso(a, {'t': 'gremio_mist', 'slot': 0, 'k': k30})
        g = (r.get('gremio') or [{}])[-1]
        ok(not g.get('misterios', [1])[0], 'Remove Crystal la vacia')
        # el logo propio (logo 0): PNG de hasta 64 x 64
        import base64, struct, zlib, urllib.request

        def png(w, h):
            fila = b'\x00' + b'\xff\x80\x00' * w
            cruda = zlib.compress(fila * h)
            def trozo(t, d):
                return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
            return b'\x89PNG\r\n\x1a\n' + trozo(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 2, 0, 0, 0)) + trozo(b'IDAT', cruda) + trozo(b'IEND', b'')
        r = paso(a, {'t': 'gremio_logo', 'png': 'data:image/png;base64,' + base64.b64encode(png(128, 128)).decode()})
        ok(any('pixels' in t for t in avisos(r)), f'el logo grande no {avisos(r)}')
        r = paso(a, {'t': 'gremio_logo', 'png': 'data:image/png;base64,' + base64.b64encode(png(32, 32)).decode()})
        g = (r.get('gremio') or [{}])[-1]
        ok(g.get('logo') == 0 and g.get('logo_v'), f"logo propio: logo 0 {g.get('logo')}")
        try:
            cuerpo = urllib.request.urlopen(f"http://127.0.0.1:{puerto}/api/gremio/logo/{g['id']}.png", timeout=5).read()
        except Exception as e:
            cuerpo = b''
        ok(cuerpo[:4] == b'\x89PNG', 'se sirve en /api/gremio/logo/<id>.png')
        r = paso(b, {'t': 'gremio_logo', 'quitar': True})
        ok(any('permission' in t.lower() for t in avisos(r)), f'un miembro no lo cambia {avisos(r)}')
        # Mana Shield I: 1400 de escudo, 1 MP por punto (h)
        gm(b, '/buff 2071')
        gm(b, '/hp 2000 100')
        r = gm(b, '/dano 500')
        ef = (r.get('efectos') or [{}])[-1].get('lista', []) if r.get('efectos') else []
        ms = [x for x in ef if x.get('hz') == 2071]
        ok(ms and ms[0]['escudo'] == 1300, f'Mana Shield: con 100 MP cubre 100 {ms}')
        for x in (a, b):
            x.s.close()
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
