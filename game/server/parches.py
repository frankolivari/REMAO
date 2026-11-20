"""Parches de datos (h): lo que en MAO hacia un guion del servidor que no viene en el cliente.

Algunas etapas dependen de los scripts de IA del servidor (monster.xml AI >= 200, sin entrada en
simpleai.xml). Sin ellos la etapa no se puede terminar. Aca va, en un solo lugar y marcado como
hipotesis, lo minimo para que se juegue; todo sale de los datos que si estan (eventos sin dueno,
TAGs, misiones del mapa). Las filas que se agregan llevan `parche: True` en `datos`.

Ruin Cave (97): los eventos 20-23 (GOTO_TAG 111-114, las cuatro alas cerradas) y 24 (GOTO_TAG 2,
la vuelta) no cuelgan de ningun objeto; el Ruin Cave Trigger (1259, AI 224) de la sala del medio
seguramente abria esos pasos. Se usan las marcas TAG-紫 120-123 que rodean al trigger como
entradas (evento 20+n) y las TAG-灰 115-118 de cada ala como salida (evento 24). El evento 9
(SHOW_SCORE_BOARD) es de la mision 377 "Banshee Siren": la Banshee Siren (397, 王) no la pone
ningun generador; se agrega en el TAG 119 (donde esta el trigger) como jefe por evento, asi
sale cuando no queda ningun monstruo de los fijos (etapas.jefes_huerfanos).

Protoss battlefield (167) y 164: ver SPAWNS.
"""

OBJETOS = {
    # mapa: [(TAG, evento), ...] -> cada casilla del TAG pasa a ser un objeto con ese evento
    97: [(120, 20), (121, 21), (122, 22), (123, 23), (115, 24), (116, 24), (117, 24), (118, 24)],
}

SPAWNS = {
    # mapa: [{ref, tag, evento, grupo, tras_grupo?, demora?}] -> generador de monstruo por evento en
    # el TAG; con `tras_grupo` sale `demora` s despues de que algo saca ese grupo
    97: [{'ref': 397, 'tag': 119, 'evento': 9, 'grupo': 9001}],
    # Protoss battlefield (167) y la 164: pisar la linea 150 saca el "special effects" (817 / 816,
    # AI 254 / 252, guion del servidor que no esta). El ultimo rey (Gu Weiying 812 / Vide fournier
    # 788, 王, sin generador) seguramente lo sacaba ese guion: el TAG 99 es un generador vacio y el
    # evento 8 / 3 pide GENERATOR_ALIVE 99 = 0 para poner la variable en 9 (la que pide el
    # marcador del NPC 2246).
    167: [{'ref': 812, 'tag': 99, 'evento': 8, 'grupo': 99, 'tras_grupo': 101, 'demora': 5}],
    164: [{'ref': 788, 'tag': 99, 'evento': 3, 'grupo': 99, 'tras_grupo': 100, 'demora': 5}],
    # Kingdom of giants (178) y Death underworld (182): el "Remiel triggers" (1447, AI 258) / "HeLa
    # trigger" (1448, AI 260) son fijos; el jefe (Remiel 871 / Hella 901, 王, AI 259 / 261) no lo
    # pone nadie y su evento (10 / 99: sube la variable a 9, la que pide el marcador) no cuelga de
    # ningun objeto. Sale donde esta el trigger al empezar la pelea con el (`junto_a`).
    178: [{'ref': 871, 'junto_a': 1447, 'evento': 10, 'grupo': 99}],
    182: [{'ref': 901, 'junto_a': 1448, 'evento': 99, 'grupo': 99}],
}


def tras_grupo(mid, grupo):
    """[(grupo, demora)] de los parches que salen despues de `grupo`."""
    return [(s['grupo'], s.get('demora', 0)) for s in SPAWNS.get(int(mid), ()) if s.get('tras_grupo') == grupo]

# mapa: {grupos}: grupos "contador" (h). Dark cave (299): el Earth Core Demon 6784 x10 tiene el
# generador adentro de la roca (305,110); cada hito hace GENERATE 137, el piso ev3 pide 137 >= 3 y
# el marcador 2246 pide 137 >= 5 y 144 = 0: cuentan vivos, no se pelean.
CONTADORES = {299: {137}}

ID_BASE = 9_000_000          # ids de las filas de spawns agregadas (lejos de los de content.db)

