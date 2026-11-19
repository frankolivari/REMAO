"""Etapas (關卡): cada corrida es una copia del mapa para el jugador, con
barreras que se abren al limpiar cada zona, reloj, puntaje y la ventana de
resultados.

Lo que sale de los datos del cliente:
  - stage.xml (mapas.datos): 名稱備註 / 類型 關卡, 動態空間 是 (la copia se crea al
    entrar), 平行空間 (copias a la vez), 分配類型 隊伍或個人, 副本基本時間 (s),
    副本經驗 / 副本經驗2 / 副本金錢 / 副本掉寶1..N (el premio), 下一關1 (la etapa
    siguiente), 副本入口 + 副本入口tag (adonde se vuelve: Celestial Athens, TAG 2).
  - Las barreras son objetos del .mpc 光柱閘門-白 (server.obd 60999, columnas de luz)
    con un TAG (u16[4] >> 8 del registro: 101, 102...). Los eventos de los
    monstruos dicen, con el disparador 11 死亡(個人) y la condicion 14
    GENERATOR_ALIVE [grupo, =, 0], EVENT_ACT_CHANGE_STATICOBJ [101, 61000]: el TAG
    pasa a ser el objeto 61000 (NULLSHP, vacio) = la barrera se abre; y
    EVENT_ACT_SHOW_PIC_SP [771, 7]: el cartel 新GO ("GO!!", common.obd 771).
    El grupo del generador es su propio TAG (u16[4] >> 8: 51, 52...).
  - Con el jefe muerto (grupo 54 en Celestial Yard) el evento corre
    EVENT_ACT_SHOW_SCORE_BOARD (68): la ventana 32000 "Instance Run Results" de
    wnd06.xml (Player, Kills, Boss KOs, Deaths, Combos, Score, Rank; Rating;
    Final Rewards: Experience, Skill XP, Silver y tres objetos; Clear Time; los
    botones Castle "Return to the entrance." y Next "Go to next level").
  - El reloj de la etapa es la ventana 58700 (wnd07.xml): ocho cifras de 16x27,
    icono 52030 = shape/font/i048 (el 0) y 52040 = el ':' -> HH:MM:SS.
  - Los codigos de accion son los de eventdef.xml corridos en 3 desde el 12
    (como los que ya usabamos: 110 SETJOB, 116 OPEN_JOBEXP_STATION): 52 =
    CHANGE_STATICOBJ, 67 = SHOW_PIC_SP, 68 = SHOW_SCORE_BOARD, 70 = SHOW_PIC_SP2.
    Comprobado con los parametros: 771 es 新GO y 803 任務完成name en common.obd.

Lo que NO esta en los datos (h, en REGLAS): la cuenta del puntaje y de la nota
(S/A/B/C/D), cuanto dura un combo y que el premio no depende de la nota.
"""
import re
import time

import character as _pj
import habilidades as _hab
import items as _items

NULLSHP = 61000                     # server.obd 61000: NULLSHP, el objeto vacio
ACC_CAMBIAR_ESTATICO, ACC_CARTEL, ACC_PUNTAJE, ACC_CARTEL2 = 52, 67, 68, 70
ACC_ABRIR_ETAPA = 76                 # EVENT_ACT_SET_INSTANCE_ENTER [mapa, 0/1]

REGLAS = {
    'etapa_combo_s': 6,             # (h) matar otro antes de N s sigue el combo
    'etapa_vacia_s': 900,           # (h) una copia sin nadie se cierra a los N s (hasta entonces se vuelve a
                                    # ella; el boton Reset Instance la cierra antes: strings 2251-2253)
    'inst_entradas_max': 4,         # string 1929 "You cannot enter the same instance more than 4 times within
    'inst_entradas_h': 2,           # 2 hours!": el 4 y las 2 h son data; que cuente copias nuevas por etapa es (h)
    'etapa_pts_muerte': 10,         # (h) puntaje: por monstruo
    'etapa_pts_jefe': 100,          # (h) por jefe (los del evento que corre SHOW_SCORE_BOARD)
    'etapa_pts_combo': 5,           # (h) por cada golpe del combo mas largo
    'etapa_pts_caida': 50,          # (h) se resta por cada vez que el jugador muere
    'etapa_pts_segundo': 1,         # (h) por cada segundo que sobra del 副本基本時間
    'etapas_candado': 0,            # (h) 1 = 開啟副本開關 / 76: la etapa siguiente se abre al terminar la anterior (0: todas abiertas)
    # Dificultad (ventana 31500 New Instance: Easy / Medium / Hard, mapselect.lua PARA_MAP_CREATE_MODE
    # 0..2; string 3478 "The higher the difficulty of the dungeon, the richer the experience gained from
    # killing monsters and the treasure dropped"). Cuanto, no esta en la data (h): por dificultad
    'dif_vida': '1,1.6,2.6',        # (h) vida de los monstruos
    'dif_ataque': '1,1.25,1.6',     # (h) ataque (y ataque magico) de los monstruos
    'dif_exp': '1,1.5,2',           # (h) exp de cada monstruo y premio de la etapa
    'dif_botin': '1,1.5,2',         # (h) probabilidad de lo que tiran y del premio
}
DIFICULTADES = [(2257, 'Easy'), (2258, 'Medium'), (2259, 'Hard')]      # string.xml


