"""La bolsa, el equipo, usar objetos, tiendas y botin.

La bolsa es una lista de casillas (None o {'item', 'cant'}). El equipo es
{ranura: {'item', 'cant'}}. Lo que se usa (pociones, comida) aplica su
常駐法術: un hechizo de magic.xml con hp/mp y HP定義/MP定義 (數值 = puntos,
百分比 = %): Low Potency Red Potion (4501) = +150 HP.
"""
import functools
import json
import random
import re

import character as _pj


def info(c, i):
    it = c.item(i)
    if not it:
        return None
    nombre = it['nombre']
    pre = (it.get('prefijo') or '').strip()
    if pre and pre.lower().rstrip(':') not in ('plain', 'weak', ''):
        nombre = f'{pre} {nombre}'.replace(': ', ' ')
    out = {'id': it['id'], 'nombre': nombre, 'icono': it['icono'], 'categoria': it['categoria'], 'ranura': it['ranura'],
           'nivel_req': it['nivel_req'], 'clases': it.get('clases') or [], 'precio': it['precio'],
           'venta': it['venta'], 'apilable': it['apilable'], 'usable': it['usable'],
           'stats': it.get('stats') or {}, 'desc': it.get('descripcion') or ''}
    if out['desc'].strip() == '%s' and it.get('categoria') in ('紅包', '禮物', '扭蛋'):
        out['desc'] = desc_caja(c, it)       # el cliente pone ahi lo que trae la caja
    if it.get('genero'):
        out['genero'] = it['genero']        # 限男性 / 限女性 (el probador del mall y equipar)
    import conjuntos as _set
    sid = _set.de_item(c, it['id'])
    if sid:
        out['set'] = sid                    # pieza de un set (el tooltip pide el bloque con 'conjunto')
    if it.get('categoria') == '強化道具' and datos(it).get('使用公式') != '37':
        out['refuerzo'] = True              # piedra de refuerzo: el cliente pasa al cursor de refuerzo (modo 14)
    if it.get('categoria') == '寶石':
        out['cursor'] = 'gema'              # gema: cursor de engarce (modo 12)
    elif it.get('categoria') == '重鑄道具':
        out['cursor'] = 'recast'            # martillo de recast (modo 28)
    elif datos(it).get('使用公式') == '22':
        out['cursor'] = 'quitar_verde'      # quitar un verde (modo 32)
    elif datos(it).get('使用公式') == '39':
        out['cursor'] = 'quitar_gema'       # Gem Remover (modo 35)
    if datos(it).get('使用公式') == '33':
        out['sopa'] = True                  # sopa de potencial: antes el popup 59401 con la probabilidad (2786)
    if datos(it).get('使用公式') == '28':
        out['exp_propia'] = True            # esencia de EXP: mascota o uno mismo (58800)
    if datos(it).get('使用公式') == '34':
        out['cursor'] = 'manteca'           # Pet Butter: sobre el objeto mascota (59410)
    if datos(it).get('使用公式') == '50':
        out['cursor'] = 'evo_sec'           # Fusion Of Secondary Pet Evolution Feed: sobre la mascota principal
    if datos(it).get('使用公式') == '41':
        out['cursor'] = 'grabar'            # Oath Carving Knife: sobre el diamante 4993 (cursor 0x24)
    if datos(it).get('使用公式') == '21':
        out['cursor'] = 'mender'            # Stellar Mender / 7★..9★ Mender: sobre el equipo
    if out['desc'].strip() == '%s':
        out['desc'] = ''                    # el cliente arma el texto de las cajas con su contenido
    # los codigos de imagen del texto del cliente (/s#050050/i#00595536: tamano e icono en linea) no se dibujan
    out['desc'] = re.sub(r'/s#[0-9a-fA-F]{6}|/i#[0-9a-fA-F]+', '', out['desc'])
    d = datos(it)
    if it.get('categoria') in ('紅包', '禮物', '扭蛋') or d.get('使用公式') == '26':
        caja = contenido_caja(c, _n(d.get('動態資料1')))
        if caja:
            def nom(i):
                x = c.item(i)
                return x['nombre'] if x else f'Item {i}'
            out['caja'] = {'todo': caja['todo'], 'items': [
                {'nombre': nom(i), 'cant': n, 'pct': None if caja['todo'] else round(100 * pp / caja['factor'], 2)}
                for i, n, pp in caja['items'][:14]], 'mas': max(0, len(caja['items']) - 14)}
    if d.get('使用公式') == '49':
        out['cargas_max'] = cargas_de(it)
    if it.get('categoria') == '配方' and _n(d.get('動態資料1')):
        out['receta'] = _n(d.get('動態資料1'))      # el id de make.xml (Has learned / right click to learn)
    if d.get('使用公式') == '10':
        out['revive'] = True
    if it.get('usable') and d.get('使用公式') in (None, '', '49') and d.get('使用目標') in (None, ''):
        ef = efecto_uso(c, it)
        if ef:                              # para la barra de pociones (58500): que cura y cuanto
            out['cura'] = {k: ef[k] for k in ('hp', 'mp', 'hp_pct', 'mp_pct') if k in ef}
    return out


