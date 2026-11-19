"""Usar un objeto de la mochila (el clic sobre la casilla; en el original, el boton derecho).

Lo decide item.xml: 物品類別 (la categoria), 使用公式 (un numero que interpreta el codigo del cliente y del
servidor; cada caso abajo dice de donde se saco lo que hace), 使用目標 (a quien: 怪物 / 玩家 / 地板 / 道具 /
目標寵物 / 技能), 常駐法術 (el hechizo que lanza), 動態資料1 / 2 (sus parametros), 使用不扣 (no se gasta),
等級限制, 職業限制 y 地圖限制 .. 地圖限制上限.

  categoria / formula                     que hace
  ranura de equipo                         se equipa (items.equipar)
  卷軸                                     ensena la habilidad de 動態資料1
  紅包 / 禮物 / 扭蛋, 使用公式 26           abre la caja: la tabla de drop.xml de 動態資料1 (items.abrir_caja)
  計時道具                                 動態資料1 > 0: el buff de ese hechizo por 動態資料2 segundos (las tarjetas
                                           de 3x de Prophetic Style); < 0: la caja -動態資料1 (h)
  道具格鑰匙                               +1 casilla de mochila (動態資料1 0 = mochila; 動態資料2 = el tramo:
                                           0 hasta 50, 1 de 51 a 75, 2 de 76 a 100); 1 = el deposito; 2 = un
                                           tramo de 25 de Dress up 2 (PD 2)
  sin formula / 27 con 常駐法術            pociones (hp / mp) o el hechizo, lanzado como habilidad
                                           (Jugador.usar_hechizo: 公式 16 teletransporta)
  49                                       cristal con cargas: 動態資料1 usos del 常駐法術 ("500 Times Mega Potion")
  10                                       revivir donde se murio (動態資料1 = % de vida, 動態資料2 = el buff que deja;
                                           si ese buff esta puesto y es oculto -el de 24 h de Phoenix Feathers- no se
                                           puede)
  8 / 9                                    Marker Stone guarda la posicion (solo 主城 y 通道) / Mark Teleport Scroll va
  19                                       Skill Orb: +1 punto de habilidad, uno cada 10 niveles
  30                                       Reset Crystal: reinicia las pasivas; con 使用目標 技能, baja una
  46                                       peluqueria: 動態資料1 1 peinado, 2 color de pelo, 3 piel (ventana para elegir)
  表情卡                                   suma el emote 12 + 動態資料1 (emotes.py)
  SP 最大值 + 永久性效果                   +1 lampara de SP para siempre (SP Energy Expansion Scroll)
Lo que pide sistemas que el juego todavia no tiene (mascotas, recetas, gemas y mejoras de equipo, banco, heroes,
torres) lo dice en vez de "no pasa nada".
"""
import time

import character as _pj
import habilidades as _hab
import items as _items
import banco as _banco
import fabricar as _fabricar
import emotes as _emotes

SI = '是'
_n = _items._n


def _gastar(p, k, x, it):
    if not it.get('consumible'):
        return
    x['cant'] -= 1
    if x['cant'] <= 0:
        p['bolsa'][k] = None


_MASCOTA_F = ('3', '4', '5', '6', '28', '29', '33', '49')


def _sin_sistema(it, d):
    """El mensaje para lo que necesita un sistema que no hay, o None."""
    cat, obj, f = it.get('categoria') or '', d.get('使用目標') or '', d.get('使用公式') or ''
    if f == '50':
        return 'Click the main pet (its item in your backpack) to pick the fused secondary pet to evolve.'
    if ((f in _MASCOTA_F or f == '18') and obj == '目標寵物') or (f == '5' and obj == '道具') or f in ('51', '52') \
            or cat == '幻獸培養皿':
        return None                                  # los objetos de mascota que hay (mascotas.py, mascotas_avanzado.py)
    if cat in ('寵物奧義', '幻獸培養皿', '經驗寶石') or obj == '目標寵物':
        return 'That pet item is not available yet.'
    if f == '21':
        return 'Click the equipment to repair.'
    if f == '41':
        return 'Click the Diamond you want to engrave.'          # Oath Carving Knife (amor.grabar)                # Mender: cursor sobre el equipo (durabilidad.mender)
    if cat == '重鑄道具' or f == '22':
        return 'Click the equipment.'                          # (recast, modo 28 / quitar un verde, modo 32)
    if cat == '寶石' or f == '39':
        return 'Click the equipment.'                          # (cursor de gema, modo 12 / quitar gema, modo 35)
    if cat == '強化道具' and f != '37':
        return 'Click the equipment you want to enhance.'      # (el cliente pasa al cursor de refuerzo, modo 14)
    if cat in ('寶石', '強化道具', '重鑄道具', '武器精靈') or obj == '道具':
        return 'Equipment enhancement is not available yet.'
    if cat == 'DOTA道具' or f == '35':
        return 'That item belongs to a game mode that is not available yet.'
    if f in ('11', '41', '45', '47', '36'):
        return 'That item is not available yet.'
    return None


