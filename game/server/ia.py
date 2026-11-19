"""IA de los monstruos: lo que dicen monster.xml y simpleai.xml.

monster.xml (el ALIAS del final de la tabla da los nombres en ingles):
  - 主動 (aggressive): el radio, en casillas, en el que el monstruo ve a un jugador
    y se le tira encima. Sin 主動 es pasivo: los de la zona de principiantes (Strawman
    1355, Grass Slime 1356... las copias de 1, 2... con 經驗價值 bajo) no lo traen y
    los mismos del mundo abierto si (Strawman 1: 10). Casi todos traen 12.
  - 逃跑 (fear): "是" en casi todos; un numero (5, 12, 20, 50, 80, 99) en los que
    escapan: (h) con la vida en ese % o menos se van corriendo del que les pega
    (99: Familiar of Wind "Can't catch me", los faisanes: siempre).
  - 追目標到死: lo persigue hasta que uno de los dos muere (sin correa).
  - 忽略呆呆模式: (h) ataca aunque el jugador le saque muchos niveles ("modo bobo":
    sin el, un monstruo no se tira encima de alguien aggro_dif_nivel niveles arriba).
  - AI 2 sin 平均攻擊 (las Lucky balls, Santa): no pelean; (h) le escapan al que les pega.
  - 攻擊法術1..4 con 施展機率 (magic_prob): sus hechizos; 補血法術1..2: se cura;
    常駐法術1: lo tiene puesto siempre.
  - SimAI / SimAI2 / SimAI3: tres guiones de simpleai.xml que corren a la vez.

simpleai.xml: cada regla es "si pasa X (判斷類型 / cond_type, con 判斷值1-2) hacer
hasta tres 動作 con su 機率 (%)"; 變換AI cambia la regla que mira ese guion (asi se
encadenan: 112 進入戰鬥 dice algo y pasa a 113 vida 10-50%, que pasa a 114 自己死亡).
觸發間隔 = cada cuantos segundos puede volver a disparar. 喊話 = un msg que se grita
con la accion. Lo que no se usa en los mapas de esta version queda sin hacer (avisa
una vez en el log): 傳送/移動 a tag o xy, 路徑行走, 觸發周圍npc, 強迫產生器..., 發送顯示OBD.
"""
import logging
import random
import time

import content as _contenido
import habilidades as _hab

log = logging.getLogger('ia')

REGLAS = {
    'monstruos_agresivos': 1,       # 0 = nadie ataca primero (pruebas)
    'aggro_max': 16,                # (h) tope del radio de 主動 (hay de 20, 25 y 50)
    'aggro_cada_s': 0.4,            # cada cuanto mira alrededor
    'aggro_dif_nivel': 10,          # (h) "modo bobo": no ataca primero si el jugador le saca tantos niveles
    'aggro_gracia_s': 3,            # (h) recien llegado al mapa (cargando): nadie lo ataca primero
    'monstruo_prob_hechizo': 30,    # (h) % de usar un 攻擊法術 en vez del golpe, si no trae 施展機率
    'monstruo_cura_pct': 50,        # (h) con menos vida que esto usa su 補血法術
    'monstruo_cura_cada_s': 8,      # (h)
    'invocados_max': 8,             # (h) cuantos llamados (招喚怪物) puede tener vivos a la vez
    'huida_s': 3,                   # (h) cuanto corre cuando escapa
    'simai_cada_s': 0.5,
}
for _k, _v in REGLAS.items():
    _contenido.REGLAS.setdefault(_k, _v)

_n = _hab._n
SI = '是'
_avisados = set()


def _sin_hacer(que):
    if que not in _avisados:
        _avisados.add(que)
        log.info('simpleai: %s sin hacer', que)


# ------------------------------------------------------------------ datos del monstruo
def radio_aggro(mo):
    v = _n(mo.md.get('主動'))
    return min(v, mo.mapa.mundo.c.regla('aggro_max')) if v > 0 else 0


def miedo(mo):
    """% de vida con el que escapa (逃跑 numerico), 0 si no escapa."""
    v = mo.md.get('逃跑')
    return _n(v) if v not in (None, '', SI) else 0