def mult(c, regla, dif):
    try:
        vs = [float(x) for x in str(c.regla(regla)).split(',')]
        return vs[max(0, min(len(vs) - 1, int(dif)))]
    except (TypeError, ValueError):
        return 1.0


def nombre_dif(c, dif):
    i, defecto = DIFICULTADES[max(0, min(2, int(dif or 0)))]
    return c.texto(i, 'string') or defecto


import content as _contenido
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


TIPOS = ('關卡', 'BOSS關卡')          # stage.xml 名稱備註: las 107 etapas y las 48 de jefe (con llave)


def es_etapa(c, mid):
    """La etapa se juega en una copia propia (動態空間 是)."""
    info = c.mapa(mid) or {}
    return info.get('tipo') in TIPOS and c.datos_mapa(mid).get('動態空間') == '是'


def datos(c, mid):
    return c.datos_mapa(mid) if c.mapa(mid) else {}


def objetos_tag(c, mid):
    """[(seq, nombre, x, y, tag)] de los objetos del .mpc con TAG."""
    import json
    out = []
    for r in c.q("select seq, nombre, x, y, f from mpc_objetos where mapa=? and clase in ('otro','marca','casa')",
                 (int(mid),)):
        f = json.loads(r['f'] or '[]')
        tag = (f[4] >> 8) if len(f) > 4 else 0
        if tag:
            out.append((r['seq'], r['nombre'], r['x'], r['y'], tag))
    return out


def cambios(c, mid):
    """{tag: set(objetos)} de todas las CHANGE_STATICOBJ de los eventos del mapa."""
    ev = c.eventos(mid)
    out = {}
    for e in (ev.ev.values() if ev else ()):
        for _t, _o, _conds, accs in e['disparadores']:
            for cod, a in accs:
                if cod == ACC_CAMBIAR_ESTATICO and a:
                    out.setdefault(int(a[0]), set()).add(int(a[1]) if len(a) > 1 else 0)
    return out


def tags_cambiados(c, mid):
    """{tag: objeto} de las acciones CHANGE_STATICOBJ de los eventos del mapa."""
    ev = c.eventos(mid)
    out = {}
    if not ev:
        return out
    for e in ev.ev.values():
        for _t, _o, _conds, accs in e['disparadores']:
            for cod, a in accs:
                if cod == ACC_CAMBIAR_ESTATICO and a:
                    out[int(a[0])] = int(a[1]) if len(a) > 1 else 0
    return out


def eventos_jefe(c, mid):
    """Los eventos que terminan la etapa (corren SHOW_SCORE_BOARD): sus monstruos son los jefes."""
    ev = c.eventos(mid)
    if not ev:
        return set()
    return {eid for eid, e in ev.ev.items()
            if any(cod == ACC_PUNTAJE for _t, _o, _c, accs in e['disparadores'] for cod, _a in accs)}


def puntaje_en_dialogo(c, mid):
    """El SHOW_SCORE_BOARD en el guion de dialogos (el NPC "Copy Scored Edition", 2246, de Protoss
    battlefield / Land of dwarfs / Styx Bridge): la etapa termina cuando se le habla con el ultimo
    jefe muerto, no al caer el ultimo 王 (98 etapas, de la 54 en adelante). Solo si algun NPC
    puesto en el mapa llega a ese nodo (la 54 lo tiene suelto: sigue con el 王)."""
    def f():
        r = c.q1('select xml from guiones where mapa=?', (int(mid),))
        if not (r and re.search(r'<動作 編號="%d"' % ACC_PUNTAJE, r['xml'])):
            return False
        g = c.guion(mid)
        entradas = [(s.get('datos') or {}).get('entrada') for s in c.spawns(mid) if s['tipo'] == 'npc']
        return any(e and llega_a(g, e, (ACC_PUNTAJE,)) for e in entradas)
    return c._c(('puntaje_dlg', int(mid)), f)