def usar(s, m):
    """c2s 'usar': {k: casilla, tgt?: entidad, x?, y?, grupo?: habilidad (使用目標 技能)}."""
    p, c, j = s.p, s.c, s.j
    k = int(m.get('k', -1))
    if m.get('cont') in ('pd', 'pd2'):              # en PD / PD 2 solo hay ropa: usar = ponersela
        return s.c_equipar({'k': k, 'cont': m['cont']})
    if not (0 <= k < len(p['bolsa'])) or not p['bolsa'][k]:
        return
    x = p['bolsa'][k]
    it = c.item(x['item'])
    if not it:
        return
    d = _items.datos(it)
    f = d.get('使用公式') or ''
    if j.muerto and f != '10':
        return
    if it.get('ranura'):
        return s.c_equipar({'k': k})
    if (it.get('categoria') or '') in ('強化繼承書', '強化繼承輔助道具'):
        # (h) la ventana 71830 la abre el "Strengthen inheritance merchants" (npc 8829, accion 131), que este cliente
        # no pone en ningun mapa: aca la abre tambien la carta (o el auxiliar)
        return s.mandar({'t': 'herencia', 'abrir': True, 'k': k if it.get('categoria') == '強化繼承書' else None})
    if not it.get('usable'):
        return s.aviso('That item cannot be used.', 'malo')
    if f == '10' and not j.muerto:
        return s.aviso('Use it when your character has fallen.', 'malo')
    if int(it.get('nivel_req') or 0) > p['nivel']:
        return s.aviso(f"Level {it['nivel_req']} required.", 'malo')
    clases = it.get('clases') or []
    if clases:
        kl = int(p.get('clase') or 0)
        if kl not in clases and _pj.BASE_CLASE.get(kl, kl) not in clases:
            return s.aviso('Your class cannot use that item.', 'malo')
    lo, hi = _n(d.get('地圖限制')), _n(d.get('地圖限制上限'))
    if lo and not (lo <= j.mapa.id <= max(lo, hi)):
        return s.aviso('That item cannot be used on this map.', 'malo')
    cat = it.get('categoria') or ''
    import mascotas as _ms
    if _ms.es_buff_mascotas(c, it, d):              # pociones / tarjetas para todas las mascotas (mall)
        ok, msg = _ms.usar_buff(s, it, d)
        if ok:
            _gastar(p, k, x, it)
            s.mandar(_items.vista(c, p))
        return s.aviso(msg, 'sistema' if ok else 'malo')
    if f == '48':                                    # carta de heroe del DotA (動態資料1 heroe, 動態資料2 segundos)
        import dota as _dota
        if _dota.usar_carta(s, _n(d.get('動態資料1')), _n(d.get('動態資料2'))):
            _gastar(p, k, x, it)
            s.mandar(_items.vista(c, p))
        return
    msg = _sin_sistema(it, d)
    if msg:
        return s.aviso(msg, 'malo')
    if cat == '改名道具':                            # Angel Name Change Book: el cliente pide el nombre nuevo
        return s.mandar({'t': 'renombrar', 'k': k})
    if cat == '配方':                                # aprender la receta (動態資料1 = id de make.xml)
        ok, msg = _fabricar.aprender(s, _n(d.get('動態資料1')))
        if ok:
            x['cant'] -= 1
            if x['cant'] <= 0:
                p['bolsa'][k] = None
            s.mandar(_items.vista(c, p))
        return s.aviso(msg, 'sistema' if ok else 'malo')
    import mascotas_avanzado as _mav
    if cat == '寵物' and (x.get('m') or {}).get('renac_en'):     # en reencarnacion: abre 68102 (CreatePetTenseiWnd)
        return s.mandar(_mav.vista_renacer(s, k))
    if cat == '幻獸培養皿' and not f:                 # el huevo de bestia fantasma: abre 61646
        return s.mandar(_mav.vista_crianza(s, k))
    if f == '51':                                    # lagrimas: acortan la conversion
        ok, msg = _mav.lagrimas(s, d)
        if ok:
            _gastar(p, k, x, it)
            s.mandar(_items.vista(c, p))
        return s.aviso(msg, 'sistema' if ok else 'malo')
    if f == '52':
        return s.aviso('Put it in the reincarnation window (right click the pet being reincarnated).', 'malo')
    if f == '18' and d.get('使用目標') == '目標寵物':  # jalea de reencarnacion o secreto (寵物奧義)
        import mascotas as _ms
        y = _ms._objetivo(s, m.get('mascota'), f)
        if y is None:
            return s.aviso(c.s(2379) if not _ms.afuera(s) else 'Choose the pet first (click its portrait).', 'malo')
        ok, msg = (_mav.aprender_secreto(s, y, d) if cat == '寵物奧義' else _mav.jalea(s, y, it, d))
        if ok:
            _gastar(p, k, x, it)
            s.mandar(_items.vista(c, p))
            _ms.mandar(s)
        return s.aviso(msg, 'sistema' if ok else 'malo')
    if cat == '寵物':                                # (h) clic en la mascota: la saca a la primera casilla libre o la retira
        import mascotas as _ms
        m = _ms.datos(c, x)
        if m['uid'] in _ms.afuera(s):
            return _ms.retirar(s, m['uid'])
        libres = [q for q in (7, 11, 13, 17, 6, 8, 16, 18) if not any(getattr(e, 'pos', None) == q for e in _ms.afuera(s).values())]
        return _ms.sacar(s, k, libres[0] if libres else 6)
    if m.get('para') in ('pj', 'hab') and (f == '28' or x.get('gexp')):    # 58800: la EXP al personaje / a las habilidades
        return _exp_propia(s, k, x, it, d, f, m['para'])
    if (f in _MASCOTA_F and d.get('使用目標') == '目標寵物') or (f == '5' and d.get('使用目標') == '道具'):
        import mascotas as _ms
        ok, msg = _ms.usar_en(s, m.get('mascota'), it, d, f, x)
        if ok and f != '49':                         # 49: las cargas las cuenta mascotas.cristal
            x['cant'] -= 1
            if x['cant'] <= 0:
                p['bolsa'][k] = None
            s.mandar(_items.vista(c, p))
        return s.aviso(msg, 'sistema' if ok else 'malo') if msg else None
    if cat == '陣行' and _n(d.get('動態資料1')):     # formacion de mascotas (pet_array.xml): se aprende
        import formaciones as _form
        ok, msg = _form.aprender(s, _n(d.get('動態資料1')))
        if ok:
            _gastar(p, k, x, it)
            s.mandar(_items.vista(c, p))
        return s.aviso(msg, 'sistema' if ok else 'malo')
    if cat == '表情卡':                              # suma el emote 12+動態資料1 (920 / 921, S->C 93)
        ok, msg = _emotes.aprender(c, p, _n(d.get('動態資料1')))
        if ok:
            x['cant'] -= 1
            if x['cant'] <= 0:
                p['bolsa'][k] = None
            s.mandar(_items.vista(c, p))
            s.mandar(_emotes.vista(c, p))
        return s.aviso(msg, 'sistema' if ok else 'malo')
    if cat == '卷軸':
        return _libro(s, k, x, it, d)
    if cat in ('紅包', '禮物', '扭蛋') or f == '26':
        return _caja(s, k, x, it, _n(d.get('動態資料1')))
    if cat == '計時道具':
        d1, d2 = _n(d.get('動態資料1')), _n(d.get('動態資料2'))
        if d1 < 0:
            return _caja(s, k, x, it, -d1)
        return _buff(s, k, x, it, d1, d2)
    if cat == '道具格鑰匙':
        return _llave(s, k, x, it, d)
    if f == '10':
        return _revivir(s, k, x, it, d)
    if f == '40':
        return _pastel(s, k, x, it, d, m)
    if f == '42':
        return _tarjeta_felicidad(s, k, x, it, d)
    if f in ('8', '9'):
        return _marca(s, k, x, it, f)
    if f == '19' and _n(d.get('動態資料1')) == 0:
        return _gremio_item(s, k, x, it, 'orbe')     # Research And Development Orb (gremio_skills.orbe)
    if f == '19':
        return _orbe(s, k, x, it)
    if f == '20':
        if _n(d.get('動態資料1')) == 1:
            return _gremio_item(s, k, x, it, 'reset')    # Reset Crystal
        return s.mandar({'t': 'gremio_bajar', 'k': k})   # Wash Some Crystals: se elige la habilidad en la ventana
    if f == '24' and _n(d.get('動態資料1')) == 3:          # Guild secrets: Level N Slot (gremio_skills.mist_abrir)
        import gremio_skills as _gsk
        return _gsk.mist_abrir(s, k, x, _n(d.get('動態資料2')))
    if f == '24':
        return s.aviso('The Mysteries slots are already open.', 'sistema')
    if f == '25' and _n(d.get('動態資料1')) == 2:          # Remove Crystal del gremio: se elige la casilla en la ventana
        return s.mandar({'t': 'gremio_mist_quitar', 'k': k})
    if f in ('25', '53'):
        return s.aviso('You can already change the skills in those slots freely.', 'sistema')
    if f == '30':
        return _reiniciar(s, k, x, it, d, m.get('grupo'))
    if f == '46':
        return _peluqueria(s, k, x, it, d, m)
    if f == '44':
        return _bonus(s, k, x, it, d)
    if _n(d.get('SP')) and d.get('SP定義') == '最大值' and d.get('永久性效果') == SI:
        return _lampara(s, k, x, it)
    if f == '49':
        return _cristal(s, k, x, it, m)
    if it.get('magia'):
        if _n((c.hechizo_datos(it['magia']) or {}).get('公式')) == 18:
            import amor as _amor                     # Love Call: que se pueda antes de gastar el MP
            err = _amor.puede_llamar(s)
            if err:
                return s.aviso(err, 'malo')
        return _hechizo(s, k, x, it, d, m)
    if _n(d.get('特效編號')) and d.get('使用目標') in ('玩家', '地板'):
        # los tubos de amor (Big Love Tube, 特效編號 21): solo el efecto, sobre el jugador elegido
        t = j.mapa.ents.get(int(m.get('tgt') or 0)) if m.get('tgt') else None
        t = t if t is not None and getattr(t, 'tipo', '') == 'jugador' else j
        j.mapa.difundir({'t': 'efecto', 'id': t.id, 'src': j.id, 'efecto': f"effect{_n(d.get('特效編號')):03d}"})
        _gastar(p, k, x, it)
        return s.mandar(_items.vista(c, p))
    if it['id'] == 850:
        return s.aviso(f"You already have the maximum number of character slots ({c.regla('personajes_max')}).", 'sistema')
    if it['id'] in (876,):
        return s.aviso('Broadcasting is not available yet.', 'malo')
    return s.aviso('Nothing happens.', 'malo')


