"""Interprete de los guiones de NPC del juego original (MAO).

Tomado del juego de AO (AngelsOnlinePreservation, game/server/script.py): el
formato del XML es el mismo motor. Las condiciones se reescribieron con los
numeros de setting/eventdef.xml de MAO.

Cada .mpc trae un XML (tabla `guiones`, ver importar.imp_guiones) con nodos
<對話 編號 訊息 下一句 臉譜>: un texto de msg.xml, el siguiente nodo y la cara.
Adentro, en orden:

    <觸發器 ...><條件 編號=N 反向=1><參數 數值=../></條件>...</觸發器>
    <成立 下一句=X/>          si las condiciones se cumplen se salta a X
    <觸發器 ...><動作 編號=N>...</動作></觸發器>   acciones al pasar por el nodo
    <選項 訊息=M 下一句=X/>   opciones del jugador
    (<旗標 一項成立算成立=1/> dentro del 觸發器: alcanza con una condicion)

El NPC del mapa dice en que nodo entra (npc_guion.entrada). Las misiones se
llevan por pasos (accion 4 [quest, paso]; el paso == cantidad de pasos es
"terminada") y por objetos ocultos (隱藏): firmas, contadores de muertes,
marcas del tutorial.

Codigos medidos contra los textos de los dialogos (los que no se conocen no
hacen nada y sus condiciones dan falso):

  comparaciones: 0 ==, 1 <, 2 >, 3 <=, 4 >=, 5 !=
  条件  2 [q, paso] mision en ese paso    3 [29, cmp, v] nivel
        4 [hab, cmp, v] nivel de habilidad  5 [item, cmp, v] lo lleva puesto
        6/7 [item, cmp, v] cantidad          8 [cmp, v] casillas libres en la bolsa
        9 [] ya eligio carrera   11 [q] mision terminada  12 [n] nacion (5 = sin pais)
        13 [q] mision en curso   17 [cmp, v] oro          38 [item] tiene el objeto
  動作  3 [mapa, punto] viajar a un punto del .mpc (tabla puntos)
        4 [q, paso] mision       7 [32, n] exp del personaje; [49, n] exp de angel
        9/48 [item, n]*5 quitar  10 [item, n]*5 dar   12/13/47 dar uno
        14 [n] abrir la tienda n  17 [punto, mapa] lugar de renacer (0 = este mapa)
        19 [n] dar oro ("I will give you 10 dollars")   20 [n] cobrar oro
        23 [] elegir carrera (la ventana de la Clase Guia)
        29 [n] pais al graduarse (1 Aurora, 2 Breeze Woods, 3 Iron Castle, 4 Dark City)
  El 7 no es exp de habilidad: el primer numero es un atributo (32 = exp,
  49 = exp de angel; "I have exchanged your [Exp Scroll]s for Exp." = 7 [32, n]).
  El 19 es oro: "Please take this money" / "I will give you 10 dollars".
"""
import html
import random
import re
import xml.etree.ElementTree as ET

# --- XML sin expat. El Python 3.12 de Homebrew de la Mac de Franco trae un
# pyexpat roto (busca XML_SetAllocTrackerActivationThreshold en el libexpat
# del sistema, que no lo tiene): ET.fromstring falla con ImportError, todos
# los guiones quedaban vacios y Raphael solo decia "Hello, I'm Angel
# Raphael". Los XML de los guiones los arma import_content.py y son simples
# (etiquetas, atributos con comillas dobles, <?xml?>), asi que si expat no
# esta se leen con este lector chico. prueba_tutorial compara los dos arboles
# en todos los guiones y eventos de la base.
_TOKEN = re.compile(r'<!--.*?-->|<\?.*?\?>|<!\[CDATA\[(.*?)\]\]>|<!.*?>|<(/?)([^\s/>]+)((?:\s+[^\s=/>]+\s*=\s*(?:"[^"]*"|\'[^\']*\'))*)\s*(/?)>', re.S)
_ATRIB = re.compile(r'([^\s=/>]+)\s*=\s*(?:"([^"]*)"|\'([^\']*)\')')