def llega_a(g, nid, codigos, tope=40):
    """Si desde el nodo `nid` del guion se llega (siguiente, opciones, saltos) a una accion de `codigos`."""
    vistos, pila = {nid}, [nid]
    while pila and len(vistos) < 400:
        n = g.nodos.get(pila.pop())
        if not n:
            continue
        sig = [n.sig] + [d for _m, d in n.opciones]
        for p in n.pasos:
            if p[0] == 'hacer':
                if any(cod in codigos for cod, _a in p[1]):
                    return True
            else:
                sig.append(p[3])
        for s in sig:
            if s and s not in vistos:
                vistos.add(s)
                pila.append(s)
    return False


def _linea(a, b):
    """Las casillas de a a b sin huecos en diagonal (4-conectadas)."""
    (x0, y0), (x1, y1) = a, b
    out = [(x0, y0)]
    x, y = x0, y0
    while (x, y) != (x1, y1):
        dx, dy = (x1 > x) - (x1 < x), (y1 > y) - (y1 < y)
        if dx and dy:
            # primero en x y despues en y: no queda un paso en diagonal entre dos casillas
            out.append((x + dx, y))
            x, y = x + dx, y + dy
        else:
            x, y = x + dx, y + dy
        out.append((x, y))
    return out


def bloquea(obj):
    """Un objeto de server.obd tapa el paso si trae SP_ATTRIB_HITTEST: los 光柱閘門, las
    marcas ocultas TAG-黃2(4格) / TEST黃(1格), 大藍火, 迷霧符文... (las TAG-白/黑 y el
    地板點 60037 no). NULLSHP no es nada."""
    if not obj or int(obj) == NULLSHP:
        return False
    import assets
    o = assets.objetos_obd().get(int(obj)) or {}
    if '地板點' in (o.get('nombre') or ''):
        return False             # el piso que teletransporta (60037) trae HITTEST pero se pisa / toca
    return 'HITTEST' in (o.get('flags') or '')


def _huella(nombre, x, y):
    if '(4格)' in nombre:
        return {(x + i, y + j) for i in (0, 1) for j in (0, 1)}          # (h) 2x2
    if '(1格)' in nombre:
        return {(x, y)}
    return {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}       # (h) 3x3


def geometria(c, mid):
    """{tag: set(casillas)} de los objetos con TAG que algun evento cambia (CHANGE_STATICOBJ):
    lo que tapan cuando lo que hay en ese TAG trae HITTEST. Las columnas 光柱閘門 van de a dos
    casillas en diagonal (59,31 / 61,30 / 63,29): se tapa la linea entera entre ellas, una
    casilla mas en cada punta (h); las demas marcas tapan su huella y la linea hasta la vecina
    si esta a 3 casillas o menos (las paredes de TAG-黃2(4格) en fila) (h)."""
    def f():
        cambia = tags_cambiados(c, mid)
        try:
            import assets
            im = assets.info_mapa(int(mid))
            paso = (assets.banderas_mapa(int(mid)), im['ancho'], im['alto'])
        except Exception:
            paso = None
        por_tag = {}
        for seq, nombre, x, y, tag in objetos_tag(c, mid):
            if tag in cambia:
                por_tag.setdefault(tag, []).append((nombre, x, y))
        out = {}
        for tag, objs in por_tag.items():
            cas = set()
            col = [(x, y) for n, x, y in objs if '閘門' in n or '光柱' in n]
            otros = [(n, x, y) for n, x, y in objs if not ('閘門' in n or '光柱' in n)]
            # un mismo TAG puede ser varias compuertas separadas (Ancient Shrine, TAG 51: dos
            # puertas rojas a 50 casillas): se arma una linea por grupo de columnas vecinas (h: a 4
            # casillas o menos), no una cadena con todas
            for grupo in _racimos(col, 4):
                grupo.sort()
                if len(grupo) == 1:
                    x, y = grupo[0]
                    cas |= {(x + i, y + j) for i in (-1, 0, 1) for j in (-1, 0, 1)}
                    continue
                for a, b in zip(grupo, grupo[1:]):
                    cas.update(_linea(a, b))
                # (h) la linea sigue mas alla de las columnas de las puntas hasta la pared (hasta 7
                # casillas): con una sola casilla de mas quedaban huecos (Jungle bend, TAG 18)
                (ax, ay), (bx, by) = grupo[0], grupo[1]
                cas.update(_hasta_pared(paso, grupo[0], (ax - bx, ay - by)))
                (ax, ay), (bx, by) = grupo[-2], grupo[-1]
                cas.update(_hasta_pared(paso, grupo[-1], (bx - ax, by - ay)))
            pts = [(x, y) for _n, x, y in otros]
            for n, x, y in otros:
                cas |= _huella(n, x, y)
            for k, a in enumerate(pts):
                for b in pts[k + 1:]:
                    if max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= 3:
                        cas.update(_linea(a, b))
            out[tag] = cas
        return out
    return c._c(('geom_etapa', int(mid)), f)


