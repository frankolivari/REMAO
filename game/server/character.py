"""El personaje: creacion, atributos derivados, niveles y clases.

Lo que sale de la data de MAO:
  - las 19 clases de class.xml. La clase se ELIGE AL CREAR el personaje entre
    las 6 base (Warrior 1, Hunter 2, Mage 3, Priest 4, Spellsword 13, Fighter
    16): el mensaje de creacion de bao.dat (FUN_00448ea0, c2s 0x0003) lleva la
    clase en +8, y la pantalla (FUN_0044bc80) solo acepta esas 6 y muestra el
    help de class.xml. Trainee (0) no se usa. Las avanzadas (5..12, 14, 15,
    17, 18) se toman en Eye of the Sky (mapa 121, EVENT_ACT_SETJOB 110);
  - la experiencia acumulada por nivel de level.xml (exp_char, hasta el 301);
  - los atributos de cada pieza de item.xml (atk_avg/var, def, mdef, hp, mp,
    accuracy, 格擋, crit_rate, atk_speed, atk_range, move_speed...) y quien la
    puede usar (職業限制 1..4, 等級限制).
Lo que no esta en la data (vida y ataque base por nivel y clase) son reglas
marcadas (h) en content.REGLAS.
"""
import content as _contenido

RANURAS = ('mano_der', 'mano_izq', 'cabeza', 'cuerpo', 'manos', 'pies', 'espalda', 'accesorio1', 'accesorio2',
           'montura', 'insignia')
# 紙娃娃 (Fashion, la pestana "Fashion" de la ventana 33800): una ranura por parte, segun los 頭部裝備 / 身體裝備 /
# 腳部裝備 / 右手裝備 / 左手裝備 / 背部裝備 de la pieza
MODA = (('身體裝備', 'moda_cuerpo'), ('頭部裝備', 'moda_cabeza'), ('腳部裝備', 'moda_pies'), ('右手裝備', 'moda_der'),
        ('左手裝備', 'moda_izq'), ('背部裝備', 'moda_espalda'))


def ranura_moda(it):
    """La ranura de Fashion de una pieza 紙娃娃 (la primera parte que marca) o None."""
    import json
    d = it.get('datos')
    d = json.loads(d) if isinstance(d, str) else (d or {})
    return next((r for campo, r in MODA if d.get(campo) == '是'), None)
BASE_CLASE = {0: 0, 1: 1, 2: 2, 3: 3, 4: 4, 5: 1, 6: 1, 7: 2, 8: 2, 9: 3, 10: 3, 11: 4, 12: 4, 13: 13, 14: 13, 15: 13,
              16: 16, 17: 16, 18: 16}


CLASES_INICIALES = (1, 2, 3, 4, 13, 16)


def nuevo(c, nombre, genero, pelo, color_pelo, piel, clase=1):
    R = c.regla
    mapa = R('mapa_inicial')
    pts = c.punto(mapa, R('punto_inicial')) or [(100, 100)]
    import random
    x, y = random.choice(pts)            # una de las casillas del punto
    p = {'nombre': nombre, 'genero': 'g' if genero == 'g' else 'b', 'pelo': int(pelo or 0),
         'color_pelo': int(color_pelo or 0), 'piel': int(piel or 0), 'clase': int(clase), 'nivel': 1, 'exp': 0,
         'oro': R('oro_inicial'), 'mapa': mapa, 'x': x, 'y': y, 'hp': 1, 'mp': 1,
         'bolsa': [None] * R('ranuras_bolsa'), 'equipo': {}, 'quests': {}, 'ocultos': {}, 'revivir': None}
    import habilidades as _hab
    _hab.asegurar(c, p)                  # las 3 habilidades del principio
    d = derivados(c, p)
    p['hp'], p['mp'] = d['hp_max'], d['mp_max']
    return p


def asegurar(c, p):
    """Claves que los personajes viejos no tienen."""
    p.setdefault('bolsa', [None] * c.regla('ranuras_bolsa'))
    if len(p['bolsa']) < c.regla('ranuras_bolsa'):
        p['bolsa'] += [None] * (c.regla('ranuras_bolsa') - len(p['bolsa']))
    for k, v in (('equipo', {}), ('quests', {}), ('ocultos', {}), ('clase', 0), ('oro', 0), ('exp', 0)):
        p.setdefault(k, v)
    if p.get('mapa') == 1 and (p.get('x'), p.get('y')) == (101, 59):
        # los creados con el punto de inicio viejo (encima del NPC Portal): al de verdad
        import random
        p['x'], p['y'] = random.choice(c.punto(1, c.regla('punto_inicial')) or [(101, 76)])
    import habilidades as _hab
    return _hab.asegurar(c, p)


