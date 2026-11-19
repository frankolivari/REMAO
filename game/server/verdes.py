"""Los atributos verdes (綠字 / adv) del equipo. Ver docs/re/notas_verdes.md.

- Hasta 5 por objeto: [tipo, valor] (registro +0x04..0x17: u32 tipo << 16 | valor; un tipo puede repetirse).
- Pueden tenerlos las categorias 2-17, 24, 25 y 52-56 sin 無組合變化 (FUN_00497b80).
- Cuantos: serv_drop adv_probk / adv_factor = probabilidad de exactamente k (el resto, ninguno); en los drops el del
  monstruo (18 % / 1,8 % / ...), en el recast el del martillo (動態資料1). 綠字率 (objetos 綠字率加倍, buffs y verdes 70) sube
  esas probabilidades en ese % (string 2383).
- Cuales y cuanto: adv.xml, la fila (parte, nivel) con la parte de la tabla del cliente @0x849dd0 por categoria (siempre la
  fila 輕 en las armaduras: ninguna trae 技能限制1) y el nivel: el del monstruo en el drop, 物品等級 en el recast; cada
  atributo sale entre su 下限 y 上限 (x1.2 el maximo si la plantilla tiene 動態資料2 = 1).
  (h: el tipo se elige al azar parejo entre las columnas de la fila y el valor parejo en el rango.)
- Recast (重鑄道具, modo 28, ventana 57600): el objeto debe tener verdes (2359), nivel del martillo / 10 >= el del objeto / 10
  (2358), objeto de nivel < 306 (2705). Quitar uno (使用公式 22, 57650). Fusion (57703): el secundario se destruye y el
  principal se queda con los verdes del secundario que superan a los suyos y con los tipos nuevos si tiene menos de 5
  (lo que cuenta la vista previa FUN_0055bd90).
"""
import json
import random

MAX = 5
# categoria (item2.xml) -> parte de adv.xml (tabla @0x849dd0; las armaduras 2-5 en su fila 輕)
PARTE = {'頭飾': '頭輕', '衣服': '衣輕', '手套': '手輕', '鞋子': '鞋輕', '飾品': '飾', '背包': '包', '披風': '披', '劍': '劍',
         '匕首': '匕首', '斧': '斧鎚', '錘': '斧鎚', '槍': '槍', '杖': '杖', '弓箭': '弓彈', '彈弓': '弓彈', '盾': '盾', '機甲': '機甲',
         '座騎': '座', '拳套': '拳', '法器': '法器', '大劍': '大劍', '大斧': '大斧', '大鎚': '大鎚'}
# columna de adv.xml -> tipo (FUN_006ad2d0)
TIPO = {'HP': 1, 'MP': 3, '最大負重': 7, '平均攻擊': 8, '防禦': 10, '魔攻': 11, '魔防': 12, '精準': 13, '靈敏': 14, '移動速度': 15,
        '攻擊速度': 16, '雷電攻擊': 18, '火焰攻擊': 19, '寒冰攻擊': 20, '腐蝕攻擊': 21, '雷電防禦': 22, '火焰防禦': 23,
        '寒冰防禦': 24, '腐蝕防禦': 25, '體質抵抗': 26, '心靈抵抗': 27, '重擊機率': 40, '耐久': 43, '直接傷害': 63, '格擋': 64,
        '掉寶率': 69, '綠字率': 70, '經驗加倍': 71, '技能經驗加倍': 72}
# tipo -> (nombre del tooltip: string, estadistica nuestra)
STAT = {1: (571, 'hp'), 3: (572, 'mp'), 7: (586, 'carga'), 8: (520, 'atk'), 10: (521, 'def'), 11: (522, 'matk'),
        12: (523, 'mdef'), 13: (524, 'precision'), 14: (525, 'agilidad'), 15: (529, 'vel_pct'), 16: (594, 'vel_atk_pct'),
        18: (532, 'el_rayo'), 19: (533, 'el_fuego'), 20: (534, 'el_hielo'), 21: (535, 'el_corrosion'), 22: (536, 'res_rayo'),
        23: (537, 'res_fuego'), 24: (538, 'res_hielo'), 25: (539, 'res_corrosion'), 26: (526, 'res_cuerpo'),
        27: (527, 'res_mente'), 40: (528, 'critico'), 43: (2361, None), 63: (2370, 'directo'), 64: (2371, 'bloqueo'),
        69: (2368, 'botin_pct'), 70: (2369, 'verde_pct'), 71: (2366, 'exp_pct'), 72: (2367, 'exp_hab_pct')}


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def _datos(c, item):
    import items as _items
    return _items.datos(c.item(item) or {})