def _racimos(pts, r):
    """Agrupa casillas: dos van juntas si estan a `r` casillas o menos (encadenado)."""
    resto, out = list(pts), []
    while resto:
        g, pila = [], [resto.pop()]
        while pila:
            a = pila.pop()
            g.append(a)
            cerca = [b for b in resto if max(abs(a[0] - b[0]), abs(a[1] - b[1])) <= r]
            for b in cerca:
                resto.remove(b)
            pila += cerca
        out.append(g)
    return out


MOTA = 4                     # (h) una pared de hasta 4 casillas sueltas no corta la linea de una barrera


def _hasta_pared(paso, desde, d, tope=7):
    """Las casillas desde `desde` en la direccion `d` (paso de una columna a la otra) hasta la
    primera que tapa la grilla del mapa (bit 1|2), sin pasar de `tope` casillas. Una mota de pared
    (MOTA casillas o menos, 8 vecinos) no corta: Giant tree forest (147), barrera 14: la pared de
    (291,167) son 2 casillas y el pasillo seguia abierto hasta (296,162)."""
    def tapa(q):
        if paso is None:
            return False
        grilla, w, h = paso
        return not (0 <= q[0] < w and 0 <= q[1] < h) or grilla[q[1] * w + q[0]] & 3

    def mota(q):
        vistos, pila = {q}, [q]
        while pila:
            a = pila.pop()
            for i in (-1, 0, 1):
                for k in (-1, 0, 1):
                    b = (a[0] + i, a[1] + k)
                    if b not in vistos and tapa(b):
                        vistos.add(b)
                        if len(vistos) > MOTA:
                            return False
                        pila.append(b)
        return True
    dx, dy = d
    n = max(abs(dx), abs(dy)) or 1
    out = []
    x, y = float(desde[0]), float(desde[1])
    ant = desde
    for _ in range(tope * 2):
        x, y = x + dx / n / 2, y + dy / n / 2
        q = (int(round(x)), int(round(y)))
        if q == ant:
            continue
        if tapa(q) and (not mota(q) or max(abs(q[0] - desde[0]), abs(q[1] - desde[1])) >= tope):
            break
        out += _linea(ant, q)
        ant = q
        if max(abs(q[0] - desde[0]), abs(q[1] - desde[1])) >= tope:
            break
    return out


def inicial(c, mid):
    """{tag: objeto} de lo que hay en cada TAG al empezar (el primer objeto del .mpc)."""
    out = {}
    for seq, _n, _x, _y, tag in objetos_tag(c, mid):
        out.setdefault(tag, seq)
    return out


def barreras(c, mid):
    """{tag: set(casillas)} de lo que tapa el paso al empezar: los TAG que cambian y cuyo
    objeto del .mpc trae HITTEST."""
    ini = inicial(c, mid)
    return {tag: set(cas) for tag, cas in geometria(c, mid).items() if bloquea(ini.get(tag))}


def entrada(c, mid):
    """Donde se aparece al entrar a la etapa `mid` (boton Next, /ir): el TAG del destino del
    mapa del mundo (mapselect.xml 地圖tagN) que lleva ahi o, si no hay, el TAG 2 / el punto 1.
    (座標x/yN de mapselect.xml son donde va el icono en el dibujo del mapa del mundo, no casillas.)"""
    import json
    tag = 2
    for r in c.q('select destinos from mapselect order by id'):
        for d in json.loads(r['destinos']):
            if d.get('mapa') == int(mid) and d.get('punto'):
                tag = int(d['punto'])
                break
        else:
            continue
        break
    pts = c.punto(mid, tag) or c.punto(mid, 2) or c.punto(mid, 1)
    return pts[0] if pts else (None, None)