def equipo_stats(c, p):
    import durabilidad as _dur
    tot = {}
    for r, e in (p.get('equipo') or {}).items():
        it = c.item(e['item']) if e and e.get('item') else None
        if not it:
            continue
        if _dur.rota(c, e) and _dur._r(c, 'dur_rota_sin_stats'):     # (h) rota: no da nada
            continue
        for k, v in (it.get('stats') or {}).items():
            if k in ('durabilidad', 'carga'):
                continue
            tot[k] = tot.get(k, 0) + v
        if e.get('verdes'):                          # los atributos verdes (verdes.py, adv.xml)
            import verdes as _ver
            for k, v in _ver.bono(e).items():
                tot[k] = tot.get(k, 0) + v
        if e.get('gemas'):                           # las gemas engarzadas (gemas.py, jeweleffect.xml)
            import gemas as _gem
            for k, v in _gem.bono(c, e).items():
                tot[k] = tot.get(k, 0) + v
        if e.get('ref'):                             # el +N (refuerzo.py, formula del tooltip del cliente)
            import refuerzo as _ref
            for k, v in _ref.bono(c, e).items():
                tot[k] = tot.get(k, 0) + v
    import conjuntos as _set                        # los bonos de set (itemset.xml: objetos "Set effect:")
    for k, v in _set.stats(c, p).items():
        tot[k] = tot.get(k, 0) + v
    if (p.get('estrellas') or {}).get('astro'):     # los nucleos estelares del astrolabio (estrellas.py)
        import estrellas as _est
        for k, v in _est.bono(c, p).items():
            tot[k] = tot.get(k, 0) + v
    return tot


def derivados(c, p):
    if p.get('dota') and p['dota'].get('heroe'):
        import dota as _dota
        return _dota.derivados(c, p)          # transformado en heroe: sus stats, no los del personaje
    R = c.regla
    nv = int(p.get('nivel') or 1)
    base = BASE_CLASE.get(int(p.get('clase') or 0), 0)
    eq = equipo_stats(c, p)
    import habilidades as _hab           # (aca: habilidades importa este modulo)
    hb = _hab.mods(c, p)                 # pasivas aprendidas y buffs vigentes
    hp_max = int((R('hp_base') + R('hp_por_nivel') * (nv - 1)) * _contenido.CLASE_HP.get(base, 1)) + eq.get('hp', 0)
    mp_max = int((R('mp_base') + R('mp_por_nivel') * (nv - 1)) * _contenido.CLASE_MP.get(base, 1)) + eq.get('mp', 0)
    hp_max = int((hp_max + hb.get('hp_max', 0)) * (100 + hb.get('hp_max_pct', 0)) / 100)
    mp_max = int((mp_max + hb.get('mp_max', 0)) * (100 + hb.get('mp_max_pct', 0)) / 100)
    arma = (p.get('equipo') or {}).get('mano_der')
    it = c.item(arma['item']) if arma and arma.get('item') else None
    st = (it or {}).get('stats') or {}
    atk = R('atk_base') + R('atk_por_nivel') * (nv - 1) + eq.get('atk', 0) + hb.get('atk', 0)
    vel_atk = st.get('vel_atk') or 0
    intervalo = max(500, vel_atk * 12) if vel_atk else R('ataque_base_ms')
    intervalo = max(400, int(intervalo * 100 / (100 + hb.get('vel_atk_pct', 0) + eq.get('vel_atk_pct', 0))))
    rango = max(1, min(15, st.get('rango') or 1))
    vel = (R('vel_puntos_jugador') + eq.get('vel_mov', 0)) * R('vel_casillas_por_punto')
    vel *= (100 + hb.get('vel_pct', 0) * R('hab_vel_por_punto_pct')) / 100
    vel *= (100 + eq.get('vel_pct', 0)) / 100           # 移動速度 de los verdes: en % (724 / 725)
    return {
        'hp_max': max(1, hp_max), 'mp_max': max(0, mp_max), 'atk': atk, 'atk_var': eq.get('atk_var', 0) + 2,
        'matk': eq.get('matk', 0) + nv * 2 + hb.get('matk', 0),
        'def': eq.get('def', 0) + R('def_por_nivel') * nv + hb.get('def', 0),
        'mdef': eq.get('mdef', 0) + nv + hb.get('mdef', 0),
        'precision': R('precision_base') + R('precision_por_nivel') * nv + eq.get('precision', 0) + hb.get('precision', 0),
        'bloqueo': eq.get('bloqueo', 0) + eq.get('agilidad', 0) + hb.get('bloqueo', 0), 'critico': 2 + eq.get('critico', 0) + hb.get('critico', 0),
        'intervalo_ms': intervalo, 'rango': rango, 'vel': vel,
        # resistencias elementales (stats res_* de los items) y ataque elemental de los buffs
        **{f'res_{e}': eq.get(f'res_{e}', 0) + hb.get(f'res_{e}', 0) for e in ('fuego', 'rayo', 'hielo', 'corrosion')},
        **{f'el_{e}': hb.get(f'el_{e}', 0) + eq.get(f'el_{e}', 0) for e in ('fuego', 'rayo', 'hielo', 'corrosion')},
        **{k: hb.get(k, 0) for k in ('dano_fis_pct', 'dano_mag_pct', 'red_fis_pct', 'red_mag_pct')},
        'directo': eq.get('directo', 0) + hb.get('directo', 0),     # 直接傷害 de las gemas, los verdes y los buffs: fijo
        'verde_pct': eq.get('verde_pct', 0) + hb.get('verde_pct', 0),   # 綠字率: sube la chance de verdes en lo que suelta
        'lamparas': R('lamparas_base') + int(p.get('lamparas_extra') or 0),
        # 經驗加倍 / 技能經驗加倍 / 掉寶加倍 de las gemas: +N % ("Gain experience points +1%")
        'x_exp': hb.get('x_exp', 1) * (100 + eq.get('exp_pct', 0)) / 100,
        'x_exp_hab': hb.get('x_exp_hab', 1) * (100 + eq.get('exp_hab_pct', 0)) / 100,
        'x_botin': hb.get('x_botin', 1) * (100 + eq.get('botin_pct', 0)) / 100,
        'bp_max': (R('bp_base') + hb.get('bp_max', 0) if base in (5, 16, 17, 18) or int(p.get('clase') or 0) == 5 else 0),
    }