def _xml_simple(texto):
    if isinstance(texto, bytes):
        texto = texto.decode('utf-8')
    pila, raiz, ultimo, pos = [], None, None, 0

    def suelto(t):                       # texto entre etiquetas: .text del padre o .tail del anterior
        if not t:
            return
        if ultimo is not None:
            ultimo.tail = (ultimo.tail or '') + t
        elif pila:
            pila[-1].text = (pila[-1].text or '') + t

    for m in _TOKEN.finditer(texto):
        if pila:
            suelto(html.unescape(texto[pos:m.start()]))
        pos = m.end()
        cdata, cierre, tag, atribs, sola = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
        if cdata is not None:
            if pila:
                suelto(cdata)
            continue
        if tag is None:
            continue                         # comentario, <?xml?>, <!DOCTYPE>
        if cierre:
            if not pila or pila[-1].tag != tag:
                raise ValueError(f'XML mal cerrado: </{tag}>')
            ultimo = pila.pop()
            continue
        e = ET.Element(tag, {a.group(1): html.unescape(a.group(2) if a.group(2) is not None else a.group(3))
                                for a in _ATRIB.finditer(atribs or '')})
        if pila:
            pila[-1].append(e)
        elif raiz is None:
            raiz = e
        else:
            raise ValueError('XML con dos raices')
        if sola:
            ultimo = e
        else:
            pila.append(e)
            ultimo = None
    if raiz is None or pila:
        raise ValueError('XML incompleto')
    return raiz


_SIN_EXPAT = []


def leer_xml(texto):
    if not _SIN_EXPAT:
        try:
            return ET.fromstring(texto.encode('utf-8') if isinstance(texto, str) else texto)
        except ImportError as e:         # sin expat (ver arriba)
            _SIN_EXPAT.append(str(e))
            import sys
            print(f'[guion] este Python no tiene expat ({e}): los guiones se leen con el lector propio',
                  file=sys.stderr, flush=True)
    return _xml_simple(texto)


CMP = {0: lambda a, b: a == b, 1: lambda a, b: a < b, 2: lambda a, b: a > b,
       3: lambda a, b: a <= b, 4: lambda a, b: a >= b, 5: lambda a, b: a != b}


def _ints(e):
    out = []
    for p in e.findall('參數'):
        try:
            out.append(int(p.get('數值', '0')))
        except ValueError:
            out.append(0)
    return out


class Nodo:
    __slots__ = ('id', 'msg', 'sig', 'cara', 'pasos', 'opciones')

    def __init__(self, e):
        self.id = int(e.get('編號', '0'))
        self.msg = int(e.get('訊息', '0') or 0)
        self.sig = int(e.get('下一句', '0') or 0)
        self.cara = int(e.get('臉譜', '0') or 0)
        self.pasos = []          # ('si', o, [(cod, params, inv)], destino) | ('hacer', [(cod, params)])
        self.opciones = []       # (msg, destino)
        hijos = list(e)
        for k, h in enumerate(hijos):
            if h.tag == '觸發器':
                conds = [(int(x.get('編號', '0')), _ints(x), bool(x.get('反向'))) for x in h.findall('條件')]
                accs = [(int(x.get('編號', '0')), _ints(x)) for x in h.findall('動作')]
                if conds:
                    sig = hijos[k + 1] if k + 1 < len(hijos) else None
                    destino = int(sig.get('下一句', '0')) if sig is not None and sig.tag == '成立' else 0
                    self.pasos.append(('si', h.find('旗標') is not None, conds, destino))
                if accs:
                    self.pasos.append(('hacer', accs))
            elif h.tag == '選項':
                self.opciones.append((int(h.get('訊息', '0') or 0), int(h.get('下一句', '0') or 0)))


class Guion:
    def __init__(self, texto):
        raiz = leer_xml(texto)
        self.nodos = {}
        for e in raiz.findall('對話'):
            n = Nodo(e)
            self.nodos[n.id] = n