def candados(c):
    """{etapa: [etapas que la abren]}: la que nombra el 開啟副本開關 de otra etapa (Celestial Yard
    abre Deep Into The Yard) o una accion 76 SET_INSTANCE_ENTER [etapa, 1] (Deep Into The Yard abre
    Pandora Altar al caer su jefe). Las primeras de cada camino no tienen candado."""
    def f():
        out = {}
        for r in c.q('select id from mapas'):
            mid = r['id']
            if not es_etapa(c, mid):
                continue
            sig = _n(c.datos_mapa(mid).get('開啟副本開關'))
            if sig:
                out.setdefault(sig, []).append(mid)
        for r in c.q('select distinct mapa from eventos'):
            ev = c.eventos(r['mapa'])
            for e in (ev.ev.values() if ev else ()):
                for _t, _o, _c, accs in e['disparadores']:
                    for cod, a in accs:
                        if cod == ACC_ABRIR_ETAPA and len(a) > 1 and a[1]:
                            out.setdefault(int(a[0]), []).append(r['mapa'])
        return out
    return c._c(('candados',), f)


def hay_mapa(c, mid):
    """Si el .mpc del mapa esta en este cliente (372-374 del fondo del mar no estan)."""
    def f():
        try:
            import assets
            assets.info_mapa(int(mid))
            return bool(assets.banderas_mapa(int(mid)))
        except Exception:
            return False
    return c._c(('hay_mapa', int(mid)), f)


def cerrada(c, mid, p):
    """(h) Una etapa con candado se entra una vez abierta (al terminar la que la abre, o con
    la 76). Regla etapas_candado = 0: todas abiertas."""
    if not hay_mapa(c, mid):
        return True
    if not c.regla('etapas_candado') or not es_etapa(c, mid):
        return False
    return int(mid) in candados(c) and not (p.get('instancias') or {}).get(str(int(mid)))


def ficha(c, mid, p, mundo):
    """Lo que muestra la ventana del mapa del mundo (30000 Instance) de un destino: el texto de
    stage.xml (文字檔: "Suitable level: Lv 7 - Lv 11", gente recomendada, la llave), el tiempo
    base, el premio, la llave y si ya hay una corrida propia empezada (se vuelve a esa)."""
    if not es_etapa(c, mid):
        return {'etapa': False}
    import re as _re
    d = datos(c, mid)
    texto = _re.sub(r'/c(\$[0-9a-fA-F]|\*|#[0-9a-fA-F]{6})', '', d.get('文字檔') or '').replace('\\n', '\n').strip()
    llave = _n(d.get('進入需求物品'))
    it = c.item(llave) if llave else None
    m = mundo.mapas.get(f"{int(mid)}#{p.get('id')}")
    corrida = m.etapa if m is not None and m.etapa and m.etapa.fin is None else None
    copias = []
    import equipo as _eq
    eq_id = next((e.id for e in _eq.equipos(mundo).values() if any((x.p or {}).get('id') == p.get('id') for x in e.miembros)), None)
    for cm in mundo.copias(mid):
        mia = cm.clave == f"{int(mid)}#{p.get('id')}"
        del_equipo = eq_id is not None and getattr(cm, 'equipo', None) == eq_id
        if not (mia or del_equipo or getattr(cm, 'publica', False)) or cm.etapa.fin is not None:
            continue
        copias.append({'clave': cm.clave, 'dueno': getattr(cm, 'dueno_nombre', '') or '?', 'mia': mia or del_equipo,
                       'equipo': del_equipo,
                       'dificultad': cm.etapa.dif, 'nombre_dif': nombre_dif(c, cm.etapa.dif),
                       'gente': len(cm.jugadores()), 'transcurrido': int(cm.etapa.transcurrido()),
                       'publica': bool(getattr(cm, 'publica', False))})
    copias.sort(key=lambda x: (not x['mia'], -x['gente']))
    return {'etapa': True, 'texto': texto, 'base_s': _n(d.get('副本基本時間')), 'exp': _n(d.get('副本經驗')),
            'oro': _n(d.get('副本金錢')), 'jefe': (c.mapa(mid) or {}).get('tipo') == 'BOSS關卡',
            'llave': (it or {}).get('nombre') if llave else None, 'llave_icono': (it or {}).get('icono') if llave else None,
            'tengo_llave': _items.cuantos(p, llave) if llave else 0, 'hecha': int(mid) in (p.get('etapas_hechas') or []),
            'corrida': {'dificultad': corrida.dif, 'nombre': nombre_dif(c, corrida.dif),
                        'transcurrido': int(corrida.transcurrido())} if corrida else None,
            'copias': copias, 'entradas': entradas_recientes(c, p, mid), 'entradas_max': c.regla('inst_entradas_max')}


def entradas_recientes(c, p, mid):
    """Cuantas copias nuevas de esta etapa empezo en las ultimas inst_entradas_h horas."""
    lim = time.time() - c.regla('inst_entradas_h') * 3600
    return sum(1 for t in (p.get('entradas') or {}).get(str(int(mid)), []) if t > lim)