# (h) Mapas sin data que toman la de otro con la misma forma. El Battlefield of Dark Palace (69, la guerra de ciudades
# de Dark Palace, 44) trae en MAO solo el .mpc con el dibujo: sin guion, sin eventos, sin generadores, sin marcas
# (docs/research/BATTLEFIELDS.md). Sus casillas caminables son el 98 % de las del Battlefield of Moonlit Land (68),
# asi que toma del 68 los generadores (soldados, guardias, el Guardian / Watcher, la enfermeria), las marcas TAG, las
# rutas, el guion y los eventos; las salidas y la vuelta van a Dark Palace (44) en vez de Moonlit Land (17).
# {mapa: (de donde, {ciudad de alla: ciudad de aca}, regla que lo prende)}
PRESTADOS = {69: (68, {17: 44}, 'as_dark_palace')}
ID_PRESTADO = 8_000_000      # + el id de la fila de spawns del otro mapa


def prestado(c, mid):
    """(mapa del que sale la data, {ciudad: ciudad}) o None."""
    p = PRESTADOS.get(int(mid))
    if not p:
        return None
    try:
        activo = c.regla(p[2]) if hasattr(c, 'regla') else True
    except Exception:
        activo = True
    return (p[0], p[1]) if activo is None or activo else None


def disparadores_servidor(c, mid):
    """(h) Monstruos fijos con guion del servidor (monster.xml AI >= 200, no 王) parados al lado de
    generadores por evento que nada del mapa saca: el guion seguramente los sacaba al empezar la
    pelea (Withered Forest: el Sharvat 1381, AI 207, defensa 9999, junto a los generadores del
    Sharvat de verdad, grupo 111, y sus escuderos, grupo 1; sin ellos la barrera 52 no abre).
    {i del generador fijo (spawns.datos.i): [grupos]}. Al pelear con el, desaparece y salen."""
    def f():
        import etapas
        forz = etapas._forzados(c, mid) | etapas.jefes_huerfanos(c, mid)
        sp = c.spawns(mid)
        huerf = {}
        for s in sp:
            d = s.get('datos') or {}
            if s['tipo'] == 'monstruo' and d.get('por_evento') and not d.get('parche') and d.get('grupo') not in forz:
                huerf.setdefault(d.get('grupo'), []).append((s['x'], s['y']))
        out = {}
        for s in sp:
            d = s.get('datos') or {}
            if s['tipo'] != 'monstruo' or d.get('por_evento') or d.get('i') is None:
                continue
            md = c.monstruo_datos(s['ref']) or {}
            try:
                ai = int(float(md.get('AI') or 0))
            except ValueError:
                ai = 0
            if ai < 200 or md.get('王') == '是':
                continue
            gs = sorted({g for g, pts in huerf.items()
                         if any(max(abs(x - s['x']), abs(y - s['y'])) <= RADIO_DISPARADOR for x, y in pts)}
                        | {p['grupo'] for p in SPAWNS.get(int(mid), ()) if p.get('junto_a') == s['ref']})
            if gs:
                out[d['i']] = gs
        return out
    return c._c(('parche_disp', int(mid)), f)


RADIO_DISPARADOR = 16        # (h) casillas entre el monstruo con guion y los generadores que saca


# (h) Placas de piso (地板點, como las de 195,133 / 202,130 / 209,126 que abren las paginas 7 / 8 / 9 del mapa del mundo)
# para eventos que ningun objeto dispara. Dark Palace (44): el evento 8 (OPEN_PARAMAP_SELECT 38: Hell Dragon's Lair)
# esta en MAO sin placa; el 9 (pagina 53: las instancias de evento 449-451 de AL2 TW) lo agrega la capa AL2 TW (su
# map044 lo trae, tambien sin placa: AL2 la prende desde el servidor en sus eventos). Van siguiendo la fila de placas.
# {mapa: [(x, y, evento, regla que la prende o None)]}
OBJETOS_XY = {44: [(188, 133, 8, None), (216, 122, 9, 'al2tw_activo')]}
EVENTOS_EXTRA = {44: {9: ('al2tw_activo', '<事件 編號="9" 游標="0" 觸發器="1"><觸發器 編號="0" 觸發="3" 次數="0" 動作="1">'
                                         '<動作 編號="66"><參數 數值="53"/></動作></觸發器></事件>')}}