def cuantos(p, item):
    n = sum(x['cant'] for x in p['bolsa'] if x and x['item'] == int(item))
    return n + int((p.get('ocultos') or {}).get(str(item), 0))


def oculto(c, item):
    it = c.item(item)
    return bool(it and it.get('categoria') in ('隱藏', '任務'))


def agregar(c, p, item, cant=1):
    """Pone `cant` del objeto en la bolsa; devuelve lo que no entro."""
    it = c.item(item)
    if not it:
        return cant
    import puesto as _puesto
    if int(item) in _puesto.TARJETAS:            # el objeto escondido de la tarjeta de puesto: a la casilla 0x125
        _puesto.usar_tarjeta(c, p, item)
        return 0
    if it.get('categoria') == '隱藏':
        o = p.setdefault('ocultos', {})
        o[str(item)] = int(o.get(str(item), 0)) + cant
        if int(it.get('duracion_min') or 0) > 0:     # los marcadores ocultos con 持續時間 (diarios: 1440) vencen (h)
            import time as _t
            p.setdefault('ocultos_vence', {}).setdefault(str(item), int(_t.time() + int(it['duracion_min']) * 60))
        return 0
    tope = max(1, it.get('apilable') or 1)
    cargas = cargas_de(it)
    if cargas:
        tope = 1
    if tope > 1 and not it.get('duracion_min'):
        for x in p['bolsa']:
            if x and x['item'] == int(item) and x['cant'] < tope and not x.get('vence'):
                pone = min(cant, tope - x['cant'])
                x['cant'] += pone
                cant -= pone
                if not cant:
                    return 0
    dura = int(it.get('duracion_min') or 0)
    for k, x in enumerate(p['bolsa']):
        if x is None:
            pone = min(cant, tope)
            p['bolsa'][k] = {'item': int(item), 'cant': pone}
            if cargas:
                p['bolsa'][k]['cargas'] = cargas
            if dura > 0:     # 持續時間 (item.xml time, minutos): vence desde que se obtiene (notas_boda_durabilidad §3.3, h)
                import time as _t
                p['bolsa'][k]['vence'] = int(_t.time() + dura * 60)
            cant -= pone
            if not cant:
                return 0
    return cant


def colocar(c, p, x, k=None):
    """Pone la casilla x ({'item', 'cant', 'cargas'?, 'vence'?...}) en la bolsa: en la casilla k (que tiene que
    estar vacia) o donde entre. Lo que vence o tiene cargas no se apila. Todo o nada: True si entro."""
    bol = p['bolsa']
    # lo que vence, tiene cargas o datos propios (mascota, verdes, gemas, +N, durabilidad, EXP guardada) no se apila
    propio = any(x.get(a) is not None for a in x if a not in ('item', 'cant'))
    if k is not None:
        if not (0 <= k < len(bol)) or bol[k] is not None:
            return False
        tope = max(1, (c.item(x['item']) or {}).get('apilable') or 1)
        if x['cant'] > tope and not propio:
            return False
        bol[k] = dict(x)
        return True
    if propio or (c.item(x['item']) or {}).get('categoria') == '隱藏':
        if (c.item(x['item']) or {}).get('categoria') == '隱藏':
            return agregar(c, p, x['item'], x['cant']) == 0
        for i, y in enumerate(bol):
            if y is None:
                bol[i] = dict(x)
                return True
        return False
    if not cabe(c, p, x['item'], x['cant']):
        return False
    agregar(c, p, x['item'], x['cant'])
    return True


