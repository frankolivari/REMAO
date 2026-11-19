"""Logros (achievement.l, ventana 60001; setting/big5/achievement.xml, 2055 logros; __ACHIEVEMENT).

Cada logro: 主類別 (一般 / 系統 / 任務 / 副本 / 運氣 / 其他成就), 次類別, 難度 (藍 / 銅 / 銀 / 金), hasta 4 reglas
(規則N類別 + 參數1 / 參數2: todas tienen que cumplirse), los bonos 附加能力N種類 / 數值, el 稱號 (titulo) y el
獎賞道具編號. EVENT_ACT_SETACHIEVEMENT 108 [logro] lo da directo (444 usos en los guiones; 119 lo mismo para
todos los del mapa). Al cumplirse: "%s completed achievement: [%s]" (2957) y la ventana 60100.

Los contadores van en p['logro_n'] ('tipo:clave' -> n) y los cumplidos en p['logros'] (id -> fecha).
(h) Las reglas que piden sistemas que no hay (mascotas, casamiento, campos de batalla, alquimia, refuerzo, ...)
no se pueden cumplir todavia; los logros sin reglas solo los da un guion.
"""
import time

import items as _items

# reglas de la data -> como se miden (las de contador suman con evento(); las de estado se miran en revisar())
CONTADOR = {
    '殺指定怪編號和數量': 'mata',              # [monstruo, n]
    '打到指定物品和數量': 'botin',             # [objeto, n]
    '使用物品編號和數量': 'usa',               # [objeto, n]
    '被施放指定編號buff次數': 'buff',          # [hechizo, n]
    '被指定編號怪物擊殺次數': 'muere_por',     # [monstruo, n]
    '與指定npc採購金額': 'compra_npc',         # [npc, plata]
    '一般難度副本破關': 'etapa0',              # [etapa] (h: el 參數1 es el id de stage.xml)
    '進階難度副本破關': 'etapa1',
    '卓越難度副本破關': 'etapa2',
    '特殊關卡過關次數': 'etapa',               # [etapa, n]
    '針對指定合成編號進行合成': 'fabrica',     # [receta, n]
    '合成出指定編號物品': 'fabrica_item',      # [objeto, n]
}
NIVEL, PLATA, COMPUESTO, SKILLS, SKILLS10, SKILL, STAT, SENTADO = (
    '達指定等級', '擁有遊戲幣', '複合條件依據成就編號', '學會技能種類和數量', 'lv10技能種類和數量', '學會指定編號技能',
    '角色素質', '角色原地坐著')
ESTADO = {NIVEL, PLATA, COMPUESTO, SKILLS, SKILLS10, SKILL, STAT, SENTADO}
# 角色素質 / 附加能力: el nombre de la data -> la clave de Jugador.d
STATS = {'HP最大值': 'hp_max', 'MP最大值': 'mp_max', '物攻': 'atk', '物防': 'def', '魔攻': 'matk', '魔防': 'mdef',
         '精準': 'precision', '格擋': 'bloqueo', '爆擊': 'critico', '火焰抗性': 'res_fuego', '寒冰抗性': 'res_hielo',
         '雷電抗性': 'res_rayo', '暗影抗性': 'res_corrosion', '移動速度': 'vel_pct', '攻擊速度': 'vel_atk_pct'}


def _n(v):
    try:
        return int(float(v))
    except (TypeError, ValueError):
        return 0


def reglas(d):
    return [(d.get(f'規則{k}類別'), d.get(f'規則{k}參數1'), d.get(f'規則{k}參數2')) for k in range(1, 5)
            if d.get(f'規則{k}類別')]


def _cuenta(p, tipo, clave):
    return int((p.get('logro_n') or {}).get(f'{tipo}:{clave}', 0))


