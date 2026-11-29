"""El muneco de papel de MAO (setting/chardef.xml del cliente).

MAO no es AO en esto:
  - cuerpo: <男生 號碼="1000"/> y <女生 號碼="1050"/> (el .obd los lleva a
    shape/chr/p001b/999_* y p001g/1050_*); peinados <男生髮型> 1001..1013 y
    <女生髮型> 1051..1063 (shape/chr/hairNNb|g); 髮色 y 膚色 son Bias (p1, p2, p3)
    como en AO.
  - 14 capas: 騎乘 右手 右反 裸體 衣褲 腳部 袍裙 披風 左手 左反 頭部 背包 飾品1
    飾品2. El orden depende de la ACCION (<站立背面_N 動作="act_wait" ...>), de la
    direccion (背面 背左 正左 側左 正面) y del cuadro N (1..7). No hay capa de pelo:
    el pelo va en 頭部 (el casco tapa o no segun 頭部半罩/頭部全罩).
  - las piezas: sprite = 200000 + 原型外觀 (+100000 la de chico, +20000 la de la
    mano izquierda: shape/chr/i0001 = 200001 Knife, i0001l = 220001,
    i0049b = 300049, i0049g = 200049). Es la cuenta de AO (0x4ad730: +20000,
    +10000 chico, +2000 izquierda) por diez. Los 外觀 >= 2000 los resuelve el
    .obd (202266 -> i0511/200511).
  - acciones: wait (de pie, con o sin arma) / hwait (montado), run1 / hrun1 (montado), att1_l1..4 (arma liviana),
    att1_m*, att2_h* (pesada), att3_*, sht1/2 (arco), hurt, dead, sit, rage...
"""
import json
import re

CAPAS = ('騎乘', '右手', '右反', '裸體', '衣褲', '腳部', '袍裙', '披風', '左手', '左反', '頭部', '背包', '飾品1', '飾品2')
DIRS = ('背面', '背左', '正左', '側左', '正面')
NUMS = ('一', '二', '三', '四', '五', '六', '七', '八', '九', '十', '十一', '十二', '十三', '十四')

_CD = None


def chardef(A):
    """{'cuerpo': {b, g}, 'pelo': {b: [...], g: [...]}, 'color_pelo': [[p1,p2,p3]],
    'piel': [...], 'orden': {act: [fila por direccion: [capas]]}}"""
    global _CD
    if _CD is not None:
        return _CD
    cache = A.CACHE / 'doll_v1.json'
    try:
        t = A.leer('setting/chardef.xml').decode('utf-8', errors='replace')
    except Exception:
        if cache.exists():               # sin el cliente (solo la cache)
            _CD = json.loads(cache.read_text(encoding='utf-8'))
            return _CD
        raise

    def lista(tag):
        m = re.search(rf'<{tag}>(.*?)</{tag}>', t, re.S)
        return [int(x) for x in re.findall(r'<號碼>(\d+)</號碼>', m.group(1)) if int(x)] if m else []

    def colores(tag):
        out = []
        for a in re.findall(rf'<{tag}\s+([^>]*)/>', t):
            at = dict(re.findall(r'([^\s=]+)="([^"]*)"', a))
            out.append([int(at.get(f'參數{i}', '0'), 0) for i in (1, 2, 3)])
        return out
    cuerpo = {'b': int((re.search(r'<男生\s+號碼="(\d+)"', t) or [0, 1000])[1]),
              'g': int((re.search(r'<女生\s+號碼="(\d+)"', t) or [0, 1050])[1])}
    orden = {}
    for m in re.finditer(r'<站立(背面|背左|正左|側左|正面)_1\s+([^>]*)/>', t):
        at = dict(re.findall(r'([^\s=]+)="([^"]*)"', m.group(2)))
        act = at.get('動作', 'act_wait')
        fila = [at[f'第{n}層'] for n in NUMS if at.get(f'第{n}層') in CAPAS]
        orden.setdefault(act, [None] * 5)[DIRS.index(m.group(1))] = fila
    for act, filas in orden.items():
        for k in range(5):
            if filas[k] is None:
                filas[k] = list(CAPAS)
    montas = [[int(a), int(b), c, int(k)] for a, b, c, k in re.findall(
        r'<騎乘\s+號碼="(\d+)"\s+高度="(-?\d+)"\s+層級="(\w+)"\s+種類="(\d+)"', t)]
    # <右手 號碼=外觀 攻擊音效1 擊中音效1>: el sonido de golpe del arma (FUN_0043b510: 1 punch, 2 dagger, 3 punch,
    # 4 sword, 5 axe, 6 hammer, 7 spear, 8 staff, 9 bigsword, 10 bigaxe, 11 bighammer, 12 bow, 13 catapult)
    sonidos = {}
    for a in re.findall(r'<右手\s+([^>]*)/>', t):
        at = dict(re.findall(r'([^\s=]+)="([^"]*)"', a))
        if at.get('號碼', '').isdigit():
            sonidos[int(at['號碼'])] = [int(at.get('攻擊音效1') or 0), int(at.get('擊中音效1') or 0)]
    _CD = {'cuerpo': cuerpo, 'pelo': {'b': lista('男生髮型'), 'g': lista('女生髮型')},
           'color_pelo': colores('髮色'), 'piel': colores('膚色'), 'orden': orden, 'montas': montas,
           'capas': list(CAPAS), 'sonidos': sonidos}
    try:
        cache.parent.mkdir(parents=True, exist_ok=True)
        cache.write_text(json.dumps(_CD, ensure_ascii=False), encoding='utf-8')
    except OSError:
        pass
    return _CD