def vencer(c, p, ahora=None):
    """Saca lo que vencio (有效期限 del mall) de la bolsa, PD / PD 2, el equipo y el Mall Inventory.
    Devuelve ([nombres], si cambio el equipo)."""
    import time as _t
    ahora = ahora or _t.time()
    fuera, eq_cambio = [], False
    nom = lambda x: (info(c, x['item']) or {}).get('nombre', f"Item {x['item']}")
    for lista in (p['bolsa'], p.get('pd') or [], p.get('pd2') or []):     # mochila, Dress up y Dress up 2
        for k, x in enumerate(lista):
            if x and x.get('vence') and x['vence'] <= ahora:
                fuera.append(nom(x))
                lista[k] = None
    eq = p.get('equipo') or {}
    for r, x in list(eq.items()):
        if x and x.get('vence') and x['vence'] <= ahora:
            fuera.append(nom(x))
            del eq[r]
            eq_cambio = True
    ov = p.get('ocultos_vence') or {}
    for i, t in list(ov.items()):
        if t <= ahora:
            (p.get('ocultos') or {}).pop(i, None)
            del ov[i]
    mb = p.get('mall_bolsa') or []
    quedan = [x for x in mb if not (x.get('vence') and x['vence'] <= ahora)]
    if len(quedan) != len(mb):
        fuera += [nom(x) for x in mb if x not in quedan]
        p['mall_bolsa'] = quedan
    return fuera, eq_cambio


def cabe(c, p, item, cant=1):
    """Si `cant` del objeto entra en la bolsa (sin tocarla)."""
    import copy
    return agregar(c, copy.deepcopy(p), item, cant) == 0


def quitar(c, p, item, cant=1):
    """Saca `cant` del objeto (primero de los ocultos). Devuelve cuantos saco."""
    sacados = 0
    o = p.setdefault('ocultos', {})
    if o.get(str(item)):
        k = min(cant, int(o[str(item)]))
        o[str(item)] = int(o[str(item)]) - k
        if not o[str(item)]:
            del o[str(item)]
            (p.get('ocultos_vence') or {}).pop(str(item), None)
        sacados += k
    for k, x in enumerate(p['bolsa']):
        if sacados >= cant:
            break
        if x and x['item'] == int(item):
            s = min(cant - sacados, x['cant'])
            x['cant'] -= s
            sacados += s
            if not x['cant']:
                p['bolsa'][k] = None
    return sacados


def vista(c, p):
    def uno(x):
        if not x:
            return None
        i = info(c, x['item']) or {'id': x['item'], 'nombre': f"Item {x['item']}", 'icono': 0}
        i = dict(i, cant=x['cant'])
        if x.get('cargas') is not None:
            i['cargas'] = x['cargas']
        if x.get('vence'):
            i['vence'] = x['vence']
        import durabilidad as _dur
        dv = _dur.vista(c, x)
        if dv:
            i['dur'] = dv                            # 2269 "Durability %d /" y el tinte del icono
        if x.get('verdes'):                          # los atributos verdes (verdes.py)
            import verdes as _ver
            i['verdes'] = _ver.vista(c, x)
        if x.get('gemas'):                           # las gemas engarzadas (699 "Inlaid gem (%d / %d)")
            import gemas as _gem
            i['gemas'] = [(info(c, g) or {}).get('nombre', '') for g in x['gemas']]
            i['huecos'] = _gem.huecos(c, x)
            i['gemas_bono'] = _gem.bono(c, x)
        import refuerzo as _ref
        if _ref.reforzable(c, x):
            i['reforzable'] = True                   # (la herencia de refuerzo, herencia.py, elige entre estos)
        if x.get('ref'):                             # el +N (refuerzo.py) y lo que suma
            i['ref'] = x['ref']
            i['ref_bono'] = _ref.bono(c, x)
            i['nombre'] = f"{i['nombre']} +{x['ref']}"
        if x.get('grabado'):                         # el diamante grabado (amor.grabar): /c$9%s/c*
            i['grabado'] = x['grabado']
        elif x['item'] in (4996, 4997) and (p.get('grabado_pareja') or {}).get('texto'):
            g = p['grabado_pareja']                  # (h) el anillo lleva lo que grabo el conyuge
            i['grabado'] = g['texto']
            i['grabado_de'] = g.get('de', '')
        if x.get('gexp') is not None:                # gema sacada de una mascota: 2278 "Stored experience value: %d"
            i['gexp'] = x['gexp']
            i['exp_propia'] = True                   # se usa sobre una mascota o sobre uno mismo (58800)
        if x.get('m'):                               # una mascota (mascotas.py): el tooltip 605
            import mascotas as _ms
            i['mascota'] = _ms.resumen(c, x)
        elif ((c.item(x['item']) or {}).get('categoria') or '') == '寵物':     # una mascota que todavia no salio nunca (sin 'm')
            i['mascota_nueva'] = True
        return i
    return {'t': 'bolsa', 'bolsa': [uno(x) for x in p['bolsa']],
            'equipo': {r: uno(e) for r, e in (p.get('equipo') or {}).items() if e}, 'oro': p['oro'],
            'pd': [uno(x) for x in lista_de(p, 'pd')], 'pd2': [uno(x) for x in lista_de(p, 'pd2')],
            'pd2_abiertas': pd2_abiertas(p), 'peso': [carga(c, p), carga_max(c, p)]}