def _cumple(c, s, regla):
    p = s.p
    t, a, b = regla
    if a is None:
        return False                               # (h) sin parametro (2.000.000.000 de plata no entro en el xml)
    if t in CONTADOR:
        tipo = CONTADOR[t]
        meta = max(1, _n(b) if tipo not in ('etapa0', 'etapa1', 'etapa2') else 1)
        return _cuenta(p, tipo, _n(a)) >= meta
    if t == NIVEL:
        return int(p.get('nivel') or 1) >= _n(a)
    if t == PLATA:
        return int(p.get('oro') or 0) >= _n(a)
    if t == COMPUESTO:
        return str(_n(a)) in (p.get('logros') or {})
    if t == STAT:
        d = getattr(s.j, 'd', None) or {}
        return STATS.get(a) in d and d[STATS[a]] >= _n(b)
    if t in (SKILLS, SKILLS10, SKILL):
        import habilidades as _hab
        hab = p.get('hab') or {}
        if t == SKILL:
            return str(_n(a)) in hab
        # 主動技能 / 被動技能 (los de la ventana) y 主動奧義技能 / 被動奧義技能 (los secretos de Mysteries)
        pasiva, secreta = '被動' in str(a), '奧義' in str(a)
        cuenta = 0
        for g, nv in hab.items():
            info = _hab.grupo(c, g)
            nv = int(nv.get('nivel', 0) if isinstance(nv, dict) else nv or 0)
            if info and bool(info['pasiva']) == pasiva and bool(info.get('secreta')) == secreta \
                    and (nv >= 10 if t == SKILLS10 else nv > 0):
                cuenta += 1
        return cuenta >= max(1, _n(b))
    if t == SENTADO:
        desde = getattr(s, 'sentado_desde', None)
        return bool(desde) and getattr(s.j, 'sentado', False) and time.time() - desde >= _n(a)
    return False                                   # (h) un sistema que no hay


def _indice(c):
    """{tipo de regla: [ids]} y la lista de los que se pueden cumplir midiendo."""
    def f():
        por = {}
        for d in c.logros():
            if d.get('關閉此成就') == '是':
                continue
            for t, _a, _b in reglas(d):
                por.setdefault(t, []).append(int(d['id']))
        return por
    return c._c(('logros_indice',), f)


def evento(s, tipo, clave, n=1):
    """Suma n al contador 'tipo:clave' y mira los logros con esa regla."""
    p = s.p
    cnt = p.setdefault('logro_n', {})
    k = f'{tipo}:{int(clave)}'
    cnt[k] = int(cnt.get(k, 0)) + int(n)
    tipos = [t for t, v in CONTADOR.items() if v == tipo]
    revisar(s, tipos)
    import pase as _pase                           # el pase de AL2 TW: matar, etapas, fabricar
    if tipo == 'mata':
        d = s.c.monstruo_datos(clave)
        _pase.evento(s, 'mata', n, raza=_pase.RAZA_ZH.get(d.get('element') or ''))
        if d.get('王') == '是':
            _pase.evento(s, 'jefe', n)
    elif tipo == 'etapa':
        _pase.evento(s, 'etapa', n)
    elif tipo == 'fabrica':
        _pase.evento(s, 'fabrica', n)


def revisar(s, tipos=None):
    """Da los logros cuyas reglas (todas) se cumplen. tipos: solo los que tienen alguna de esas reglas."""
    c = s.c
    if not getattr(s, 'p', None) or not c.logros():
        return
    hechos = s.p.setdefault('logros', {})
    idx = _indice(c)
    cand = set()
    for t in (tipos if tipos is not None else idx):
        cand.update(idx.get(t, []))
    nuevos = []
    for i in sorted(cand):
        if str(i) in hechos:
            continue
        d = c.logro(i)
        rs = reglas(d) if d else []
        if rs and all(_cumple(c, s, r) for r in rs):
            nuevos.append(i)
    for i in nuevos:
        dar(s, i, revisar_compuestos=False)
    if nuevos:
        revisar(s, [COMPUESTO])                     # los que piden otros logros


