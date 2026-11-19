"""Los nucleos estelares / "Star core system" (星牌, ventana 70010, Alt+Y). Ver docs/re/notas_estrellas.md.

Datos (import 'estrellas'): star_client.xml (los 572 nucleos: stats, 轉化獲得 = poder al convertir, 升級所需) y su canje,
star_serv.xml (casillas del astrolabio por nivel, premios del bingo y las 7 loterias con sus probabilidades).
Id de un nucleo = rango*10000 + nombre*100 + nivel (FUN_006b7570); 99901 es el fragmento.

Estado del personaje p['estrellas']: temp (20, los resultados de la adivinacion), alm (10, el almacen), astro (8, el
astrolabio: suman sus stats), mejora (la casilla de subir de nivel), frag (fragmentos), poder (poder estelar), nivel (el
romano I..V de la adivinacion), extras (tiradas extra por nivel), bingo (9 cartas, abiertas, premios cobrados), auto.

Lo que es del cliente o de los datos: costos y probabilidades de cada loteria, el canje, las casillas por nivel, los
premios del bingo por lineas, el costo de subir (el 升級所需 de la fila del nivel siguiente, lo que muestra el cliente),
el AG de la tirada dorada (25) y del bingo (3, tooltip 70211), los mensajes 3941..3968.
Lo que decidia el servidor original y aca es (h), con reglas:
- 上升機率: la probabilidad de pasar al romano siguiente despues de adivinar; si no, vuelve a I (regla
  estrellas_falla_vuelve; 0 = se queda).
- Las tiradas extra (premio de 6 lineas "IV extra", la tirada AG "con chance de V directa" con su 上升機率) dejan usar el
  boton IV / V sin estar en ese nivel, pagando su precio (estrellas_extra_gratis) y sin cambiar el nivel; la V extra
  tira la loteria 102.
- El bingo: 9 cartas distintas del tarot (1..15); se abre la casilla de la carta que sale al adivinar (o una al azar por
  3 AG); "Receive" cobra los premios de las lineas alcanzadas que no se cobraron; Reset arma otro tablero gratis.
- Convertir todo: los nucleos de la zona temporal pasan a poder y los fragmentos al contador.
- Mover a una casilla ocupada intercambia.
- La auto-adivinacion tira de una vez hasta llenar la zona temporal o quedarse sin plata.
"""
import json
import random

TEMP, ALM, ASTRO = 20, 10, 8
FRAG = 99901
TAROT = list(range(1, 16))
# id de carta -> string (FUN_006d57b0)
NOMBRE_S = {**{i: 3907 + i for i in range(1, 16)}, 98: 3923, 99: 3924, **{i: 3909 + i for i in range(16, 28)}}
RANGO_S = {1: 3903, 3: 3904, 5: 3905, 7: 3906, 9: 3907}
# stat de star_client -> (string del tooltip FUN_006d5600, estadistica nuestra)
STAT = {1: (561, 'hp'), 3: (562, 'mp'), 8: (2129, 'atk'), 10: (2114, 'def'), 11: (522, 'matk'), 12: (523, 'mdef'),
        13: (524, 'precision'), 14: (525, 'agilidad'), 18: (532, 'el_rayo'), 19: (533, 'el_fuego'), 20: (534, 'el_hielo'),
        21: (535, 'el_corrosion'), 22: (536, 'res_rayo'), 23: (537, 'res_fuego'), 24: (538, 'res_hielo'),
        25: (539, 'res_corrosion'), 26: (526, 'res_cuerpo'), 27: (527, 'res_mente'), 40: (528, 'critico'),
        63: (2266, 'directo'), 64: (2071, 'bloqueo')}
AG_DORADA, AG_BINGO = 25, 3
CERRADA = 'The level is not high enough and cannot be opened.'      # tooltip de los candados (70035)
FALTA = 'Not enough materials.'                                     # (el cliente solo apaga el boton)
LINEAS = [(0, 1, 2), (3, 4, 5), (6, 7, 8), (0, 3, 6), (1, 4, 7), (2, 5, 8), (0, 4, 8), (2, 4, 6)]


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


