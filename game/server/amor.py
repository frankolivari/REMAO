"""El diario de amor (愛情日記, __LOVE_DIARY) y la boda. Ver docs/re/notas_boda_durabilidad.md §1.

Del cliente:
  - la pagina 59839 de la ventana de amigos (pestaña 59825): hasta 5 amantes (59840..59844) con el nivel de amor 1..9
    (+100 casados), el favor contra la columna 愛情 de level.xml de la fila nivel+1, "Let the love heat up!" (59832)
    con el objeto del nivel (4982..4989, x1), "Return to the dead group" (59857, el favor vuelve a 0);
  - C->S 0x52 lovecommand: 1 invitar (2395 "Join love diary" del menu 2389), 2 / 3 aceptar / rechazar (59821), 5 subir,
    6 romper, 8 proponer (59850, elige un amante con 3 < nivel < 100), 9 / 10 aceptar / rechazar la propuesta (59870),
    11 cancelar; S->C 112 con los codigos 0..19 (los textos 2979..3061) y 113 la lista;
  - solo entre sexos opuestos (3039), con el conyuge no se rompe (3023), el canal Lover (1843 "You are not married yet.",
    1845 [mate]); los objetos 限定結婚 (los anillos) solo casados (3050).
  - la accion de NPC 58 (EVENT_ACT_MARRY, mapa 106) con 婚禮動作 0 boda / 1 boda y baile -> 59850; 2 divorcio (4948, sin
    el consentimiento del otro: 5869); 3 repetir la boda. Las condiciones las pone el guion (35 MARRY, 68
    MAX_LOVER_RANK, 69 MEMORIALDAY).
Lo que decide el servidor original y no se conoce (reglas (h)):
  - cuanto favor da jugar juntos: amor_pts_muerte por monstruo que mata uno estando en el mismo equipo y cerca del otro,
    con tope diario amor_tope_dia; -20 si pasan 2 dias sin sumar (texto 3047, del cliente);
  - el favor con que se empieza (0) y que la boda gasta el diamante 4993 y la piedra 4994 de los dos.
El grabado (4990 Oath Carving Knife, 使用公式 41, cursor 0x24 sobre el objeto): solo sobre el diamante 4993 (3034 si no,
3035 si ya tiene), la ventana 58851 "Please enter the words you want to engrave:" (48 letras) y C->S 0x53 [cuchillo]
[diamante][texto]; el tooltip lo muestra en /c$9. "After the wedding, this message will be imprinted on the other party's
ring forever" (4993): (h) la boda copia el texto del diamante de cada uno al otro (p['grabado_pareja']) y los anillos
4996 / 4997 lo muestran; el divorcio lo borra.
Love Call (4969, 使用公式 27 -> 6421 公式 18, 消耗MP 2, 消耗道具 4992 x1, 使用不扣): al conyuge le llega 24250 con 948
"Do you want to accept %s's summons and teleport to him?" y contesta con netcommand(24, 1 | 0). (h) no sirve si alguno de
los dos esta en un mapa con copias (動態空間 / etapas), en los campos de batalla o muerto; el pedido vence a los 60 s.
"""
import time

MAX = 5
OBJETO_NIVEL = {1: 4982, 2: 4983, 3: 4984, 4: 4985, 5: 4986, 6: 4987, 7: 4988, 8: 4989}
NOMBRE_NIVEL = {1: 2993, 2: 2994, 3: 2995, 4: 2996, 5: 2997, 6: 3041, 7: 3042, 8: 3043, 9: 3044}
REGLAS = {'amor_pts_muerte': 1, 'amor_tope_dia': 500, 'amor_distancia': 15,
          'amor_llamada_s': 60,          # (h) cuanto espera la respuesta de Love Call
          }
DIAMANTE, CUCHILLO, FRAGMENTO, ANILLOS = 4993, 4990, 4992, (4996, 4997)
GRABADO_MAX = 48                          # 58853 (MEDIT, el limite del cliente)
VETADOS = {64, 65, 66, 67, 68, 69, 155, 447, 448}     # (h) campos de batalla y guerras de ciudades
DIA = 86400


def _r(c, k):
    v = c.regla(k)
    return REGLAS[k] if v is None else v