def huidizo(mo):
    """Las que no pelean (AI 2 sin ataque: Lucky balls) le escapan al que les pega. Los "trigger"
    (Pandora trigger, Minotaur trigger: AI 2, 99999 de vida, sin exp) se quedan quietos."""
    md = mo.md
    return (_n(md.get('AI')) == 2 and not _n(md.get('平均攻擊') or md.get('atk_avg')) and mo.vel_base > 0
            and bool(_n(md.get('經驗價值') or md.get('exp_value')) or _n(md.get('一般掉寶'))))


def sin_correa(mo):
    return mo.md.get('追目標到死') == SI


def hechizos_ataque(mo):
    return [h for h in (_n(mo.md.get(f'攻擊法術{i}')) for i in range(1, 5)) if h]


def hechizos_cura(mo):
    return [h for h in (_n(mo.md.get(f'補血法術{i}')) for i in range(1, 3)) if h]


def prob_hechizo(mo):
    v = _n(mo.md.get('施展機率'))
    return v if v > 0 else mo.mapa.mundo.c.regla('monstruo_prob_hechizo')


# ------------------------------------------------------------------ aggro
def puede_atacar_primero(mo, j, ahora):
    c = mo.mapa.mundo.c
    if j.muerto or j.invisible():
        return False
    if getattr(j, 'llego', 0) and ahora - j.llego < c.regla('aggro_gracia_s'):
        return False
    if getattr(j, 'gm_oculto', False):
        return False
    if mo.md.get('忽略呆呆模式') != SI and j.p['nivel'] - (mo.m.get('nivel') or 1) >= c.regla('aggro_dif_nivel'):
        return False
    return mo.mapa.linea_libre(mo.casilla(), j.casilla())


def buscar(mo, ahora):
    """El jugador al que se le tira encima, o None."""
    c = mo.mapa.mundo.c
    if ahora < mo.prox_aggro or not c.regla('monstruos_agresivos'):
        return None
    mo.prox_aggro = ahora + c.regla('aggro_cada_s') * random.uniform(0.8, 1.2)
    r = radio_aggro(mo)
    if not r:
        return None
    from world import dist
    cerca = sorted((dist(mo, j), j.id, j) for j in mo.mapa.jugadores() if not j.muerto and dist(mo, j) <= r)
    import bandos as _bandos
    for _, _, j in cerca:
        if _bandos.aliados(mo, j):                   # los soldados de un campo de batalla no atacan a los suyos
            continue
        if puede_atacar_primero(mo, j, ahora):
            return j
    return None


# ------------------------------------------------------------------ hechizos
def lanzar(mo, hz, o, ahora, grito=0):
    """El monstruo lanza el hechizo hz (sobre o, si es de ataque). Devuelve si lo lanzo."""
    from world import dist, direccion
    mapa, c = mo.mapa, mo.mapa.mundo.c
    d = c.hechizo_datos(hz)
    if not d or mo.muerto:
        return False
    h = c.hechizo(hz) or {}
    ataque = d.get('攻擊型') == SI
    obj = d.get('對象', '')
    propio = obj == '自己' or not ataque
    if ataque and (o is None or o.muerto or o.mapa is not mapa):
        return False
    if ataque and not propio:
        rango = _n(d.get('射程'))
        if rango and dist(mo, o) > rango + 0.5:
            return False
    pre = _n(d.get('前置時間')) / 1000
    impacto = _n(d.get('命中時間')) / 1000
    blanco = mo if propio else o
    if o is not None and o is not mo:
        mo.dir = direccion(o.x - mo.x, o.y - mo.y)
    if mo.ruta:
        mo.parar()
    acc = {'att': 'att', 'cast': 'cast', 'sht': 'shoot'}.get(h.get('accion') or '', 'att')
    tx, ty = (o.x, o.y) if o is not None else (mo.x, mo.y)
    mapa.difundir({'t': 'lanza', 'id': mo.id, 'tgt': o.id if o is not None and o is not mo else 0,
                   'x': round(tx, 2), 'y': round(ty, 2), 'accion': acc, 'efecto': h.get('efecto') or 0,
                   'ms': int(pre * 1000), 'hechizo': hz, 'hz': hz, 'proyectil': d.get('射出型') == SI,
                   'impacto_ms': int(impacto * 1000)})
    if grito:
        hablar(mo, grito)
    mo.prox_golpe = max(mo.prox_golpe, ahora + pre + 0.3)
    mo.quieto_hasta = ahora + pre

    def efecto():
        if mo.muerto or mo.mapa is not mapa:
            return
        import world as W
        if ataque and _n(d.get('範圍')):
            centro = mo if propio else o
            W.alrededor_jugadores(mo, hz, d, mapa, centro)
        elif ataque:
            if not o.muerto and o.mapa is mapa:
                W.aplicar(mo, o, hz, mapa, principal=True)
        else:
            curar_o_buff(mo, hz, d)
        guion(mo).evento('使用攻擊法術觸發', time.monotonic(), hz=hz)
    mapa.mundo.programar(pre + impacto, efecto)
    return True