@functools.lru_cache(maxsize=65536)
def _datos_json(s):
    return json.loads(s)


def datos(it):
    """La fila entera del objeto (item.xml) como dict. Se parsea una vez por texto (una copia por llamada: quien la
    toque no cambia la de los demas)."""
    d = it.get('datos') if it else None
    return dict(_datos_json(d)) if isinstance(d, str) else (d or {})


def _n(v, por=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return por


def cargas_de(it):
    """Los usos de un objeto con cargas: 使用公式 49 (Life / Magic Crystal: 動態資料1 = 200 / 1000 / 2000 usos,
    "Event: 500 Times Mega Potion Stone" = 500) o 0."""
    d = datos(it)
    return _n(d.get('動態資料1')) if d.get('使用公式') == '49' else 0


def contenido_caja(c, drop):
    """Lo que trae una caja (紅包 / 禮物 / 扭蛋: 動態資料1 = una tabla de drop.xml / serv_drop.xml):
    {'todo': bool, 'items': [(item, cant, prob)], 'factor', 'tiradas'} o None."""
    t = c.botin(drop) if drop else None
    if not t or not t.get('items'):
        return None
    its = [(x['item'], x['cant'], x['prob']) for x in t['items'] if x['item']]
    # (h) las cajas de regalo con todas las probabilidades en 1 (Warrior Yellow Gift Box: 4 piezas, prob 1 de
    # 100 cada una) dan todo: con una sola tirada no tendria sentido que casi siempre salieran vacias
    todo = all(p <= 1 for _, _, p in its)
    return {'todo': todo, 'items': its, 'factor': max(1, t.get('factor') or 100),
            'tiradas': (max(1, t.get('tiradas_min') or 1), max(1, t.get('tiradas_max') or 1))}


def abrir_caja(c, drop):
    """[(item, cant)] al abrir una caja. Si no da todo: en cada tirada (搖寶次數) sale UNO, por su
    probabilidad sobre factor ("You can get one of the following"); si las probabilidades no llegan al factor
    (Magic Seal Tier 8: 500 de 1000) a veces no sale nada (h). La tabla tiene 外部機率無效: el drop_mult de
    los monstruos no la toca."""
    caja = contenido_caja(c, drop)
    if not caja:
        return None
    if caja['todo']:
        return [(i, n) for i, n, _ in caja['items']]
    out = []
    for _ in range(random.randint(*caja['tiradas'])):
        r = random.randrange(caja['factor'])
        for i, n, p in caja['items']:
            if r < p:
                out.append((i, n))
                break
            r -= p
    return out


def ranura_destino(p, it):
    r = it['ranura']
    if r == 'fashion':
        return _pj.ranura_moda(it)
    d = datos(it)
    if r == 'mano_der' and d.get('左手裝備') == '是':
        # las armas que el xml marca 右手裝備 y 左手裝備 (espadas, dagas, punos, hachas, martillos): con la derecha
        # ocupada por un arma de una mano van a la izquierda (dos armas, 雙持: el Holy Fist Fighter)
        eq = p.get('equipo') or {}
        der = eq.get('mano_der')
        if der and not eq.get('mano_izq'):
            return 'mano_izq'
    if r == 'accesorio':
        eq = p.get('equipo') or {}
        return 'accesorio1' if not eq.get('accesorio1') else 'accesorio2' if not eq.get('accesorio2') else 'accesorio1'
    return r


# ------------------------------------------------------------------ bolsas de ropa (PD / PD 2)
# La mochila (50000) tiene las pestanas Bag / Dress up (PD: 150 casillas, slots 303..452 del cliente, siempre
# abiertas) / Dress up 2 (PD 2: 100 casillas, 523..622, en 4 tramos de 25 que abren las llaves "PD Expansion"
# 21682 / 21726-21729: 道具格鑰匙 動態資料1 = 2, 動態資料2 = tramo). Solo aceptan 紙娃娃 (cliente: 2020 para PD;
# servidor: 1990 para PD 2). Ver docs/re/notas_oro_pd_emotes.md.
PD, PD2, TRAMO_PD2 = 150, 100, 25
CAT_PD = '紙娃娃'


def lista_de(p, cont):
    """La lista de casillas de 'bolsa' / 'pd' / 'pd2' (las crea si faltan)."""
    if cont == 'pd':
        b = p.setdefault('pd', [])
        b.extend([None] * (PD - len(b)))
        return b
    if cont == 'pd2':
        b = p.setdefault('pd2', [])
        b.extend([None] * (PD2 - len(b)))
        return b
    return p['bolsa']


def pd2_abiertas(p):
    a = list(p.get('pd2_abiertas') or [])
    return [max(0, min(TRAMO_PD2, int(x))) for x in (a + [0] * 4)[:4]]


def pd2_abierta(p, k):
    return 0 <= k < PD2 and k % TRAMO_PD2 < pd2_abiertas(p)[k // TRAMO_PD2]


def llave_pd2(p, tramo):
    """+1 casilla en el tramo (0..3) de PD 2; los tramos se abren en orden (h, como las llaves de la mochila)."""
    a = pd2_abiertas(p)
    tramo = int(tramo)
    if not 0 <= tramo < 4:
        return False, 'That key does nothing.'
    if any(a[i] < TRAMO_PD2 for i in range(tramo)):
        return False, f'Open slots {tramo * 25 - 24}~{tramo * 25} of Dress up 2 first.'
    if a[tramo] >= TRAMO_PD2:
        return False, f'Slots {tramo * 25 + 1}~{tramo * 25 + 25} of Dress up 2 are already open.'
    a[tramo] += 1
    p['pd2_abiertas'] = a
    return True, f'Dress up 2 now has {sum(a)} slots.'


def puede_ir(c, p, cont, k, x):
    """None si x puede ir a la casilla k de cont; si no, el mensaje."""
    if cont == 'pd2' and not pd2_abierta(p, k):
        return 'Use a PD Expansion key to open this slot.'
    if not x or cont == 'bolsa':
        return None
    it = c.item(x['item']) or {}
    if (it.get('categoria') or '') != CAT_PD:
        return c.s(2020, it.get('nombre', '')) if cont == 'pd' else c.s(1990)
    return None


def mover(c, p, de, a, cde='bolsa', ca='bolsa', n=None):
    """Mueve (o junta, o intercambia) entre casillas de la mochila / PD / PD 2. (ok, mensaje).
    n: partir la pila (item.lua CreateSplitItemWnd 3701 -> game.setsplititemnum): pasan n a la casilla a, que
    tiene que estar vacia o tener el mismo objeto."""
    if cde not in ('bolsa', 'pd', 'pd2') or ca not in ('bolsa', 'pd', 'pd2'):
        return False, ''
    la, lb = lista_de(p, cde), lista_de(p, ca)
    if not (0 <= de < len(la) and 0 <= a < len(lb)) or (cde == ca and de == a) or not la[de]:
        return False, ''
    x, y = la[de], lb[a]
    if n is not None and 0 < int(n) < (x.get('cant') or 1):
        n = int(n)
        msg = puede_ir(c, p, ca, a, x)
        if msg:
            return False, msg
        if y is None:
            lb[a] = dict(x, cant=n)
            x['cant'] -= n
            return True, ''
        if y['item'] == x['item'] and not x.get('vence') and not y.get('vence'):
            tope = (c.item(x['item']) or {}).get('apilable') or 1
            pasa = min(n, tope - y['cant'])
            if pasa > 0:
                y['cant'] += pasa
                x['cant'] -= pasa
                return True, ''
        return False, ''
    x, y = la[de], lb[a]
    for cont, k, z in ((ca, a, x), (cde, de, y)):
        msg = puede_ir(c, p, cont, k, z)
        if msg:
            return False, msg
    if x and y and x['item'] == y['item'] and not x.get('vence') and not y.get('vence'):
        tope = (c.item(x['item']) or {}).get('apilable') or 1
        pasa = min(x['cant'], tope - y['cant'])
        if pasa > 0:
            y['cant'] += pasa
            x['cant'] -= pasa
            if not x['cant']:
                la[de] = None
            return True, ''
    la[de], lb[a] = y, x
    return True, ''


def equipar(c, p, k, de='bolsa'):
    """Equipa lo de la casilla k (de la mochila, o de PD / PD 2: lo que se saca vuelve a esa casilla si es ropa).
    (ok, mensaje)."""
    lista = lista_de(p, de)
    if not (0 <= k < len(lista)) or not lista[k]:
        return False, ''
    x = lista[k]
    if de != 'bolsa':
        return _equipar_pd(c, p, lista, k, x)
    it = c.item(x['item'])
    motivo = _pj.puede_equipar(c, p, it)
    if motivo:
        return False, motivo
    eq = p.setdefault('equipo', {})
    r = ranura_destino(p, it)
    sacar = [r]
    if r == 'mano_der' and it.get('dos_manos'):
        sacar.append('mano_izq')
    if r == 'mano_izq':
        der = eq.get('mano_der')
        if der and (c.item(der['item']) or {}).get('dos_manos'):
            sacar.append('mano_der')
    p['bolsa'][k] = None
    for s in sacar:
        viejo = eq.pop(s, None)
        if viejo and not colocar(c, p, dict(viejo, cant=viejo.get('cant', 1))):
            eq[s] = viejo                    # no entra en la bolsa: se queda puesto
            p['bolsa'][k] = x
            return False, 'Your backpack is full.'
    eq[r] = dict(x)                          # con lo suyo: 'vence' (有效期限) sigue corriendo puesto
    return True, ''


def desequipar(c, p, r):
    eq = p.setdefault('equipo', {})
    e = eq.get(r)
    if not e:
        return False, ''
    if not colocar(c, p, dict(e, cant=e.get('cant', 1))):
        return False, 'Your backpack is full.'
    del eq[r]
    return True, ''


def efecto_uso(c, it):
    """{'hp', 'mp', 'hp_pct', 'mp_pct', 'efecto'} del 常駐法術 de un consumible."""
    h = c.hechizo(it.get('magia') or 0) if it.get('magia') else None
    if not h:
        return None
    d = json.loads(h.get('datos') or '{}') if isinstance(h.get('datos'), str) else (h.get('datos') or {})
    # las pociones no traen 特效編號 sino 命中特效 (Low Potency Red Potion 4501: 595): ese es el que se ve
    out = {'efecto': h.get('efecto') or _n(d.get('命中特效')), 'hz': h['id']}
    for k in ('hp', 'mp'):
        try:
            v = int(float(d.get(k) or 0))
        except ValueError:
            v = 0
        if v:
            out[k] = v
            out[k + '_pct'] = d.get(k.upper() + '定義') == '百分比'
    return out if ('hp' in out or 'mp' in out) else None


def tirar_botin(c, m, mult=1.0):
    """(oro, [(item, cant)]) al morir un monstruo. drop.xml / serv_drop.xml:
    搖寶次數 tiradas; en cada una cada objeto sale con prob / factor."""
    t = c.botin(m.get('botin') or 0)
    if not t:
        return 0, []
    R = c.regla
    oro = 0
    if t.get('oro'):
        oro = max(0, int((t['oro'] + random.randint(-t.get('oro_var') or 0, t.get('oro_var') or 0)) * R('oro_mult')))
    out = []
    factor = max(1, t.get('factor') or 10000000)
    for _ in range(random.randint(max(1, t.get('tiradas_min') or 1), max(1, t.get('tiradas_max') or 1))):
        for x in t.get('items') or []:
            if x['item'] and random.random() < x['prob'] / factor * R('drop_mult') * mult:
                out.append((x['item'], x['cant']))
    return oro, out


def _equipar_pd(c, p, lista, k, x):
    it = c.item(x['item'])
    motivo = _pj.puede_equipar(c, p, it)
    if motivo:
        return False, motivo
    eq = p.setdefault('equipo', {})
    r = ranura_destino(p, it)
    viejo = eq.pop(r, None)
    lista[k] = None
    if viejo:
        vi = c.item(viejo['item']) or {}
        if (vi.get('categoria') or '') == CAT_PD:
            lista[k] = dict(viejo, cant=viejo.get('cant', 1))
        elif not colocar(c, p, dict(viejo, cant=viejo.get('cant', 1))):
            eq[r], lista[k] = viejo, x
            return False, 'Your backpack is full.'
    eq[r] = dict(x)
    return True, ''

# ------------------------------------------------------------------ peso (weight)
# La barra 50022 de la mochila (PROGRESS que llena el exe). El peso de cada unidad es la columna weight de item.xml;
# lo que no se guarda en el deposito (不可存倉庫: pociones, alas) no pesa. El tope = carga_base + 負重 del equipo
# y de los efectos (los mismos numeros que midio RE:AO en las capturas de AO: 5000 de base; h para MAO).
REGLAS_PESO = {'carga_base': 5000, 'carga_bloquea': 1}


def peso_unidad(c, item_id):
    it = c.item(item_id)
    if not it or datos(it).get('不可存倉庫') == '是':
        return 0
    return int(it.get('peso') or 0)


def carga(c, p):
    """Lo que se lleva: la bolsa y lo puesto (el oro no pesa)."""
    return sum(peso_unidad(c, x['item']) * x['cant'] for x in p['bolsa'] if x) + \
        sum(peso_unidad(c, e['item']) * e.get('cant', 1) for e in (p.get('equipo') or {}).values() if e and e.get('item'))


def carga_max(c, p):
    base = c.regla('carga_base')
    base = REGLAS_PESO['carga_base'] if base is None else int(base)
    extra = 0
    for e in (p.get('equipo') or {}).values():
        it = c.item(e['item']) if e and e.get('item') else None
        if it:
            extra += int((it.get('stats') or {}).get('carga') or 0)
            if e.get('verdes'):
                import verdes as _ver
                extra += int(_ver.bono(e).get('carga', 0))
    try:
        import habilidades as _hab
        extra += int(_hab.mods(c, p).get('carga', 0))
    except Exception:
        pass
    extra += int(p.get('_g_carga') or 0)            # Weight Sharing del gremio (gremio_skills.py)
    return base + extra


def caben_por_peso(c, p, item_id, cant):
    """Cuantas unidades entran por peso (todas si la regla carga_bloquea es 0 o el objeto no pesa)."""
    w = peso_unidad(c, item_id)
    bloquea = c.regla('carga_bloquea')
    if w <= 0 or not (REGLAS_PESO['carga_bloquea'] if bloquea is None else int(bloquea)):
        return cant
    return max(0, min(cant, (carga_max(c, p) - carga(c, p)) // w))


import content as _contenido
for _k, _v in REGLAS_PESO.items():
    _contenido.REGLAS.setdefault(_k, _v)


def desc_caja(c, it):
    """La descripcion "%s" de las cajas: lo que trae (todo, o uno de la lista con su probabilidad)."""
    try:
        drop = int(float(datos(it).get('動態資料1') or 0))
    except (TypeError, ValueError):
        drop = 0
    caja = contenido_caja(c, drop)
    if not caja:
        return 'A gift box.'
    lineas = []
    for i, n, pr in caja['items'][:12]:
        nom = (c.item(i) or {}).get('nombre') or f'Item {i}'
        q = f' x{n}' if n > 1 else ''
        lineas.append(f'- {nom}{q}' if caja['todo'] else f'- {nom}{q} ({100 * pr / caja["factor"]:.3g}%)')
    if len(caja['items']) > 12:
        lineas.append(f'... and {len(caja["items"]) - 12} more')
    cab = 'Open it to receive:' if caja['todo'] else 'Open it to receive one of:'
    return cab + '\n' + '\n'.join(lineas)