# ---------------------------------------------------------------- los casos
def _libro(s, k, x, it, d):
    hz = _n(d.get('動態資料1'))
    ok, texto = _hab.aprender_libro(s.c, s.p, hz) if hz else (False, 'Nothing happens.')
    s.aviso(texto, 'sistema' if ok else 'malo')
    if ok:
        _gastar(s.p, k, x, it)
        s.mandar(_items.vista(s.c, s.p))
        s.habilidad_cambio()


def _caja(s, k, x, it, drop):
    p, c = s.p, s.c
    caja = _items.contenido_caja(c, drop)
    if not caja:
        return s.aviso('The contents of this box are not in the data of this client.', 'malo')
    # que entre todo antes de abrir (h: el original avisa que la mochila esta llena)
    libres = sum(1 for b in p['bolsa'] if b is None)
    if libres < (len(caja['items']) if caja['todo'] else caja['tiradas'][1]):
        return s.aviso('Your backpack is full.', 'malo')
    sale = _items.abrir_caja(c, drop) or []
    _gastar(p, k, x, it)
    if not sale:
        s.aviso(f"{it['nombre']}: nothing inside this time.", 'sistema')
    for item, cant in sale:
        if _items.agregar(c, p, item, cant) < cant:
            s._avisar_item(item, cant)
        else:
            s.aviso('Your backpack is full.', 'malo')
    s.mandar(_items.vista(c, p))