def contar_entrada(c, p, mid):
    lim = time.time() - c.regla('inst_entradas_h') * 3600
    e = p.setdefault('entradas', {})
    e[str(int(mid))] = [t for t in e.get(str(int(mid)), []) if t > lim] + [time.time()]


def _forzados(c, mid):
    """Los generadores que algo del mapa saca: 31 GENERATE / 33 ENABLE_GENERATOR de los eventos y
    强迫產生器產生一隻怪 de los guiones (simpleai.xml) de los monstruos que salen en el mapa."""
    out = set()
    ev = c.eventos(mid)
    for e in (ev.ev.values() if ev else ()):
        for _t, _o, _c, accs in e['disparadores']:
            for cod, a in accs:
                if cod in (31, 33) and a:
                    out.add(int(a[0]))
    vistos = set()
    pila = []
    for s in c.spawns(mid):
        if s['tipo'] == 'monstruo':
            d = c.monstruo_datos(s['ref'])
            pila += [_n(d.get(k)) for k in ('SimAI', 'SimAI2', 'SimAI3') if _n(d.get(k)) > 0]
    while pila:
        i = pila.pop()
        if i in vistos or i <= 0:
            continue
        vistos.add(i)
        r = c.simpleai(i) or {}
        for k in (1, 2, 3):
            if r.get(f'動作{k}') == '強迫產生器產生一隻怪':
                out.add(_n(r.get(f'動作{k}值1')))
            elif r.get(f'動作{k}') == '變換AI':
                pila.append(_n(r.get(f'動作{k}值1')))
    return out


def jefes_huerfanos(c, mid):
    """(h) Los generadores de evento del jefe que nada del mapa saca (Wonderland: Norman, el 113,
    no tiene quien lo llame en el mapa 47). Salen cuando no queda ningun monstruo de los fijos."""
    def f():
        jefes = eventos_jefe(c, mid)
        forz = _forzados(c, mid)
        out = set()
        for s in c.spawns(mid):
            d = s.get('datos') or {}
            if s['tipo'] == 'monstruo' and d.get('por_evento') and d.get('evento') in jefes and d.get('grupo') not in forz:
                out.add(d.get('grupo'))
        return out
    return c._c(('jefes_huerfanos', int(mid)), f)


def es_disparador(e):
    """Los "trigger" (Chimerara triggers, Ruin Cave Trigger): vida 99999 justa (o AI 2 y vida
    enorme) y no 王. No se matan: llaman al jefe."""
    hp = (getattr(e, 'm', None) or {}).get('hp') or getattr(e, 'hp_max', 0)     # sin la dificultad
    ai = str((getattr(e, 'md', None) or {}).get('AI') or '')
    return not es_rey(e) and (hp == 99999 or (ai == '2' and hp >= 99999))


def es_rey(monstruo):
    return (getattr(monstruo, 'md', None) or {}).get('王') == '是'


def reyes(c, mid):
    """Los 王 de los generadores fijos de la etapa (sin los que saca un evento)."""
    out = []
    for s in c.spawns(mid):
        d = s.get('datos') or {}
        if s['tipo'] == 'monstruo' and not d.get('por_evento') and c.monstruo_datos(s['ref']).get('王') == '是':
            out.append(s)
    return out