def muestra(A, bias, clave):
    """Color de muestra (#rrggbb) de un Bias sobre su color clave (para la UI)."""
    if hasattr(A, 'muestra'):            # el mundo propio tiene su propio tenido (propio.tenir)
        return A.muestra(bias, clave)
    import sprites as sp
    f = sp.tenir(*bias)
    base = sp.rgb565(bias[1] or clave)
    c = f(base) if f else base
    return '#%02x%02x%02x' % tuple(c[:3])


def sprite_pieza(spr, look, genero, izq=False):
    """El sprite de una pieza de equipo o None."""
    look = int(look or 0)
    if look <= 0:
        return None
    base = 200000 + look + (20000 if izq else 0)
    if genero == 'b' and base + 100000 in spr:
        return base + 100000
    return base if base in spr else None


def capas(A, c, equipo, genero='b', pelo=0, color_pelo=0, piel=0):
    """Las capas a dibujar [{'id', 'e', 't'?}] de un personaje.
    equipo: {ranura: {'item': id}}; c: Contenido (items)."""
    genero = 'g' if genero == 'g' else 'b'
    cd = chardef(A)
    spr = A.sprites()
    out = []
    cuerpo = {'id': cd['cuerpo'][genero], 'e': '裸體'}
    if 0 < int(piel or 0) < len(cd['piel']):
        b = cd['piel'][int(piel)]
        if b[0] or b[1]:
            cuerpo['t'] = ','.join(map(str, b))
    out.append(cuerpo)
    tapa_pelo = 0
    piezas = []
    for ranura, e in (equipo or {}).items():
        it = c.item((e or {}).get('item') or 0) if e else None
        if not it:
            continue
        d = json.loads(it.get('datos') or '{}') if isinstance(it.get('datos'), str) else (it.get('datos') or {})
        look = it.get('apariencia')
        if ranura == 'mano_der':
            sid = sprite_pieza(spr, look, genero)
            if sid:
                piezas.append({'id': sid, 'e': '右手'})
            else:                          # arcos y gomeras: solo la variante izquierda
                sid = sprite_pieza(spr, look, genero, izq=True)
                if sid:
                    piezas.append({'id': sid, 'e': '左手'})
        elif ranura == 'mano_izq':
            sid = sprite_pieza(spr, look, genero, izq=True) or sprite_pieza(spr, look, genero)
            if sid:
                piezas.append({'id': sid, 'e': '左手'})
        elif ranura == 'cuerpo':
            sid = sprite_pieza(spr, look, genero)
            if sid:
                piezas.append({'id': sid, 'e': '袍裙' if d.get('身體袍') == '是' else '衣褲'})
        elif ranura == 'cabeza':
            sid = sprite_pieza(spr, look, genero)
            if sid:
                piezas.append({'id': sid, 'e': '頭部', 'casco': 1})
                if d.get('頭部全罩') == '是':
                    tapa_pelo = 2
                elif d.get('頭部半罩') == '是':
                    tapa_pelo = max(tapa_pelo, 1)
        elif ranura == 'pies':
            sid = sprite_pieza(spr, look, genero)
            if sid:
                piezas.append({'id': sid, 'e': '腳部'})
        elif ranura == 'manos':
            sid = sprite_pieza(spr, look, genero)
            if sid:
                piezas.append({'id': sid, 'e': '衣褲'})
        elif ranura == 'espalda':
            sid = sprite_pieza(spr, look, genero)
            if sid:
                piezas.append({'id': sid, 'e': '披風' if d.get('背部另一層') == '是' else '背包'})
    # 紙娃娃 (Fashion): el aspecto de doll.xml tapa la pieza de esa parte (頭部 / 身體 / 腳部 / 主手 / 副手 / 背部)
    capa_de = {'頭部': ('頭部',), '身體': ('衣褲', '袍裙'), '腳部': ('腳部',), '主手': ('右手',), '副手': ('左手',),
               '背部': ('背包', '披風')}
    for ranura, e in (equipo or {}).items():
        if not ranura.startswith('moda_'):
            continue
        it = c.item((e or {}).get('item') or 0) if e else None
        dl = c.doll(it.get('apariencia') or 0) if it and hasattr(c, 'doll') else None
        if not dl:
            continue
        for parte, capas_p in capa_de.items():
            look = int(dl.get(parte) or 0)
            if not look:
                continue
            sid = sprite_pieza(spr, look, genero, izq=parte == '副手') or (sprite_pieza(spr, look, genero) if parte == '副手' else None)
            if not sid:
                continue
            piezas = [x for x in piezas if x['e'] not in capas_p]
            if parte == '頭部':
                tapa_pelo = 2 if dl.get('頭部全罩') == '是' else 1 if dl.get('頭部半罩') == '是' else 0
                piezas.append({'id': sid, 'e': '頭部', 'casco': 1})
            elif parte == '身體':
                piezas.append({'id': sid, 'e': '袍裙' if dl.get('身體袍') == '是' else '衣褲'})
            elif parte == '背部':
                piezas.append({'id': sid, 'e': '披風' if dl.get('背部另一層') == '是' else '背包'})
            else:
                piezas.append({'id': sid, 'e': capas_p[0]})
    # la montura (座騎) o el robot (機甲): la entrada 原型外觀 (desde 1) de <騎乘> de chardef.xml = [sprite, 高度,
    # 層級, 種類]; el cliente sube al jinete 高度 y en DOLL_LAYER_RIDE lo dibuja con hwait / hrun1
    e = (equipo or {}).get('montura')
    it = c.item(e['item']) if e and e.get('item') else None
    lm = cd.get('montas') or []
    look = int((it or {}).get('apariencia') or 0)
    if it and 0 < look <= len(lm) and lm[look - 1][0] in spr:
        sid, alto, capa_m, tipo = lm[look - 1]
        piezas.append({'id': sid, 'e': '騎乘', 'm': 1, 'h': alto, 'k': tipo,
                       'l': {'DOLL_LAYER_RIDE': 1, 'DOLL_LAYER_ROBOT': 2}.get(capa_m, 1)})
    if tapa_pelo < 2:
        pelos = cd['pelo'][genero] or [1001 if genero == 'b' else 1051]
        cp = {'id': pelos[int(pelo or 0) % len(pelos)], 'e': '頭部'}
        if tapa_pelo == 1 and hasattr(A, 'pelo_bajo_casco'):     # mundo propio: el peinado aplastado bajo el sombrero
            cp['id'] = A.pelo_bajo_casco(cp['id'])
        if 0 <= int(color_pelo or 0) < len(cd['color_pelo']):
            b = cd['color_pelo'][int(color_pelo)]
            cp['t'] = ','.join(map(str, b)) if (b[0] or b[1]) else '-'
        out.append(cp)
    out.extend(piezas)
    return out