def _bonus(s, k, x, it, d):
    """使用公式 44 con 動態資料1 = 2: puntos de bonus del mall (動態資料2: "1 Bonus Point" 18600 = 1,
    "15 Points Gift Box" 24286 = 15: "After use, you can get 15 mall bonus points"). String 3207 / 3208."""
    if _n(d.get('動態資料1')) != 2:
        return s.aviso('That item is not available yet.', 'malo')
    n = max(1, _n(d.get('動態資料2')))
    if s.mundo.partidas.sumar_bonus(s.usuario, n) is None:
        return s.aviso(s.c.s(3208, defecto='Could not add the bonus points.'), 'malo')
    x['cant'] -= 1
    if x['cant'] <= 0:
        s.p['bolsa'][k] = None
    s.aviso(s.c.s(3207, f'{n:,}', defecto='Received %s bonus points.'), 'sistema')
    s.mandar(_items.vista(s.c, s.p))
    s.mandar(s._mall_saldos())
    s.guardar()


def _buff(s, k, x, it, hz, seg):
    c, p, j = s.c, s.p, s.j
    d = c.hechizo_datos(hz) if hz else None
    if not d:
        return s.aviso('Nothing happens.', 'malo')
    b = _hab.poner_buff(c, p, hz, d)
    if seg > 0:
        b['hasta'] = time.time() + seg
    _gastar(p, k, x, it)
    j.recalcular()
    j.yo()
    j._mandar_buffs()
    h = c.hechizo(hz) or {}
    j.mapa.difundir({'t': 'efecto', 'id': j.id, 'src': j.id, 'efecto': h.get('efecto') or 0, 'hz': hz})
    s.aviso(f"{h.get('nombre') or it['nombre']}: {seg // 60 if seg >= 60 else seg} {'min' if seg >= 60 else 's'}.", 'sistema')
    s.mandar(_items.vista(c, p))