def diario(p):
    return p.setdefault('amor', [])


def entrada(p, pid):
    return next((a for a in diario(p) if a['id'] == pid), None)


def nivel_real(a):
    return int(a.get('nivel') or 1) % 100


def umbral(c, nivel):
    """愛情 de level.xml en la fila nivel + 1 (tope 999999999)."""
    if nivel >= 9:
        return 999999999
    import json
    r = c.q1('select datos from niveles where nivel=?', (nivel + 1,))
    try:
        return int(json.loads(r['datos']).get('愛情')) if r else 999999999
    except (TypeError, ValueError):
        return 999999999


def _otro(s, pid):
    import amigos as _am
    return _am.en_linea(s.mundo, pid)


def _ack(s, cod, nombre='', valor=0):
    """S->C 112: el codigo y su texto (FUN_005ba8f0)."""
    c = s.c
    T = {0: 2982, 1: 2982, 2: 2979, 3: 2980, 4: 2981, 5: 2983, 8: 3061, 9: 2987, 11: 2985, 12: 3004, 13: 3005, 14: 3006,
         17: 3023, 19: 3039}
    if cod == 7:
        t = 2999 if valor < 11 else 3000 if valor < 26 else 3001 if valor < 41 else 3002 if valor < 46 else 3003
        texto = c.s(t, nombre, defecto=f'{nombre} has been added to your love diary.')
    elif cod == 15:
        texto = c.s(3010, nombre, c.s(NOMBRE_NIVEL.get((valor - 1) % 100, 2993)), c.s(NOMBRE_NIVEL.get(valor % 100, 2993)),
                    defecto=f'Your love with {nombre} has improved!')
    elif cod in T:
        texto = c.s(T[cod], nombre, valor) if '%' in c.s(T[cod]) else c.s(T[cod])
    else:
        texto = ''
    s.mandar({'t': 'amor_ack', 'cod': cod, 'nombre': nombre, 'valor': valor, 'texto': texto})
    if texto:
        s.aviso(texto, 'malo' if cod in (0, 1, 2, 3, 4, 8, 9, 13, 17, 19) else 'sistema')


def vista(s):
    """S->C 113: las 5 filas (nombre, id, favor, nivel, en linea, ultima vez) y la fecha de la boda."""
    c, p = s.c, s.p
    _decaer(s)
    filas = []
    for a in diario(p):
        o = _otro(s, a['id'])
        filas.append({'id': a['id'], 'nombre': a['nombre'], 'pts': int(a.get('pts') or 0), 'nivel': int(a.get('nivel') or 1),
                      'umbral': umbral(c, nivel_real(a)), 'ult': int(a.get('ult') or 0), 'en_linea': bool(o),
                      'clase': (o.p.get('clase') if o else a.get('clase')), 'genero': (o.p.get('genero') if o else a.get('genero')),
                      'objeto': OBJETO_NIVEL.get(nivel_real(a)),
                      'objeto_nombre': (c.item(OBJETO_NIVEL[nivel_real(a)]) or {}).get('nombre', '') if nivel_real(a) in OBJETO_NIVEL else '',
                      'nivel_nombre': c.s(NOMBRE_NIVEL.get(nivel_real(a), 2993))})
    filas.sort(key=lambda f: (-f['nivel'], -f['pts']))
    return {'t': 'amor', 'lista': filas, 'boda': int(p.get('boda') or 0), 'pareja': int(p.get('pareja') or 0)}


def mandar(s):
    s.mandar(vista(s))


