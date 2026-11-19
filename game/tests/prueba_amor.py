"""El diario de amor y la boda (amor.py): invitar (solo sexo opuesto, 3039), aceptar (59821), el favor con el amante en el
equipo (h), subir de nivel con el objeto (4982) y el umbral 愛情 de level.xml, el canal Lover sin casarse (1843), la boda
por la accion 58 (59850 -> 59870), el anillo 限定結婚, el canal Lover casados, romper con el conyuge no (3023) y el
divorcio con 4948.

    python3 game/tests/prueba_amor.py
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
    puerto = 18122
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

        def entrar(u, nombre, genero='g'):
            c = Cliente(puerto=puerto)
            c.mandar({'t': 'entrar', 'usuario': u, 'clave': 'clave123', 'crear': True})
            c.esperar('login')
            c.esperar('personajes')
            c.mandar({'t': 'crear_pj', 'nombre': nombre, 'genero': genero, 'pelo': 1, 'color_pelo': 0, 'piel': 0, 'clase': 1})
            m = c.esperar('personajes', cond=lambda m: m['lista'])
            c.mandar({'t': 'jugar', 'id': m['lista'][0]['id']})
            mp = c.esperar('mapa', timeout=60)
            c.esperar('bolsa')
            return c, mp

        a, _ = entrar('amoruno', 'Romeo', 'b')
        b, _ = entrar('amordos', 'Julieta', 'g')
        c3, _ = entrar('amortres', 'Rosalina', 'g')
        for x in (a, b, c3):
            x.drenar(1.0)

        def paso(cl, msg, s=0.6):
            for x in (a, b, c3):
                x.recibidos.clear()
            cl.mandar(msg)
            time.sleep(s)
            out = []
            for x in (a, b, c3):
                x.drenar(0.05)
                r = {}
                for m in x.recibidos:
                    r.setdefault(m['t'], []).append(m)
                out.append(r)
            return out
        av = lambda r: [x['texto'] for x in r.get('aviso', [])]
        gm = lambda cl, t: paso(cl, {'t': 'chat', 'texto': t, 'canal': 'general'})
        ra, rb, rc = paso(c3, {'t': 'amor', 'cod': 1, 'nombre': 'Julieta'})
        ok(any('opposite sex' in t for t in av(rc)), f'3039: solo sexo opuesto {av(rc)}')
        ra, rb, rc = paso(a, {'t': 'amor', 'cod': 1, 'nombre': 'Julieta'})
        ok(rb.get('amor_pedido') and 'invites you' in rb['amor_pedido'][-1]['texto'], 'a Julieta le llega la invitacion (2984)')
        ra, rb, rc = paso(b, {'t': 'amor', 'cod': 2})
        la = (ra.get('amor') or [{}])[-1].get('lista', [])
        ok(la and la[0]['nombre'] == 'Julieta' and la[0]['nivel'] == 1 and la[0]['umbral'] == 1000, f'en el diario de los dos: nivel 1, umbral 1000 {la}')
        jid = la[0]['id']
        ra, rb, rc = paso(a, {'t': 'amor', 'cod': 5, 'arg': jid})
        ok(any('1000' in t for t in av(ra)), f'sin favor no sube {av(ra)}')
        ra, rb, rc = paso(a, {'t': 'chat', 'texto': 'hola', 'canal': 'pareja'})
        ok(any('not married' in t for t in av(ra)), '1843: el canal Lover sin casarse')
        # el favor: en equipo y matando cerca (h: 1 por monstruo); para la prueba la regla da 1000
        gm(a, '/regla amor_pts_muerte 6000')
        gm(a, '/regla amor_tope_dia 1000000')
        paso(a, {'t': 'equipo_invitar', 'nombre': 'Julieta'})
        paso(b, {'t': 'equipo_responder', 'de': 'Romeo', 'si': True}, 0.8)
        gm(b, '/ir ' + str(0)) if False else None
        gm(a, '/monstruo 2 1 2')
        ra, rb, rc = gm(a, '/vaciar todo')
        time.sleep(1.0)
        ra, rb, rc = paso(a, {'t': 'amor', 'cod': 0})
        la = (ra.get('amor') or [{}])[-1].get('lista', [])
        ok(la and la[0]['pts'] >= 1000, f"el favor sube jugando juntos: {la and la[0]['pts']}")
        gm(a, '/item 4982 1')
        ra, rb, rc = paso(a, {'t': 'amor', 'cod': 5, 'arg': jid}, 0.8)
        la = (ra.get('amor') or [{}])[-1].get('lista', [])
        lb = (rb.get('amor') or [{}])[-1].get('lista', [])
        ok(la and la[0]['nivel'] == 2 and lb and lb[0]['nivel'] == 2, f'con 4982 sube a 2 en los dos {av(ra)}')
        # boda: el amante tiene que estar en nivel >= 4
        ra, rb, rc = gm(a, '/accion 58 0')
        ok(any('strengthened' in t for t in av(ra)), f'5899: falta favor {av(ra)}')
        for nv, obj in ((2, 4983), (3, 4984)):
            gm(a, '/monstruo 2 1 2')
            gm(a, '/vaciar todo')
            time.sleep(0.8)
            gm(a, f'/item {obj} 1')
            paso(a, {'t': 'amor', 'cod': 5, 'arg': jid}, 0.6)
        ra, rb, rc = paso(a, {'t': 'amor', 'cod': 0})
        la = (ra.get('amor') or [{}])[-1].get('lista', [])
        ok(la and la[0]['nivel'] == 4, f"nivel 4 (In love): {la and la[0]['nivel']} {la and la[0]['pts']}")
        # el grabado: el cuchillo 4990 sobre el diamante 4993 (3034 sobre otra cosa)
        def casilla(r, item):
            bol = (r.get('bolsa') or [{}])[-1].get('bolsa') or []
            return next((k for k, x in enumerate(bol) if x and x['id'] == item), None)
        gm(a, '/item 4993 1')
        gm(b, '/item 4993 1')
        gm(a, '/item 4994 1')
        gm(b, '/item 4994 1')
        ra, rb, rc = gm(a, '/item 4990 1')
        ka, kd = casilla(ra, 4990), casilla(ra, 4993)
        ok(((ra.get('bolsa') or [{}])[-1].get('bolsa') or [None] * 99)[ka].get('cursor') == 'grabar', 'el cuchillo pide el cursor de grabar')
        ra, rb, rc = paso(a, {'t': 'grabar', 'k': ka, 'destino': {'cont': 'bolsa', 'k': casilla(ra, 4994)}})
        ok(any('Unable to annotate' in t for t in av(ra)), f'3034: solo el diamante {av(ra)}')
        ra, rb, rc = paso(a, {'t': 'grabar', 'k': ka, 'destino': {'cont': 'bolsa', 'k': kd}})
        ok(ra.get('grabar_texto') and ra['grabar_texto'][-1]['max'] == 48, 'pide el texto (58851)')
        ra, rb, rc = paso(a, {'t': 'grabar', 'k': ka, 'destino': {'cont': 'bolsa', 'k': kd}, 'texto': 'Para siempre, Julieta'})
        bol = (ra.get('bolsa') or [{}])[-1].get('bolsa') or []
        ok(bol[kd] and bol[kd].get('grabado') == 'Para siempre, Julieta' and casilla(ra, 4990) is None, 'grabado; el cuchillo se gasta')
        ra, rb, rc = gm(a, '/item 4990 1')
        ra, rb, rc = paso(a, {'t': 'grabar', 'k': casilla(ra, 4990), 'destino': {'cont': 'bolsa', 'k': kd}})
        ok(any('has been noted' in t for t in av(ra)), f'3035: ya grabado {av(ra)}')
        ra, rb, rc = gm(a, '/accion 58 0')
        ok(ra.get('amor_casar') and ra['amor_casar'][-1]['lista'][0]['nombre'] == 'Julieta', 'la accion 58 abre 59850')
        ra, rb, rc = paso(a, {'t': 'amor', 'cod': 8, 'nombre': 'Julieta'})
        ok(rb.get('amor_propuesta'), 'a Julieta le llega la propuesta (59870)')
        ra, rb, rc = paso(b, {'t': 'amor', 'cod': 9}, 0.8)
        la = (ra.get('amor') or [{}])[-1]
        ok(la.get('pareja') == jid and la['lista'][0]['nivel'] == 104, f"casados: nivel 104 {la.get('pareja')}")
        ra, rb, rc = paso(a, {'t': 'chat', 'texto': 'te quiero', 'canal': 'pareja'})
        ok(any(m.get('canal') == 'pareja' and m['texto'] == 'te quiero' for m in rb.get('chat', [])), 'el canal Lover le llega a la pareja')
        ra, rb, rc = gm(b, '/item 4997 1')
        bol = (rb.get('bolsa') or [{}])[-1].get('bolsa') or []
        an = bol[casilla(rb, 4997)] or {}
        ok(an.get('grabado') == 'Para siempre, Julieta' and an.get('grabado_de') == 'Romeo', f"el anillo de Julieta lleva lo que grabo Romeo {an.get('grabado')}")
        # Love Call: 4969 (6421, 2 MP + un fragmento 4992); Julieta acepta y aparece al lado de Romeo
        ra, rb, rc = gm(c3, '/item 4969 1')
        ra, rb, rc = paso(c3, {'t': 'usar', 'k': casilla(rc, 4969)})
        ok(any('not married' in t for t in av(rc)), f'sin casarse no {av(rc)}')
        ra, rb, rc = gm(a, '/item 4969 1')
        kl = casilla(ra, 4969)
        ra, rb, rc = paso(a, {'t': 'usar', 'k': kl})
        ok(any('Diamond Fragments' in t for t in av(ra)), f'sin fragmento no {av(ra)}')
        gm(a, '/item 4992 2')
        gm(b, '/ir 5')
        time.sleep(1.0)
        ra, rb, rc = paso(a, {'t': 'usar', 'k': kl}, 1.8)
        ok(rb.get('amor_llamada') and 'Romeo' in rb['amor_llamada'][-1]['texto'], f"a Julieta le llega 948 {av(ra)}")
        ok(casilla(ra, 4969) == kl and (((ra.get('bolsa') or [{}])[-1].get('bolsa') or [None] * 99)[casilla(ra, 4992)] or {}).get('cant') == 1, 'gasta un fragmento, el objeto queda (使用不扣)')
        ra, rb, rc = paso(b, {'t': 'amor', 'cod': 24, 'arg': 1}, 2.0)
        ok(rb.get('mapa'), f'Julieta viaja a donde esta Romeo {av(rb)}')
        ra, rb, rc = paso(a, {'t': 'amor', 'cod': 6, 'arg': jid})
        ok(any('cannot directly say goodbye' in t for t in av(ra)), '3023: con el conyuge no se rompe')
        gm(a, '/item 4948 1')
        ra, rb, rc = gm(a, '/accion 58 2')
        la = (ra.get('amor') or [{}])[-1]
        lb = (rb.get('amor') or [{}])[-1]
        ok(not la.get('pareja') and not la.get('lista') and not lb.get('lista'), f'divorcio con 4948: se va de los dos diarios {av(ra)}')
        for x in (a, b, c3):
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