TRAMOS_BOLSA = {0: (0, 50), 1: (50, 75), 2: (75, 100)}


def _llave(s, k, x, it, d):
    p, c = s.p, s.c
    if _n(d.get('動態資料1')) == 1:                 # Bank Expansion / Warehouse Expander: el deposito (banco.py)
        ok, msg = _banco.llave(p, _n(d.get('動態資料2')))
        if not ok:
            return s.aviso(msg, 'malo')
        _gastar(p, k, x, it)
        s.aviso(msg, 'sistema')
        s.mandar(_items.vista(c, p))
        if getattr(s, 'banco_abierto', False):
            s.mandar(_banco.vista(c, p))
        return
    if _n(d.get('動態資料1')) == 2:                 # PD Expansion: un tramo de Dress up 2 (items.llave_pd2)
        ok, msg = _items.llave_pd2(p, _n(d.get('動態資料2')))
        if not ok:
            return s.aviso(msg, 'malo')
        _gastar(p, k, x, it)
        s.aviso(msg, 'sistema')
        return s.mandar(_items.vista(c, p))
    if _n(d.get('動態資料1')) != 0:
        return s.aviso('That key does nothing.', 'malo')
    desde, hasta = TRAMOS_BOLSA.get(_n(d.get('動態資料2')), (0, 50))
    n = len(p['bolsa'])
    if n >= min(hasta, c.regla('ranuras_bolsa_max')):
        return s.aviso(f'Your backpack already has {n} slots: this key goes up to {hasta}.', 'malo')
    if n < desde:
        return s.aviso(f'This key works from {desde + 1} slots on (you have {n}).', 'malo')
    _gastar(p, k, x, it)
    p['bolsa'].append(None)
    s.aviso(f'Your backpack now has {n + 1} slots.', 'sistema')
    s.mandar(_items.vista(c, p))