def curar_o_buff(mo, hz, d):
    """補血法術 / 輔助法術 sobre si mismo."""
    c = mo.mapa.mundo.c
    h = c.hechizo(hz) or {}
    hp = _n(d.get('hp'))
    if hp and d.get('攻擊型') != SI:
        defin = d.get('HP定義')
        cura = (mo.hp_max * hp // 100 if defin == '最大值百分比'
                else max(1, mo.stat('matk')) * hp // 100 if defin == '百分比' else hp)     # (h) como el jugador
        dh = max(0, min(int(cura), mo.hp_max - mo.hp))
        mo.hp += dh
        mo.mapa.difundir({'t': 'cura', 'src': mo.id, 'tgt': mo.id, 'valor': dh, 'mp': 0, 'efecto': h.get('efecto') or 0,
                          'hp': round(100 * mo.hp / max(1, mo.hp_max))})
        return True
    if _n(d.get('持續時間')):
        mo.poner_estado(mo, hz, d)
        mo.mapa.difundir({'t': 'efecto', 'id': mo.id, 'src': mo.id, 'efecto': h.get('efecto') or 0, 'hz': hz})
        return True
    return False


def pelear(mo, o, ahora, rango):
    """En rango del blanco: algun hechizo (攻擊法術 con su probabilidad, 補血法術 si
    esta herido) o el golpe normal. Devuelve True si ya hizo algo este turno."""
    c = mo.mapa.mundo.c
    if mo.hp < mo.hp_max * c.regla('monstruo_cura_pct') / 100 and ahora >= mo.prox_cura:
        cs = hechizos_cura(mo)
        if cs:
            mo.prox_cura = ahora + c.regla('monstruo_cura_cada_s')
            if lanzar(mo, random.choice(cs), mo, ahora):
                return True
    hs = hechizos_ataque(mo)
    if not hs or ahora < mo.prox_hz or ahora < mo.prox_golpe:
        return False
    if random.random() * 100 >= prob_hechizo(mo):
        mo.prox_hz = ahora + mo.intervalo          # la tirada va al ritmo de sus golpes
        return False
    hz = random.choice(hs)
    d = c.hechizo_datos(hz) or {}
    if lanzar(mo, hz, o, ahora):
        mo.prox_hz = ahora + max(1.5, _n(d.get('後置時間')) / 1000)       # (h) su 後置時間, minimo 1,5 s
        mo.prox_golpe = max(mo.prox_golpe, ahora + mo.intervalo)
        return True
    mo.prox_hz = ahora + 0.5                       # fuera de su 射程: se acerca y prueba de nuevo
    return False


def alcance(mo):
    """Hasta donde llega: el golpe (攻擊範圍) o el mas largo de sus 攻擊法術 (射程)."""
    c = mo.mapa.mundo.c
    r = mo.m['rango_atk'] or 1
    for hz in hechizos_ataque(mo):
        d = c.hechizo_datos(hz) or {}
        if d.get('對象') != '自己':
            r = max(r, min(_n(d.get('射程')), 12))
    return r


# ------------------------------------------------------------------ habla
def hablar(mo, txt_id):
    t = mo.mapa.mundo.c.msg(txt_id) if txt_id else ''
    if t:
        mo.mapa.difundir({'t': 'habla', 'id': mo.id, 'texto': t})


# ------------------------------------------------------------------ guiones (simpleai.xml)
class Guion:
    CONTINUAS = ('自身血量介於', '目標血量介於', '距離目標介於', '周圍敵人數量介於', '位於TAG座標', '位於座標',
                 '玩家位於TAG座標')

    def __init__(self, mo):
        self.mo = mo
        self.ini = [r for r in (_n(mo.md.get(k)) for k in ('SimAI', 'SimAI2', 'SimAI3')) if r]
        self.reiniciar()

    def reiniciar(self):
        self.act = list(self.ini)
        self.prox = [0.0] * len(self.ini)
        self.prox_tick = 0.0

    def _regla(self, i):
        return self.mo.mapa.mundo.c.simpleai(self.act[i]) if self.act[i] else None

    def evento(self, tipo, ahora, **ctx):
        for i in range(len(self.act)):
            r = self._regla(i)
            if r and r.get('cond_type') == tipo:
                if tipo == '使用攻擊法術觸發' and _n(r.get('cond_v1')) and _n(r.get('cond_v1')) != ctx.get('hz'):
                    continue
                self._correr(i, r, ahora)

    def tick(self, ahora):
        if not self.act or ahora < self.prox_tick:
            return
        self.prox_tick = ahora + self.mo.mapa.mundo.c.regla('simai_cada_s')
        mo = self.mo
        for i in range(len(self.act)):
            r = self._regla(i)
            if not r or r.get('cond_type') not in self.CONTINUAS or ahora < self.prox[i]:
                continue
            if self._cumple(r):
                self._correr(i, r, ahora)

    def _cumple(self, r):
        from world import dist
        mo, o = self.mo, self.mo.objetivo
        t, v1, v2 = r.get('cond_type'), _n(r.get('cond_v1')), _n(r.get('cond_v2'), 100)
        if t == '自身血量介於':
            return v1 <= 100 * mo.hp / max(1, mo.hp_max) <= v2
        if t in ('位於TAG座標', '玩家位於TAG座標'):
            # (h) 判斷值1 = el TAG, 判斷值2 = a cuantas casillas
            pts = mo.mapa.mundo.c.punto(mo.mapa.id, v1)
            r = max(1, _n(r.get('cond_v2'), 2))
            quien = [mo] if t == '位於TAG座標' else [j for j in mo.mapa.jugadores() if not j.muerto]
            return any(abs(e.x - x) <= r and abs(e.y - y) <= r for e in quien for x, y in pts)
        if t == '位於座標':
            return abs(mo.x - v1) <= 2 and abs(mo.y - _n(r.get('cond_v2'))) <= 2       # (h) a 2 casillas
        if o is None or o.muerto:
            return False
        if t == '目標血量介於':
            return v1 <= 100 * o.hp_actual() / max(1, o.hp_max_()) <= v2
        if t == '距離目標介於':
            return v1 <= dist(mo, o) <= v2
        if t == '周圍敵人數量介於':
            n = sum(1 for j in mo.mapa.jugadores() if not j.muerto and dist(mo, j) <= 8)
            return v1 <= n <= v2
        _sin_hacer(t)
        return False

    def _correr(self, i, r, ahora):
        mo = self.mo
        self.prox[i] = ahora + max(0.5, float(r.get('trigger_interval') or 1))
        for k in (1, 2, 3):
            tipo = r.get(f'動作{k}')
            if not tipo or random.random() * 100 >= _n(r.get(f'動作{k}機率'), 100):
                continue
            vals = [_n(r.get(f'動作{k}值{j}')) for j in (1, 2, 3)]
            grito = _n(r.get(f'動作{k}喊話'))
            try:
                self._accion(i, tipo, vals, grito, ahora)
            except Exception:
                log.exception('simpleai %s %s', r.get('id'), tipo)
            if mo.muerto:
                break

    def _accion(self, i, tipo, vals, grito, ahora):
        mo, c = self.mo, self.mo.mapa.mundo.c
        v1, v2 = vals[0], vals[1]
        if tipo == '說話':
            ids = [v for v in vals if v]
            if ids:
                hablar(mo, random.choice(ids))
        elif tipo == '變換AI':
            self.act[i] = v1
            self.prox[i] = ahora + 0.5
        elif tipo == '使用攻擊法術':
            lanzar(mo, v1, mo.objetivo, ahora, grito)
        elif tipo in ('使用輔助法術', '使用補血法術'):
            d = c.hechizo_datos(v1)
            if d and curar_o_buff(mo, v1, d):
                if grito:
                    hablar(mo, grito)
        elif tipo in ('招喚怪物', '產生怪物'):
            llamar(mo, v1, max(1, v2))
            if grito:
                hablar(mo, grito)
        elif tipo == '發magic特效':
            h = c.hechizo(v1) or {}
            mo.mapa.difundir({'t': 'efecto', 'id': mo.id, 'src': mo.id, 'efecto': h.get('efecto') or 0, 'hz': v1})
        elif tipo == '發effect特效':
            mo.mapa.difundir({'t': 'efecto', 'id': mo.id, 'src': mo.id, 'efecto': v1, 'hz': 0})
        elif tipo == '消失':
            mo.muerto = True
            mo.ruta = []
            mo.mapa.quitar(mo)
        elif tipo == '死亡':
            mo.recibir(None, mo.hp)
        elif tipo == '設定血量':
            mo.hp = max(1, min(mo.hp_max, mo.hp_max * v1 // 100))     # (h) 值1 = % de la vida
        elif tipo == '強迫產生器產生一隻怪':
            fuerza_generador(mo.mapa, v1)
        elif tipo == '觸發周圍npc':
            from world import dist
            for e in list(mo.mapa.ents.values()):
                if e is not mo and getattr(e, 'tipo', '') == 'monstruo' and not e.muerto and dist(mo, e) <= (v1 or 10):
                    guion(e).evento('npc周圍觸發', ahora)
        elif tipo in ('傳送到tag', '移動到tag', '移動到xy', '傳送到xy'):
            if tipo.endswith('tag'):
                pts = c.punto(mo.mapa.id, v1)
                q = pts[0] if pts else None
            else:
                q = (v1, v2)
            if q:
                x, y = mo.mapa.libre_cerca(int(q[0]), int(q[1]), 4)
                if tipo.startswith('傳送'):
                    mo.ruta = []
                    mo.x, mo.y = float(x), float(y)
                    mo.mapa.difundir({'t': 'pos', 'id': mo.id, 'x': mo.x, 'y': mo.y})
                else:
                    ruta = mo.mapa.camino(mo.casilla(), (x, y), limite=4000)
                    if ruta:
                        mo.ir(ruta)
                mo.ox, mo.oy = float(x), float(y)            # (h) su nuevo lugar (no vuelve al de antes)
        elif tipo == '發送顯示OBD':
            mo.mapa.difundir({'t': 'cartel', 'obj': v1, 'tipo': v2})
        else:
            _sin_hacer(tipo)


def guion(mo):
    g = getattr(mo, '_guion', None)
    if g is None:
        g = mo._guion = Guion(mo)
    return g


def fuerza_generador(mapa, grupo):
    """強迫產生器產生一隻怪 [generador]: un monstruo de los generadores de ese TAG, aunque sean
    de evento (el Pandora trigger del Pandora Altar saca a Pandora, el 120)."""
    for s in mapa.mundo.c.spawns(mapa.id):
        d = s.get('datos') or {}
        if s['tipo'] == 'monstruo' and d.get('grupo') == grupo:
            mapa.reaparecer(s)
            return True
    return False


def llamar(mo, mid, cant):
    """招喚怪物 / 產生怪物: cant monstruos mid alrededor, del lado del que llama."""
    import world as W
    mapa, c = mo.mapa, mo.mapa.mundo.c
    m = c.monstruo(mid)
    if not m:
        return
    vivos = [e for e in mapa.ents.values() if getattr(e, 'llamador', None) is mo and not e.muerto]
    for _ in range(max(0, min(cant, c.regla('invocados_max') - len(vivos)))):
        x, y = mapa.libre_cerca(int(mo.x), int(mo.y), 3)
        nuevo = W.Monstruo(mapa, {'datos': {'suelto': True}, 'radio': 2, 'ref': mid, 'x': x, 'y': y}, m, x, y)
        nuevo.llamador = mo
        mapa.poner(nuevo)
        if mo.objetivo is not None:
            nuevo.trabar(mo.objetivo)