class Eventos:
    """El segundo XML del .mpc: <事件 編號 游標> con disparadores
    <觸發器 觸發=T> (condiciones y acciones como las de los dialogos).

    Los eventos cuelgan de los registros del .mpc: u16[19] de generadores y
    recursos, u16[6] de puertas, estatuas, altares y carteles. Disparadores
    (deducidos de su uso en el Lyceum, los Playgrounds y el Training Palace):
      2 hablar (cursor 20)      3 clic (cursor 3, puertas)   9 pisarlo
      4 matar un monstruo del generador   11 matar uno puesto por la accion 21
      6 pasar cerca (globo)     7 trabajar (cursor 2: hornos, telares)   10 cartel
    Se recorren en orden y cada uno ve lo que hicieron los anteriores: el 115
    da el contador de Slarm y, en el mismo golpe, el siguiente ve 10/10 y
    avanza la mision."""

    def __init__(self, texto):
        raiz = leer_xml(texto)
        self.ev = {}
        for e in raiz.findall('事件'):
            disp = []
            for t in e.findall('觸發器'):
                conds = [(int(x.get('編號', '0')), _ints(x), bool(x.get('反向'))) for x in t.findall('條件')]
                accs = [(int(x.get('編號', '0')), _ints(x)) for x in t.findall('動作')]
                disp.append((int(t.get('觸發', '0') or 0), t.find('旗標') is not None, conds, accs))
            self.ev[int(e.get('編號', '0'))] = {'cursor': int(e.get('游標', '0') or 0), 'disparadores': disp}

    def tiene(self, evento, tipo):
        e = self.ev.get(int(evento or 0))
        return bool(e and any(d[0] == tipo for d in e['disparadores']))


# ------------------------------------------------------------------ estado de misiones
def quests(p):
    return p.setdefault('quests', {})


# (h) una mision es "de bajo nivel" (la oculta 54009 Show/close low-level tasks) si su 承接等級 queda
# mas de N niveles debajo del personaje: el cliente no dice cuantos.
REGLAS_QUESTS = {'quests_bajo_nivel': 10}

# 職業限制 de quest.xml -> clase base (character.BASE_CLASE)
CLASE_QUEST = {'戰士': 1, '獵人': 2, '巫師': 3, '法師': 3, '牧師': 4}


def disponibles(c, p):
    """La pestaña Available del diario (54100, game.updateunacceptquest del cliente): las misiones
    que algun NPC da (content.quests_iniciables), con 承接等級 <= nivel <= 最高承接等級 (999 en
    承接等級 = no se toma por el diario: eventos), los 前置任務 terminados, el 職業限制 de la clase,
    el 物品判斷 en la mochila (h) y que no esten en curso ni terminadas (salvo 可重接).
    Los filtros de abajo (54009 bajo nivel, 54012 repetibles) los hace la ventana."""
    import character as _pj
    import items as _items
    nv = int(p.get('nivel') or 1)
    base = _pj.BASE_CLASE.get(int(p.get('clase') or 0), 0)
    out = []
    for q in c.quests_iniciables():
        d = c.quest(q)
        if not d or not d.get('nivel') or d['nivel'] >= 999 or not (d['nivel'] <= nv <= d.get('nivel_max', 999)):
            continue
        e = estado(p, q)
        if e and (not e.get('hecha') or not d.get('repetible')):
            continue
        if any(not terminada(p, k) for k in d.get('previas') or []):
            continue
        if d.get('clase') and CLASE_QUEST.get(d['clase']) not in (None, base):
            continue
        if d.get('objeto') and _items.cuantos(p, d['objeto']) < 1:
            continue
        out.append({'id': q, 'nombre': d['nombre'], 'nivel': d['nivel'], 'zona': d.get('zona') or '',
                    'lugar': d.get('inicio_lugar') or '', 'npc': d.get('inicio_npc') or '',
                    'intro': d.get('intro') or '', 'oro': d.get('oro') or 0, 'exp': d.get('exp') or 0,
                    'premios': [dict(_items.info(c, it) or {}, cant=k) for it, k in d.get('premios') or []][:4],
                    'repetible': bool(d.get('repetible')), 'bajo': nv - d['nivel'] > c.regla('quests_bajo_nivel')})
    return out


def estado(p, q):
    return quests(p).get(str(q))


def en_curso(p, q):
    e = estado(p, q)
    return bool(e and not e.get('hecha'))


def terminada(p, q):
    e = estado(p, q)
    return bool(e and e.get('hecha'))