def _prendida(c, regla):
    if not regla:
        return True
    try:
        return bool(c.regla(regla)) if hasattr(c, 'regla') else False
    except Exception:
        return False


def objetos(c, mid):
    out = []
    for tag, ev in OBJETOS.get(int(mid), ()):
        for x, y in c.punto(mid, tag):
            out.append({'x': x, 'y': y, 'evento': ev, 'nombre': f'TAG {tag} (h)', 'parche': True})
    for x, y, ev, regla in OBJETOS_XY.get(int(mid), ()):
        if _prendida(c, regla):
            out.append({'x': x, 'y': y, 'evento': ev, 'nombre': '地板點(一般) (h)', 'parche': True})
    return out


# mapa: [{ref, regla (la posicion [x, y]), entrada, sprite}] -> NPC que la data no pone en ningun mapa. El maestro del
# DotA (2371 "DOTA master"): el guion del 64 tiene su dialogo (D5, msg 40922 -> A115 OPEN_DOTALOBBY) pero ningun NPC
# del 64 tiene la entrada 5 (docs/research/DOTA.md 2.5). La posicion es (h).
NPCS = {
    64: [{'ref': 2371, 'regla': 'dota_maestro_pos', 'entrada': 5, 'sprite': 40001, 'activo': 'dota_activo'}],
}


def spawns(c, mid):
    out = []
    for k, s in enumerate(NPCS.get(int(mid), ())):
        pos = c.regla(s['regla']) if hasattr(c, 'regla') else None
        if not pos or (s.get('activo') and not c.regla(s['activo'])):
            continue
        n = c.npc(s['ref']) if hasattr(c, 'npc') else None
        out.append({'id': ID_BASE + int(mid) * 10 + 5 + k, 'mapa': int(mid), 'tipo': 'npc', 'ref': s['ref'],
                    'nombre': (n or {}).get('nombre') or 'DotA Master', 'sprite': s['sprite'], 'x': int(pos[0]), 'y': int(pos[1]),
                    'cantidad': 1, 'radio': 0, 'reaparece_s': 0, 'dir': 7, 'origen': 'parche',
                    'datos': {'entrada': s['entrada'], 'variante': 0, 'sprite_npc': s['sprite'], 'evento': 0, 'parche': True}})
    for k, s in enumerate(SPAWNS.get(int(mid), ())):
        if s.get('junto_a'):
            pts = [(r['x'], r['y']) for r in c.q("select x, y from spawns where mapa=? and ref=? and tipo='monstruo'",
                                                 (int(mid), s['junto_a']))]
        else:
            pts = c.punto(mid, s['tag'])
        m = c.monstruo(s['ref']) if hasattr(c, 'monstruo') else None
        if not pts or not m:
            continue
        x, y = pts[0]
        out.append({'id': ID_BASE + int(mid) * 10 + k, 'mapa': int(mid), 'tipo': 'monstruo', 'ref': s['ref'],
                    'nombre': m.get('nombre', ''), 'sprite': m.get('sprite', 0), 'x': x, 'y': y, 'cantidad': 1,
                    'radio': 2, 'reaparece_s': 4294967295, 'dir': 0, 'origen': 'parche',
                    'datos': {'evento': s['evento'], 'grupo': s['grupo'], 'por_evento': True, 'una_vez': True,
                              'parche': True, 'tras_grupo': s.get('tras_grupo'), 'demora': s.get('demora')}})
    return out


# (h) La inscripcion de Dark Palace: Lady Justice (2024) esta en el 44 pero su menu (nodo 21) solo trae el Holy
# Battlefield. Se le agregan las dos opciones de la guerra de ciudades (40782 inscribirse, 40801 entrar) con los nodos
# del menu de Moonlit Land (17, nodo 32), los mismos textos, cambiando el mapa 68 por el 69.
# {ciudad: (mapa de guerra, nodo del menu aca, ciudad de la que se copia, su nodo, {mapa: mapa}, regla)}
INSCRIPCION = {44: (69, 21, 17, 32, {68: 69}, 'as_dark_palace')}
_OFFSET_NODO = 5_000_000