def dar(s, i, revisar_compuestos=True):
    """EVENT_ACT_SETACHIEVEMENT o una regla cumplida."""
    c, p = s.c, s.p
    d = c.logro(int(i))
    hechos = p.setdefault('logros', {})
    if not d or str(int(i)) in hechos:
        return False
    hechos[str(int(i))] = int(time.time())
    nombre = d.get('name') or f'#{i}'
    if VISIBLE.get(d.get('顯示'), 1) == 1:
        s.aviso(c.s(2957, p['nombre'], nombre, defecto='%s completed achievement: [%s]'), 'sistema')
    oculto = VISIBLE.get(d.get('顯示'), 1) == 2
    if oculto:                                           # 2975 "Player %s has completed [%s] hidden achievement."
        s.aviso(c.s(2975, p['nombre'], nombre, defecto='Player %s has completed [%s] hidden achievement.'), 'sistema')
    if VISIBLE.get(d.get('顯示'), 1) > 0:                # los de 顯示 否 no avisan (ni se listan)
        s.mandar({'t': 'logro', 'id': int(i), 'nombre': nombre, 'desc': d.get('desc') or '', 'dif': DIF.get(d.get('難度'), 0),
                  'oculto': oculto, 'bonos': bonos_de(d)})
    if bonos_de(d) and getattr(s, 'j', None):
        s.j.recalcular()
        s.j.yo()
    if revisar_compuestos:
        revisar(s, [COMPUESTO])
    return True


def bonos_de(d):
    out = []
    for k in ('', '2', '3', '4', '5'):
        t, v = d.get(f'附加能力{k}種類'), _n(d.get(f'附加能力{k}數值'))
        if t and v:
            out.append((t, v))
    return out


def mods(c, p, out):
    """Los bonos 附加能力 de los logros cumplidos (3482 "When completing achievements, you can get character
    attribute bonus rewards!"). (h) Se suman todos; 體質 / 心靈 / 靈敏 / 直接傷害 no tienen equivalente."""
    for i in (p.get('logros') or {}):
        d = c.logro(int(i))
        for t, v in bonos_de(d or {}):
            k = STATS.get(t)
            if k:
                out[k] = out.get(k, 0) + v
    return out


# ---------------------------------------------------------------- la ventana 60001 (re/notas_logros.md)
SUB = {('一般成就', '一般'): 0, ('一般成就', '角色'): 1, ('一般成就', '技能'): 2,
       ('副本成就', '普通'): 3, ('副本成就', 'Extra'): 4, ('副本成就', '特殊'): 5,
       ('任務成就', '主線'): 6, ('任務成就', '支線'): 7, ('任務成就', '其他'): 8,
       ('系統成就', '戰鬥'): 9, ('系統成就', '幸福'): 10, ('系統成就', '活動'): 11,
       ('運氣成就', '打寶'): 12, ('運氣成就', '裝備'): 13, ('運氣成就', '神祕'): 14,
       ('其他成就', '寵物'): 15, ('其他成就', '座騎'): 16, ('其他成就', '探索'): 17}
DIF = {'藍': 0, '銅': 1, '銀': 2, '金': 3}
VISIBLE = {'否': 0, '是': 1, '完成後顯示': 2}
# los 19 tipos de 附加能力 (FUN_005b0b70) en el orden de las filas 60170..
HAB = ['HP最大值', '物攻', '物防', '精準', '格擋', '爆擊', '攻擊速度', '火焰抗性', '雷電抗性', '直接傷害', 'MP最大值', '魔攻',
       '魔防', '靈敏', '體質', '心靈', '移動速度', '寒冰抗性', '暗影抗性']


HAB_STR = (561, 2129, 2114, 2117, 2125, 2126, 594, 2122, 2121, 2266, 562, 2115, 2116, 2118, 2119, 2120, 2128, 2123, 2124)