class Interprete:
    """Corre un guion para una sesion. Los efectos (dar objetos, viajar, abrir
    la tienda) los hace la sesion (session.acciones): aca se decide que pasa."""

    def __init__(self, sesion):
        self.s = sesion

    @property
    def p(self):
        return self.s.p

    # ---- condiciones: los numeros de setting/eventdef.xml de MAO (<DEFINE
    # EVENT_COND_*>). Lo que no existe aca da "no" (y no se puede invertir).
    def cond(self, cod, a, inv):
        p, c = self.p, self.s.c
        import items as _items
        v = None
        try:
            if cod == 1:                                     # SEX [comparar, 0 mujer / 1 varon]
                v = CMP.get(a[0], CMP[0])(1 if p.get('genero') == 'b' else 0, a[1])
            elif cod == 2:                                   # QUEST_STEP [q, paso]
                e = estado(p, a[0])
                v = bool(e and not e.get('hecha') and e.get('paso') == a[1])
            elif cod == 3:                                   # PROPERTY [29 nivel, comparar, valor]
                actual = {29: p.get('nivel', 1), 32: p.get('exp', 0), 49: int(p.get('creditos') or 0),
                          51: int(p.get('rango_militar') or 0)}.get(a[0])     # 49 功勳 (creditos), 51 軍階
                v = None if actual is None else CMP.get(a[1], CMP[0])(actual, a[2])
            elif cod in (5, 41):                             # EQUIPITEM / DOLLITEM
                puesto = sum(1 for e in (p.get('equipo') or {}).values() if (e or {}).get('item') == a[0])
                v = CMP.get(a[1], CMP[0])(puesto, a[2])
            elif cod in (6, 7):                              # BAGITEM / QUESTITEM [item, comparar, n]
                v = CMP.get(a[1], CMP[0])(_items.cuantos(p, a[0]), a[2])
            elif cod == 8:                                   # EMPTYSLOT_COUNT [comparar, n]
                v = CMP.get(a[0], CMP[0])(sum(1 for x in p.get('bolsa') or [] if not x), a[1])
            elif cod == 10:                                  # PROB100
                v = random.random() * 100 < a[0]
            elif cod == 11:                                  # QUEST_FINISH
                v = terminada(p, a[0])
            elif cod == 12:                                  # ALIGNMENT (5 = 天國, sin faccion)
                v = p.get('faccion', 5) == a[0]
            elif cod == 13:                                  # QUEST_RUNNING
                v = en_curso(p, a[0])
            elif cod == 14:                                  # GENERATOR_ALIVE [grupo, comparar, n]
                v = CMP.get(a[1], CMP[0])(self.s.j.mapa.vivos_grupo(a[0]), a[2])
            elif cod == 17:                                  # MONEY [comparar, n]
                v = CMP.get(a[0], CMP[0])(p.get('oro', 0), a[1])
            elif cod in (18, 20, 32, 36, 37):                # carcel, GM, PVP, evento, IP
                v = False
            elif cod == 21:                                  # HAVE_GUILD
                import gremio as _gr
                v = bool(_gr.de(self.s))
            elif cod == 33:                                  # GUILD_PERM [rango]: el rango del jugador (h: igual o mejor)
                import gremio as _gr
                g = _gr.de(self.s)
                r = _gr.rango_de(g, p['id']) if g else None
                v = r is not None and r <= a[0]
            elif cod == 34:                                  # GUILD_LEVEL [comparar, nivel]
                import gremio as _gr
                g = _gr.de(self.s)
                v = bool(g) and CMP.get(a[0], CMP[0])(g['nivel'], a[1])
            elif cod in (44, 45, 46):                        # GUILD_CANLEVELUP_EXP / _MONEY / _ITEM
                import gremio as _gr
                v = _gr.puede_subir(self.s, cod)
            elif cod == 74:                                  # WORLDVAR_INT [nombre, indice, comparar, valor]
                v = CMP.get(a[2], CMP[0])(self.s.mundo.partidas.var_mundo(a[0], a[1]), a[3])
            elif cod == 62:                                  # MAP_NPC_IS_LIFE [TAG, npc]: hay uno vivo en ese TAG del mapa
                pts = c.puntos_marca(self.s.j.mapa.id, a[0]) or c.punto(self.s.j.mapa.id, a[0]) or []
                v = any((getattr(e, 'ref', None) == a[1] or (getattr(e, 'm', None) or {}).get('id') == a[1])
                        and not getattr(e, 'muerto', False) and any(abs(e.x - x) <= 2.5 and abs(e.y - y) <= 2.5 for x, y in pts)
                        for e in self.s.j.mapa.ents.values())
            elif cod == 50:                                  # BATTLEFIELD_STATE [mapa, 0 inscripcion / 1 combate] (campo.py)
                import campo as _campo
                v = _campo.de(self.s.mundo, a[0]).estado(a[1])
            elif cod == 61:                                  # MAP_PLAYER_NUM_FULL [mapa]
                import campo as _campo
                v = _campo.de(self.s.mundo, a[0]).lleno()
            elif cod == 52:                                  # TEAMID [comparar, equipo]: en el campo donde esta
                import campo as _campo
                v = CMP.get(a[0], CMP[0])(_campo.equipo_aqui(self.s), a[1])
            elif cod == 58:                                  # BATTLE_TEAMID_MAP_OUTSIDE [mapa, comparar, equipo]
                import campo as _campo
                v = CMP.get(a[1], CMP[0])(_campo.de(self.s.mundo, a[0]).equipo(p['id']), a[2])
            elif cod == 65:                                  # BF4_GULDSIGN [mapa, lado] (asedio.py)
                import asedio as _as
                v = _as.cond_firma(self.s, a[0], a[1])
            elif cod == 66:                                  # BF4_ISMAPOWNER [mapa]
                import asedio as _as
                v = _as.cond_duenio(self.s, a[0])
            elif cod == 63:                                  # BF4_SCORE [lado, comparar, puntos]
                import asedio as _as
                v = CMP.get(a[1], CMP[0])(_as.puntos(self.s, a[0]), a[2])
            elif cod == 64:                                  # GUILDWINNUM [mapa, comparar, veces]
                import asedio as _as
                v = CMP.get(a[1], CMP[0])(_as.defensas(self.s.mundo, a[0]), a[2])
            elif cod == 53:                                  # BATTLE_CHECK_CRYSTAL [si / no] (rojoblanco.py)
                import rojoblanco as _rb
                v = _rb.tiene_cristal(self.s) == bool(a[0])
            elif cod == 55:                                  # BATTLE_WALL_ALIVE [equipo de la puerta, puerta, si / no]
                import rojoblanco as _rb
                v = _rb.viva(self.s, a[0], a[1]) == bool(a[2])
            elif cod == 59:                                  # BATTLE_WALL_ALIVE_SELF [puerta, si / no]
                import campo as _campo
                import rojoblanco as _rb
                v = _rb.viva(self.s, _campo.equipo_aqui(self.s), a[0]) == bool(a[1])
            elif cod == 57:                                  # BATTLE_CHECK_WALL_MATERIAL [puerta, comparar, n]
                import rojoblanco as _rb
                v = CMP.get(a[1], CMP[0])(_rb.falta(self.s, a[0]), a[2])
            elif cod == 77:                                  # BF5_COND [1 en curso / 2 quedan / 3 ola, comparar, valor]
                import guardian as _guard
                g = _guard.de(self.s.j.mapa) if self.s.j else None
                v = g is not None and CMP.get(a[1], CMP[0])(g.estado(a[0]), a[2])
            elif cod == 29:                                  # MAPVAR [mapa, variable, comparar, valor]
                v = CMP.get(a[2], CMP[0])(self.s.mundo.var_mapa(self.s.mundo.clave_var(self.s.j.mapa, a[0]), a[1]), a[3])
            elif cod == 35:                                  # MARRY
                v = bool(p.get('pareja'))
            elif cod == 39:                                  # GROUP [0 cuantos / 1 varones / 2 mujeres, comparar, n]
                import equipo as _eq
                v = CMP.get(a[1], CMP[0])(_eq.cuantos(self.s, a[0]), a[2])
            elif cod == 42:                                  # JOB [comparar, clase base] (判斷基礎職業)
                import character as _pj
                k = int(p.get('clase', 0))
                v = CMP.get(a[0], CMP[0])(_pj.BASE_CLASE.get(k, k), a[1])
            elif cod == 72:                                  # ALLJOB [comparar, clase] (判斷職業(所有))
                v = CMP.get(a[0], CMP[0])(int(p.get('clase', 0)), a[1])
            elif cod == 4:                                   # SKILL_LEVEL [hechizo, comparar, nivel]
                import habilidades as _hab
                g = _hab.grupo_de(c, a[0])
                v = CMP.get(a[1], CMP[0])(_hab.nivel(p, g) if g else 0, a[2])
            elif cod == 9:                                   # HAVE_LEARN_SKILL [hechizo]
                import habilidades as _hab
                v = _hab.sabe(c, p, a[0]) if a else False
            elif cod == 38:                                  # HAVE_MAGIC_STATE [estado (高權位 o hechizo), ignorar 高權位]
                import time as _t
                ahora = _t.time()
                # el mismo 高權位 cuenta como el mismo estado (los portadores de cristal del Holy Battlefield: el 5792
                # del equipo 2 y el 5727 que pide la entrega son los dos 372); con el 2do parametro, solo el hechizo
                cl = None
                if not (len(a) > 1 and a[1]):
                    import habilidades as _hab
                    cl = _hab._n((self.s.c.hechizo_datos(a[0]) or {}).get('高權位')) or None
                v = any(b.get('hasta', 0) > ahora and (b.get('hz') == a[0] or b.get('clave') == a[0] or (cl and b.get('clave') == cl))
                        for b in p.get('buffs') or [])
            elif cod == 68:                                  # MAX_LOVER_RANK [comparar, nivel] (el amante de nivel mas alto)
                import amor as _amor
                v = CMP.get(a[0], CMP[0])(_amor.max_nivel(p), a[1])
            elif cod == 69:                                  # MEMORIALDAY: hoy es el aniversario de la boda
                import time as _t
                b = int(p.get('boda') or 0)
                v = bool(b) and _t.strftime('%m%d', _t.localtime(b)) == _t.strftime('%m%d')
            elif cod == 60:                                  # IS_LIVE
                v = not self.s.j.muerto
            elif cod == 73:                                  # CURRENTMAP [mapa]
                v = self.s.j.mapa.id == a[0]
            elif cod == 80:                                  # CHECKTEAMSTAGE [comparar, n]
                v = CMP.get(a[0], CMP[0])(int(p.get('etapas_equipo') or 0), a[1])
            elif cod == 83:                                  # EMPTYQUESTSLOT_COUNT [comparar, n]
                v = CMP.get(a[0], CMP[0])(20 - sum(1 for e in quests(p).values() if not e.get('hecha')), a[1])
            if v is None and cod in (15, 30, 31):           # generadores y relojes del mapa (guion_mapa.py)
                import guion_mapa as _gm
                v = _gm.cond(self.s, cod, a)
        except IndexError:
            v = None
        if v is None:
            return False
        return (not v) if inv else v

    def cumple(self, o, conds):
        r = [self.cond(cod, a, inv) for cod, a, inv in conds]
        return any(r) if o else all(r)

    # ---- recorrido
    def resolver(self, g, nid, acciones, prof=0):
        """Sigue saltos y nodos vacios hasta un nodo con texto (o el fin).
        Junta las acciones de los nodos que atraviesa."""
        while nid and prof < 60:
            prof += 1
            n = g.nodos.get(nid)
            if not n:
                return None
            salto = None
            pend = []
            for paso in n.pasos:
                if paso[0] == 'si':
                    if self.cumple(paso[1], paso[2]):
                        salto = paso[3]
                        break
                else:
                    pend.extend(paso[1])
            if salto is not None:
                nid = salto
                continue
            acciones.extend(pend)
            if n.msg:
                return n
            if n.opciones:
                return n
            nid = n.sig
        return None


