"""Objetos y sistemas avanzados de mascota (mascotas.py, notas_mascotas2.md): la gema de EXP (使用公式 6: d2 % extra hasta
d1, sacarla llena con el comando 3, usarla en uno mismo 58800), la esencia (28) y su buff de digestion, el digestivo (29),
la sopa de potencial (33), el cristal de vida (49), la fusion de dos mascotas (57703: 融合* en las stats, tope por
rareza), la mantequilla (34) y Pet Breeding (公式 32, 對象 只有寵物).

    python3 game/tests/prueba_mascotas2.py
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
    puerto = 18121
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

        a, _ = entrar('domados', 'Criador')
        a.drenar(1.0)

        def paso(msg, s=0.6):
            a.recibidos.clear()
            a.mandar(msg)
            a.drenar(s)
            r = {}
            for x in a.recibidos:
                r.setdefault(x['t'], []).append(x)
            if r.get('bolsa'):
                ult['bolsa'] = r['bolsa'][-1]
            if r.get('mascotas'):
                ult['mascotas'] = r['mascotas'][-1]
            return r
        ult = {}
        avisos = lambda r: [x['texto'] for x in r.get('aviso', [])]
        gm = lambda t, s=0.6: paso({'t': 'chat', 'texto': t, 'canal': 'general'}, s)
        donde = lambda i, extra=lambda x: True: next((k for k, x in enumerate(ult['bolsa']['bolsa']) if x and x['id'] == i and extra(x)), None)
        lista = lambda: ult.get('mascotas', {}).get('lista', [])
        gm('/nivel 60')
        gm('/oro 1000000')
        gm('/item 2963 1')
        gm('/item 2963 1')
        k1 = donde(2963)
        r = paso({'t': 'mascota_sacar', 'k': k1, 'pos': 7}, 0.8)
        uid = lista()[0]['uid']
        # --- gema de EXP 7066 (Experience Drops: d1 50 000, d2 100 %)
        gm('/item 7066 1')
        r = paso({'t': 'usar', 'k': donde(7066), 'mascota': uid}, 0.8)
        g = lista()[0].get('gema')
        ok(g and g['cap'] == 50000 and g['pct'] == 100 and g['exp'] == 0 and donde(7066) is None, f'equipa la gema (42023): {g} {avisos(r)}')
        gm('/item 7066 1')
        r = paso({'t': 'usar', 'k': donde(7066), 'mascota': uid})
        ok(any('already in use' in t for t in avisos(r)), '944: ya tiene gema')
        r = paso({'t': 'mascota', 'uid': uid, 'cmd': 3})
        ok(any('once the gem is full' in t for t in avisos(r)), '945: no se saca hasta que este llena')
        gm('/mexp 30000', 0.8)
        g = lista()[0]['gema']
        ok(g['exp'] == 30000, f"guarda el 100 % extra: {g['exp']}")
        gm('/mexp 30000', 0.8)
        ok(lista()[0]['gema']['exp'] == 50000, 'hasta el tope d1 (50 000)')
        ini0 = lista()[0]['ini']
        r = paso({'t': 'mascota', 'uid': uid, 'cmd': 3}, 0.8)
        kg = donde(7066, lambda x: x.get('gexp') == 50000)
        ok(kg is not None and not lista()[0].get('gema') and lista()[0]['ini'] == ini0 - 10, f'sale con 50 000 guardados, intimidad -10 ({ini0} -> {lista()[0]["ini"]})')
        ok(ult['bolsa']['bolsa'][kg].get('exp_propia'), 'la gema llena se usa en una mascota o en uno mismo')
        exp0 = None
        r = paso({'t': 'usar', 'k': kg, 'para': 'pj'}, 0.8)
        ok(any('Gained 50,000 EXP' in t for t in avisos(r)), f'58800 "Role": 50 000 de EXP al personaje {avisos(r)}')
        # --- esencia 6852 (d1 40, d2 9 %) con el buff de digestion 4961 (la gema tambien lo pone)
        gm('/item 6852 2')
        r = paso({'t': 'usar', 'k': donde(6852), 'para': 'hab'}, 0.6)
        ok(any('digesting' in t for t in avisos(r)), 'con el buff de digestion de la gema no se toma otra')
        gm('/item 3079 2')
        r = paso({'t': 'usar', 'k': donde(3079), 'mascota': uid}, 0.6)
        ok(any('digested' in t for t in avisos(r)), f'el digestivo (29) lo saca {avisos(r)}')
        r = paso({'t': 'usar', 'k': donde(6852), 'para': 'hab'}, 0.8)
        ok(any('skill experience' in t for t in avisos(r)), f'esencia a las habilidades {avisos(r)}')
        r = paso({'t': 'usar', 'k': donde(6852), 'para': 'pj'}, 0.6)
        ok(any('digesting' in t for t in avisos(r)), 'otra vez digiriendo')
        r = paso({'t': 'usar', 'k': donde(3079), 'mascota': uid}, 0.6)
        r = paso({'t': 'usar', 'k': donde(6852), 'para': 'pj'}, 0.8)
        ok(any('Gained' in t for t in avisos(r)), 'despues del digestivo, si')
        # --- sopa 3541 (+5 / -3)
        pot0 = lista()[0]['pot']
        gm('/item 3541 1')
        r = paso({'t': 'usar', 'k': donde(3541), 'mascota': uid}, 0.6)
        ok(lista()[0]['pot'] - pot0 in (5, -3) or (pot0 < 3 and lista()[0]['pot'] == 0), f"sopa: potencial {pot0} -> {lista()[0]['pot']} {avisos(r)}")
        # --- cristal de vida 10667 (200 cargas, 4950)
        gm('/mhp 1') if False else None
        gm('/item 10667 1')
        kc = donde(10667)
        r = paso({'t': 'usar', 'k': kc, 'mascota': uid}, 0.6)
        ok(any('recover' in t for t in avisos(r)) and ult['bolsa']['bolsa'][kc].get('cargas') == 199, f"cristal: cura a las sacadas, 199 cargas {avisos(r)}")
        # --- fusion: la sacada no (2788); guardadas, la segunda se absorbe
        gm('/item 2963 1')
        k2 = [k for k, x in enumerate(ult['bolsa']['bolsa']) if x and x['id'] == 2963 and k != k1][0]
        r = paso({'t': 'descomp', 'accion': 'poner_f', 'k': k1, 'casilla': 'prin'})
        ok(any('put away' in t for t in avisos(r)), '2788: hay que guardarla')
        paso({'t': 'mascota', 'uid': 0, 'cmd': 7}, 0.6)
        hp0 = None
        paso({'t': 'descomp', 'accion': 'poner_f', 'k': k1, 'casilla': 'prin'})
        paso({'t': 'descomp', 'accion': 'poner_f', 'k': k2, 'casilla': 'sec'})
        gm('/item 7098 1')
        paso({'t': 'descomp', 'accion': 'poner_f', 'k': donde(7098), 'casilla': 'cat'})
        r = paso({'t': 'descomp', 'accion': 'fundir'}, 0.8)
        fu = (r.get('fusion') or [{}])[-1]
        pm = (fu.get('prod') or {}).get('mascota') or {}
        ok(pm.get('fus') == 1 and pm.get('fus_max') == 3 and not fu.get('sec') and not fu.get('cat'), f'fusion: 1/3, la secundaria y el jugo se van {pm.get("fus")} {avisos(r)}')
        r = paso({'t': 'descomp', 'accion': 'sacar_f', 'casilla': 'prod'}, 0.6)
        kp = next(k for k, x in enumerate(ult['bolsa']['bolsa']) if x and x.get('mascota') and x['mascota'].get('fus'))
        r = paso({'t': 'mascota_sacar', 'k': kp, 'pos': 7}, 0.8)
        st = lista()[0]['stats']
        ok(st['alma'] >= 25, f"suma los 融合* de la secundaria (心靈抵抗 +25): alma {st['alma']}")
        # --- evolucion de secundaria (10962, 使用公式 50, tope 頂階V): el menu de 3637 y sube una etapa (3636)
        gm('/item 10962 1')
        r = paso({'t': 'evo_sec', 'k': donde(10962), 'destino': {'cont': 'bolsa', 'k': kp}})
        ev = (r.get('evo_sec') or [{}])[-1]
        ok(ev.get('lista') and ev['lista'][0]['ok'] and ev['lista'][0]['a'] == 'Elf', f"3637: Goblin eggs -> Elf {ev.get('lista')}")
        r = paso({'t': 'evo_sec', 'k': donde(10962), 'destino': {'cont': 'bolsa', 'k': kp}, 'i': 0}, 0.8)
        ok(any('evolved from' in t for t in avisos(r)) and donde(10962) is None, f'3636 y se gasta {avisos(r)}')
        # --- mantequilla 7097
        gm('/item 7097 1')
        r = paso({'t': 'manteca_lista', 'k': donde(7097), 'destino': {'cont': 'bolsa', 'k': kp}})
        ml = (r.get('manteca') or [{}])[-1]
        ok(len(ml.get('lista', [])) == 1, f'59410 lista la secundaria {ml}')
        r = paso({'t': 'manteca', 'k': donde(7097), 'destino': {'cont': 'bolsa', 'k': kp}, 'i': 0}, 0.8)
        ok(lista()[0]['fus'] == 0 and donde(7097) is None, 'la mantequilla la saca y se gasta')
        # --- Pet Breeding I (151, 公式 32)
        r = gm('/hab 151', 0.8)
        def buscar(o, f):
            if isinstance(o, dict):
                if f(o):
                    return o
                o = list(o.values())
            if isinstance(o, list):
                for v in o:
                    x = buscar(v, f)
                    if x is not None:
                        return x
            return None
        gh = buscar(r.get('habilidades'), lambda d: d.get('hz') == 151 and 'grupo' in d)
        ok(gh is not None, f'aprende Pet Breeding I {avisos(r)}')
        gm('/hp 999999 999999')
        st0 = None
        r = paso({'t': 'lanzar', 'grupo': gh['grupo'], 'id': lista()[0]['id']}, 2.5)
        ok(buscar(list(r.values()), lambda d: d.get('hz') == 151 and ('hasta' in d or 'fin' in d or 'ms' in d or 'restan' in d)) is not None
           or any('151' in str(x) for x in r.get('yo', [])), f"Pet Breeding: el buff en el dueño {avisos(r)} {sorted(r)}")
        # --- formacion: Destroy (10744 -> 1), magic1 13018 sobre la mascota mientras esta activa
        gm('/item 10744 1')
        r = paso({'t': 'usar', 'k': donde(10744)}, 0.6)
        fv = (r.get('formacion') or [{}])[-1]
        ok(any(x['id'] == 1 for x in fv.get('aprendidas', [])), f'aprende la formacion Destroy {avisos(r)}')
        r = paso({'t': 'formacion', 'poner': 1}, 0.8)
        fv = (r.get('formacion') or [{}])[-1]
        ok(fv.get('activa') == 1 and fv.get('estado') == 0 and fv['exige'].get('1') == 2, f"activa; con una mascota queda incompleta (estado 0) {fv.get('exige')}")
        ef = [x for x in r.get('efectos', []) if x['id'] == lista()[0]['id']]
        ok(ef and any(e['hz'] == 13018 for e in ef[-1]['lista']), 'magic1 13018 "Pet Formation: Destruction" sobre la mascota')
        r = paso({'t': 'formacion', 'pos': 7, 'bit': 4}, 0.6)
        ok((r.get('formacion') or [{}])[-1]['tipos'].get('7') == 4, 'el tipo de la casilla 7 pasa a Defensive (61524)')
        r = paso({'t': 'formacion', 'poner': 0}, 0.6)
        ef = [x for x in r.get('efectos', []) if x['id'] == lista()[0]['id']]
        ok(ef and not any(e['hz'] in (13018, 13019) for e in ef[-1]['lista']), 'sin formacion se va')
        # --- reencarnacion: la forma 3027 (頂階V段, 精英), nivel 150, potencial 100
        paso({'t': 'mascota', 'uid': 0, 'cmd': 7}, 0.6)
        gm('/mforma 3027 150 100')
        kr = next(k for k, x in enumerate(ult['bolsa']['bolsa']) if x and x.get('mascota'))
        gm('/nivel 160')
        r = paso({'t': 'mascota_sacar', 'k': kr, 'pos': 7}, 0.8)
        ur = lista()[0]['uid']
        gm('/item 17195 1')
        r = paso({'t': 'usar', 'k': donde(17195), 'mascota': ur}, 0.8)
        ok(any('begins reincarnation' in t for t in avisos(r)) and not lista(), f'la jalea la pone en reencarnacion y la guarda {avisos(r)}')
        r = paso({'t': 'mascota_sacar', 'k': kr, 'pos': 7})
        ok(any('reincarnat' in t.lower() for t in avisos(r)), f'2304: no se saca {avisos(r)}')
        r = paso({'t': 'usar', 'k': kr}, 0.6)
        rv = (r.get('renacer') or [{}])[-1]
        ok(rv.get('energia') == 0 and rv.get('k') == kr, 'clic derecho abre 68102 con energia 0')
        gm('/item 17940 10')
        for _ in range(10):
            r = paso({'t': 'renacer', 'k': kr, 'pocion': 17940}, 0.3)
        rv = (r.get('renacer') or [{}])[-1]
        ok(rv.get('energia') == 100, f"10 pociones de +10 al 100 % (escalon <= 100): {rv.get('energia')}")
        r = paso({'t': 'renacer', 'k': kr, 'reencarnar': True}, 0.8)
        mm = ult['bolsa']['bolsa'][kr]['mascota']
        ok(mm['renac'] == 1 and mm['nivel'] == 10 and not mm['renac_en'], f"reencarna: 1/10, nivel 10 (guia oficial) {avisos(r)}")
        # --- secretos: 18011 (601) se aprende y va en la casilla 0 (abierta con 1 reencarnacion)
        r = paso({'t': 'mascota_sacar', 'k': kr, 'pos': 7}, 0.8)
        ur = lista()[0]['uid']
        gm('/item 18011 1')
        r = paso({'t': 'usar', 'k': donde(18011), 'mascota': ur}, 0.8)
        sv = (r.get('secretos') or [{}])[-1]
        ok(any(x['hz'] == 601 for x in sv.get('lista', [])), f'aprende el secreto 601 {avisos(r)}')
        r = paso({'t': 'secreto', 'uid': ur, 'casilla': 1, 'hz': 601})
        ok(any('not been unlocked' in t for t in avisos(r)), '3858: la casilla 1 todavia no')
        r = paso({'t': 'secreto', 'uid': ur, 'casilla': 0, 'hz': 601})
        sv = (r.get('secretos') or [{}])[-1]
        ok(sv.get('casillas') and sv['casillas'][0] and sv['casillas'][0]['hz'] == 601, 'puesto en la casilla 0')
        # --- crianza: huevo 40071 (energia 1), una mascota guardada (培育點數 8)
        paso({'t': 'mascota', 'uid': 0, 'cmd': 7}, 0.6)
        gm('/regla crianza_seg_por_punto 0')
        gm('/item 40071 1')
        gm('/item 2963 1')
        kh = donde(40071)
        km = next(k for k, x in enumerate(ult['bolsa']['bolsa']) if x and x['id'] == 2963 and not x.get('mascota'))
        r = paso({'t': 'usar', 'k': kh}, 0.6)
        cv = (r.get('crianza') or [{}])[-1]
        ok(cv.get('necesita') == 1 and cv.get('posibles'), f'el huevo abre 61646 {cv}')
        r = paso({'t': 'crianza', 'huevo': kh, 'mascota': km}, 0.6)
        ok(ult['bolsa']['bolsa'][km] is None, 'la mascota invertida se va')
        time.sleep(1.2)
        r = paso({'t': 'crianza', 'huevo': kh}, 0.6)
        cv = (r.get('crianza') or [{}])[-1]
        ok(cv.get('energia', 0) > 0, f"termina la conversion y suma la energia: {cv.get('energia')}")
        r = paso({'t': 'crianza', 'huevo': kh, 'despertar': True}, 0.8)
        ok(any('wakes up' in t for t in avisos(r)) and donde(40071) is None, f'despierta la bestia y el huevo se va {avisos(r)}')
        a.s.close()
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
