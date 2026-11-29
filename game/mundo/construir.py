"""Arma game/mundo/mundo.db, la base de contenido del mundo propio, desde los datos escritos para REMAO
(game/mundo/datos/*.json). Solo libreria estandar: el servidor la arma solo la primera vez (propio.asegurar_base).

    python3 game/mundo/construir.py          # rearma la base
    python3 game/mundo/construir.py --ver    # cuenta lo que hay

Como lo hace: los datos se pasan a filas con las mismas claves que las tablas del juego de MAO (item, monster,
magic, quest...) en un "corpus" en memoria y se cargan con los mismos pasos de game/content/import_mao.py, asi la
base queda con el formato exacto que el servidor ya sabe leer. Los mapas (generadores, NPC, puntos, portales), los
dialogos (de npcs.json a guiones XML) y los eventos de los portales se escriben aca.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import pathlib
import sqlite3
import sys
import tempfile
import shutil

AQUI = pathlib.Path(__file__).resolve().parent
RAIZ = AQUI.parents[1]
DATOS = AQUI / 'datos'
SALIDA = AQUI / 'mundo.db'
SI = '是'
VERSION = 1

# clase -> nombre de la clase en las tablas del juego (技能限制 / 職業限制) y prefijo de sus ramas
CLASE_ZH = {0: '通用', 1: '戰士', 2: '獵人', 3: '巫師', 4: '牧師', 13: '魔劍士', 16: '武鬥家'}
RAMA_PRE = {0: '通用', 1: '戰士', 2: '獵人', 3: '法師', 4: '牧師', 13: '魔劍士', 16: '武鬥家'}
OBJETIVO = {'enemigo': '角色', 'aliado': '角色', 'propio': '自己', 'suelo': '地面順發'}
ACCION = {'att': '攻擊動作', 'cast': '施法動作', '': '無動作'}
ELEMENTO = {'fuego': ('火焰攻擊', '火焰機率', '火屬性'), 'hielo': ('寒冰攻擊', '寒冰機率', '冰屬性'),
            'rayo': ('雷電攻擊', '雷電機率', '雷屬性'), 'corrosion': ('腐蝕攻擊', '腐蝕機率', '暗屬性')}
CATEGORIA_RANURA = {'劍': '右手裝備', '弓箭': '右手裝備', '杖': '右手裝備', '錘': '右手裝備', '拳套': '右手裝備',
                    '盾': '左手裝備', '衣服': '身體裝備', '鞋子': '腳部裝備', '頭飾': '頭部裝備', '飾品': '飾品裝備1'}
# condiciones y acciones de los dialogos (los numeros de eventdef.xml que entiende game/server/script.py)
CONDICION = {'paso': 2, 'hecha': 11, 'curso': 13, 'tiene': 6, 'nivel': 3, 'clase': 42}
ACCIONES = {'mision': 4, 'premio': 48, 'ver_premio': 71, 'dar': 10, 'quitar': 9, 'exp': 7, 'oro': 19, 'tienda': 14,
            'viajar': 3, 'renacer': 17, 'logro': 108}


def _leer(nombre):
    return json.loads((DATOS / nombre).read_text(encoding='utf-8'))


def _txt(v):
    """Un numero o texto como lo guardan las tablas originales (todo texto)."""
    if isinstance(v, bool):
        return SI if v else ''
    if isinstance(v, float) and v.is_integer():
        v = int(v)
    return str(v)


def _nivel(v, k):
    """El valor del nivel k (0..4) de una lista de 5, o el numero suelto."""
    return v[k] if isinstance(v, list) else v


def _esc(t):
    return (str(t).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;').replace('"', '&quot;')
            .replace('\n', '\\n'))


class Textos:
    """Los textos de dialogo (msg) y del sistema (string): cada texto nuevo toma un numero."""
    def __init__(self):
        self.filas = {'msg': {}, 'string': {}}
        self.sig = {'msg': 100001, 'string': 90001}

    def __call__(self, texto, fuente='msg'):
        n = self.sig[fuente]
        self.sig[fuente] += 1
        self.filas[fuente][n] = texto
        return n


# ------------------------------------------------------------------ filas del corpus
def filas_clases(T):
    out = []
    for c in _leer('clases.json'):
        d = {'id': _txt(c['id']), 'name': c['nombre'], 'adv_name': CLASE_ZH.get(c['id'], ''),
             'help': c['descripcion'].replace('\n', '\\n')}
        for k, r in enumerate(c.get('ramas') or [], 1):
            d[f'skillStr{k}'] = _txt(T(r, 'string'))
        out.append(d)
    return out


def filas_hechizos(T):
    hab = _leer('habilidades.json')
    out, ramas = [], {}
    for h in hab['habilidades']:
        k = h['clase']
        if h['columna'] == 'activa':
            rama = RAMA_PRE[k] + '主動'
        else:
            rama = RAMA_PRE[k] + ('被動猛攻' if h['columna'] == 'rama1' else '被動守護')
        ramas.setdefault(rama, (k, h['columna']))
        romano = ['I', 'II', 'III', 'IV', 'V']
        for n in range(5):
            i = h['id'] + n
            d = {'id': _txt(i), 'name': f"{h['nombre']} {romano[n]}", '介面圖號': _txt(h.get('icono', h['id'])),
                 '技能限制1': rama, '技能等限': _txt(_nivel(h['req'], n)), '群組編號': _txt(h['id']), '法術等級': _txt(n + 1),
                 'desc': h.get('desc', '').replace('\n', '\\n'), '高權位': _txt(h['id']), '低權位': _txt(n + 1)}
            if k:
                d['職業限制'] = CLASE_ZH[k]
            aprende = h['aprende']
            if aprende == 'puntos':
                d['學習方式'] = '2'
                d['學習需求'] = _txt(_nivel(h['costo'], n))
            else:
                d['學習方式'] = '0' if n == 0 else '1'
                if n:
                    d['學習需求'] = _txt(_nivel(h['costo'], n))
            if h.get('pasiva'):
                for campo, vals in h['pasiva'].items():
                    v = _nivel(vals, n)
                    d[campo] = _txt(v)
                    if campo in ('hp', 'mp'):
                        d['HP定義' if campo == 'hp' else 'MP定義'] = '最大值'
                out.append(d)
                continue
            d.update({'特效編號': _txt(h.get('efecto', 0)), '施展動作': ACCION.get(h.get('accion', ''), '無動作'),
                      '對象': OBJETIVO[h['objetivo']], '消耗MP': _txt(_nivel(h.get('mp', 0), n)), '消耗MP定義': '數值',
                      '後置時間': _txt(_nivel(h.get('cd', 1000), n)), '同類無法使用': SI})
            if h.get('rango'):
                d['射程'] = _txt(_nivel(h['rango'], n))
            if h.get('area'):
                d['範圍'] = _txt(_nivel(h['area'], n))
                d['影響數量'] = _txt(h.get('cantidad', 5))
            if h.get('arma'):
                d['裝備限制1'] = h['arma']
            if h.get('formula'):
                d['公式'] = _txt(h['formula'])
            if h.get('evasion'):
                d['物理迴避'] = d['魔法迴避'] = _txt(_nivel(h['evasion'], n))
            if h.get('dano_pct') is not None:
                d.update({'攻擊型': SI, 'hp': _txt(_nivel(h['dano_pct'], n)), 'HP定義': '百分比',
                          '平均傷害': _txt(_nivel(h.get('fijo', 0), n)), '命中時間': '200', '不能對NPC施放': SI,
                          '公式': d.get('公式', '39' if h.get('fisico') else '1')})
                if h.get('var'):
                    d['傷害變數'] = _txt(_nivel(h['var'], n))
                if h.get('fisico'):
                    d['物理型'] = SI
                if h.get('proyectil'):
                    d['射出型'] = SI
                if h.get('elemento'):
                    ca, cp, attr = ELEMENTO[h['elemento']]
                    d['屬性'] = attr
                    if h.get('el_valor'):
                        d[ca] = _txt(_nivel(h['el_valor'], n))
                        d[cp] = '100'
                if h.get('aturde'):
                    # el aturdido va en un hechizo aparte que se pega al blanco (轉嫁法術, 100 %)
                    sub = 4600 + len(out)
                    out.append({'id': _txt(sub), 'name': f"{h['nombre']} Stun", '對象': '角色', '魔法狀態': '1,2,3',
                                '持續時間': _txt(_nivel(h['aturde'], n)), '高權位': _txt(sub), '低權位': '1',
                                '公式': '2', '群組編號': '0'})
                    d['轉嫁法術'], d['轉嫁機率'] = _txt(sub), '100'
            if h.get('cura') is not None:
                d.update({'hp': _txt(_nivel(h['cura'], n)), 'HP定義': '數值', '公式': '2', '百分百命中': SI})
            if h.get('buff'):
                d['持續時間'] = _txt(_nivel(h.get('duracion', 30), n))
                d['公式'] = '2'
                for campo, vals in h['buff'].items():
                    d[campo] = _txt(_nivel(vals, n))
                    if campo in ('hp', 'mp'):
                        d['HP定義' if campo == 'hp' else 'MP定義'] = '最大值'
            elif h.get('duracion') and h.get('dano_pct') is None:
                d['持續時間'] = _txt(_nivel(h['duracion'], n))
            out.append(d)
    for e in hab['efectos_objeto']:
        d = {'id': _txt(e['id']), 'name': e['nombre'], '命中特效': _txt(e['efecto']), '對象': '自己', '高權位': _txt(e['id']),
             '低權位': '1', '後置時間': '1000', '公式': '2', '同類無法使用': SI, '百分百命中': SI}
        if e.get('cura_hp'):
            d['hp'], d['HP定義'] = _txt(e['cura_hp']), '數值'
        if e.get('cura_mp'):
            d['mp'], d['MP定義'] = _txt(e['cura_mp']), '數值'
        out.append(d)
    for m in hab['monstruos']:
        d = {'id': _txt(m['id']), 'name': m['nombre'], '特效編號': _txt(m['efecto']),
             '施展動作': ACCION.get(m.get('accion', 'cast')), '對象': '角色', '射程': _txt(m.get('rango', 1)),
             '後置時間': _txt(m.get('cd', 3000)), '攻擊型': SI, 'hp': _txt(m['dano_pct']), 'HP定義': '百分比',
             '平均傷害': _txt(m.get('fijo', 0)), '命中時間': '200', '公式': '39' if m.get('fisico') else '1',
             '高權位': _txt(m['id']), '低權位': '1'}
        if m.get('area'):
            d['範圍'], d['影響數量'] = _txt(m['area']), _txt(m.get('cantidad', 5))
        if m.get('fisico'):
            d['物理型'] = SI
        if m.get('proyectil'):
            d['射出型'] = SI
        if m.get('elemento'):
            d['屬性'] = ELEMENTO[m['elemento']][2]
        out.append(d)
    return out, ramas


def filas_items():
    out = []
    for it in _leer('items.json')['items']:
        cat = it['categoria']
        d = {'id': _txt(it['id']), '基本名稱': it['nombre'], '物品類別': cat, '原型介面': _txt(it.get('icono', it['id'])),
             '物品等級': _txt(it.get('nivel', 0)), '等級限制': _txt(it.get('nivel', 1) or 1),
             'price': _txt(it.get('precio', 0)), '收購價格': _txt(max(1, int(it.get('precio', 0)) // 4)),
             'weight': _txt(it.get('peso', 1))}
        if it.get('desc'):
            d['說明定義'] = it['desc'].replace('\n', '\\n')
        if it.get('look'):
            d['原型外觀'] = _txt(it['look'])
        for k, cl in enumerate(it.get('clases') or []):
            d['職業限制' + ('' if k == 0 else str(k + 1))] = CLASE_ZH[cl]
        if cat in CATEGORIA_RANURA:
            d[CATEGORIA_RANURA[cat]] = SI
            if cat in ('劍', '拳套'):
                d['左手裝備'] = ''
            for campo, v in (it.get('stats') or {}).items():
                campo = {'atk': 'atk_avg'}.get(campo, campo)       # item.xml: el ataque del arma es atk_avg
                d[campo] = _txt(v)
                if campo in ('hp', 'mp'):
                    d['HP定義' if campo == 'hp' else 'MP定義'] = '最大值'
            d['耐久'] = '60'
            if it.get('robe'):
                d['身體袍'] = SI
            if it.get('half'):
                d['頭部半罩'] = SI
        apil = it.get('apilable', 1)
        if apil > 1:
            d['可堆疊'] = _txt(apil)
        if it.get('usar'):
            d['常駐法術'] = _txt(it['usar'])
            d['可使用'] = SI
        if it.get('aprende'):
            d['動態資料1'] = _txt(it['aprende'])
            d['可使用'] = SI
        if it.get('mascota'):
            d['動態資料1'] = _txt(it['mascota'])
            d['可使用'] = SI
            d['使用不扣'] = SI
        if cat in ('隱藏', '任務'):
            d['不可交易'] = SI
        out.append(d)
    return out


def filas_monstruos():
    mon, drops = [], []
    for m in _leer('monstruos.json')['monstruos']:
        d = {'id': _txt(m['id']), 'sprite_id': _txt(m['sprite']), 'name': m['nombre'], 'level': _txt(m['nivel']),
             'element': m.get('elemento', '動物'), 'faction': '怪物陣營', '主動': _txt(m.get('agresivo', 0)),
             'hp': _txt(m['hp']), 'atk_avg': _txt(m['atk']), 'atk_var': _txt(m.get('atk_var', 0)),
             'def': _txt(m.get('def', 0)), 'mdef': _txt(m.get('mdef', 0)), 'matk': _txt(m.get('matk', 0)),
             'accuracy': _txt(m.get('precision', 0)), 'move_speed': _txt(m.get('vel_mov', 50)),
             'move_range': _txt(m.get('rango_mov', 5)), 'atk_speed': _txt(m.get('vel_atk', 50)),
             'atk_range': _txt(m.get('rango_atk', 1)), 'exp_value': _txt(m['exp']), '技能經驗': _txt(m.get('exp_hab', 0)),
             '一般掉寶': _txt(m['id']), '死亡特效': '19', '職業': '0'}
        s = m.get('sonido')
        if s:
            d.update({'snd_idle': f'{s}_idle', 'snd_atk': f'{s}_atk', 'snd_die': f'{s}_die'})
        for k, hz in enumerate(m.get('hechizos') or [], 1):
            d[f'攻擊法術{k}'] = _txt(hz)
        if m.get('jefe'):
            d['王'] = SI
            for inm in ('免疫暈', '免疫無法動作', '免疫無法移動', '免疫隨機亂跑', '免疫媚惑'):
                d[inm] = SI
        mon.append(d)
        dr = {'id': _txt(m['id']), 'monster_name': m['nombre'], 'factor': '10000000', '平均金錢': _txt(m.get('oro', 0)),
              '金錢變數': _txt(max(0, int(m.get('oro', 0)) // 3)), '搖寶次數下限': '1', '搖寶次數上限': '1'}
        for k, (item, prob, cant) in enumerate(m.get('botin') or [], 1):
            dr[f'item{k}'], dr[f'count{k}'], dr[f'prob{k}'] = _txt(item), _txt(cant), _txt(int(prob * 100000))
        drops.append(dr)
    return mon, drops


def filas_niveles():
    n = _leer('mundo.json')['niveles']
    out, acum = [], 0
    for lv in range(1, n['max'] + 2):
        if lv > 1:
            acum += int(n['exp_base'] * n['exp_crece'] ** (lv - 2) + n['exp_lineal'] * (lv - 2))
        hab = int(n['hab_base'] * n['hab_crece'] ** (lv - 1))
        out.append({'level': _txt(lv), 'exp_char': _txt(acum), '技能': _txt(hab * 6), '角色cap': _txt(hab),
                    '寵物A': _txt(lv * 20), '寵物B': _txt(lv * 30), '寵物C': _txt(lv * 40)})
    return out


def filas_quests():
    out = []
    for q in _leer('quests.json')['quests']:
        d = {'id': _txt(q['id']), '任務名稱': q['nombre'], '任務區域': q.get('zona', ''), '承接等級': _txt(q.get('nivel', 1)),
             '最高承接等級': '999', '任務前言': q.get('intro', '').replace('\n', '\\n'),
             '起始地點': q.get('lugar', ''), '起始承接': q.get('npc', ''),
             '可否重接': '可重接' if q.get('repetible') else '不可重接'}
        for k, prev in enumerate(q.get('previas') or [], 1):
            d[f'前置任務{k}'] = _txt(prev)
        for k, p in enumerate(q['pasos'], 1):
            d[f'步驟{k:02d}'] = p['texto']
            d[f'承接{k:02d}'] = p.get('npc', '')
            d[f'地點{k:02d}'] = p.get('lugar', '')
        if q.get('exp'):
            d['獎勵經驗'] = _txt(q['exp'])
        if q.get('oro'):
            d['獎勵金錢'] = _txt(q['oro'])
        for k, (item, n) in enumerate(q.get('premios') or [], 1):
            d[f'獎勵報酬{k}'], d[f'獎勵報酬{k}數量'] = _txt(item), _txt(n)
        for k, (item, n) in enumerate(q.get('quitar') or [], 1):
            d[f'刪除道具{k:02d}'], d[f'刪除數量{k:02d}'] = _txt(item), _txt(n)
        out.append(d)
    return out


def filas_mapas(T):
    out = []
    for m in _leer('mapas.json')['mapas']:
        out.append({'id': _txt(m['id']), 'name': m['nombre'], '地圖檔': f"map\\map{m['id']:03d}.mpc",
                    '雷達圖': f"smap\\{m['id']:03d}", '配樂檔1': f"music\\{m['musica']}.ogg", '名稱備註': m.get('tipo', ''),
                    '文字檔': m.get('texto', '').replace('\n', '\\n'), '顯示場景名稱': SI, '亮度': '255', '天氣': '0',
                    **({'不懲罰': SI} if m.get('tipo') == '主城' else {})})
    return out


def filas_mascotas():
    d = _leer('mascotas.json')
    pets = []
    for p in d['mascotas']:
        pets.append({'id': _txt(p['id']), 'name': p['nombre'], '頭像編號': _txt(p['icono']), '圖號1': _txt(p['sprite']),
                     '圖號2': _txt(p['sprite']), '圖號3': _txt(p['icono']), '階段': '原型', '寵物類型': _txt(p['tipo']),
                     'element': p.get('elemento', '動物'), '經驗等級表': '升級表A', 'move_speed': _txt(p.get('vel_mov', 90)),
                     'atk_speed': _txt(p.get('vel_atk', 70)), 'atk_range': _txt(p.get('rango_atk', 1)), '影子大小': '1',
                     **({'snd_idle': f"{p['sonido']}_idle", 'snd_atk': f"{p['sonido']}_atk",
                         'snd_die': f"{p['sonido']}_die"} if p.get('sonido') else {})})
    c = d['curva']
    attr = []
    for lv in range(1, c['niveles'] + 1):
        f = lambda k: _txt(int(c[k][0] + c[k][1] * (lv - 1)))
        attr.append({'id': _txt(lv), '寵物類型': _txt(c['tipo']), 'level': _txt(lv), 'hp': f('hp'), 'mp': f('mp'),
                     'atk_avg': f('atk'), 'atk_var': '1', 'matk': f('matk'), 'def': f('def'), 'mdef': f('mdef')})
    return pets, attr


def filas_tiendas():
    out = []
    for t in _leer('npcs.json')['tiendas']:
        d = {'id': _txt(t['id']), 'name': t['nombre']}
        for k, it in enumerate(t['items'], 1):
            d[f'item{k}'] = _txt(it)
        out.append(d)
    return out


# ------------------------------------------------------------------ dialogos -> guion XML
def _param(vals):
    return ''.join(f'<參數 數值="{int(v)}"/>' for v in vals)


def _cond(c):
    nombre, args = c[0], list(c[1:])
    inv = nombre.startswith('!')
    nombre = nombre.lstrip('!')
    cod = CONDICION[nombre]
    if nombre == 'tiene':
        args = [args[0], 4, args[1]]                  # [item, >=, n]
    elif nombre == 'nivel':
        args = [29, 4, args[0]]                       # [nivel, >=, n]
    elif nombre == 'clase':
        args = [0, args[0]]                           # [==, clase base]
    return f'<條件 編號="{cod}"{" 反向=" + chr(34) + "1" + chr(34) if inv else ""}>{_param(args)}</條件>'


def _accion(a):
    nombre, args = a[0], list(a[1:])
    cod = ACCIONES[nombre]
    if nombre == 'exp':
        args = [32, args[0]]
    return f'<動作 編號="{cod}">{_param(args)}</動作>'


def guion_mapa(npcs, T):
    """El XML de dialogos de un mapa. Cada NPC tiene su bloque de numeros: entrada = 1000 * k."""
    nodos = []
    entradas = {}
    for k, n in enumerate(npcs, 1):
        dlg = n['dialogo']
        ids = {nombre: 1000 * k + i for i, nombre in enumerate(['inicio'] + [x for x in dlg if x != 'inicio'])}
        entradas[n['id']] = ids['inicio']
        for nombre, nd in dlg.items():
            atrib = f' 編號="{ids[nombre]}"'
            if nd.get('texto'):
                atrib += f' 訊息="{T(nd["texto"])}"'
            if nd.get('sig'):
                atrib += f' 下一句="{ids[nd["sig"]]}"'
            hijos = []
            for r in nd.get('ramas') or []:
                conds = ''.join(_cond(c) for c in r.get('si') or [])
                hijos.append(f'<觸發器 編號="0" 觸發="0" 次數="0" 條件="{len(r.get("si") or [])}">{conds}</觸發器>'
                             f'<成立 下一句="{ids[r["ir"]]}"/>')
            if nd.get('hacer'):
                acc = ''.join(_accion(a) for a in nd['hacer'])
                hijos.append(f'<觸發器 編號="0" 觸發="0" 次數="0" 動作="{len(nd["hacer"])}">{acc}</觸發器>')
            for op in nd.get('opciones') or []:
                destino = f' 下一句="{ids[op[1]]}"' if len(op) > 1 and op[1] else ''
                hijos.append(f'<選項 訊息="{T(op[0])}"{destino}/>')
            nodos.append(f'\t<對話{atrib}>{"".join(hijos)}</對話>')
    xml = '<?xml version="1.0" encoding="UTF-8" ?>\n<root>\n\t<head version="1.0"/>\n' + '\n'.join(nodos) + '\n</root>\n'
    return xml, entradas


def eventos_mapa(m):
    """Los eventos del mapa: uno por portal (al pisarlo, viajar al punto del otro mapa)."""
    evs = []
    for k, p in enumerate(m.get('portales') or [], 1):
        evs.append(f'\t<事件 編號="{k}" 游標="3" 觸發器="1"><觸發器 編號="0" 觸發="1" 次數="0" 動作="1">'
                   f'<動作 編號="3">{_param([p["destino"], p["punto"]])}</動作></觸發器></事件>')
    return '<?xml version="1.0" encoding="UTF-8" ?>\n<root>\n\t<head version="1.0"/>\n' + '\n'.join(evs) + '\n</root>\n'


# ------------------------------------------------------------------ armado
class _Corpus:
    """Un corpus en memoria con las tablas que leen los pasos de import_mao (filas con _id y datos)."""
    def __init__(self, tablas):
        self.con = sqlite3.connect(':memory:')
        self.con.row_factory = sqlite3.Row
        for t, filas in tablas.items():
            self.con.execute(f'create table "{t}"(_id text, datos text)')
            self.con.executemany(f'insert into "{t}" values (?, ?)',
                                 [(str(d.get('id', k)), json.dumps(d, ensure_ascii=False)) for k, d in enumerate(filas)])


def _import_mao():
    spec = importlib.util.spec_from_file_location('import_mao_propio', RAIZ / 'game' / 'content' / 'import_mao.py')
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def firma():
    h = hashlib.sha256()
    h.update(f'v{VERSION}'.encode())
    for f in sorted(DATOS.glob('*.json')) + [AQUI / 'esquema.sql', pathlib.Path(__file__),
                                            RAIZ / 'game' / 'content' / 'import_mao.py']:
        h.update(f.name.encode())
        h.update(f.read_bytes())
    return h.hexdigest()[:16]


# los logros: la categoria y las reglas como las nombra achievement.xml (las que mide game/server/logros.py)
CAT_LOGRO = {'general': ('一般成就', '一般'), 'personaje': ('一般成就', '角色'), 'habilidades': ('一般成就', '技能'),
             'principal': ('任務成就', '主線'), 'secundaria': ('任務成就', '支線'), 'combate': ('系統成就', '戰鬥'),
             'botin': ('運氣成就', '打寶'), 'equipo': ('運氣成就', '裝備'), 'mascotas': ('其他成就', '寵物'),
             'exploracion': ('其他成就', '探索')}
REGLA_LOGRO = {'nivel': '達指定等級', 'mata': '殺指定怪編號和數量', 'botin': '打到指定物品和數量', 'usa': '使用物品編號和數量',
               'oro': '擁有遊戲幣', 'habilidades': '學會技能種類和數量', 'sentado': '角色原地坐著',
               'muere_por': '被指定編號怪物擊殺次數', 'logro': '複合條件依據成就編號'}
STAT_LOGRO = {'hp': 'HP最大值', 'mp': 'MP最大值', 'atk': '物攻', 'def': '物防', 'matk': '魔攻', 'mdef': '魔防',
              'precision': '精準', 'bloqueo': '格擋', 'critico': '爆擊'}


def filas_logros():
    out = []
    for g in _leer('logros.json')['logros']:
        cat, sub = CAT_LOGRO[g['cat']]
        d = {'id': _txt(g['id']), 'name': g['nombre'], 'desc': g.get('desc', ''), '主類別': cat, '次類別': sub,
             '難度': '藍銅銀金'[g.get('dif', 0)], '顯示': '完成後顯示' if g.get('oculto') else '是'}
        for k, r in enumerate(g.get('reglas') or [], 1):
            tipo, args = r[0], list(r[1:])
            if tipo == 'habilidades':
                args = ['主動技能' if args[0] == 'activas' else '被動技能', args[1]]
            d[f'規則{k}類別'] = REGLA_LOGRO[tipo]
            for j, a in enumerate(args, 1):
                d[f'規則{k}參數{j}'] = _txt(a)
        for k, (stat, v) in enumerate(g.get('bonos') or []):
            sufijo = '' if k == 0 else str(k + 1)
            d[f'附加能力{sufijo}種類'] = STAT_LOGRO[stat]
            d[f'附加能力{sufijo}數值'] = _txt(v)
        if g.get('titulo'):
            d['稱號'] = g['titulo']
        out.append(d)
    return out


# los 12 emotes del jugador: e -> T de la tabla del motor (game/server/emotes.py); el nombre va en el string 1512 + T
EMOTE_T = [0, 1, 2, 3, 4, 5, 6, 7, 11, 12, 20, 22]


def construir(salida=SALIDA, avisar=print):
    T = Textos()
    for t, nombre in zip(EMOTE_T, _leer('mundo.json').get('emotes') or []):
        T.filas['string'][1512 + t] = nombre
    hechizos, ramas = filas_hechizos(T)
    monstruos, botin = filas_monstruos()
    mascotas, curva = filas_mascotas()
    tablas = {'class': filas_clases(T), 'magic': hechizos, 'item': filas_items(), 'monster': monstruos,
              'drop': botin, 'shop': filas_tiendas(), 'setting__level': filas_niveles(), 'quest': filas_quests(),
              'stage': filas_mapas(T), 'pet': mascotas, 'petattrib': curva, 'achievement': filas_logros()}
    # los mapas: NPC (con su entrada al dialogo), generadores, puntos y portales
    mapas = _leer('mapas.json')['mapas']
    npcs = _leer('npcs.json')['npcs']
    guiones, eventos = {}, {}
    for m in mapas:
        propios = [n for n in npcs if n['mapa'] == m['id']]
        guiones[m['id']] = guion_mapa(propios, T)
        eventos[m['id']] = eventos_mapa(m)
    tablas['npc'] = [{'id': _txt(n['id']), 'name': n['nombre'], 'sprite_id': _txt(n['sprite']), 'level': '1',
                      'faction': '無陣營', 'element': '人型'} for n in npcs]
    tablas['msg'] = [{'id': _txt(i), '文字': t.replace('\n', '\\n')} for i, t in T.filas['msg'].items()]
    tablas['string'] = [{'id': _txt(i), '文字': t} for i, t in T.filas['string'].items()]
    tablas['skill'] = [{'id': _txt(i), 'name': nombre, '介面': '0'} for i, nombre in
                       ((4, 'Universal skills'), (8, 'Warrior skills'), (13, 'Hunter skills'), (18, 'Mage skills'),
                        (23, 'Priest skills'))]
    corpus = _Corpus(tablas)
    im = _import_mao()

    tmp = pathlib.Path(tempfile.mkdtemp()) / 'mundo.db'
    db = sqlite3.connect(tmp)
    db.executescript((AQUI / 'esquema.sql').read_text(encoding='utf-8'))
    with contextlib.redirect_stdout(io.StringIO()):
        for paso in ('imp_textos', 'imp_clases', 'imp_items', 'imp_monstruos', 'imp_botin', 'imp_niveles',
                     'imp_hechizos', 'imp_ramas', 'imp_quests', 'imp_mapas', 'imp_mascotas', 'imp_logros'):
            getattr(im, paso)(corpus.con, db)
    tipo_mon = {m['id']: m for m in _leer('monstruos.json')['monstruos']}
    for m in mapas:
        mid = m['id']
        db.execute('insert or replace into mapa_dim values (?,?,?)', (mid, m['ancho'], m['alto']))
        xml, entradas = guiones[mid]
        db.execute('insert or replace into guiones values (?,?)', (mid, xml))
        db.execute('insert or replace into eventos values (?,?)', (mid, eventos[mid]))
        for pid, casillas in (m.get('puntos') or {}).items():
            db.executemany('insert into puntos values (?,?,?,?,?)', [(mid, int(pid), k, x, y) for k, (x, y) in enumerate(casillas)])
        for k, p in enumerate(m.get('portales') or [], 1):
            dest = next(x for x in mapas if x['id'] == p['destino'])
            dx, dy = dest['puntos'][str(p['punto'])][0]
            for ox in range(p.get('ancho', 1)):
                for oy in range(p.get('alto', 1)):
                    db.execute('insert into portales(mapa, x, y, evento, disparo, destino, punto, dx, dy, condicion, nombre)'
                               ' values (?,?,?,?,?,?,?,?,?,?,?)',
                               (mid, p['x'] + ox - p.get('ancho', 1) // 2, p['y'] + oy - p.get('alto', 1) // 2, k, 1,
                                p['destino'], p['punto'], dx, dy, json.dumps({'o': False, 'conds': []}), 'portal'))
        for n in npcs:
            if n['mapa'] != mid:
                continue
            db.execute('insert into spawns(mapa, tipo, ref, nombre, sprite, x, y, cantidad, radio, reaparece_s, dir, origen, datos)'
                       ' values (?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       (mid, 'npc', n['id'], n['nombre'], n['sprite'], n['x'], n['y'], 1, 0, 0, n.get('dir', 7), 'mundo',
                        json.dumps({'entrada': entradas[n['id']], 'sprite_npc': n['sprite']})))
        for g, z in enumerate(m.get('zonas') or [], 1):
            mo = tipo_mon[z['monstruo']]
            db.execute('insert into spawns(mapa, tipo, ref, nombre, sprite, x, y, cantidad, radio, reaparece_s, dir, origen, datos)'
                       ' values (?,?,?,?,?,?,?,?,?,?,?,?,?)',
                       (mid, 'monstruo', mo['id'], mo['nombre'], mo['sprite'], z['x'], z['y'], z['cantidad'], z['radio'],
                        z.get('reaparece', mo.get('reaparece', 30)), 7, 'mundo', json.dumps({'grupo': 100 + g})))
    mundo = _leer('mundo.json')
    db.execute("insert or replace into meta values ('reglas', ?)", (json.dumps(mundo['reglas'], ensure_ascii=False),))
    db.execute("insert or replace into meta values ('mundo', ?)",
               (json.dumps({k: mundo.get(k) for k in ('nombre', 'descripcion', 'ciudad', 'guia')}),))
    db.execute("insert or replace into meta values ('firma', ?)", (firma(),))
    db.commit()
    db.close()
    salida.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(tmp, salida)
    shutil.rmtree(tmp.parent, ignore_errors=True)
    avisar(f'mundo propio: {salida} ({salida.stat().st_size / 1e3:.0f} KB)')
    return salida


def asegurar(salida=SALIDA):
    """La base, rearmada si falta o si cambiaron los datos."""
    if salida.exists():
        try:
            con = sqlite3.connect(f'file:{salida}?mode=ro', uri=True)
            r = con.execute("select valor from meta where clave='firma'").fetchone()
            con.close()
            if r and r[0] == firma():
                return salida
        except sqlite3.Error:
            pass
    return construir(salida, avisar=lambda t: print(t, file=sys.stderr))


if __name__ == '__main__':
    s = construir()
    if '--ver' in sys.argv:
        con = sqlite3.connect(s)
        for (t,) in con.execute("select name from sqlite_master where type='table' order by name"):
            n = con.execute(f'select count(*) from "{t}"').fetchone()[0]
            if n:
                print(f'  {t}: {n}')
