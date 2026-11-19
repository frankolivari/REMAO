"""Las gemas (寶石) engarzadas en el equipo. Ver docs/re/notas_reforzar.md (seccion 3).

- La gema (動態資料1 = jeweleffect.xml) se usa sobre el equipo (modo de cursor 12): confirmacion 23600 con 735 y la
  probabilidad de la tabla fija del cliente (@0x849c24) segun las gemas ya puestas: 100, 100, 100, 90, 80, 70, 60, 50, 40,
  30, 20. Resultado 1608 / 1604; lleno 1607; equipo de nivel menor que 最低等級 de la gema 1610; no engarzable 825.
- Huecos (FUN_00608430): 顏色 黃 10, 藍 6, si no 3. Tooltip 699 "Inlaid gem (%d / %d)".
- Lo que vale (jeweleffect.xml): en cada parte (影響武器 las armas, 影響裝備2..9 la categoria 2..9 de item2.xml, 影響盾
  el escudo y el 法器: "Shield/Magic Weapon"), hasta tres estadisticas, cada una con el valor del mismo campo de la gema.
- Quitar (Gem Remover, 使用公式 39, ventana 59801 con la gema elegida): "The gem will disappear when removed!".
Si falla el engarce la gema se pierde (h: el cliente no lo dice).
"""
import json
import random

TABLA = [100, 100, 100, 90, 80, 70, 60, 50, 40, 30, 20]
HUECOS = {'黃': 10, '藍': 6}
CAT_INDICE = {'頭飾': 2, '衣服': 3, '手套': 4, '鞋子': 5, '飾品': 6, '背包': 7, '披風': 8}
ARMA = {'劍', '匕首', '斧', '錘', '槍', '杖', '弓箭', '彈弓', '拳套', '大劍', '大斧', '大鎚'}
ESCUDO = {'盾', '法器'}
ENGARZABLE = set(CAT_INDICE) | ARMA | ESCUDO | {'座騎'}
# estadistica de jeweleffect -> (campos de la gema en item.xml, estadistica nuestra)
STAT = {'HP': (('hp',), 'hp'), 'MP': (('mp',), 'mp'), '攻擊力': (('atk_avg', '平均攻擊'), 'atk'),
        '防禦力': (('def', '防禦'), 'def'), '魔攻': (('matk', '魔攻'), 'matk'), '魔防': (('mdef', '魔防'), 'mdef'),
        '精準': (('accuracy', '精準'), 'precision'), '靈敏': (('agility', '靈敏'), 'agilidad'), '格擋': (('格擋',), 'bloqueo'),
        '爆擊': (('crit_rate', '重擊機率'), 'critico'), '直接傷害': (('直接傷害',), 'directo'),
        '火傷': (('火焰攻擊',), 'el_fuego'), '電傷': (('雷電攻擊',), 'el_rayo'), '冰傷': (('寒冰攻擊',), 'el_hielo'),
        '暗傷': (('腐蝕攻擊',), 'el_corrosion'), '火抗': (('res_fire', '火焰防禦'), 'res_fuego'),
        '電抗': (('res_lightning', '雷電防禦'), 'res_rayo'), '冰抗': (('res_ice', '寒冰防禦'), 'res_hielo'),
        '暗抗': (('res_corrosion', '腐蝕防禦'), 'res_corrosion'), '體質': (('res_body', '體質抵抗'), 'res_cuerpo'),
        '心靈': (('res_mind', '心靈抵抗'), 'res_mente'), '攻擊速度': (('atk_speed', '攻擊速度'), 'vel_atk_pct'),
        '移動速度': (('move_speed', '移動速度'), 'vel_mov'), '經驗增加': (('經驗加倍',), 'exp_pct'),
        '技能經驗增加': (('技能經驗加倍',), 'exp_hab_pct'), '掉寶率': (('掉寶加倍',), 'botin_pct'),
        '綠字率': (('綠字率加倍',), 'verde_pct')}


def _n(v, d=0):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return d


def efecto(c, i):
    def f():
        r = c.q1('select datos from gemas_efecto where id=?', (int(i),))
        return json.loads(r['datos']) if r else {}
    return c._c(('gema_ef', int(i)), f)


def _datos(c, item):
    import items as _items
    return _items.datos(c.item(item) or {})


def es_gema(c, x):
    it = c.item(x['item']) if x else None
    return bool(it and (it.get('categoria') or '') == '寶石')


def es_quitador(c, x):
    return bool(x and _datos(c, x['item']).get('使用公式') == '39')


def huecos(c, x):
    return HUECOS.get(_datos(c, x['item']).get('顏色'), 3)


def gemas(x):
    return list((x or {}).get('gemas') or [])


def _columna(cat):
    if cat in ARMA:
        return '影響武器'
    if cat in ESCUDO:
        return '影響盾'
    k = CAT_INDICE.get(cat)
    return f'影響裝備{k}' if k else None