def catalogo(c):
    """Lo que la ventana necesita de cada logro (el registro de 0x84 bytes del exe)."""
    def f():
        import items as _it
        out = []
        for d in c.logros():
            sub = SUB.get((d.get('主類別'), d.get('次類別')))
            if sub is None:
                continue
            premio = _n(d.get('獎賞道具編號'))
            out.append({'id': int(d['id']), 'sub': sub, 'nombre': d.get('name') or '', 'desc': d.get('desc') or '',
                        'dif': DIF.get(d.get('難度'), 0), 'vis': VISIBLE.get(d.get('顯示'), 1),
                        'antes': _n(d.get('完成成就編號顯示')), 'cerrado': d.get('關閉此成就') == '是',
                        'bonos': [[HAB.index(t) if t in HAB else -1, v] for t, v in bonos_de(d)],
                        'premio': (_it.info(c, premio) or {}).get('nombre', '') if premio else '',
                        'titulo': d.get('稱號') or ''})
        return out
    return c._c(('logros_catalogo',), f)


def progreso(c, s, d):
    """0..100: lo que falta de la regla que menos avanzo (las de contador); las de estado son 0 o 100."""
    p = s.p
    if str(int(d['id'])) in (p.get('logros') or {}):
        return 100
    rs = reglas(d)
    if not rs:
        return 0
    pct = 100
    for r in rs:
        t, a, b = r
        if t in CONTADOR and a is not None:
            tipo = CONTADOR[t]
            meta = max(1, _n(b) if tipo not in ('etapa0', 'etapa1', 'etapa2') else 1)
            pct = min(pct, int(100 * min(1, _cuenta(p, tipo, _n(a)) / meta)))
        elif t == NIVEL and a is not None:
            pct = min(pct, int(100 * min(1, int(p.get('nivel') or 1) / max(1, _n(a)))))
        else:
            pct = min(pct, 100 if _cumple(c, s, r) else 0)
    return min(99, pct)


def vista(s):
    """S->C 347: cumplidos, progreso, titulo elegido y premios ya cobrados (+ el catalogo para la ventana)."""
    c, p = s.c, s.p
    prog = {}
    for d in c.logros():
        v = progreso(c, s, d)
        if v:
            prog[int(d['id'])] = v
    return {'t': 'logros', 'catalogo': catalogo(c), 'prog': prog, 'titulo': int(p.get('titulo_logro') or 0),
            'cobrados': [int(x) for x in p.get('logros_cobrados') or []],
            'textos': {k: c.s(k) for k in (2957, 2960, 2974, 2976, 2977, 3024, 3465) + HAB_STR}}


def titulo_de(d):
    import re
    return re.sub(r'^/c(\$[0-9a-fA-F]|#[0-9a-fA-F]{6})', '', d.get('稱號') or '').replace('/c*', '').strip()


def elegir_titulo(s, i):
    """C->S 22 / 76: el titulo de un logro cumplido con 稱號; se ve bajo el nombre (S->C 68)."""
    d = s.c.logro(int(i))
    if not d or not d.get('稱號') or str(int(i)) not in (s.p.get('logros') or {}):
        return
    s.p['titulo_logro'] = int(i)
    s.p['titulo'] = titulo_de(d)
    if s.j:
        s.j.mapa.difundir({'t': 'titulo', 'id': s.j.id, 'titulo': s.p['titulo'], 'color': (d.get('稱號') or '')[:4]})
    s.guardar()


def cobrar(s):
    """EVENT_ACT_GETACHREWARD 109 (el tasador de logros): da los 獎賞道具編號 de los cumplidos sin cobrar
    (S->C 30 tipo 83). 3465 "Achievement reward: %s"."""
    import items as _it
    c, p = s.c, s.p
    cob = p.setdefault('logros_cobrados', [])
    dio = 0
    for i in sorted(int(x) for x in (p.get('logros') or {})):
        d = c.logro(i)
        premio = _n((d or {}).get('獎賞道具編號'))
        if not premio or i in cob:
            continue
        if not _it.cabe(c, p, premio, 1):
            s.aviso('Your bag is full.', 'malo')
            break
        _it.agregar(c, p, premio, 1)
        cob.append(i)
        dio += 1
        s.aviso(c.s(3465, (_it.info(c, premio) or {}).get('nombre', premio), defecto='Achievement reward: %s'), 'sistema')
    if not dio:
        s.aviso('You have no achievement rewards to collect.', 'malo')          # (h)
    return dio