def pasos_texto(c, p, q):
    """Pasos de una mision para el registro, con %N% reemplazado por lo que se lleva."""
    import re
    import items as _items
    d = c.quest(q)
    if not d:
        return None
    e = estado(p, q) or {}
    actual = e.get('paso', 0)
    out = []
    for i, st in enumerate(d.get('pasos') or []):
        t = re.sub(r'c\$\d', '', st.get('texto') or '')
        t = re.sub(r'%(\d+)%', lambda m: str(_items.cuantos(p, int(m.group(1)))), t)
        out.append({'texto': t.strip(), 'npc': st.get('npc') or '', 'lugar': st.get('lugar') or '',
                    'hecho': bool(e.get('hecha')) or i < actual, 'actual': not e.get('hecha') and i == actual})
    return out


def contadores(c, p, q):
    """[(item, max, nombre_del_monstruo)] del paso actual de una mision en curso:
    'Defeat Slarm: %1400% /10' -> (1400, 10, 'slarm'). Solo cuenta con objetos ocultos.
    Se leen los dos textos del paso: el reescrito (traducciones.json, que trae la cantidad y todos los renglones aunque
    el original diga 'Kill 30 ferns%13734%/.') y el de quest.xml; un objeto puede salir con varios nombres (el de cada
    texto y el 承接0N) y cuenta la muerte de cualquiera de ellos."""
    import re
    import items as _items
    d = c.quest(q)
    e = estado(p, q)
    if not d or not e or e.get('hecha'):
        return []
    pasos = d.get('pasos') or []
    i = e.get('paso', 0)
    if i >= len(pasos):
        return []
    cant, nombres = {}, {}
    for clave in ('texto', 'texto_orig'):
        texto = re.sub(r'/?c(\$[0-9a-fA-F]|\*|#[0-9a-fA-F]{6})', '', pasos[i].get(clave) or '')
        texto = re.sub(r'%\s*(\d+)\s*%', r'%\1%', texto)               # "%7252 %" del original
        for m in re.finditer(r"([A-Za-z][A-Za-z '\-]*?)\s*:?\s*%(\d+)%\s*/\s*(\d+)", texto):
            nombre = re.sub(r'^\d+\.\s*', '', m.group(1)).strip()
            nombre = re.sub(r'^(Defeat|Kill|Beat|Collect|Obtain)\s+(the\s+)?', '', nombre, flags=re.I).strip().lower()
            item = int(m.group(2))
            if clave == 'texto_orig' and cant and item not in cant:
                continue                  # el original es de otra mision (2422-2436): manda el reescrito
            cant.setdefault(item, int(m.group(3)))
            nombres.setdefault(item, []).append(nombre)
    out = []
    for item, n in cant.items():
        if not _items.oculto(c, item):
            continue
        lista = list(dict.fromkeys(nombres[item] + [x.strip().lower() for x in (pasos[i].get('npc_orig'), pasos[i].get('npc')) if x]))
        out += [(item, n, x) for x in lista if x]
    return out


