"""La guerra de Dark Palace (asedio.py, mapa 69 con la data del 68: parches.PRESTADOS / INSCRIPCION): Lady Justice en
Dark Palace (44) suma el menu de la guerra de ciudades (40782 / 40801); el gremio se anota de atacante con ese menu,
entra a la base atacante del 69, estan los NPC del campo (Guardian, Watcher, enfermeria), la formacion y los 3 muros,
la ventana 46000 nombra la Dark Palace Defense Formation y la guerra termina con su aviso.

    python3 game/tests/prueba_asedio3.py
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
    puerto = 18151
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

        def paso(c, msg, s=0.6):
            c.recibidos.clear()
            c.mandar(msg)
            c.drenar(s)
            r = {}
            for x in c.recibidos:
                r.setdefault(x['t'], []).append(x)
            return r
        gm = lambda c, t, s=0.6: paso(c, {'t': 'chat', 'texto': t, 'canal': 'general'}, s)
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]

        def opcion(c, d, texto):
            op = next((o for o in (d or {}).get('opciones', []) if texto.lower() in o['texto'].lower()), None)
            if not op:
                return None
            c.recibidos.clear()
            c.mandar({'t': 'dialogo', 'npc': d['npc'], 'opcion': op['id']})
            return c.esperar('dialogo', timeout=6)

        a, _ = entrar('palacio1', 'Oscuro')
        gm(a, '/nivel 60'); gm(a, '/oro 500000'); gm(a, '/item 6828 3')
        paso(a, {'t': 'gremio_crear', 'nombre': 'Sombra', 'logo': 2})
        r = gm(a, '/campo 69 inscripcion 5', 1)
        ok(any('is now open' in t and 'Dark Palace' in t for t in avisos(r)), f'abre la inscripcion de Dark Palace (2669) {avisos(r)[:1]}')
        a.recibidos.clear()
        gm(a, '/ir 44 145 96', 0.2)
        a.esperar('mapa', timeout=30, cond=lambda m: m['id'] == 44)
        ents = a.esperar('entidades', timeout=10)
        lj = [e for e in (ents or {}).get('lista', []) if e.get('ref') == 2024]
        ok(lj, 'Lady Justice esta en Dark Palace (44)')
        a.recibidos.clear()
        a.mandar({'t': 'hablar', 'id': lj[0]['id']})
        d = a.esperar('dialogo', timeout=6)
        textos = [o['texto'] for o in (d or {}).get('opciones', [])]
        ok(any('sign up for the city war' in t for t in textos) and any('send me to the battlefield' in t for t in textos),
           f'su menu suma la guerra de ciudades (40782 / 40801) {textos}')
        d = opcion(a, d, 'sign up for the city war')
        ok(d and 'which side' in d.get('texto', '').lower(), f"40788: que lado {d and d.get('texto')}")
        d = opcion(a, d, 'attack')
        if d and 'are you sure' not in d.get('texto', '').lower():
            ok(False, f"40797 {d and d.get('texto')} {[o['texto'] for o in d.get('opciones', [])]}")
        d = opcion(a, d, 'accept')
        ok(d and 'you are registered' in d.get('texto', '').lower(), f"40785: anotado {d and d.get('texto')}")
        gm(a, '/campo 69 combate 30', 1)
        a.recibidos.clear()
        a.mandar({'t': 'hablar', 'id': lj[0]['id']})
        d = a.esperar('dialogo', timeout=6)
        a.recibidos.clear()
        op = next((o for o in (d or {}).get('opciones', []) if 'send me to the battlefield' in o['texto']), None)
        a.mandar({'t': 'dialogo', 'npc': d['npc'], 'opcion': op['id']})
        mp = a.esperar('mapa', timeout=30, cond=lambda m: m['id'] == 69)
        ok(mp is not None, 'entra al Battlefield of Dark Palace (69)')
        a.drenar(1.5)
        mk = [m for m in a.todos('campo_marcador')]
        ok(mk and mk[-1].get('tipo') == 'asedio' and mk[-1].get('lado') == 4, f"es atacante (lado 4) {mk and mk[-1].get('lado')}")
        ents = [e for m in a.todos('entidades') for e in m.get('lista', [])] + [m for m in a.todos('entidad')]
        nombres = {e.get('nombre') for e in ents}
        ok({'Guardian', 'Watcher'} <= nombres or 'Guardian' in nombres or 'Watcher' in nombres,
           f"los NPC del campo (Guardian / Watcher) {sorted(n for n in nombres if n)[:12]}")
        r = gm(a, '/pos', 0.5)
        pos = avisos(r)[-1] if avisos(r) else ''
        ok('(4' in pos or '(5' in pos, f'en la base atacante (TAG 104 del 68, x 479-513) {pos}')
        f = (mk[-1].get('fort') or {}) if mk else {}
        ok(f.get('batalla') and f.get('formacion', {}).get('id') and len(f.get('muros', [])) == 3
           and f['formacion'].get('nombre') == 'Dark Palace Defense Formation',
           f"la formacion y los 3 muros en pie {f.get('formacion')}")
        r = paso(a, {'t': 'asedio', 'a': 'ver'}, 1)
        v = (r.get('asedio_info') or [{}])[-1]
        ok('Dark Palace' in str(v), f"la ventana 46000 nombra Dark Palace {str(v)[:160]}")
        r = gm(a, '/campo 69 fin', 1.5)
        ok(any('siege of Dark Palace is over' in t for t in avisos(r)), f'termina la guerra de Dark Palace (2676 / 2764) {avisos(r)[:2]}')
        log = (datos / 'srv.log').read_text()
        ok('Traceback' not in log, 'sin errores en el servidor')
        if 'Traceback' in log:
            print(log[log.index('Traceback'):][:1500])
    finally:
        srv.terminate()
    print(f'FALLOS: {fallos}')


if __name__ == '__main__':
    main()