def puede(c, item):
    it = c.item(item) or {}
    return (it.get('categoria') or '') in PARTE and _datos(c, item).get('無組合變化') != '是'


def fila(c, parte, nivel):
    nv = max(5, min(310, 5 * (1 + max(0, int(nivel)) // 5)))

    def f():
        r = c.q1('select datos from verdes where parte=? and nivel=?', (parte, nv))
        return json.loads(r['datos']) if r else {}
    return c._c(('verdes', parte, nv), f)


def rangos(c, item, nivel):
    """{tipo: (下限, 上限)} de la fila del objeto para ese nivel."""
    it = c.item(item) or {}
    fl = fila(c, PARTE.get(it.get('categoria') or '', ''), nivel)
    x12 = _datos(c, item).get('動態資料2') == '1'
    out = {}
    for col, t in TIPO.items():
        lo, hi = _n(fl.get(col + '下限')), _n(fl.get(col + '上限'))
        if hi:
            out[t] = (max(1, lo), int(hi * 1.2) if x12 else hi)
    return out


def cuantos(tabla, mult=1.0):
    """k con probabilidad adv_probk / adv_factor (x mult por el 綠字率)."""
    d = tabla or {}
    if isinstance(d.get('datos'), str):
        try:
            d = json.loads(d['datos'])
        except ValueError:
            d = {}
    factor = _n(d.get('adv_factor'))
    if factor <= 0:
        return 0
    r = random.random() * factor
    acum = 0.0
    for k in range(1, MAX + 1):
        acum += _n(d.get(f'adv_prob{k}')) * mult
        if r < acum:
            return k
    return 0


def tirar(c, item, nivel, k):
    rg = rangos(c, item, nivel)
    if not rg or k <= 0:
        return []
    tipos = list(rg)
    out = []
    for _ in range(min(MAX, k)):
        t = random.choice(tipos)
        lo, hi = rg[t]
        out.append([t, random.randint(lo, max(lo, hi))])
    return out


def para_drop(c, item, nivel_monstruo, tabla_botin, mult=1.0):
    """Los verdes de un objeto que suelta un monstruo (o [] )."""
    if not puede(c, item):
        return []
    return tirar(c, item, nivel_monstruo, cuantos(c.botin(tabla_botin) if isinstance(tabla_botin, int) else tabla_botin, mult))


def bono(x):
    """{estadistica: valor} de los verdes del objeto x."""
    out = {}
    for t, v in (x or {}).get('verdes') or []:
        k = STAT.get(int(t), (0, None))[1]
        if k:
            out[k] = out.get(k, 0) + int(v)
    return out


def vista(c, x):
    """[{tipo, nombre, valor}] para el tooltip."""
    return [{'tipo': int(t), 'nombre': c.s(STAT.get(int(t), (0, None))[0]) if STAT.get(int(t)) else str(t), 'valor': int(v)}
            for t, v in (x or {}).get('verdes') or []]


# ---------------------------------------------------------------- recast, quitar, fusion
def recast(s, km, destino):
    """Martillo 重鑄道具 (動態資料1 = serv_drop) sobre el objeto: vuelve a tirar todos sus verdes."""
    import items as _items
    import refuerzo as _ref
    c, p = s.c, s.p
    bol = p['bolsa']
    km = _n(km, -1)
    mart = bol[km] if 0 <= km < len(bol) else None
    obj, donde = _ref._destino(s, destino)
    it = c.item(mart['item']) if mart else None
    if not it or (it.get('categoria') or '') != '重鑄道具' or not obj:
        return
    oi = c.item(obj['item']) or {}
    nom = oi.get('nombre', '')
    if not obj.get('verdes'):
        return s.aviso(c.s(2359, nom), 'malo')
    ilv = _n(oi.get('nivel'))
    if ilv >= 306:
        return s.aviso(c.s(2705, nom), 'malo')
    if _n(_datos(c, mart['item']).get('物品等級')) // 10 < ilv // 10:
        return s.aviso(c.s(2358, nom), 'malo')
    k = cuantos(c.botin(_n(_datos(c, mart['item']).get('動態資料1'))))
    obj['verdes'] = tirar(c, obj['item'], ilv, k)
    mart['cant'] -= 1
    if mart['cant'] <= 0:
        bol[km] = None
    s.aviso(f"{nom}: {len(obj['verdes'])} green attribute(s).", 'sistema')
    if donde[0] == 'equipo':
        s._equipo_cambio()
    else:
        s.mandar(_items.vista(c, p))


def quitar(s, kq, destino, i):
    """Objeto de 使用公式 22 (57650): saca el verde i."""
    import items as _items
    import refuerzo as _ref
    c, p = s.c, s.p
    bol = p['bolsa']
    kq = _n(kq, -1)
    q = bol[kq] if 0 <= kq < len(bol) else None
    obj, donde = _ref._destino(s, destino)
    vs = list((obj or {}).get('verdes') or [])
    i = _n(i, -1)
    if not q or _datos(c, q['item']).get('使用公式') != '22' or not obj:
        return
    if not vs:
        return s.aviso(c.s(2556), 'malo')
    if not 0 <= i < len(vs):
        return
    vs.pop(i)
    obj['verdes'] = vs
    q['cant'] -= 1
    if q['cant'] <= 0:
        bol[kq] = None
    if donde[0] == 'equipo':
        s._equipo_cambio()
    else:
        s.mandar(_items.vista(c, p))


def fundir(principal, secundario):
    """Los verdes del principal despues de absorber al secundario."""
    vs = [list(v) for v in principal.get('verdes') or []]
    for t, v in secundario.get('verdes') or []:
        mio = [x for x in vs if x[0] == t]
        if mio:
            peor = min(mio, key=lambda x: x[1])
            if v > peor[1]:
                peor[1] = v
        elif len(vs) < MAX:
            vs.append([t, v])
    return vs


def pedir_recast(s, km, destino):
    """La ventana 57600: cada atributo de la fila (nombre, valor actual y rango 0 - 上限) para el objeto."""
    import refuerzo as _ref
    c = s.c
    bol = s.p['bolsa']
    km = _n(km, -1)
    mart = bol[km] if 0 <= km < len(bol) else None
    obj, _ = _ref._destino(s, destino)
    if not mart or (c.item(mart['item']) or {}).get('categoria') != '重鑄道具' or not obj:
        return
    oi = c.item(obj['item']) or {}
    if not obj.get('verdes'):
        return s.aviso(c.s(2359, oi.get('nombre', '')), 'malo')
    actual = {}
    for t, v in obj.get('verdes') or []:
        actual[int(t)] = actual.get(int(t), 0) + int(v)
    filas = [{'nombre': c.s(STAT[t][0]) if t in STAT else str(t), 'actual': actual.get(t, 0), 'max': hi}
             for t, (lo, hi) in sorted(rangos(c, obj['item'], _n(oi.get('nivel'))).items())]
    s.mandar({'t': 'recast_conf', 'k': km, 'destino': destino, 'filas': filas})


def pedir_quitar(s, kq, destino):
    """La ventana 57650: los verdes con nombre del objeto."""
    import refuerzo as _ref
    c = s.c
    bol = s.p['bolsa']
    kq = _n(kq, -1)
    q = bol[kq] if 0 <= kq < len(bol) else None
    obj, _ = _ref._destino(s, destino)
    if not q or _datos(c, q['item']).get('使用公式') != '22' or not obj:
        return
    if not obj.get('verdes'):
        return s.aviso(c.s(2556), 'malo')
    s.mandar({'t': 'verdes_quitar', 'k': kq, 'destino': destino, 'verdes': vista(c, obj)})