def _revivir(s, k, x, it, d):
    c, p, j = s.c, s.p, s.j
    marca = _n(d.get('動態資料2'))
    dm = c.hechizo_datos(marca) if marca else None
    ahora = time.time()
    if dm and dm.get('隱藏狀態') == SI and any(b.get('hz') == marca and b.get('hasta', 0) > ahora
                                              for b in p.get('buffs') or []):
        return s.aviso(f"{it['nombre']} can only be used once within 24 hours.", 'malo')
    _gastar(p, k, x, it)
    s.revivir_aqui(_n(d.get('動態資料1'), 100), (marca, it.get('magia')))
    s.j.mapa.difundir({'t': 'efecto', 'id': s.j.id, 'src': s.j.id, 'efecto': f"effect{_n(d.get('特效編號')):03d}"})
    s.mandar(_items.vista(c, p))


def _marca(s, k, x, it, f):
    c, p, j = s.c, s.p, s.j
    if f == '8':
        tipo = (c.mapa(j.mapa.id) or {}).get('tipo') or ''
        if tipo not in ('主城', '通道') or j.mapa.etapa:
            return s.aviso('The Marker Stone can only be used in the main cities and on the roads.', 'malo')
        p['marca'] = {'mapa': j.mapa.id, 'x': round(j.x), 'y': round(j.y)}
        _gastar(p, k, x, it)
        s.aviso(f"Position recorded: {(c.mapa(j.mapa.id) or {}).get('nombre', '')} ({round(j.x)}, {round(j.y)}).", 'sistema')
    else:
        mk = p.get('marca')
        if not mk:
            return s.aviso('Record a position with a Marker Stone first.', 'malo')
        _gastar(p, k, x, it)
        s.mandar(_items.vista(c, p))
        return s.entrar_mapa(mk['mapa'], mk['x'], mk['y'])
    s.mandar(_items.vista(c, p))


def _gremio_item(s, k, x, it, que):
    import gremio_skills as _gsk
    if (_gsk.orbe(s) if que == 'orbe' else _gsk.reset(s)):
        _gastar(s.p, k, x, it)
        s.mandar(_items.vista(s.c, s.p))


def _orbe(s, k, x, it):
    p = s.p
    dec = int(p['nivel']) // 10
    usados = p.setdefault('orbes', [])
    if dec < 1 or dec in usados:
        return s.aviso('You can use a Skill Orb once every 10 levels.', 'malo')
    usados.append(dec)
    p['pts_hab'] = int(p.get('pts_hab') or 0) + 1
    _gastar(p, k, x, it)
    s.aviso('You gain 1 skill point.', 'sistema')
    s.mandar(_items.vista(s.c, p))
    s.habilidad_cambio()


def _reiniciar(s, k, x, it, d, grupo):
    c, p = s.c, s.p
    if d.get('使用目標') == '技能':
        if grupo is None:
            # el cliente elige la pasiva en la ventana de habilidades y vuelve a mandar 'usar' con el grupo
            return s.mandar({'t': 'elegir_habilidad', 'k': k, 'tipo': 'pasiva',
                             'texto': 'Choose the passive skill to lower.'})
        ok, texto = _hab.bajar_pasiva(c, p, int(grupo))
    else:
        ok, texto = _hab.reiniciar_pasivas(c, p)
    s.aviso(texto, 'sistema' if ok else 'malo')
    if ok:
        _gastar(p, k, x, it)
        s.j.recalcular()
        s.j.yo()
        s.mandar(_items.vista(c, p))
        s.habilidad_cambio()