def _cambiar_param(xml, tags_codigos, mapeo):
    """En los <條件>/<動作> de `tags_codigos` ({(tag, codigo)}), el primer 參數 si esta en `mapeo`."""
    import re as _re
    def f(m):
        bloque = m.group(0)
        tag, cod = m.group(1), m.group(2)
        if (tag, cod) not in tags_codigos:
            return bloque
        def g(mm):
            v = int(mm.group(1))
            return f'<參數 數值="{mapeo[v]}"' if v in mapeo else mm.group(0)
        return _re.sub(r'<參數 數值="(-?\d+)"', g, bloque, count=1)
    return _re.sub(r'<(條件|動作) 編號="(\d+)"[^>]*>.*?</\1>', f, xml, flags=_re.S)


# las acciones / condiciones que llevan un mapa como primer parametro (eventdef.xml): 3 CHANGE_MAP, 50 BATTLEFIELD_STATE,
# 65 BF4_GULDSIGN, 66 BF4_ISMAPOWNER, 84 GOTO_BATTLEFIELD, 97 GOTO_BATTLEFIELD_AUTO_TEAMID, 103 BATTLEFIELD4_SIGN_GUILD
_CON_MAPA = {('動作', '3'), ('條件', '50'), ('條件', '65'), ('條件', '66'), ('動作', '84'), ('動作', '97'), ('動作', '103')}


def eventos_xml(c, mid, xml):
    p = prestado(c, mid)
    if p:
        xml = _cambiar_param(xml, _CON_MAPA, p[1])
    for ev, (regla, bloque) in EVENTOS_EXTRA.get(int(mid), {}).items():
        if _prendida(c, regla) and f'<事件 編號="{ev}"' not in xml:
            xml = xml.replace('</root>', bloque + '</root>', 1)
    return xml


def guion_xml(c, mid, xml):
    """El guion de `mid` con los parches: el de un mapa prestado lleva sus ciudades; el de una ciudad con INSCRIPCION
    suma el menu de la guerra de ciudades."""
    p = prestado(c, mid)
    if p:
        xml = _cambiar_param(xml, _CON_MAPA, p[1])
    ins = INSCRIPCION.get(int(mid))
    if not ins:
        return xml
    guerra, nodo, ciudad_src, nodo_src, mapeo, regla = ins
    try:
        if hasattr(c, 'regla') and c.regla(regla) is False:
            return xml
    except Exception:
        pass
    import re as _re
    import xml.etree.ElementTree as ET
    r = c.q1('select xml from guiones where mapa=?', (int(ciudad_src),)) if hasattr(c, 'q1') else None
    if not r:
        return xml
    try:
        raiz = ET.fromstring(r['xml'])
    except ET.ParseError:
        return xml
    nodos = {n.get('編號'): n for n in raiz if n.tag == '對話'}
    menu = nodos.get(str(nodo_src))
    if menu is None:
        return xml
    # las opciones del menu de alla que no estan en el de aca, y todo lo que cuelga de ellas
    opciones = [o for o in menu.findall('選項') if o.get('訊息') not in ('40778', '5034')]
    pila = [o.get('下一句') for o in opciones]
    vistos = []
    while pila:
        i = pila.pop()
        if not i or i == '0' or i in vistos or i not in nodos:
            continue
        vistos.append(i)
        for e in nodos[i].iter():
            if e.get('下一句'):
                pila.append(e.get('下一句'))
    nuevo = {i: str(_OFFSET_NODO + int(i)) for i in vistos}

    def renumerar(t):
        return _re.sub(r'下一句="(\d+)"', lambda m: f'下一句="{nuevo.get(m.group(1), m.group(1))}"', t)
    clonados = []
    for i in vistos:
        t = ET.tostring(nodos[i], encoding='unicode')
        t = _re.sub(r'^<對話 編號="\d+"', f'<對話 編號="{nuevo[i]}"', t)
        clonados.append(_cambiar_param(renumerar(t), _CON_MAPA, mapeo))
    ops = ''.join(renumerar(ET.tostring(o, encoding='unicode')) for o in opciones)
    # las opciones nuevas antes de "Leave" (5034) en el nodo del menu de aca
    m = _re.search(rf'<對話 編號="{nodo}"[^>]*>.*?</對話>', xml, flags=_re.S)
    if not m:
        return xml
    bloque = m.group(0)
    k = bloque.find('<選項 訊息="5034"')
    bloque2 = bloque[:k] + ops + bloque[k:] if k >= 0 else bloque
    xml = xml[:m.start()] + bloque2 + xml[m.end():]
    return xml.replace('</root>', ''.join(clonados) + '</root>', 1)