def _decaer(s):
    """3047: "When you don't care about the other person for more than two days, the favorability level will be
    reduced by 20" (cada 2 dias sin sumar)."""
    ahora = time.time()
    for a in diario(s.p):
        ult = float(a.get('ult') or a.get('desde') or ahora)
        n = int((ahora - ult) // (2 * DIA))
        if n > 0:
            a['pts'] = max(0, int(a.get('pts') or 0) - 20 * n)
            a['ult'] = ult + n * 2 * DIA


# ---------------------------------------------------------------- invitar / responder / romper
def invitar(s, nombre):
    """Codigo 1 (C->S 0x52 [1][nombre])."""
    c, p = s.c, s.p
    o = s._en_linea(str(nombre or '').strip())
    if not o or o is s:
        return _ack(s, 0, nombre)
    if (o.p.get('genero') or 'g') == (p.get('genero') or 'g'):
        return _ack(s, 19, o.p['nombre'])
    if entrada(p, o.p['id']) or entrada(o.p, p['id']):
        return _ack(s, 9, o.p['nombre'])
    if len(diario(p)) >= MAX:
        return _ack(s, 3, o.p['nombre'])
    if len(diario(o.p)) >= MAX:
        return _ack(s, 4, o.p['nombre'])
    if getattr(o, 'amor_de', None) is not None and o.amor_de is not s:
        return _ack(s, 2, o.p['nombre'])
    o.amor_de = s
    _ack(s, 5, o.p['nombre'])
    o.mandar({'t': 'amor_pedido', 'nombre': p['nombre'],
              'texto': o.c.s(2984, p['nombre'], defecto=f"{p['nombre']} invites you to add each other to your love diary.")})


def responder(s, ok):
    """Codigos 2 / 3."""
    de = getattr(s, 'amor_de', None)
    s.amor_de = None
    if de is None or not de.p:
        return
    if not ok:
        return _ack(de, 8, s.p['nombre'])
    if len(diario(de.p)) >= MAX or len(diario(s.p)) >= MAX:
        return _ack(de, 3, s.p['nombre'])
    ahora = int(time.time())
    for a, b in ((de, s), (s, de)):
        if not entrada(a.p, b.p['id']):
            diario(a.p).append({'id': b.p['id'], 'nombre': b.p['nombre'], 'pts': 0, 'nivel': 1, 'ult': ahora, 'desde': ahora,
                                'genero': b.p.get('genero'), 'clase': b.p.get('clase')})
        _ack(a, 7, b.p['nombre'], 0)
        a.guardar()
        mandar(a)


def romper(s, pid):
    """Codigo 6: el otro tambien se va (aunque no este conectado); con el conyuge no (3023)."""
    p = s.p
    a = entrada(p, int(pid))
    if not a:
        return _ack(s, 13)
    if int(p.get('pareja') or 0) == a['id']:
        return _ack(s, 17, a['nombre'])
    _quitar(s, a['id'])
    _ack(s, 11, a['nombre'])


def _quitar(s, pid):
    p = s.p
    p['amor'] = [x for x in diario(p) if x['id'] != pid]
    s.guardar()
    mandar(s)
    o = _otro(s, pid)
    if o:
        o.p['amor'] = [x for x in diario(o.p) if x['id'] != p['id']]
        if int(o.p.get('pareja') or 0) == p['id']:
            o.p['pareja'], o.p['boda'] = 0, 0
            o.mandar({'t': 'pareja', 'id': 0})
        o.guardar()
        mandar(o)
    else:
        def f(q):
            q['amor'] = [x for x in q.get('amor') or [] if x.get('id') != p['id']]
            if int(q.get('pareja') or 0) == p['id']:
                q['pareja'], q['boda'] = 0, 0
        s.mundo.partidas.modificar(pid, f)


# ---------------------------------------------------------------- favor y nivel
def sumar(s, pid, n):
    """Suma favor a los dos (14 / 12), con el tope del dia (h)."""
    c = s.c
    o = _otro(s, pid)
    if not o:
        return
    hoy = int(time.time() // DIA)
    for a, b in ((s, o), (o, s)):
        e = entrada(a.p, b.p['id'])
        if not e:
            return
        if e.get('dia') != hoy:
            e['dia'], e['hoy'] = hoy, 0
        pone = max(0, min(int(n), int(_r(c, 'amor_tope_dia')) - int(e.get('hoy') or 0)))
        if not pone:
            continue
        e['pts'] = int(e.get('pts') or 0) + pone
        e['hoy'] = int(e.get('hoy') or 0) + pone
        e['ult'] = int(time.time())
        mandar(a)


def al_matar(s):
    """(h) Cada monstruo que mata uno con el amante en el equipo y cerca: amor_pts_muerte de favor."""
    import equipo as _eq
    eq = _eq.de(s)
    if not eq or not diario(s.p) or s.j is None:
        return
    for a in diario(s.p):
        o = _otro(s, a['id'])
        if o and o.j is not None and _eq.de(o) is eq and o.j.mapa is s.j.mapa \
                and max(abs(o.j.x - s.j.x), abs(o.j.y - s.j.y)) <= _r(s.c, 'amor_distancia'):
            sumar(s, a['id'], _r(s.c, 'amor_pts_muerte'))


def subir(s, pid):
    """Codigo 5: favor >= 愛情[nivel + 1] y el objeto del nivel (3046 / 3008)."""
    import items as _items
    c, p = s.c, s.p
    a = entrada(p, int(pid))
    if not a:
        return _ack(s, 13)
    nv = nivel_real(a)
    if nv >= 9:
        return s.aviso(c.s(3045, defecto='Reached the highest level'), 'malo')
    if int(a.get('pts') or 0) < umbral(c, nv):
        return s.aviso(f"Favorability {a.get('pts', 0)} / {umbral(c, nv)} is required to upgrade.", 'malo')
    obj = OBJETO_NIVEL[nv]
    if _items.cuantos(p, obj) < 1:
        nombre = (c.item(obj) or {}).get('nombre', '')
        return s.aviso(c.s(3008, nombre, 1, defecto=f'{nombre}x1 is required to upgrade!'), 'malo')
    _items.quitar(c, p, obj, 1)
    s.mandar(_items.vista(c, p))
    a['nivel'] = int(a.get('nivel') or 1) + 1
    _ack(s, 15, a['nombre'], a['nivel'])
    mandar(s)
    o = _otro(s, a['id'])
    if o:
        e = entrada(o.p, p['id'])
        if e:
            e['nivel'] = a['nivel']
            _ack(o, 15, p['nombre'], e['nivel'])
            mandar(o)
    else:
        def f(q):
            for e in q.get('amor') or []:
                if e.get('id') == p['id']:
                    e['nivel'] = a['nivel']
        s.mundo.partidas.modificar(a['id'], f)


def max_nivel(p):
    """La condicion 68 MAX_LOVER_RANK: el nivel de amor mas alto (sin el +100)."""
    return max([nivel_real(a) for a in diario(p)] or [0])


# ---------------------------------------------------------------- boda
def accion(s, param):
    """La accion de NPC 58 (婚禮動作): 0 / 1 abre 59850 (codigo 16), 2 divorcio, 3 repetir la boda."""
    c, p = s.c, s.p
    if param in (0, 1):
        cand = [a for a in diario(p) if 3 < int(a.get('nivel') or 1) < 100]
        if not cand:
            return s.aviso(c.s(5899, defecto='Your favorability still needs to be strengthened!'), 'malo')
        s.boda_baile = param == 1
        s.mandar({'t': 'amor_casar', 'lista': [{'id': a['id'], 'nombre': a['nombre']} for a in cand]})
    elif param == 2:
        divorciar(s)
    elif param == 3:
        if not p.get('pareja'):
            return s.aviso(c.s(5903, defecto='You are not married.'), 'malo')
        s.j.mapa.difundir({'t': 'efecto', 'id': s.j.id, 'efecto': 'nivel'})
        s.aviso('The wedding is celebrated again!', 'sistema')


def proponer(s, nombre):
    """Codigo 8 [nombre]: le llega a la otra persona 59870 (codigo 18)."""
    c, p = s.c, s.p
    a = next((x for x in diario(p) if x['nombre'].lower() == str(nombre or '').lower()), None)
    if not a or not 3 < int(a.get('nivel') or 1) < 100:
        return _ack(s, 13)
    if p.get('pareja'):
        return s.aviso(c.s(5709, defecto='You are already married.'), 'malo')
    o = _otro(s, a['id'])
    if not o:
        return _ack(s, 0, a['nombre'])
    if o.p.get('pareja'):
        return s.aviso(f"{a['nombre']} is already married.", 'malo')
    o.boda_de = s
    o.mandar({'t': 'amor_propuesta', 'nombre': p['nombre'],
              'texto': f"{p['nombre']}:{o.c.s(3027, defecto='Are you willing to join hands with me for a lifetime?')}"})
    _ack(s, 5, a['nombre'])


def responder_boda(s, ok):
    """Codigos 9 / 10. (h) La boda gasta el diamante 4993 y la piedra 4994 de los dos (si los tienen)."""
    import items as _items
    de = getattr(s, 'boda_de', None)
    s.boda_de = None
    if de is None or not de.p:
        return
    if not ok:
        return _ack(de, 8, s.p['nombre'])
    ahora = int(time.time())
    grab = {id(a): _grabado_de(a.p) for a in (de, s)}
    for a, b in ((de, s), (s, de)):
        if grab[id(b)]:
            a.p['grabado_pareja'] = {'de': b.p['nombre'], 'texto': grab[id(b)]}
        for obj in (4993, 4994):
            if _items.cuantos(a.p, obj):
                _items.quitar(a.c, a.p, obj, 1)
        e = entrada(a.p, b.p['id'])
        if e and int(e.get('nivel') or 1) < 100:
            e['nivel'] = int(e['nivel']) + 100
        a.p['pareja'], a.p['boda'] = b.p['id'], ahora
        a.mandar({'t': 'pareja', 'id': b.p['id']})
        a.mandar(_items.vista(a.c, a.p))
        a.aviso(f"Congratulations! You and {b.p['nombre']} are now married.", 'nivel')
        a.guardar()
        mandar(a)
    if de.j is not None:
        de.j.mapa.difundir({'t': 'efecto', 'id': de.j.id, 'efecto': 'nivel'})
        de.j.mapa.difundir({'t': 'efecto', 'id': s.j.id, 'efecto': 'nivel'})


def divorciar(s):
    """58[2]: con el Divorce Certificate (4948; 5868 sin el), el conyuge se va del diario (5869)."""
    import items as _items
    c, p = s.c, s.p
    if not p.get('pareja'):
        return s.aviso(c.s(5881, defecto='You are not married.'), 'malo')
    if _items.cuantos(p, 4948) < 1:
        return s.aviso(c.s(5868, defecto='You need a Divorce Certificate.'), 'malo')
    _items.quitar(c, p, 4948, 1)
    pid = int(p['pareja'])
    p['pareja'], p['boda'] = 0, 0
    p.pop('grabado_pareja', None)
    s.mandar({'t': 'pareja', 'id': 0})
    s.mandar(_items.vista(c, p))
    _quitar(s, pid)
    s.aviso('You are divorced.', 'sistema')


def chat(s, texto):
    """El canal Lover (habla 5): al conyuge (C->S 0x126 tipo 13; 1845 [mate])."""
    c, p = s.c, s.p
    if not p.get('pareja'):
        return s.aviso(c.s(1843, defecto='You are not married yet.'), 'malo')
    o = _otro(s, int(p['pareja']))
    msg = {'t': 'chat', 'canal': 'pareja', 'de': p['nombre'], 'texto': str(texto)[:120]}
    s.mandar(msg)
    if o:
        o.mandar(msg)
    else:
        s.aviso(c.s(2982, defecto='The other party is not online.'), 'malo')


def conectado(s):
    """1846 "Your partner %s is online~" al conyuge; el diario de los amantes cambia de en linea."""
    for a in diario(s.p):
        o = _otro(s, a['id'])
        if o and o is not s:
            if int(o.p.get('pareja') or 0) == s.p['id']:
                o.aviso(o.c.s(1846, s.p['nombre'], defecto=f"Your partner {s.p['nombre']} is online~"), 'sistema')
            mandar(o)



# ---------------------------------------------------------------- el grabado del diamante
def _grabado_de(p):
    """El texto del diamante grabado que lleva (el primero), o ''."""
    for x in p['bolsa']:
        if x and x['item'] == DIAMANTE and x.get('grabado'):
            return x['grabado']
    return ''


def grabar(s, k, destino, texto=None):
    """c2s 'grabar' {k: el cuchillo, destino, texto?}: sin texto valida y pide el texto (58851); con texto graba.
    (h) el cuchillo se gasta (1)."""
    import items as _items
    import refuerzo as _ref
    c, p = s.c, s.p
    try:
        k = int(k)
    except (TypeError, ValueError):
        return
    x = p['bolsa'][k] if 0 <= k < len(p['bolsa']) else None
    it = c.item(x['item']) if x else None
    if not it or _items.datos(it).get('使用公式') != '41':
        return
    obj, donde = _ref._destino(s, destino)
    if not obj or donde[0] != 'bolsa' or obj['item'] != DIAMANTE:
        return s.aviso(c.s(3034, defecto='Unable to annotate this item'), 'malo')
    if obj.get('grabado'):
        return s.aviso(c.s(3035, defecto='This prop has been noted'), 'malo')
    if texto is None:
        return s.mandar({'t': 'grabar_texto', 'k': k, 'destino': {'cont': 'bolsa', 'k': donde[1]}, 'max': GRABADO_MAX})
    texto = ' '.join(str(texto).split())[:GRABADO_MAX]
    if not texto:
        return
    obj['grabado'] = texto
    x['cant'] -= 1
    if x['cant'] <= 0:
        p['bolsa'][k] = None
    s.mandar(_items.vista(c, p))
    s.aviso('The words are carved into the Diamond. After the wedding they will shine on your partner\'s ring.', 'sistema')
    s.guardar()


# ---------------------------------------------------------------- Love Call
def _vetado(c, mapa):
    import etapas as _etapas
    return (mapa is None or mapa.id in VETADOS or mapa.clave != mapa.id or _etapas.es_etapa(c, mapa.id)
            or bool(c.datos_mapa(mapa.id).get('進入需求物品')))


def puede_llamar(s):
    """El error de Love Call antes de lanzarlo, o None."""
    c, p = s.c, s.p
    if not p.get('pareja'):
        return c.s(1843, defecto='You are not married yet.')
    o = _otro(s, int(p['pareja']))
    if not o or o.j is None:
        return c.s(2982, defecto='The other party is not online.')
    import items as _items
    if _items.cuantos(p, FRAGMENTO) < 1:
        return f"You need {(c.item(FRAGMENTO) or {}).get('nombre', 'Diamond Fragments')} to call your partner."
    if _vetado(c, s.j.mapa) or _vetado(c, o.j.mapa):
        return 'Love Call cannot be used here, or your partner is in a restricted map (such as a dungeon).'
    if getattr(o, 'llamada_de', None) and time.time() < o.llamada_de[1]:
        return 'Your partner has not answered your last call yet.'
    return None


def llamar(s):
    """El efecto de 6421 (公式 18): gasta el fragmento y le pregunta al conyuge (24250 / 948)."""
    import items as _items
    c, p = s.c, s.p
    err = puede_llamar(s)
    if err:
        return s.aviso(err, 'malo')
    o = _otro(s, int(p['pareja']))
    _items.quitar(c, p, FRAGMENTO, 1)
    s.mandar(_items.vista(c, p))
    o.llamada_de = (p['id'], time.time() + _r(c, 'amor_llamada_s'))
    o.mandar({'t': 'amor_llamada', 'nombre': p['nombre'], 'texto': o.c.s(948, p['nombre'])})
    s.aviso(f"Your call reaches {o.p['nombre']}...", 'sistema')


def responder_llamada(s, ok):
    """netcommand(24, 1 | 0): el conyuge va (o no) a donde esta quien llamo."""
    pedido = getattr(s, 'llamada_de', None)
    s.llamada_de = None
    if not pedido or time.time() > pedido[1]:
        return s.aviso('The call has expired.', 'malo') if ok and pedido else None
    o = _otro(s, pedido[0])
    if o is None or o.j is None:
        return s.aviso(s.c.s(2982, defecto='The other party is not online.'), 'malo')
    if not ok:
        return o.aviso(f"{s.p['nombre']} did not answer your call.", 'malo')
    if s.j is None or s.j.muerto or o.j.muerto:
        return s.aviso('You cannot answer the call right now.', 'malo')
    if _vetado(s.c, s.j.mapa) or _vetado(s.c, o.j.mapa):
        return s.aviso('Love Call cannot take you there.', 'malo')
    mid, x, y = o.j.mapa.id, o.j.x, o.j.y
    s.mandar({'t': 'dialogo_fin'})
    s.entrar_mapa(mid, x, y)
    if s.j is not None:
        s.j.mapa.difundir({'t': 'efecto', 'id': s.j.id, 'efecto': 'nivel'})
    o.aviso(f"{s.p['nombre']} answers your call!", 'sistema')


import content as _contenido
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)