def _peluqueria(s, k, x, it, d, m):
    c, p = s.c, s.p
    tipo = _n(d.get('動態資料1'))
    campo = {1: 'pelo', 2: 'color_pelo', 3: 'piel'}.get(tipo)
    if not campo:
        return s.aviso('Nothing happens.', 'malo')
    if m.get('valor') is None:
        return s.mandar({'t': 'peluqueria', 'k': k, 'campo': campo, 'actual': int(p.get(campo) or 0),
                           'genero': p.get('genero', 'b')})
    v = int(m['valor'])
    import doll as _doll
    cd = _doll.chardef(s.mundo.A)
    tope = {'pelo': len(cd['pelo'][p.get('genero', 'b')]), 'color_pelo': len(cd['color_pelo']), 'piel': len(cd['piel'])}[campo]
    if not (0 <= v < tope):
        return
    p[campo] = v
    _gastar(p, k, x, it)
    s.actualizar_apariencia()
    s.mandar(_items.vista(c, p))
    s.aviso('Your new look is ready.', 'sistema')


def _lampara(s, k, x, it):
    p = s.p
    if int(p.get('lamparas_extra') or 0) >= s.c.regla('lamparas_extra_max'):
        return s.aviso('Your SP energy bar is already at its limit.', 'malo')
    p['lamparas_extra'] = int(p.get('lamparas_extra') or 0) + 1
    _gastar(p, k, x, it)
    s.j.recalcular()
    s.j.yo()
    s.aviso('The upper limit of your SP energy bar increases by one space.', 'sistema')
    s.mandar(_items.vista(s.c, p))


def _exp_propia(s, k, x, it, d, f, para):
    """La gema llena (EXP en el objeto, 2278) o la esencia (使用公式 28: d2 % de la EXP del nivel d1) sobre uno mismo:
    58800 "Role" (C->S 0x2F [59][1000 + slot]) o "Skill" (2000 + slot). El 常駐法術 (4960-4969, 同類無法使用) queda puesto
    mientras se "digiere" y no deja tomar otra (h: la EXP se da entera al usarla)."""
    import mascotas as _ms
    import habilidades as _hab
    c, p = s.c, s.p
    hz = _n(d.get('常駐法術'))
    if hz and _ms.digiriendo(c, p, hz):
        return s.aviso('You are still digesting experience.', 'malo')
    exp = int(x.get('gexp') or 0) if f != '28' else _ms.exp_esencia(c, d, 'pj')
    if exp <= 0:
        return s.aviso(c.s(946), 'malo')
    if hz and c.hechizo_datos(hz):
        _hab.poner_buff(c, p, hz, c.hechizo_datos(hz))
        s.j.yo()
    x['cant'] -= 1
    if x['cant'] <= 0:
        p['bolsa'][k] = None
    if para == 'pj':
        s.dar_exp(exp)
    else:
        _hab.ganar_exp(c, p, exp)
        s.aviso(f'Gained {exp:,} skill experience.', 'sistema')
    s.mandar(_items.vista(c, p))


def _cristal(s, k, x, it, m):
    p, c, j = s.p, s.c, s.j
    ef = _items.efecto_uso(c, it)
    if not ef:
        return s.aviso('Nothing happens.', 'malo')
    clave = ('item', _n((c.hechizo_datos(ef['hz']) or {}).get('高權位')) or -ef['hz'])
    ahora = time.monotonic()
    if ahora < j.cds.get(clave, 0):
        return
    if x.get('cargas') is None:
        x['cargas'] = _items.cargas_de(it)
    hp, mp = _cura(j, ef)          # (h) con la vida llena igual se usa, como antes (y como la pocion)
    j.cds[clave] = ahora + max(c.regla('hab_cd_min_ms'), _n((c.hechizo_datos(ef['hz']) or {}).get('後置時間'))) / 1000
    x['cargas'] -= 1
    if x['cargas'] <= 0:
        p['bolsa'][k] = None
    j.curar(hp=hp, mp=mp, efecto=ef.get('efecto'), item=True)
    s.mandar(_items.vista(c, p))


def _cura(j, ef):
    hp, mp = ef.get('hp', 0), ef.get('mp', 0)
    if ef.get('hp_pct'):
        hp = j.d['hp_max'] * hp // 100
    if ef.get('mp_pct'):
        mp = j.d['mp_max'] * mp // 100
    hp = min(hp, j.d['hp_max'] - j.p['hp'])
    mp = min(mp, j.d['mp_max'] - j.p['mp'])
    return max(0, hp), max(0, mp)