def tipo_arma(c, equipo):
    """Como golpea el personaje (el sufijo de att1_l / att1_m / att2_h / sht):
    'l' liviana, 'm' media, 'h' pesada (dos manos), 'b' arco, '' sin arma."""
    e = (equipo or {}).get('mano_der')
    it = c.item(e['item']) if e and e.get('item') else None
    if not it:
        return ''
    cat = it.get('categoria') or ''
    if cat in ('弓箭', '彈弓'):
        return 'b'
    if it.get('dos_manos') or cat in ('大劍', '大斧', '大鎚', '槍'):
        return 'h'
    if cat in ('匕首', '拳套'):
        return 'l'
    return 'm'


SONIDO_ARMA = {1: 'punch', 2: 'dagger', 3: 'punch', 4: 'sword', 5: 'axe', 6: 'hammer', 7: 'spear', 8: 'staff',
               9: 'bigsword', 10: 'bigaxe', 11: 'bighammer', 12: 'bow', 13: 'catapult'}


def sonido_arma(A, c, equipo):
    """[ataque, golpe] (nombre base de sound/<x>_attack / _hit / _critical) del arma de la mano derecha, o None."""
    try:
        cd = chardef(A)
    except Exception:
        return None
    e = (equipo or {}).get('mano_der')
    it = c.item(e['item']) if e and e.get('item') else None
    look = int((it or {}).get('apariencia') or 0)
    s = (cd.get('sonidos') or {}).get(look) or (cd.get('sonidos') or {}).get(str(look)) or (cd.get('sonidos') or {}).get(0) \
        or (cd.get('sonidos') or {}).get('0')
    if not s:
        return None
    return [SONIDO_ARMA.get(s[0]), SONIDO_ARMA.get(s[1])]