class Corrida:
    """Una vuelta por la etapa: reloj, muertes, combo, caidas y el final."""

    def __init__(self, mapa, dueno, dificultad=0):
        self.mapa = mapa
        self.c = mapa.mundo.c
        self.d = datos(self.c, mapa.id)
        self.dif = max(0, min(2, int(dificultad or 0)))
        self.dueno = dueno                     # id del personaje (p['id'])
        self.inicio = time.monotonic()
        self.fin = None
        self.base_s = _n(self.d.get('副本基本時間'), 0)
        self.jefes_ev = eventos_jefe(self.c, mapa.id)
        self.por_dialogo = puntaje_en_dialogo(self.c, mapa.id)
        self.total = 0
        self.total_jefes = 0
        for s in self.c.spawns(mapa.id):
            dd = s.get('datos') or {}
            if s['tipo'] == 'monstruo' and not dd.get('por_evento'):
                n = max(1, s['cantidad'] or 1)
                self.total += n
                if (dd.get('evento') in self.jefes_ev if self.jefes_ev
                        else self.c.monstruo_datos(s['ref']).get('王') == '是'):
                    self.total_jefes += n
        self.huerfanos = jefes_huerfanos(self.c, mapa.id)
        self.stats = {}                        # nombre -> {muertes, jefes, caidas, combo, combo_max, ultimo}
        self.entradas = {}                     # nombre -> (x, y) donde entro (ahi revive)
        self.resultado = None

    def _st(self, nombre):
        return self.stats.setdefault(nombre, {'muertes': 0, 'jefes': 0, 'caidas': 0, 'combo': 0, 'combo_max': 0,
                                              'ultimo': 0})

    def transcurrido(self):
        return (self.fin or time.monotonic()) - self.inicio

    def vista(self, j=None):
        st = self._st(j.nombre) if j else {}
        return {'t': 'etapa', 'nombre': (self.c.mapa(self.mapa.id) or {}).get('nombre', ''), 'base_s': self.base_s,
                'transcurrido': round(self.transcurrido(), 1), 'terminada': self.fin is not None,
                'muertes': st.get('muertes', 0), 'combo': st.get('combo', 0), 'total': self.total,
                'dificultad': self.dif, 'dificultad_nombre': nombre_dif(self.c, self.dif)}

    def avisar(self, j):
        j.mandar(self.vista(j))

    def muerte(self, monstruo, j):
        """El jugador j mato a un monstruo de la etapa."""
        if self.fin is not None:
            return
        R = self.c.regla
        st = self._st(j.nombre)
        ahora = time.monotonic()
        st['muertes'] += 1
        st['combo'] = st['combo'] + 1 if ahora - st['ultimo'] <= R('etapa_combo_s') else 1
        st['combo_max'] = max(st['combo_max'], st['combo'])
        st['ultimo'] = ahora
        if self.es_jefe(monstruo):
            st['jefes'] += 1
        self.avisar(j)
        if not self.jefes_ev and not self.por_dialogo and es_rey(monstruo):
            # sin SHOW_SCORE_BOARD: se mira despues de los eventos de su muerte (abren columnas)
            self.mapa.mundo.programar(0.3, self._fin_por_jefes)
        if self.huerfanos:
            self.mapa.mundo.programar(0.5, self._despertar_huerfanos)

    def _despertar_huerfanos(self):
        if self.fin is not None or not self.huerfanos:
            return
        # los "trigger" (vida 99999, no 王) no cuentan: no se matan, llaman al jefe (Ruin Cave Trigger)
        fijos = [e for e in self.mapa.ents.values() if getattr(e, 'tipo', '') == 'monstruo' and not e.muerto
                 and not ((e.s or {}).get('datos') or {}).get('por_evento') and not ((e.s or {}).get('datos') or {}).get('suelto')
                 and not es_disparador(e)]
        if fijos:
            return
        for g in sorted(self.huerfanos):
            self.mapa.despertar_grupo(g)
        self.huerfanos = set()

    def es_jefe(self, monstruo):
        if self.jefes_ev:
            return ((monstruo.s or {}).get('datos') or {}).get('evento') in self.jefes_ev
        return es_rey(monstruo)

    def _fin_por_jefes(self):
        """(h) Las etapas sin SHOW_SCORE_BOARD (98 de las 155: de la 54 en adelante) terminan
        cuando cae el ultimo 王 (monster.xml 王 是, los de 名條OBD) que hay en la copia (antes
        tambien pedia que no quedaran columnas cerradas: The abyss of eternal night quedaba trabada
        con una zona optativa). Los 王 que solo saca un evento y no salieron no cuentan."""
        if self.fin is not None:
            return
        if any(es_rey(e) and not e.muerto for e in self.mapa.ents.values() if getattr(e, 'tipo', '') == 'monstruo'):
            return
        if self.mapa.jugadores():
            self.terminar()

    def caida(self, j):
        if self.fin is None:
            self._st(j.nombre)['caidas'] += 1

    def puntaje(self, st, t):
        R = self.c.regla
        p = (st['muertes'] * R('etapa_pts_muerte') + st['jefes'] * R('etapa_pts_jefe')
             + st['combo_max'] * R('etapa_pts_combo') - st['caidas'] * R('etapa_pts_caida'))
        if self.base_s:
            p += max(0, self.base_s - int(t)) * R('etapa_pts_segundo')
        return max(0, int(p))

    def nota(self, puntos):
        """(h) La nota contra la vuelta ideal: todo muerto, los jefes, sin caidas
        y la mitad del tiempo base de sobra."""
        R = self.c.regla
        ideal = (self.total * R('etapa_pts_muerte') + self.total_jefes * R('etapa_pts_jefe')
                 + self.base_s // 2 * R('etapa_pts_segundo')) or 1
        r = puntos / ideal
        return 'S' if r >= 0.9 else 'A' if r >= 0.75 else 'B' if r >= 0.6 else 'C' if r >= 0.4 else 'D'

    def premio(self):
        """副本經驗 / 副本經驗2 / 副本金錢 y las tablas de botin 副本掉寶1..N (serv_drop.xml:
        1308 el cofre de la etapa, 7035 "Customs clearance bag (below LV110)")."""
        d = self.d
        tablas = [_n(d.get(f'副本掉寶{k}')) for k in range(1, 7) if _n(d.get(f'副本掉寶{k}'))]
        k = mult(self.c, 'dif_exp', self.dif)
        return {'exp': int(_n(d.get('副本經驗')) * k), 'exp_hab': int(_n(d.get('副本經驗2')) * k),
                'oro': int(_n(d.get('副本金錢')) * k), 'tablas': tablas}

    def tirar(self, pr):
        """Los objetos de las tablas del premio, para un jugador."""
        out = []
        for t in pr['tablas']:
            _oro, objs = _items.tirar_botin(self.c, {'botin': t}, mult(self.c, 'dif_botin', self.dif))
            out += objs
        return out

    def terminar(self):
        """EVENT_ACT_SHOW_SCORE_BOARD: para el reloj, cuenta y paga a los que estan adentro."""
        if self.fin is not None:
            return self.resultado
        self.fin = time.monotonic()
        t = self.transcurrido()
        filas = []
        for j in self.mapa.jugadores():
            st = self._st(j.nombre)
            pts = self.puntaje(st, t)
            filas.append({'nombre': j.nombre, 'muertes': st['muertes'], 'jefes': st['jefes'], 'caidas': st['caidas'],
                          'combo': st['combo_max'], 'puntaje': pts, 'nota': self.nota(pts)})
        import territorios as _terr                # los puntos de territorio del gremio (h: el puntaje de la etapa)
        _terr.sumar(self.mapa.mundo, self.mapa.id, filas, self.mapa.jugadores())
        pr = self.premio()
        sig = _n(self.d.get('下一關1'))
        self.resultado = {'filas': filas, 'tiempo_s': int(t), 'base_s': self.base_s,
                          'premio': {k: pr[k] for k in ('exp', 'exp_hab', 'oro')},
                          'siguiente': sig if sig and self.c.mapa(sig) else 0,
                          'siguiente_nombre': (self.c.mapa(sig) or {}).get('nombre', '') if sig else '',
                          'dificultad_nombre': nombre_dif(self.c, self.dif)}
        import logros as _logros                   # 一般 / 進階 / 卓越難度副本破關 y 特殊關卡過關次數
        eid = _n(self.d.get('id')) or self.mapa.id
        for j in self.mapa.jugadores():
            _logros.evento(j.sesion, f'etapa{self.dif}', eid)
            _logros.evento(j.sesion, 'etapa', eid)
        abre = _n(self.d.get('開啟副本開關'))
        en_equipo = len(self.mapa.jugadores()) > 1
        for j in self.mapa.jugadores():
            if en_equipo:
                # condicion 80 CHECKTEAMSTAGE (判斷組隊關卡破關次數): etapas terminadas en equipo (h)
                j.p['etapas_equipo'] = int(j.p.get('etapas_equipo') or 0) + 1
            hechas = j.p.setdefault('etapas_hechas', [])
            if self.mapa.id not in hechas:
                hechas.append(self.mapa.id)
            if abre:
                j.p.setdefault('instancias', {})[str(abre)] = 1
            objs = self.tirar(pr)
            self.pagar(j, pr, objs)
            fila = next((f for f in filas if f['nombre'] == j.nombre), None)
            j.mandar({'t': 'etapa_fin', **self.resultado, 'nota': fila['nota'] if fila else 'D',
                      'premio_items': [dict(_items.info(self.c, i) or {}, cant=k) for i, k in objs if _items.info(self.c, i)]})
            self.avisar(j)
        return self.resultado

    def pagar(self, j, pr, objs):
        s, c, p = j.sesion, self.c, j.p
        if pr['exp']:
            s.dar_exp(pr['exp'])
        if pr['exp_hab']:
            n = _hab.ganar_exp(c, p, pr['exp_hab'])
            if n:
                s.aviso(c.s(503, n, defecto='Gain %s skill experience points.'), 'sistema')
        if pr['oro']:
            p['oro'] += pr['oro']
            s.aviso(f"Obtain {pr['oro']} Gold.", 'sistema')
        for it, k in objs:
            if _items.agregar(c, p, it, k) < k:
                s._avisar_item(it, k)
        j.yo()
        s.mandar(_items.vista(c, p))
        s.mandar(_hab.vista(c, p))
        s.mandar({'t': 'ficha', **_pj.ficha(c, p, j.d)})