rango = lambda x: x // 10000
nombre = lambda x: (x // 100) % 100
nivel = lambda x: x % 100


# ---------------------------------------------------------------- datos
def carta(c, x):
    def f():
        r = c.q1('select datos from estrellas where id=?', (int(x),))
        return json.loads(r['datos']) if r else None
    return c._c(('estrella', int(x)), f)


def serv(c, clave):
    def f():
        r = c.q1('select datos from estrellas_serv where clave=?', (clave,))
        return json.loads(r['datos']) if r else ({} if clave == 'loterias' else [])
    return c._c(('estrellas_serv', clave), f)


def canjes(c, grupo):
    def f():
        return [dict(json.loads(r['datos']), id=r['id']) for r in
                c.q('select id, datos from estrellas_canje where grupo=? order by id', (int(grupo),))]
    return c._c(('estrellas_canje', int(grupo)), f)


def nombre_de(c, x):
    return f"{c.s(RANGO_S.get(rango(x), 3948))} {c.s(NOMBRE_S.get(nombre(x), 3948))}"


def catalogo(c):
    """Lo que el cliente original lee de star_client.xml: nombre, efecto, poder al convertir y costo de subir."""
    def f():
        out = {}
        for r in c.q('select id, datos from estrellas'):
            d = json.loads(r['datos'])
            sig = carta(c, r['id'] + 1) if d['nivel'] < 10 else None
            out[r['id']] = {'nombre': nombre_de(c, r['id']), 'nivel': d['nivel'], 'turn': d['turn'],
                            'sube': sig['upgrade'] if sig else 0,
                            'props': [[c.s(STAT[t][0]) if t in STAT else str(t), v] for t, v in d['props']]}
        canje = {g: [{'producto': x['producto'], 'materiales': x['materiales']} for x in canjes(c, g)] for g in (1, 2)}
        return {'cartas': out, 'canje': canje, 'bingo': serv(c, 'bingo'),
                'premios': {1: c.s(3945), 4: c.s(3946)}, 'abre': serv(c, 'abre'),
                'loterias': {k: {'moneda': v['moneda'], 'costo': v['costo']} for k, v in serv(c, 'loterias').items()},
                'textos': {i: c.s(i) for i in (3937, 3938, 3939, 3940, 3947, 3952, 3953, 3954, 3955)}}
    return c._c(('estrellas_cat',), f)


# ---------------------------------------------------------------- estado
def estado(p):
    e = p.setdefault('estrellas', {})
    for k, n in (('temp', TEMP), ('alm', ALM), ('astro', ASTRO)):
        v = e.setdefault(k, [0] * n)
        v.extend([0] * (n - len(v)))
    e.setdefault('extras', [0] * 5)
    for k in ('mejora', 'frag', 'poder', 'auto'):
        e.setdefault(k, 0)
    e.setdefault('nivel', 1)
    b = e.setdefault('bingo', {})
    if not b.get('cartas'):
        _bingo_nuevo(e)
    e.setdefault('canje', None)
    return e


def _bingo_nuevo(e):
    e['bingo'] = {'cartas': random.sample(TAROT, 9), 'abiertas': [0] * 9, 'cobradas': []}


def abiertas(c, p):
    """Casillas del astrolabio abiertas por el nivel del personaje (等級開啟)."""
    nv = _n(p.get('nivel'), 1)
    return min(ASTRO, sum(1 for _, lv in serv(c, 'abre') if nv >= lv)) if serv(c, 'abre') else 1


def lineas(e):
    a = e['bingo']['abiertas']
    return sum(1 for l in LINEAS if all(a[i] for i in l))


def vista(s):
    c, p = s.c, s.p
    e = estado(p)
    pt = s.mundo.partidas
    return {'t': 'estrellas', 'nivel': e['nivel'], 'abiertas': abiertas(c, p), 'temp': e['temp'], 'alm': e['alm'],
            'astro': e['astro'], 'mejora': e['mejora'], 'frag': e['frag'], 'poder': e['poder'], 'extras': e['extras'],
            'bingo': {'cartas': e['bingo']['cartas'], 'abiertas': e['bingo']['abiertas'], 'lineas': lineas(e),
                      'cobradas': e['bingo']['cobradas']},
            'auto': e['auto'], 'canje': e['canje'], 'oro': _n(p.get('oro')), 'ag': pt.ag(s.usuario)}


def bono(c, p):
    """Los stats de los nucleos del astrolabio."""
    out = {}
    e = p.get('estrellas') or {}
    for x in (e.get('astro') or [])[:abiertas(c, p)]:
        d = carta(c, x) if x else None
        for t, v in (d or {}).get('props') or []:
            k = STAT.get(t, (0, None))[1]
            if k:
                out[k] = out.get(k, 0) + v
    return out


def _cambio_stats(s):
    s.j.recalcular()
    s.mandar({'t': 'ficha', **__import__('character').ficha(s.c, s.p, s.j.d)})
    s.j.yo()


# ---------------------------------------------------------------- adivinar
def _regla(c, k):
    return _n(c.regla(k))


def _pagar(s, lot):
    c, p = s.c, s.p
    costo = _n(lot.get('costo'))
    if lot.get('moneda') == 9:
        pt = s.mundo.partidas
        if pt.ag(s.usuario) < costo or pt.sumar_ag(s.usuario, -costo) is None:
            s.aviso(c.s(839, defecto="You don't have enough Angel Gold to purchase."), 'malo')
            return False
        s.mandar(s._mall_saldos())
        return True
    if _n(p.get('oro')) < costo:
        s.aviso(c.s(379, defecto='Not enough money'), 'malo')
        return False
    p['oro'] = _n(p.get('oro')) - costo
    return True


def _sortear(lot):
    cartas = lot.get('cartas') or []
    tot = sum(pr for _, pr in cartas)
    r = random.random() * tot
    for x, pr in cartas:
        r -= pr
        if r < 0:
            return x
    return cartas[-1][0] if cartas else 0


def _tirar(s, lot_id, gratis=False):
    """Una tirada de la loteria lot_id: paga, sortea, pone el nucleo en la zona temporal y abre el bingo. -> id o None."""
    c, e = s.c, estado(s.p)
    lot = serv(c, 'loterias').get(str(lot_id))
    if not lot:
        return None
    if 0 not in e['temp']:
        s.aviso(c.s(3949), 'malo')
        return None
    if not gratis and not _pagar(s, lot):
        return None
    x = _sortear(lot)
    e['temp'][e['temp'].index(0)] = x
    b = e['bingo']
    if nombre(x) in b['cartas']:
        b['abiertas'][b['cartas'].index(nombre(x))] = 1
    return x


def adivinar(s, b):
    """C->S 0x16 [109][b]: b 1..5 el boton romano, 101 la tirada AG."""
    c, e = s.c, estado(s.p)
    b = _n(b)
    lots = serv(c, 'loterias')
    if b == 101:
        x = _tirar(s, 101)
        if x is not None and random.random() * 10000 < _n(lots.get('101', {}).get('sube')):
            e['extras'][4] += 1
    elif 1 <= b <= 5:
        if b == e['nivel']:
            x = _tirar(s, b)
            if x is not None:
                if random.random() * 10000 < _n(lots.get(str(b), {}).get('sube')):
                    e['nivel'] = min(5, b + 1)
                elif _regla(c, 'estrellas_falla_vuelve'):
                    e['nivel'] = 1
        elif e['extras'][b - 1] > 0:
            x = _tirar(s, 102 if b == 5 else b, gratis=bool(_regla(c, 'estrellas_extra_gratis')))
            if x is not None:
                e['extras'][b - 1] -= 1
        else:
            return
    else:
        return
    if x:
        s.aviso(f"{nombre_de(c, x)} Lv{nivel(x)}" if x != FRAG else nombre_de(c, x), 'sistema')
        import pase as _pase
        _pase.evento(s, 'estrella')                # 抽取星核類 (el pase de AL2 TW)
    _enviar(s, oro=True)


def auto(s):
    """0x16 [109][13]: tira en el nivel actual hasta llenar la zona temporal o quedarse sin plata (h: de una vez)."""
    c, e = s.c, estado(s.p)
    e['auto'] = 1
    s.mandar(vista(s))
    for _ in range(TEMP):
        if 0 not in e['temp']:
            break
        b = e['nivel']
        x = _tirar(s, b)
        if x is None:
            break
        if random.random() * 10000 < _n(serv(c, 'loterias').get(str(b), {}).get('sube')):
            e['nivel'] = min(5, b + 1)
        elif _regla(c, 'estrellas_falla_vuelve'):
            e['nivel'] = 1
    e['auto'] = 0
    _enviar(s, oro=True)


def convertir_todo(s):
    """0x16 [109][15]: la zona temporal a poder estelar (los fragmentos, al contador: 3953)."""
    c, e = s.c, estado(s.p)
    for i, x in enumerate(e['temp']):
        if not x:
            continue
        if x == FRAG:
            e['frag'] += 1
        else:
            e['poder'] += _n((carta(c, x) or {}).get('turn'))
        e['temp'][i] = 0
    _enviar(s)


# ---------------------------------------------------------------- mover (0x14D)
def _cont(e, tipo):
    return {1: e['temp'], 2: e['alm'], 3: e['astro']}.get(tipo)


MOVS = {1: (1, 2), 2: (2, 1), 3: (2, 3), 4: (2, 4), 5: (3, 4), 6: (3, 2), 7: (4, 3), 8: (4, 2), 9: (1, 1), 10: (2, 2),
        11: (3, 3)}


def mover(s, accion, a, b):
    """C->S 0x14D [accion][a][b] (indices desde 1; b = -1: la primera libre). Tipos: 1 temp, 2 almacen, 3 astrolabio,
    4 mejora."""
    c, p = s.c, s.p
    e = estado(p)
    mv = MOVS.get(_n(accion))
    if not mv:
        return
    de, a_ = mv
    i, j = _n(a) - 1, _n(b, -1)
    j = j - 1 if j > 0 else -1
    # origen
    if de == 4:
        x = e['mejora']
    else:
        src = _cont(e, de)
        if not 0 <= i < len(src):
            return
        x = src[i]
    if not x:
        return
    if x == FRAG and a_ != 1:
        return s.aviso(c.s(3950), 'malo')
    # destino
    if a_ == 4:
        y = e['mejora']
        e['mejora'] = x
        _poner(e, de, i, y)
        return _enviar(s, stats=de == 3)
    dst = _cont(e, a_)
    if a_ == 3:
        n_ab = abiertas(c, p)
        if j < 0:
            j = next((k for k in range(n_ab) if not dst[k]), -1)
        if not 0 <= j < n_ab:
            return s.aviso(CERRADA, 'malo')
        if any(k != j and (de != 3 or k != i) and dst[k] and nombre(dst[k]) == nombre(x) for k in range(ASTRO)):
            return s.aviso(c.s(3968), 'malo')
    elif j < 0:
        j = next((k for k in range(len(dst)) if not dst[k]), -1)
        if j < 0:
            return s.aviso(c.s(3951 if a_ == 2 else 3949), 'malo')
    if not 0 <= j < len(dst):
        return
    if de == a_ and i == j:
        return
    y = dst[j]
    if y == FRAG and de != 1:
        return s.aviso(c.s(3950), 'malo')
    if y and de == 3 and any(k != i and e['astro'][k] and nombre(e['astro'][k]) == nombre(y) for k in range(ASTRO)):
        return s.aviso(c.s(3968), 'malo')
    dst[j] = x
    _poner(e, de, i, y)
    _enviar(s, stats=3 in (de, a_))


def _poner(e, tipo, i, x):
    if tipo == 4:
        e['mejora'] = x
    else:
        _cont(e, tipo)[i] = x


# ---------------------------------------------------------------- subir de nivel
def subir(s):
    """0x16 [109][12]: el nucleo de la casilla de mejora sube un nivel con el 升級所需 de la fila siguiente."""
    c, e = s.c, estado(s.p)
    x = e['mejora']
    if not x or x == FRAG or nivel(x) >= 10:
        return
    sig = carta(c, x + 1)
    if not sig:
        return
    if e['poder'] < sig['upgrade']:
        return s.aviso(c.s(3967), 'malo')
    e['poder'] -= sig['upgrade']
    e['mejora'] = x + 1
    s.aviso(f"{nombre_de(c, x)} Lv{nivel(x) + 1}", 'sistema')
    _enviar(s)


# ---------------------------------------------------------------- bingo
def bingo_ag(s):
    """0x16 [109][17]: 3 AG abren una casilla cerrada al azar."""
    c, e = s.c, estado(s.p)
    cerradas = [i for i, a in enumerate(e['bingo']['abiertas']) if not a]
    if not cerradas or not _pagar(s, {'moneda': 9, 'costo': AG_BINGO}):
        return
    e['bingo']['abiertas'][random.choice(cerradas)] = 1
    _enviar(s)


def bingo_cobrar(s):
    """0x16 [109][16]: los premios (賓果獎勵) de las lineas alcanzadas que no se cobraron."""
    c, e = s.c, estado(s.p)
    L = lineas(e)
    dio = []
    for nl, tipo, cant in serv(c, 'bingo'):
        if nl <= L and nl not in e['bingo']['cobradas']:
            e['bingo']['cobradas'].append(nl)
            if tipo == 1:
                e['poder'] += cant
            elif tipo == 4:
                e['extras'][3] += cant
            dio.append(f"{c.s(3945 if tipo == 1 else 3946)} x{cant}")
    if dio:
        s.aviso(', '.join(dio), 'sistema')
    _enviar(s)


def bingo_reset(s):
    _bingo_nuevo(estado(s.p))
    _enviar(s)


# ---------------------------------------------------------------- canje (0x14E)
def canje_pedir(s, grupo, indice):
    """C->S 0x14E [grupo][indice]: elige los materiales (los fragmentos del contador; del almacen, los del mismo rango y
    nombre con nivel >= el pedido, el de menor nivel primero) y manda la lista (S->C 395 tipo 10)."""
    c, e = s.c, estado(s.p)
    lista = canjes(c, _n(grupo))
    k = _n(indice) - 1
    if not 0 <= k < len(lista):
        return
    rec = lista[k]
    usar, libres = [], list(range(ALM))
    for mat, cant in rec['materiales']:
        if mat == FRAG:
            if e['frag'] < cant:
                return s.aviso(FALTA, 'malo')
            usar.append({'casilla': 0, 'cant': cant, 'id': mat})
            continue
        ok = sorted((e['alm'][i], i) for i in libres if e['alm'][i] and e['alm'][i] // 100 == mat // 100
                    and nivel(e['alm'][i]) >= nivel(mat))
        if len(ok) < cant:
            return s.aviso(FALTA, 'malo')
        for x, i in ok[:cant]:
            libres.remove(i)
            usar.append({'casilla': i + 1, 'cant': 1, 'id': x})
    e['canje'] = {'grupo': _n(grupo), 'indice': k + 1, 'usar': usar, 'producto': rec['producto']}
    nombres = ' + '.join(f"{nombre_de(c, u['id'])}" + (f" x{u['cant']}" if u['cant'] > 1 else f" Lv{nivel(u['id'])}")
                         for u in usar)
    s.mandar(dict(vista(s), canje_texto=c.s(3952, nombres, nombre_de(c, rec['producto']))))


def canje_confirmar(s, ok):
    c, e = s.c, estado(s.p)
    cj, e['canje'] = e['canje'], None
    if not cj or not ok:
        return _enviar(s)
    for u in cj['usar']:                         # se revalida: el almacen pudo cambiar
        if u['id'] == FRAG:
            if e['frag'] < u['cant']:
                return _enviar(s)
        elif e['alm'][u['casilla'] - 1] != u['id']:
            return _enviar(s)
    libre = next((i for i in range(ALM) if not e['alm'][i] or any(u['casilla'] == i + 1 for u in cj['usar'])), -1)
    if libre < 0:
        s.aviso(c.s(3951), 'malo')
        return _enviar(s)
    for u in cj['usar']:
        if u['id'] == FRAG:
            e['frag'] -= u['cant']
        else:
            e['alm'][u['casilla'] - 1] = 0
    libre = e['alm'].index(0)
    e['alm'][libre] = cj['producto']
    s.aviso(c.s(3965), 'sistema')
    _enviar(s)


# ---------------------------------------------------------------- envio
def _enviar(s, stats=False, oro=False):
    if stats:
        _cambio_stats(s)
    if oro:
        import items as _items
        s.mandar(_items.vista(s.c, s.p))
    s.mandar(vista(s))


def comando(s, b):
    b = _n(b)
    if 1 <= b <= 5 or b == 101:
        adivinar(s, b)
    elif b == 12:
        subir(s)
    elif b == 13:
        auto(s)
    elif b == 15:
        convertir_todo(s)
    elif b == 16:
        bingo_cobrar(s)
    elif b == 17:
        bingo_ag(s)
    elif b == 18:
        bingo_reset(s)
    elif b in (20, 21):
        canje_confirmar(s, b == 20)


import content as _contenido
for _k, _v in {'estrellas_falla_vuelve': 1, 'estrellas_extra_gratis': 0}.items():
    _contenido.REGLAS.setdefault(_k, _v)