def puede_equipar(c, p, it):
    """None si puede; si no, el motivo."""
    if not it or not it.get('ranura') or (it['ranura'] == 'fashion' and not ranura_moda(it)):
        return 'That item cannot be equipped.'
    if int(it.get('nivel_req') or 0) > int(p.get('nivel') or 1):
        return f"Level {it['nivel_req']} required."
    import json as _json
    d = it.get('datos')
    d = _json.loads(d) if isinstance(d, str) else (d or {})
    if d.get('限定結婚') == '是' and not p.get('pareja'):
        return c.s(3050, defecto='Only available for marriage')     # los anillos 4996 / 4997 (flag 0x100000)
    clases = it.get('clases') or []
    if clases:
        k = int(p.get('clase') or 0)
        if k not in clases and BASE_CLASE.get(k, k) not in clases:
            nombres = {x['id']: x['nombre'] for x in c.clases()}
            return 'Only for: ' + ', '.join(nombres.get(x, str(x)) for x in clases)
    g = it.get('genero') or ''
    if '男' in g and p.get('genero') != 'b' or '女' in g and p.get('genero') != 'g':
        return 'That item is for the other gender.'
    return None


def ganar_exp(c, p, n):
    """Suma experiencia y sube de nivel. Devuelve cuantos niveles subio."""
    p['exp'] = int(p.get('exp', 0)) + int(n)
    subio = 0
    while p['nivel'] < c.regla('nivel_max') and p['exp'] >= c.exp_nivel(p['nivel'] + 1):
        p['nivel'] += 1
        subio += 1
    if subio:
        import habilidades as _hab
        _hab.al_subir_nivel(c, p, subio)
    return subio


ARMA_CAT = {'劍', '匕首', '斧', '錘', '槍', '杖', '弓箭', '彈弓', '拳套', '大劍', '大斧', '大鎚', '法器'}
ARMADURA_R = ('cabeza', 'cuerpo', 'manos', 'pies', 'espalda')


def _ficha_extra(c, p):
    """Lo demas de la ventana 33800: Agility, Stamina / Soul (體質 / 心靈) y Offense / Guard (33834 / 33832). Offense y Guard
    los manda el servidor original (S->C, +0xd75 / +0xd79); el cliente solo dice "Total weapon level (x2 for two-handed
    weapons)" y "Total armor level": (h) la suma de los 物品等級 de las armas puestas (x2 las de dos manos) y de las piezas
    de cabeza, cuerpo, manos, pies y espalda."""
    eq = equipo_stats(c, p)
    of = gu = 0
    for r, e in (p.get('equipo') or {}).items():
        it = c.item(e['item']) if e and e.get('item') else None
        if not it:
            continue
        nv = int(it.get('nivel') or 0)
        if r in ('mano_der', 'mano_izq') and (it.get('categoria') or '') in ARMA_CAT:
            of += nv * (2 if it.get('dos_manos') else 1)
        elif r in ARMADURA_R:
            gu += nv
    return {'agilidad': eq.get('agilidad', 0), 'res_cuerpo': eq.get('res_cuerpo', 0), 'res_mente': eq.get('res_mente', 0),
            'ofensa': of, 'guardia': gu}


def ficha(c, p, d=None):
    d = d or derivados(c, p)
    nombres = {x['id']: x['nombre'] for x in c.clases()}
    return {'nombre': p['nombre'], 'clase': p.get('clase', 0), 'clase_nombre': nombres.get(p.get('clase', 0), ''),
            'nivel': p['nivel'], 'exp': p['exp'], 'exp_nivel': c.exp_nivel(p['nivel']),
            'exp_sig': c.exp_nivel(p['nivel'] + 1), 'oro': p['oro'],
            'stats': {k: d[k] for k in ('hp_max', 'mp_max', 'atk', 'atk_var', 'matk', 'def', 'mdef', 'precision',
                                        'bloqueo', 'critico', 'rango', 'res_fuego', 'res_rayo', 'res_hielo', 'res_corrosion')},
            **_ficha_extra(c, p),
            'intervalo_ms': d['intervalo_ms']}