def bono(c, x):
    """Lo que suman las gemas de x."""
    it = c.item(x['item']) if x else None
    col = _columna((it or {}).get('categoria') or '')
    out = {}
    if not col:
        return out
    for g in gemas(x):
        dg = _datos(c, g)
        ef = efecto(c, _n(dg.get('動態資料1')))
        for suf in ('', '2', '3'):                  # 影響武器 / 影響武器2 / 影響武器3, 影響裝備4 / 影響裝備42 / 影響裝備43...
            nombre = ef.get(f'{col}{suf}')
            if not nombre or nombre == '0' or nombre not in STAT:
                continue
            campos, k = STAT[nombre]
            v = next((_n(dg.get(cp)) for cp in campos if dg.get(cp) not in (None, '')), 0)
            if v:
                out[k] = out.get(k, 0) + v
    return out


def chequear(c, gema, obj):
    it = c.item(obj['item']) or {}
    nom = it.get('nombre', '')
    if (it.get('categoria') or '') not in ENGARZABLE:
        return c.s(825, nom)
    if len(gemas(obj)) >= huecos(c, obj):
        return c.s(1607, nom)
    ef = efecto(c, _n(_datos(c, gema['item']).get('動態資料1')))
    ilv = _n(it.get('nivel'))
    if ilv < _n(ef.get('最低等級')) or (_n(ef.get('等級上限')) and ilv > _n(ef.get('等級上限'))):
        return c.s(1610, nom)
    return None


def _destino(s, d):
    import refuerzo as _ref
    return _ref._destino(s, d)


def pedir(s, kg, destino):
    """La confirmacion (23600, 735) con la probabilidad de la tabla del cliente."""
    c, bol = s.c, s.p['bolsa']
    kg = _n(kg, -1)
    gema = bol[kg] if 0 <= kg < len(bol) else None
    obj, _ = _destino(s, destino)
    if not gema or not es_gema(c, gema) or not obj:
        return
    msg = chequear(c, gema, obj)
    if msg:
        return s.aviso(msg, 'malo')
    n = len(gemas(obj))
    p = TABLA[min(n, len(TABLA) - 1)]
    s.mandar({'t': 'objeto_conf', 'tipo': 'gema', 'k': kg, 'destino': destino,
              'texto': c.s(735, (c.item(gema['item']) or {}).get('nombre', ''), (c.item(obj['item']) or {}).get('nombre', ''), n, p)})


def engarzar(s, kg, destino):
    import items as _items
    c, p = s.c, s.p
    bol = p['bolsa']
    kg = _n(kg, -1)
    gema = bol[kg] if 0 <= kg < len(bol) else None
    obj, donde = _destino(s, destino)
    if not gema or not es_gema(c, gema) or not obj:
        return
    msg = chequear(c, gema, obj)
    if msg:
        return s.aviso(msg, 'malo')
    item = gema['item']
    gema['cant'] -= 1
    if gema['cant'] <= 0:
        bol[kg] = None
    nom = (c.item(obj['item']) or {}).get('nombre', '')
    if random.random() * 100 < TABLA[min(len(gemas(obj)), len(TABLA) - 1)]:
        obj['gemas'] = gemas(obj) + [item]
        s.aviso(c.s(1608, nom + ' '), 'sistema')
    else:
        s.aviso(c.s(1604, nom + ' '), 'malo')
    if donde[0] == 'equipo':
        s._equipo_cambio()
    else:
        s.mandar(_items.vista(c, p))


def lista(s, kq, destino):
    """Gem Remover: la ventana 59801 con las gemas del equipo."""
    c, bol = s.c, s.p['bolsa']
    kq = _n(kq, -1)
    q = bol[kq] if 0 <= kq < len(bol) else None
    obj, _ = _destino(s, destino)
    if not q or not es_quitador(c, q) or not obj:
        return
    if not gemas(obj):
        return s.aviso(c.s(1617, (c.item(obj['item']) or {}).get('nombre', '')), 'malo')
    import items as _items
    s.mandar({'t': 'gemas_quitar', 'k': kq, 'destino': destino,
              'gemas': [_items.info(c, g) or {'id': g, 'nombre': f'Item {g}', 'icono': 0} for g in gemas(obj)]})


def quitar(s, kq, destino, i):
    """Saca la gema i (desaparece) y gasta el Gem Remover."""
    import items as _items
    c, p = s.c, s.p
    bol = p['bolsa']
    kq = _n(kq, -1)
    q = bol[kq] if 0 <= kq < len(bol) else None
    obj, donde = _destino(s, destino)
    gs = gemas(obj)
    i = _n(i, -1)
    if not q or not es_quitador(c, q) or not obj or not 0 <= i < len(gs):
        return
    gs.pop(i)
    obj['gemas'] = gs
    q['cant'] -= 1
    if q['cant'] <= 0:
        bol[kq] = None
    if donde[0] == 'equipo':
        s._equipo_cambio()
    else:
        s.mandar(_items.vista(c, p))