def _hechizo(s, k, x, it, d, m):
    p, c, j = s.p, s.c, s.j
    ef = _items.efecto_uso(c, it)
    if ef and d.get('使用公式') in ('', None):
        # una pocion: cura al toque; las del mismo 高權位 comparten el enfriamiento (後置時間)
        hd = c.hechizo_datos(ef['hz']) or {}
        clave = ('item', _n(hd.get('高權位')) or -ef['hz'])
        ahora = time.monotonic()
        if ahora < j.cds.get(clave, 0):
            return
        hp, mp = _cura(j, ef)      # (h) con la vida llena igual se gasta
        j.cds[clave] = ahora + max(c.regla('hab_cd_min_ms'), _n(hd.get('後置時間'))) / 1000
        _gastar(p, k, x, it)
        j.curar(hp=hp, mp=mp, efecto=ef.get('efecto'), item=True)
        return s.mandar(_items.vista(c, p))
    err = j.usar_hechizo(it['magia'], m.get('tgt'), m.get('x'), m.get('y'))
    if err:
        return s.aviso(err, 'malo')
    _gastar(p, k, x, it)
    s.mandar(_items.vista(c, p))


def _pastel(s, k, x, it, d, m):
    """使用公式 40 (Strawberry Cake): "the favorability towards the other party increases by 60 points" (動態資料1), sobre
    un amante del diario (使用目標 玩家), con el efecto del 常駐法術; "cannot be used on the same player again within two
    seconds"."""
    import amor as _amor
    c, p, j = s.c, s.p, s.j
    t = j.mapa.ents.get(int(m.get('tgt') or 0)) if m.get('tgt') else None
    if t is None or getattr(t, 'tipo', '') != 'jugador' or t is j:
        return s.aviso('Use it on the player you want to express your love for (click them first).', 'malo')
    otro = t.sesion
    if not _amor.entrada(p, otro.p['id']):
        return s.aviso(f"{t.nombre} is not in your love diary.", 'malo')
    ult = getattr(s, '_pastel', {})
    if time.time() - ult.get(otro.p['id'], 0) < 2:
        return
    ult[otro.p['id']] = time.time()
    s._pastel = ult
    n = _n(d.get('動態資料1')) or 60
    for a, b in ((s, otro), (otro, s)):        # (h) no cuenta para el tope del dia
        e = _amor.entrada(a.p, b.p['id'])
        if e:
            e['pts'] = int(e.get('pts') or 0) + n
            _amor.mandar(a)
    h = c.hechizo(_n(d.get('常駐法術'))) or {}
    j.mapa.difundir({'t': 'efecto', 'id': t.id, 'src': j.id, 'efecto': h.get('efecto') or 0, 'hz': _n(d.get('常駐法術'))})
    _gastar(p, k, x, it)
    s.mandar(_items.vista(c, p))
    s.aviso(f"{t.nombre}: +{n} love.", 'sistema')
    otro.aviso(f"{p['nombre']} gave you a {it['nombre']}: +{n} love.", 'sistema')


def _tarjeta_felicidad(s, k, x, it, d):
    """使用公式 42 (Happiness Premium Card): solo casados (限定結婚); el buff del 常駐法術 por una hora (atk / matk y
    經驗加倍). 動態資料1 (6000 / 17000) es el favor que pide con el conyuge (h: "suitable for couples whose love index is
    above passionate love / the vows")."""
    import amor as _amor
    p = s.p
    if not p.get('pareja'):
        return s.aviso(s.c.s(3050, defecto='Only married players can use this.'), 'malo')
    e = _amor.entrada(p, int(p['pareja']))
    pide = _n(d.get('動態資料1'))
    if pide and int((e or {}).get('pts') or 0) < pide:
        return s.aviso(f"Your love with your spouse needs at least {pide:,} points for this card.", 'malo')
    hz = _n(d.get('常駐法術'))
    return _buff(s, k, x, it, hz, _n((s.c.hechizo_datos(hz) or {}).get('持續時間')) or 3600)