def _singular(t):
    """El singular en ingles de un nombre de monstruo en plural ('Grudge Swordsmen', 'Hammer Octopuses',
    'Wandering Conches', 'Fireflies', 'Wolves'): solo la ultima palabra."""
    import re as _re
    t = _re.sub(r'^(the|a|an)\s+', '', t)
    for viejo, nuevo in (('men', 'man'), ('ies', 'y'), ('ves', 'f'), ('ches', 'ch'), ('shes', 'sh'), ('sses', 'ss'),
                         ('xes', 'x'), ('uses', 'us'), ('oes', 'o'), ('s', '')):
        if t.endswith(viejo) and not t.endswith('ss'):
            return t[:-len(viejo)] + nuevo
    return t


def nombre_coincide(a, b):
    """'slarm' ~ 'Slarm', 'water elf' ~ 'Water Elf', 'lily' ~ 'Lily', 'grudge swordsmen' ~ 'Grudge Swordsman',
    'hammer octopuses' ~ 'Hammer Octopus', 'wolves' ~ 'Wolf'; mayusculas, guiones y 'the' no cuentan."""
    a, b = a.lower().strip(), b.lower().strip()
    if a == b:
        return True
    for x, y in ((a, b), (b, a)):
        if x.endswith('s') and x[:-1] == y:
            return True
        if x.endswith('ves') and x[:-3] + 'f' == y:
            return True
    a, b = (' '.join(t.replace('-', ' ').split()) for t in (a, b))
    a, b = (t[4:] if t.startswith('the ') else t for t in (a, b))
    return a == b or _singular(a) == b or a == _singular(b)


def pares(a):
    """[item, n, item, n, ...] -> [(item, n)] sin los vacios."""
    return [(a[i], a[i + 1]) for i in range(0, len(a) - 1, 2) if a[i]]


import content as _contenido_q
for _k, _v in REGLAS_QUESTS.items():
    _contenido_q.REGLAS.setdefault(_k, _v)
