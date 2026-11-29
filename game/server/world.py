"""El mundo: mapas, entidades, movimiento, IA de monstruos y combate.

Coordenadas en CASILLAS (float); el cliente las multiplica por 32. El servidor
es la autoridad: valida los caminos contra la grilla del .mpc, decide los
golpes y la vida de cada cosa. Un mapa se despierta cuando entra el primer
jugador (pone sus NPC y generadores) y se duerme un rato despues de que se va
el ultimo.

Estructura y caminos tomados del juego de AO (AngelsOnlinePreservation,
game/server/world.py); lo de MAO: los generadores con reaparicion u32
(99999 = una vez por 関卡, 0xFFFFFFFF = por evento), los NPC por generador y
los portales que salen de los eventos del .mpc.
"""
import asyncio
import heapq
import itertools
import logging
import math
import random
import durabilidad as _dur
import time

import assets
import items as _items
import logros as _logros
import amigos as _amigos
import character as _pj
import habilidades as _hab
import etapas as _etapas
import ia as _ia
import guion_mapa as _gm
import gremio_skills as _gsk
import guardian as _guard
import rojoblanco as _rb
import bandos as _bandos
import asedio as _as
import dota as _dota

log = logging.getLogger('mundo')
BLOQUEA = 1 | 2          # bit 1 obstaculo, bit 2 fuera del mapa (como AO)
TICK = 0.1
GUARDAR_S = 60
DORMIR_S = 90
_ids = itertools.count(1000)


def dist(a, b):
    return max(abs(a.x - b.x), abs(a.y - b.y))


def direccion(dx, dy):
    """La direccion de los .spr: 3=N 4=NO 5=O 6=SO 7=S, 0..2 espejados (2=NE 1=E 0=SE)."""
    ang = math.atan2(-dy, dx)
    idx = round(ang / (math.pi / 4)) % 8
    return (idx + 1) % 8


# ======================================================================== entidades
class Ent:
    tipo = 'ent'

    def __init__(self, mapa, nombre, x, y, d=7):
        self.id = next(_ids)
        self.mapa, self.nombre = mapa, nombre
        self.x, self.y, self.dir = float(x), float(y), d
        self.ruta = []
        self.vel = 3.0
        self.muerto = False

    def vista(self):
        return {'id': self.id, 'tipo': self.tipo, 'nombre': self.nombre, 'x': round(self.x, 2), 'y': round(self.y, 2),
                'dir': self.dir, 'vel': round(self.vel, 4), 'vp': int(self.vel * 32 + 0.5)}

    def casilla(self):
        return int(round(self.x)), int(round(self.y))

    def destino(self):
        return tuple(self.ruta[-1]) if self.ruta else (self.x, self.y)

    def avanzar(self, dt):
        """Mueve sobre la ruta. True si llego al final en este paso."""
        if not self.ruta:
            return False
        resto = self.vel * dt
        while self.ruta and resto > 0:
            tx, ty = self.ruta[0]
            dx, dy = tx - self.x, ty - self.y
            d = math.hypot(dx, dy)
            if d <= resto:
                self.x, self.y = float(tx), float(ty)
                resto -= d
                self.ruta.pop(0)
            else:
                self.x += dx / d * resto
                self.y += dy / d * resto
                resto = 0
            if d > 0.01:
                self.dir = direccion(dx, dy)
        return not self.ruta

    def ir(self, ruta, vel=None):
        self.ruta = [list(map(float, p)) for p in ruta]
        if vel:
            self.vel = vel
        self.mapa.difundir({'t': 'mueve', 'id': self.id, 'x': round(self.x, 2), 'y': round(self.y, 2),
                            'ruta': [[round(a, 2), round(b, 2)] for a, b in self.ruta], 'vel': round(self.vel, 4),
                            'vp': int(self.vel * 32 + 0.5)})

    def parar(self):
        self.ruta = []
        self.mapa.difundir({'t': 'pos', 'id': self.id, 'x': round(self.x, 2), 'y': round(self.y, 2)})

    # combate generico
    def stat(self, k):
        return 0

    def hp_max_(self):
        return 1

    def hp_actual(self):
        return 0

    def recibir(self, atacante, dano):
        pass


class Npc(Ent):
    tipo = 'npc'

    def __init__(self, mapa, s):
        super().__init__(mapa, s['nombre'] or '', s['x'], s['y'], int(s.get('dir') or 7) % 8)
        d = s.get('datos') or {}
        self.s = s                                  # el generador de donde sale (su grupo: GENERATOR_ALIVE)
        self.ref = s.get('ref')
        # NPC del .mpc: el sprite es su Sequence del .obd (npc.obd); por generador, el 圖號 de npc.xml
        self.sprite = s.get('sprite') or d.get('sprite_npc') or 0
        self.entrada = d.get('entrada') or 0
        self.evento = d.get('evento') or 0          # u16[6]: evento del .mpc al tocarlo (el Portal de la ciudad)
        self.oculto = self.sprite in mapa.mundo.c.ocultos()
        self.patrulla = []
        if d.get('variante') and self.ref:
            pts = mapa.mundo.c.ruta_patrulla(mapa.id, d['variante'])
            if len(pts) >= 2:
                self.patrulla = pts
                self.paso, self.sentido = 0, 1
                self.espera = time.monotonic() + random.uniform(2, 6)
                self.vel = 50 / 32

    def patrullar(self, ahora):
        if self.ruta or ahora < self.espera:
            return
        k = self.paso + self.sentido
        if not 0 <= k < len(self.patrulla):
            self.sentido = -self.sentido
            self.espera = ahora + random.uniform(3, 8)
            return
        self.paso = k
        x, y = self.patrulla[k]
        self.ir(self.mapa.camino(self.casilla(), (x, y), limite=1500) or [(x, y)])
        self.espera = ahora + 0.5

    def vista(self):
        v = dict(super().vista(), sprite=self.sprite, ref=self.ref)
        if self.sprite in npc_luz():
            # SP_ATTRIB_WHITELIGHT (npc.obd): se dibuja sumando. El 場景名稱指示 (40099, el cartel con el
            # nombre del lugar junto a cada salida) es una bola de luz: dibujado normal era un punto negro
            v['capas'] = [{'id': self.sprite, 'b': 1}]
        if self.oculto:
            v['oculto'] = True
        return v


class Recurso(Ent):
    """Un nodo de recoleccion (物產 del .mpc; recolectar.py): da 開採上限 veces y vuelve a los 重置時間 s."""
    tipo = 'recurso'

    def __init__(self, mapa, s):
        import recolectar as _rec
        m = _rec.material(mapa.mundo.c, s['ref']) or {}
        super().__init__(mapa, m.get('name') or s['nombre'] or '', s['x'], s['y'], int(s.get('dir') or 7) % 8)
        self.s, self.mat = s, int(s['ref'])
        self.dibujo = _rec._n(m.get('sprite_id')) or s.get('sprite') or 0
        self.maximo = max(1, _rec._n(m.get('開採上限'), 1))
        self.restantes = self.maximo

    def vista(self):
        return dict(super().vista(), dibujo=self.dibujo, ref=self.mat)

    def agotar(self, seg):
        mapa = self.mapa
        mapa.quitar(self)

        def volver():
            self.restantes = self.maximo
            mapa.poner(self)
        mapa.mundo.programar(seg, volver)


class Monstruo(Ent):
    tipo = 'monstruo'

    def __init__(self, mapa, s, m, x, y):
        quieto = not m['vel_mov']
        super().__init__(mapa, m['nombre'], x, y, int(s.get('dir') or 7) if quieto else random.randint(0, 7))
        self.s, self.m = s, m
        self.ox, self.oy = x, y
        self.hp = self.hp_max = m['hp']
        c = mapa.mundo.c
        self.inmovil = quieto
        self.vel = max(0.5, (m['vel_mov'] or 50) * c.regla('vel_casillas_por_punto'))
        self.objetivo = None
        self.odio = {}
        self.prox = time.monotonic() + random.uniform(1, 6)
        self.prox_golpe = 0
        self.intervalo = max(c.regla('monstruo_intervalo_min_ms') / 1000, (m['vel_atk'] or 100) * 12 / 1000)
        self.vel_base = self.vel
        self.estados = {}            # estados de hechizos: clave -> {hz, hasta, mods, dot, bits}
        self.prox_estados = 0
        self.md = c.npc_datos(m['id']) if m.get('npc') else c.monstruo_datos(m['id'])   # la fila entera: inmunidades, elementos
        self.bando = s.get('bando')              # los soldados de los campos de batalla (bandos.py)
        dif = getattr(mapa, 'dif', 0)
        self.mult_atk = _etapas.mult(c, 'dif_ataque', dif) if dif else 1.0
        if dif:
            self.hp = self.hp_max = max(1, int(m['hp'] * _etapas.mult(c, 'dif_vida', dif)))
        self.prox_aggro = self.prox_hz = self.prox_cura = 0
        self.quieto_hasta = self.huye_hasta = 0      # lanzando un hechizo / escapando (ia.py)
        self.llamador = None                         # el que lo llamo (招喚怪物)

    RES = {'res_fuego': 'res_fire', 'res_rayo': 'res_lightning', 'res_hielo': 'res_ice', 'res_corrosion': '暗影防禦'}

    def bits(self):
        out = set()
        for e in self.estados.values():
            out |= e.get('bits', set())
        return out

    BASE = {'atk': 'atk', 'atk_var': 'atk_var', 'def': 'def', 'mdef': 'mdef', 'matk': 'matk',
            'precision': 'precision', 'bloqueo': 'bloqueo', 'critico': 'critico'}

    def stat(self, k):
        if k in self.RES:
            return _hab._n(self.md.get(self.RES[k]))
        v = (self.m.get(self.BASE.get(k, '')) or 0) if k in self.BASE else 0
        if k in ('atk', 'matk', 'atk_var') and self.mult_atk != 1.0:
            v = int(v * self.mult_atk)
        for e in self.estados.values():
            v += e['mods'].get(k, 0)
        return max(0, v) if k in ('def', 'mdef', 'atk', 'matk') else v

    def hp_max_(self):
        return self.hp_max

    def tiene_estado(self, hz):
        return any(e['hz'] == int(hz) for e in self.estados.values())

    def quitar_estado(self, hz):
        for k, e in list(self.estados.items()):
            if e['hz'] == int(hz):
                del self.estados[k]
                self._vel_estados()
                return True
        return False

    def poner_estado(self, src, hz, d):
        """Un hechizo que se queda sobre el monstruo (持續時間): bajas de atributos,
        lentitud (move_speed), veneno (hp con 作用間隔). Los de igual 高權位 se
        pisan (同類無法使用)."""
        c = self.mapa.mundo.c
        dur = _hab._n(d.get('持續時間'))
        dur = 30 if dur < 0 else dur                       # (h) los permanentes en un monstruo
        mods = {}
        _hab._mods_de(d, mods)
        if mods.get('vel_pct', 0) < 0 and self.md.get('免疫移動緩慢') == _hab.SI:
            mods.pop('vel_pct')                            # 免疫移動緩慢
        todos = _hab.bits(d)
        bs = {b for b in todos if not any(self.md.get(k) == _hab.SI for k in _hab.INMUNIDAD.get(b, ()))}
        if todos and not bs:
            # inmune a todo lo que hace (los jefes: 免疫暈, 免疫無法動作...): no queda
            self.mapa.difundir({'t': 'inmune', 'id': self.id, 'hz': int(hz)})
            return
        e = {'hz': int(hz), 'hasta': time.monotonic() + dur, 'mods': mods, 'src': src, 'bits': bs}
        if bs & {_hab.B_INMOVIL, _hab.B_ATADO, _hab.B_ENCANTO} and self.ruta:
            self.parar()
        cada = _hab._n(d.get('作用間隔'))
        if cada and _hab._n(d.get('hp')) and d.get('攻擊型') == _hab.SI:
            e['cada'], e['prox'] = cada, time.monotonic() + cada
            e['valor'] = _hab.dano(c, src, self, d)[0]
        clave = _hab._n(d.get('高權位')) or -int(hz)
        self.estados[clave] = e
        self._vel_estados()
        self._avisar_estados()

    def _avisar_estados(self):
        c = self.mapa.mundo.c
        ahora = time.monotonic()
        lista = []
        for e in self.estados.values():
            if (c.hechizo_datos(e['hz']) or {}).get('隱藏狀態'):
                continue
            v = {'hz': e['hz'], 'nombre': (c.hechizo(e['hz']) or {}).get('nombre', ''),
                 'icono': (c.hechizo(e['hz']) or {}).get('icono', 0), 'resta': round(e['hasta'] - ahora, 1)}
            est = _hab.estado_de(e.get('bits') or set())       # el globo sobre la cabeza (estrellas de aturdido)
            if est:
                v['estado'] = est
            lista.append(v)
        self.mapa.difundir({'t': 'efectos', 'id': self.id, 'lista': lista})

    def _vel_estados(self):
        pct = sum(e['mods'].get('vel_pct', 0) for e in self.estados.values())
        nueva = max(0.2, self.vel_base * (100 + pct) / 100)
        if abs(nueva - self.vel) > 1e-3:
            self.vel = nueva
            if self.ruta:
                self.ir(self.ruta)

    def _tick_estados(self, ahora):
        for k, e in list(self.estados.items()):
            if e['hasta'] <= ahora:
                del self.estados[k]
                self._vel_estados()
                self._avisar_estados()
            elif e.get('cada') and ahora >= e['prox'] and not self.muerto:
                e['prox'] = ahora + e['cada']
                src = e['src']
                self.recibir(src if src and not src.muerto else None, e['valor'])
                self.mapa.difundir({'t': 'golpe', 'src': src.id if src else self.id, 'tgt': self.id, 'dano': e['valor'],
                                    'hz': e['hz'], 'periodico': True,
                                    'hp': round(100 * max(0, self.hp) / max(1, self.hp_max))})

    def hp_actual(self):
        return self.hp

    def vista(self):
        v = dict(super().vista(), sprite=self.m['sprite'], nivel=self.m['nivel'], ref=self.m['id'],
                 hp=round(100 * self.hp / self.hp_max), muerto=self.muerto, jefe=self.md.get('王') == _hab.SI,
                 snd=[self.md.get('snd_atk') or '', self.md.get('snd_die') or ''])       # monster.xml: sound/<x>.wav
        pr = _hab._n(self.md.get('投射特效'))           # lo que tira al pegar de lejos (scene.js: FX.proyectil)
        if pr:
            v['pr'], v['pra'] = pr, _hab._n(self.md.get('投射身高')) or 40
        if self.bando is not None:
            v['bando'] = self.bando                   # el lado en un campo de batalla (no se le pega al propio)
        return v

    def tick(self, ahora, dt):
        if self.muerto:
            return
        if self.estados and ahora >= self.prox_estados:
            self.prox_estados = ahora + 0.25
            self._tick_estados(ahora)
            if self.muerto:
                return
        bs = self.bits() if self.estados else ()
        if _hab.B_INMOVIL in bs or _hab.B_ENCANTO in bs:      # aturdido / encantado: no hace nada
            return
        if _hab.B_MIEDO in bs:                              # miedo: corre al azar
            if not self.ruta:
                for _ in range(6):
                    tx, ty = int(self.x + random.randint(-4, 4)), int(self.y + random.randint(-4, 4))
                    if self.mapa.libre(tx, ty):
                        self.ir([[tx, ty]])
                        break
            self.avanzar(dt)
            return
        if _hab.B_ATADO in bs:
            self.ruta = []
        if getattr(self, 'guardia_elfo', False):          # el Green Vine Elf (guardian.py): solo esta
            return
        llego = self.avanzar(dt)
        gd = getattr(self, 'guardia', None)
        if gd is not None and gd.mover(self, ahora):      # las olas del Guardian: su ruta, despues el elfo
            return
        mapa, c = self.mapa, self.mapa.mundo.c
        g = _ia.guion(self)
        o = self.objetivo
        if o and (getattr(o, 'invisible', lambda: False)() and not self.odio.get(o.id)):
            self.objetivo = o = None
        if o and (o.muerto or o.mapa is not mapa):
            if o.muerto and o.mapa is mapa:
                g.evento('目標死亡', ahora)
            o = self._siguiente()
            if o is None:
                return
        correa = c.regla('radio_correa')
        if o and not _ia.sin_correa(self) and (dist(self, o) > correa
                                               or math.hypot(self.x - self.ox, self.y - self.oy) > correa):
            self.soltar()
            return
        if not o:
            j = _ia.buscar(self, ahora)          # 主動: el radio en el que se tira encima
            if j is not None:
                self.trabar(j, avisar=True)
                o = j
        if g.act:
            g.tick(ahora)                        # simpleai.xml (tambien sin pelear: el Pandora trigger)
            if self.muerto:
                return
        if o:
            o = self.objetivo
            if self.muerto or o is None or ahora < self.quieto_hasta:
                return
            m = _ia.miedo(self)
            if ahora < self.huye_hasta or _ia.huidizo(self) or (m and 100 * self.hp <= m * self.hp_max):
                return self._huir(o, ahora, llego)
            rango = self.m['rango_atk'] or 1
            cerca = dist(self, o) <= rango + 0.5
            if _hab.B_SIN_GOLPE not in bs and _ia.pelear(self, o, ahora, rango):
                return                           # 攻擊法術 / 補血法術
            if cerca:
                if self.ruta:
                    self.parar()
                if ahora >= self.prox_golpe and _hab.B_SIN_GOLPE not in bs:
                    self.prox_golpe = ahora + self.intervalo
                    self.dir = direccion(o.x - self.x, o.y - self.y)
                    golpe(self, o)
                return
            if self.inmovil or _hab.B_ATADO in bs:
                return
            if ahora >= self.prox or (llego and not cerca):
                self.prox = ahora + 0.6
                ruta = mapa.camino(self.casilla(), o.casilla(), limite=1500, parar_a=int(rango))
                if ruta:
                    self.ir(ruta[:6])
            return
        if ahora >= self.prox and not self.ruta and not self.inmovil:
            self.prox = ahora + random.uniform(3, 9)
            r = max(1, min(6, self.s.get('radio') or 4))
            for _ in range(8):
                tx = int(self.ox + random.randint(-r, r))
                ty = int(self.oy + random.randint(-r, r))
                if mapa.libre(tx, ty) and mapa.linea_libre(self.casilla(), (tx, ty)):
                    self.ir([[tx, ty]])
                    break

    def trabar(self, o, avisar=False):
        """Empieza a pelear con o (lo vio o le pegaron): '!' (emote 47) y 進入戰鬥."""
        if o is None or o is self or getattr(o, 'muerto', False):
            return
        nuevo = self.objetivo is None
        self.objetivo = o
        if nuevo:
            self.prox = 0                            # sale a perseguirlo ya (no espera al proximo paseo)
            if avisar:
                self.mapa.difundir({'t': 'emote', 'id': self.id, 'n': 47})
            _ia.guion(self).evento('進入戰鬥', time.monotonic())
            self._disparar_servidor()

    def _disparar_servidor(self):
        """(h) parches.disparadores_servidor: el monstruo con guion del servidor saca sus grupos y se va."""
        import parches
        d = (self.s or {}).get('datos') or {}
        gs = parches.disparadores_servidor(self.mapa.mundo.c, self.mapa.id).get(d.get('i')) if d.get('i') is not None else None
        if not gs or getattr(self, '_disparado', False):
            return
        self._disparado = True
        mapa = self.mapa
        for g in gs:
            mapa.despertar_grupo(g)
        if not self.muerto:
            self.muerto = True
            mapa.difundir({'t': 'muere', 'id': self.id})
            mapa.quitar(self)

    def _siguiente(self):
        """Murio o se fue el blanco: el que mas le pego de los que quedan, o vuelve."""
        vivos = {j.id: j for j in self.mapa.jugadores() if not j.muerto}
        resto = [(v, k) for k, v in self.odio.items() if k in vivos and dist(self, vivos[k]) <= self.mapa.mundo.c.regla('radio_correa')]
        if resto:
            self.objetivo = vivos[max(resto)[1]]
            return self.objetivo
        self.soltar()
        return None

    def soltar(self):
        self.objetivo = None
        self.odio.clear()
        self.volver()

    def _huir(self, o, ahora, llego):
        """逃跑: corre para el lado contrario del que le pega (h)."""
        if self.inmovil:
            return
        if ahora >= self.huye_hasta:
            self.huye_hasta = ahora + self.mapa.mundo.c.regla('huida_s')
        elif self.ruta and not llego:
            return
        dx, dy = self.x - o.x, self.y - o.y
        n = math.hypot(dx, dy) or 1
        for paso in (5, 4, 3, 2):
            for giro in (0, 1, -1, 2, -2):
                ang = math.atan2(dy / n, dx / n) + giro * 0.5
                tx, ty = int(round(self.x + math.cos(ang) * paso)), int(round(self.y + math.sin(ang) * paso))
                if self.mapa.libre(tx, ty) and self.mapa.linea_libre(self.casilla(), (tx, ty)):
                    self.ir([[tx, ty]])
                    return

    def volver(self):
        self.hp = self.hp_max
        self.estados.clear()
        self.huye_hasta = self.quieto_hasta = 0
        _ia.guion(self).reiniciar()
        self._vel_estados()
        if self.inmovil:
            return
        ruta = self.mapa.camino(self.casilla(), (int(self.ox), int(self.oy)), limite=3000)
        self.ir(ruta or [[self.ox, self.oy]])

    def recibir(self, atacante, dano):
        if getattr(self, 'protegido', False) and (isinstance(atacante, Jugador) or getattr(atacante, 'dueno', None) is not None):
            return                                          # el Green Vine Elf: los jugadores no le pegan
        self.hp = max(0, self.hp - dano)
        if isinstance(atacante, Invocacion) and atacante.md.get('不被怪物攻擊') == _hab.SI:
            atacante = atacante.dueno                       # 不被怪物攻擊: el monstruo se la agarra con el dueno
        if atacante is not None and atacante is not self:
            self.odio[atacante.id] = self.odio.get(atacante.id, 0) + dano
            self.trabar(atacante)
            if self.muerto:
                return                                      # se fue (parches.disparadores_servidor)
        if self.hp <= 0:
            self.morir(atacante)

    def morir(self, asesino):
        if getattr(asesino, 'dueno', None) is not None:
            asesino = asesino.dueno                # lo que mata una invocacion lo mata su dueno
        self.muerto = True
        self.ruta = []
        mapa = self.mapa
        _ia.guion(self).evento('自己死亡', time.monotonic())
        mapa.difundir({'t': 'muere', 'id': self.id})
        if mapa.id == _rb.MAPA:
            _rb.murio_monstruo(mapa, self, asesino)      # los guardias de las puertas del Holy Battlefield
        if getattr(mapa, 'dota', None) is not None:
            _dota.murio(mapa, self, asesino)             # los neutrales del DotA: oro y EXP del heroe, no botin
        elif isinstance(asesino, Jugador):
            d = self.s.get('datos') or {}
            if mapa.etapa:
                mapa.etapa.muerte(self, asesino)
            if d.get('evento'):
                # 死亡(個人) 11 y 死亡(隊伍) 4 (eventdef.xml): las barreras de las etapas cuelgan del 11.
                # El 4 cuenta para el equipo: a los companeros cerca les corren solo las acciones sobre
                # el personaje (misiones, objetos), no las del mapa (variables, barreras) (h)
                asesino.sesion.evento(d['evento'], 11, self)
                asesino.sesion.evento(d['evento'], 4, self)
                import equipo as _eq
                eq = _eq.de(asesino.sesion)
                for o in (eq.cerca(asesino, self) if eq else []):
                    if o is not asesino:
                        o.sesion.evento(d['evento'], 4, self, personal=True)
            asesino.mato(self)
        mapa.mundo.programar(1.6, lambda: mapa.quitar(self))
        d = self.s.get('datos') or {}
        if d.get('por_evento') or d.get('suelto') or mapa.etapa:
            return                       # en la corrida de una etapa no reaparece nada
        if d.get('grupo') and not _gm.gen_prendido(mapa, d['grupo']):
            return                       # 33 ENABLE_GENERATOR [tag, 0]: apagado no repone
        R = mapa.mundo.c.regla
        espera = self.s.get('reaparece_s') or R('reaparicion_min_s')
        if d.get('una_vez') or espera >= 99999:
            espera = R('reaparicion_una_vez_s')
        mapa.mundo.programar(max(5, min(espera, 3600)), lambda: mapa.reaparecer(self.s))


class Fortificacion(Monstruo):
    """La formacion defensiva y los muros de la guerra de ciudades (asedio.py): quietos, no se curan solos al soltar
    el blanco, los muros en pie protegen a la formacion y al romperse deciden quien defiende."""
    tipo = 'monstruo'

    def __init__(self, mapa, s, m, x, y):
        super().__init__(mapa, s, m, x, y)
        self.inmovil = True
        self.mapa_guerra = mapa.id

    def volver(self):
        self.estados.clear()
        self.huye_hasta = self.quieto_hasta = 0

    def recibir(self, atacante, dano):
        if self.muerto:
            return
        super().recibir(atacante, _as.golpe(self, atacante, dano))

    def morir(self, asesino):
        if getattr(asesino, 'dueno', None) is not None:
            asesino = asesino.dueno
        self.muerto = True
        self.ruta = []
        mapa = self.mapa
        mapa.difundir({'t': 'muere', 'id': self.id})
        mapa.mundo.programar(1.6, lambda: mapa.quitar(self) if mapa.ents.get(self.id) is self else None)
        _as.murio(mapa, self, asesino)

    def vista(self):
        return dict(super().vista(), fort=self.s.get('asedio'))


class DotaUnidad(Monstruo):
    """Las unidades del DotA (dota.py): la base, los cuarteles, las torres, los creeps y los refuerzos de un equipo. El
    lado (bando 1 / 2) lo pone el servidor (en npc.xml son todos 無陣營). No reaparecen; lo que hacen lo decide dota.py."""
    tipo = 'monstruo'

    def __init__(self, mapa, s, m, x, y, equipo, clase, ruta=None):
        super().__init__(mapa, s, m, x, y)
        self.bando = int(equipo)
        self.clase = clase                    # base | cuartel | torre | fuente | creep | refuerzo
        self.ruta_dota = ruta or []           # los tramos del camino (dota.ruta_carril)
        self.paso_dota = 0
        self.inmovil = clase in ('base', 'cuartel', 'torre', 'fuente')
        self.prox_busca = 0
        self.ultimo_golpe = {}                # heroe id -> cuando le pego (asistencias de las estructuras)

    def volver(self):
        self.estados.clear()
        self.huye_hasta = self.quieto_hasta = 0

    def tick(self, ahora, dt):
        _dota.tick_unidad(self, ahora, dt)

    def recibir(self, atacante, dano):
        if self.muerto:
            return
        dano = _dota.al_recibir(self, atacante, dano)
        if dano is None:
            return
        self.hp = max(0, self.hp - dano)
        if atacante is not None and atacante is not self and getattr(atacante, 'bando', None) != self.bando:
            if self.objetivo is None and not self.inmovil:
                self.objetivo = atacante
        if self.hp <= 0:
            self.morir(atacante)

    def morir(self, asesino):
        if getattr(asesino, 'dueno', None) is not None:
            asesino = asesino.dueno
        if self.muerto:
            return
        self.muerto = True
        self.ruta = []
        mapa = self.mapa
        mapa.difundir({'t': 'muere', 'id': self.id})
        mapa.mundo.programar(1.6, lambda: mapa.quitar(self) if mapa.ents.get(self.id) is self else None)
        _dota.murio(mapa, self, asesino)

    def vista(self):
        return dict(super().vista(), dota=self.clase)


class Invocacion(Monstruo):
    """Lo que llama un hechizo 召喚型 (Call to Valor: 動態參數1 = el monstruo de
    monster.xml, 動態參數2 = cuantos segundos). Pelea del lado de su dueno: ataca
    a lo que ataca el dueno o a lo que lo ataca; si no, lo sigue. Usa su
    攻擊法術1 si tiene (el de Loire, 14371) o el golpe normal."""
    tipo = 'invocacion'

    def __init__(self, mapa, dueno, m, x, y, segundos):
        super().__init__(mapa, {'datos': {'suelto': True}, 'radio': 0, 'ref': m['id']}, m, x, y)
        self.mult_atk = 1.0                         # la dificultad de la etapa no toca a las invocaciones
        self.hp = self.hp_max = m['hp']
        self.dueno = dueno
        self.hasta = time.monotonic() + max(5, segundos)
        self.nombre = f"{m['nombre']} ({dueno.nombre})"

    def vista(self):
        return dict(super().vista(), dueno=self.dueno.id)

    def morir(self, asesino):
        self.muerto = True
        self.mapa.difundir({'t': 'muere', 'id': self.id})
        self.mapa.mundo.programar(1.2, lambda: self.mapa.quitar(self))

    def tick(self, ahora, dt):
        if self.muerto:
            return
        d = self.dueno
        if ahora >= self.hasta or d.muerto or d.mapa is not self.mapa or self.dueno.mapa.ents.get(d.id) is not d:
            self.muerto = True
            self.mapa.quitar(self)
            return
        self.avanzar(dt)
        o = self.objetivo
        if o is None or o.muerto or o.mapa is not self.mapa:
            o = d.objetivo if isinstance(d.objetivo, Monstruo) and not isinstance(d.objetivo, Invocacion) else None
            if o is None:
                cerca = [e for e in self.mapa.ents.values() if isinstance(e, Monstruo) and not isinstance(e, Invocacion)
                         and not e.muerto and e.objetivo is d and dist(e, d) <= 8]
                o = min(cerca, key=lambda e: dist(e, self)) if cerca else None
            self.objetivo = o
        if o is not None and not o.muerto:
            rango = max(1, self.m['rango_atk'] or 1)
            if dist(self, o) <= rango + 0.5:
                if self.ruta:
                    self.parar()
                if ahora >= self.prox_golpe:
                    self.prox_golpe = ahora + self.intervalo
                    self.dir = direccion(o.x - self.x, o.y - self.y)
                    hz = _hab._n(self.md.get('攻擊法術1'))
                    hd = self.mapa.mundo.c.hechizo_datos(hz) if hz and ahora >= getattr(self, 'prox_hz', 0) else None
                    if hd:
                        # su magia cada 後置時間 (Lava storm: 4 s); con 對象 自己 y 範圍, alrededor suyo
                        self.prox_hz = ahora + max(1, _hab._n(hd.get('後置時間')) / 1000)
                        destino = self if hd.get('對象') == '自己' and _hab._n(hd.get('範圍')) else o
                        if destino is self:
                            self.mapa.difundir({'t': 'lanza', 'id': self.id, 'tgt': o.id, 'x': o.x, 'y': o.y,
                                                'accion': 'cast', 'efecto': 0, 'ms': 0, 'hz': hz})
                    if not (hd and aplicar(self, destino, hz, self.mapa, principal=True)):
                        golpe(self, o)
            elif ahora >= self.prox:
                self.prox = ahora + 0.6
                ruta = self.mapa.camino(self.casilla(), o.casilla(), limite=1500, parar_a=int(rango))
                if ruta:
                    self.ir(ruta[:6])
        elif dist(self, d) > 3 and ahora >= self.prox:
            self.prox = ahora + 0.8
            ruta = self.mapa.camino(self.casilla(), d.casilla(), limite=1500, parar_a=2)
            if ruta:
                self.ir(ruta)


class Mascota(Invocacion):
    """Una mascota sacada (mascotas.py): sigue al dueño en su casilla de la formacion (pos 0..24 de la rejilla de 5 x 5,
    la 12 es el dueño) y pelea segun su modo (15 Aggro, 0 Support, -1 Safe). Usa las skills 技能1-4 de su forma que estan
    activadas y son de ataque (h: las de apoyo no las usa), cada 後置時間."""

    def __init__(self, dueno, mm, pos, x, y):
        import mascotas as _ms
        c = dueno.mapa.mundo.c
        fo = _ms.forma(c, mm['pid']) or {}
        st = _ms.stats(c, mm)
        m = self._dict(fo, mm, st, dueno)
        super().__init__(dueno.mapa, dueno, m, x, y, 10 ** 9)
        self.md = {'直接傷害': st['directo']}
        self.m_mascota = mm
        self.pos = pos
        self.nombre = mm['nombre']
        self.hp_max = st['hp_max']
        self.hp = max(1, min(self.hp_max, int(mm.get('hp') or self.hp_max)))
        self.st = st
        self.prox_skill = 0
        self.prox_aviso = 0
        self.cds_sec = {}

    @staticmethod
    def _dict(fo, mm, st, dueno):
        return {'id': int(mm['pid']), 'nombre': mm['nombre'], 'sprite': _hab._n(fo.get('圖號1')), 'nivel': mm['nivel'],
                'hp': st['hp_max'], 'atk': st['atk'], 'atk_var': st['atk_var'], 'def': st['def'], 'matk': st['matk'],
                'mdef': st['mdef'], 'precision': st['precision'], 'bloqueo': st['bloqueo'], 'critico': st['critico'],
                'vel_mov': max(_hab._n(fo.get('move_speed'), 90), 1), 'rango_mov': 0, 'vel_atk': _hab._n(fo.get('atk_speed'), 70),
                'rango_atk': max(1, _hab._n(fo.get('atk_range'), 1)), 'exp': 0, 'exp_skill': 0, 'botin': None,
                'agresivo': 0, 'hechizos': []}

    RES_M = {'res_fuego': 'res_fuego', 'res_rayo': 'res_rayo', 'res_hielo': 'res_hielo', 'res_corrosion': 'res_corrosion'}

    def stat(self, k):
        if k in self.RES_M:
            v = self.st.get(k, 0)
            for e in self.estados.values():
                v += e['mods'].get(k, 0)
            return v
        return super().stat(k)

    def vista(self):
        return dict(super().vista(), mascota=True, dueno_nombre=self.dueno.nombre)

    def actualizar(self, mm):
        """Subio de nivel: stats nuevos y la vida llena."""
        import mascotas as _ms
        c = self.mapa.mundo.c
        self.st = _ms.stats(c, mm)
        self.m.update(self._dict(_ms.forma(c, mm['pid']) or {}, mm, self.st, self.dueno))
        self.hp = self.hp_max = self.st['hp_max']
        self.mapa.difundir({'t': 'hp', 'id': self.id, 'hp': 100})

    def cambiar_forma(self, mm):
        """Otra forma (otro dibujo): se vuelve a poner en el mapa."""
        self.actualizar(mm)
        self.nombre = mm['nombre']
        mapa = self.mapa
        mapa.quitar(self)
        self.muerto = False
        mapa.poner(self)

    def morir(self, asesino):
        import mascotas as _ms
        if self.muerto:
            return
        self.muerto = True
        self.mapa.difundir({'t': 'muere', 'id': self.id})
        self.mapa.mundo.programar(1.2, lambda: self.mapa.quitar(self) if self.mapa.ents.get(self.id) is self else None)
        s = getattr(self.dueno, 'sesion', None)
        if s is not None:
            _ms.murio(s, self)

    def _lugar(self):
        d = self.dueno
        return int(round(d.x)) + (self.pos % 5 - 2), int(round(d.y)) + (self.pos // 5 - 2)

    def tick(self, ahora, dt):
        if self.muerto:
            return
        d = self.dueno
        s = getattr(d, 'sesion', None)
        if s is None or d.mapa is not self.mapa or self.mapa.ents.get(d.id) is not d:
            return                                  # el dueño se fue: mascotas.recolocar la vuelve a poner
        if self.estados and ahora >= self.prox_estados:
            self.prox_estados = ahora + 0.25
            self._tick_estados(ahora)
            if self.muerto:
                return
        self.avanzar(dt)
        ia = self.m_mascota.get('ia', 0)
        o = self.objetivo
        if ia == -1 or d.muerto:                    # Safe: no pelea, sigue al dueño
            o = self.objetivo = None
        elif o is None or o.muerto or o.mapa is not self.mapa or dist(o, d) > 12:
            o = d.objetivo if isinstance(d.objetivo, Monstruo) and not isinstance(d.objetivo, Invocacion) and not d.objetivo.muerto else None
            if o is None:
                cerca = [e for e in self.mapa.ents.values() if isinstance(e, Monstruo) and not isinstance(e, Invocacion)
                         and not e.muerto and (e.objetivo is d or e.objetivo is self) and dist(e, d) <= 8]
                if not cerca and ia == 15:          # Aggro: lo que se acerca
                    cerca = [e for e in self.mapa.ents.values() if isinstance(e, Monstruo) and not isinstance(e, Invocacion)
                             and not e.muerto and dist(e, self) <= 5]
                o = min(cerca, key=lambda e: dist(e, self)) if cerca else None
            self.objetivo = o
        if o is not None:
            rango = max(1, self.m['rango_atk'] or 1)
            if self._skill(o, ahora):
                return
            if dist(self, o) <= rango + 0.5:
                if self.ruta:
                    self.parar()
                if ahora >= self.prox_golpe:
                    self.prox_golpe = ahora + self.intervalo
                    self.dir = direccion(o.x - self.x, o.y - self.y)
                    golpe(self, o)
            elif ahora >= self.prox:
                self.prox = ahora + 0.5
                ruta = self.mapa.camino(self.casilla(), o.casilla(), limite=1500, parar_a=int(rango))
                if ruta:
                    self.ir(ruta[:6])
            return
        lx, ly = self._lugar()
        if math.hypot(self.x - lx, self.y - ly) > 1.5 and ahora >= self.prox:
            self.prox = ahora + 0.4
            if math.hypot(self.x - d.x, self.y - d.y) > 25:          # quedo muy lejos: aparece al lado
                self.x, self.y = float(d.x), float(d.y)
                self.parar()
                return
            destino = (lx, ly) if self.mapa.libre(lx, ly) else d.casilla()
            ruta = self.mapa.camino(self.casilla(), destino, limite=1500, parar_a=0 if destino == (lx, ly) else 1)
            if ruta:
                self.ir(ruta, vel=max(self.vel_base, d.vel * 1.15))

    def _skill(self, o, ahora):
        """Una skill activada y de ataque si esta a tiro (cada 後置時間, h: minimo 3 s)."""
        if ahora < self.prox_skill:
            return False
        c = self.mapa.mundo.c
        fo = (__import__('mascotas').forma(c, self.m_mascota['pid']) or {})
        sk = self.m_mascota.get('sk') or [1, 1, 1, 1]
        # los secretos puestos (mascotas_avanzado.py, h): los pasivos (對象 自己) se los pone en pelea si no los tiene
        secretos = __import__('mascotas_avanzado').secretos_de(self.m_mascota)
        for hz in secretos:
            hd = c.hechizo_datos(hz) or {}
            if hd.get('攻擊型') != _hab.SI and hd.get('對象') == '自己':
                clave = _hab._n(hd.get('高權位')) or -hz
                if clave not in self.estados and ahora >= self.cds_sec.get(hz, 0):
                    self.cds_sec[hz] = ahora + max(3, _hab._n(hd.get('後置時間')) / 1000)
                    self.poner_estado(self, hz, hd)
        lista = [(i, _hab._n(fo.get(f'技能{i + 1}'))) for i in range(4)] + [(None, hz) for hz in secretos]
        for i, hz in lista:
            if not hz or (i is not None and not sk[i]):
                continue
            hd = c.hechizo_datos(hz) or {}
            if hd.get('攻擊型') != _hab.SI:
                continue
            alcance = max(1, _hab._n(hd.get('施法距離')) or (c.hechizo(hz) or {}).get('rango') or 1)
            if dist(self, o) > alcance + 0.5:
                continue
            self.prox_skill = ahora + max(3, _hab._n(hd.get('後置時間')) / 1000)
            if self.ruta:
                self.parar()
            self.dir = direccion(o.x - self.x, o.y - self.y)
            h = c.hechizo(hz) or {}
            self.mapa.difundir({'t': 'lanza', 'id': self.id, 'tgt': o.id, 'x': o.x, 'y': o.y, 'accion': 'cast',
                                'efecto': h.get('efecto') or 0, 'ms': 0, 'hz': hz})
            aplicar(self, o, hz, self.mapa, principal=True)
            return True
        self.prox_skill = ahora + 1
        return False


def crear_mascota(j, mm, pos):
    """La entidad de la mascota mm al lado de j (en su casilla de la formacion si esta libre)."""
    mapa = j.mapa
    lx, ly = int(round(j.x)) + (pos % 5 - 2), int(round(j.y)) + (pos // 5 - 2)
    x, y = (lx, ly) if mapa.libre(lx, ly) else mapa.libre_cerca(int(round(j.x)), int(round(j.y)), 3)
    e = Mascota(j, mm, pos, x, y)
    mapa.poner(e)
    return e


def invocar(j, d, h, centro, mapa):
    c = mapa.mundo.c
    m = c.monstruo(_hab._n(d.get('動態參數1')))
    if not m:
        j.sesion.aviso(f"{h.get('nombre', 'That skill')}: nothing answers the call.", 'malo')
        return False
    x, y = mapa.libre_cerca(int(round(centro[0])), int(round(centro[1])), 4)
    for e in list(mapa.ents.values()):          # una invocacion por dueno y hechizo
        if isinstance(e, Invocacion) and e.dueno is j and e.m['id'] == m['id']:
            mapa.quitar(e)
    inv = Invocacion(mapa, j, m, x, y, _hab._n(d.get('動態參數2'), 30))
    mapa.poner(inv)
    mapa.difundir({'t': 'efecto_suelo', 'src': j.id, 'x': x, 'y': y, 'efecto': h.get('efecto') or 0, 'hz': h.get('id')})
    return True


def _gremio_logo(j):
    import gremio as _gr
    s = getattr(j, 'sesion', None)
    return _gr.logo_de(s.mundo, j.p) if s is not None and getattr(s, 'mundo', None) else None


def _gremio_nombre(j):
    """El nombre del gremio sobre la cabeza (S->C 4 +0x2ee)."""
    import gremio as _gr
    s = getattr(j, 'sesion', None)
    return _gr.nombre_de(s.mundo, j.p) if s is not None and getattr(s, 'mundo', None) else ''


class Jugador(Ent):
    tipo = 'jugador'

    def __init__(self, mapa, sesion, p):
        super().__init__(mapa, p['nombre'], p['x'], p['y'], 7)
        self.sesion, self.p = sesion, p
        self.objetivo = None
        self.prox_golpe = 0
        self.ultimo_combate = 0
        self.prox_regen = time.monotonic() + 3
        self.sentado = False
        self.capas = []
        self.cds = {}                # grupo de habilidad -> cuando se puede volver a usar
        self.prox_hab = 0
        self.hab_pend = None         # (grupo, objetivo, x, y): caminando para quedar a tiro
        self.prox_buffs = 0
        self.disparos = {}           # hechizo disparador -> ultima vez (最短觸發間隔)
        self.recalcular()

    @property
    def c(self):
        return self.mapa.mundo.c

    def recalcular(self):
        self.d = _pj.derivados(self.c, self.p)
        if self.d['vel'] != self.vel and self.mapa.ents.get(self.id) is self:
            self.mapa.difundir({'t': 'vel', 'id': self.id, 'vel': round(self.d['vel'], 4),
                                'vp': int(self.d['vel'] * 32 + 0.5)})
        self.vel = self.d['vel']
        self.p['hp'] = min(self.p['hp'], self.d['hp_max'])
        self.p['mp'] = min(self.p['mp'], self.d['mp_max'])

    def vista(self):
        return dict(super().vista(), capas=self.capas, nivel=self.p['nivel'], arma=getattr(self, 'arma', ''),
                    hp=round(100 * self.p['hp'] / max(1, self.d['hp_max'])), muerto=self.muerto,
                    sentado=self.sentado, clase=self.p.get('clase', 0),
                    reclutando=getattr(self.sesion, 'reclutando', None), titulo=self.p.get('titulo') or '',
                    puesto=__import__('puesto').cartel(self.sesion),
                    snd=getattr(self, 'snd', None), genero=self.p.get('genero'),
                    liga=_gremio_nombre(self),          # la linea 13009 Guild de la placa (scene.js e.liga)
                    glogo=_gremio_logo(self),
                    efectos=_hab.buffs_vista(self.c, self.p),   # los buffs (y su 顯示效果) para quien recien lo ve
                    bando=_bandos.lado_jugador(self),   # el lado en un campo de batalla (PvP, campo.js)
                    **_dota.vista_jugador(self))        # el heroe del DotA: su escala y su proyectil

    def stat(self, k):
        return self.d.get(k, 0)

    def hp_max_(self):
        return self.d['hp_max']

    def hp_actual(self):
        return self.p['hp']

    def mandar(self, msg):
        self.sesion.mandar(msg)

    def yo(self):
        self.mandar({'t': 'yo', 'hp': self.p['hp'], 'hp_max': self.d['hp_max'], 'mp': self.p['mp'],
                     'mp_max': self.d['mp_max'], 'nivel': self.p['nivel'], 'exp': self.p['exp'],
                     'exp_nivel': self.c.exp_nivel(self.p['nivel']), 'exp_sig': self.c.exp_nivel(self.p['nivel'] + 1),
                     'oro': self.p['oro'], 'sp': self.p.get('sp', 0), 'lamparas': self.d['lamparas'],
                     'sp_lampara': self.c.regla('sp_por_lampara'), 'bp': self.p.get('bp', 0), 'bp_max': self.d.get('bp_max', 0)})

    def curar(self, hp=0, mp=0, efecto=0, src=None, item=False):
        dh = max(0, min(int(hp), self.d['hp_max'] - self.p['hp']))
        dm = max(0, min(int(mp), self.d['mp_max'] - self.p['mp']))
        self.p['hp'] += dh
        self.p['mp'] += dm
        self.yo()
        m = {'t': 'cura', 'src': (src or self).id, 'tgt': self.id, 'valor': dh, 'mp': dm,
             'efecto': efecto, 'hp': round(100 * self.p['hp'] / self.d['hp_max'])}
        if item:
            m['item'] = True             # una pocion: el cliente corre su efecto (no hubo 'lanza')
        self.mapa.difundir(m)

    def tick(self, ahora, dt):
        if self.muerto:
            return
        bs = self.bits() if self.p.get('buffs') else ()
        if bs and (_hab.B_INMOVIL in bs or _hab.B_ATADO in bs) and self.ruta:
            self.parar()
        llego = self.avanzar(dt)
        cas = self.casilla()
        if cas != getattr(self, 'ultima_casilla', None):
            self.ultima_casilla = cas
            if not llego:
                self.sesion.pisar(*cas)          # 踏入 al pasar
        if llego:
            self.sesion.en_casilla(*self.casilla())
        self.p['x'], self.p['y'] = int(round(self.x)), int(round(self.y))
        if self.hab_pend:
            self._seguir_pendiente(ahora)
        if ahora >= self.prox_buffs:
            self.prox_buffs = ahora + 1
            self._tick_buffs()
        if ahora >= getattr(self, '_prox_gremio', 0):  # las habilidades pasivas del gremio (gremio_skills.py)
            self._prox_gremio = ahora + 30
            _gsk.tick(self.sesion, ahora)
        o = self.objetivo
        if bs and (_hab.B_INMOVIL in bs or _hab.B_SIN_GOLPE in bs):
            o = None
        if o is not None and not self.hab_pend:
            if o.muerto or o.mapa is not self.mapa:
                self.objetivo = None
            elif dist(self, o) <= self.d['rango'] + 0.5:          # el cliente: distancia euclidea <= alcance + 0.5 (docs/re/MAO_CLIENT_BINARY.md)
                if self.ruta:
                    self.parar()
                if ahora >= self.prox_golpe:
                    self.prox_golpe = ahora + self.d['intervalo_ms'] / 1000
                    self.dir = direccion(o.x - self.x, o.y - self.y)
                    golpe(self, o)
            elif ahora >= getattr(self, '_prox_persecucion', 0):
                self._prox_persecucion = ahora + 0.5
                ruta = self.mapa.camino(self.casilla(), o.casilla(), limite=4000, parar_a=max(1, int(self.d['rango'])))
                if ruta:
                    self.ir(ruta)
        if ahora >= self.prox_regen and not self.p.get('dota'):
            R = self.c.regla
            self.prox_regen = ahora + R('regen_cada_s')
            if ahora - self.ultimo_combate > R('regen_fuera_combate_s') or self.sentado:
                f = R('regen_sentado_mult') if self.sentado else 1
                hp = min(self.d['hp_max'], self.p['hp'] + max(1, int(self.d['hp_max'] * R('regen_hp_pct') * f / 100)))
                mp = min(self.d['mp_max'], self.p['mp'] + max(1, int(self.d['mp_max'] * R('regen_mp_pct') * f / 100)))
                if (hp, mp) != (self.p['hp'], self.p['mp']):
                    dh, dm = hp - self.p['hp'], mp - self.p['mp']
                    self.p['hp'], self.p['mp'] = hp, mp
                    self.yo()
                    self.mapa.difundir({'t': 'cura', 'src': self.id, 'tgt': self.id, 'valor': dh, 'mp': dm,
                                        'regen': True, 'hp': round(100 * hp / self.d['hp_max'])})

    def bits(self):
        """Los bits de 魔法狀態 de los buffs puestos (Ice Barrier: 1,2,3,12...)."""
        out = set()
        ahora = time.time()
        for b in self.p.get('buffs') or []:
            if b.get('hasta', 0) > ahora:
                out |= _hab.bits(self.c.hechizo_datos(b['hz']))
        return out

    def invisible(self):
        return bool(self.bits() & {_hab.B_INVISIBLE, _hab.B_SIGILO})

    def sumar_sp(self, n):
        tope = self.d['lamparas'] * self.c.regla('sp_por_lampara')
        sp = max(0, min(tope, int(self.p.get('sp', 0)) + int(n)))
        if sp != self.p.get('sp', 0):
            self.p['sp'] = sp
            self.yo()

    def sumar_bp(self, n):
        bp = max(0, min(self.d.get('bp_max', 0), int(self.p.get('bp', 0)) + int(n)))
        if bp != self.p.get('bp', 0):
            self.p['bp'] = bp
            self.yo()

    def recibir(self, atacante, dano):
        self.ultimo_combate = time.monotonic()
        if self.p.get('dota'):
            _dota.golpe_a_heroe(self, atacante)          # las asistencias
            dano = _dota.dano_moral(self.mapa, atacante, dano)   # el modo moral
        self.asesino = atacante.nombre if atacante else ''
        self.asesino_j = atacante if isinstance(atacante, Jugador) else None
        self.asesino_mid = atacante.m.get('id') if isinstance(atacante, Monstruo) else None
        if atacante is not None and not self.muerto:
            self.sumar_sp(self.c.regla('sp_al_recibir'))
        if self.sentado:
            self.sentado = False
            self.mapa.difundir({'t': 'sentado', 'id': self.id, 'si': False})
        dano = self._escudos(dano)
        self.p['hp'] = max(0, self.p['hp'] - dano)
        self.yo()
        if self.p['hp'] <= 0:
            return self.morir()
        if isinstance(atacante, Monstruo) and not atacante.muerto:
            disparar(self, atacante, ('受擊觸發',))
        if atacante is not None and self.sesion is not None:
            _dur.al_recibir(self.sesion)

    def _escudos(self, dano):
        """Los buffs con 護盾類型 se comen el dano antes que la vida (habilidades.poner_buff): 吸收盾 hasta su resto;
        法力盾 ademas gasta MP (護盾參數 / escudo_mp_div por punto, h) y sin MP no cubre. Al gastarse, el buff se va."""
        if dano <= 0:
            return dano
        ahora = time.time()
        cambio = False
        for b in self.p.get('buffs') or []:
            if dano <= 0:
                break
            if b.get('escudo') is None or b.get('hasta', 0) <= ahora:
                continue
            tapa = min(dano, int(b['escudo']))
            if b.get('escudo_mp'):
                por = b['escudo_mp'] / max(1, self.c.regla('escudo_mp_div') or 10)
                tapa = min(tapa, int(self.p.get('mp', 0) / por) if por > 0 else tapa)
                self.p['mp'] = max(0, int(self.p.get('mp', 0) - round(tapa * por)))
            if tapa <= 0:
                continue
            b['escudo'] = int(b['escudo']) - tapa
            dano -= tapa
            if b['escudo'] <= 0:
                b['hasta'] = 0                       # roto
            cambio = True
        if cambio:
            self.p['buffs'] = [b for b in self.p['buffs'] if b.get('hasta', 0) > ahora]
            self._mandar_buffs()
        return dano

    def _revivir_disparado(self):
        """死亡觸發 que revive (觸發法術 con 公式 6 sobre uno mismo: Consciousness, Unyielding, [President] Automatic
        Resurrection 80 / 100 %): las pasivas, los buffs vigentes y el equipo. Devuelve el % de vida o 0."""
        c = self.c
        fuentes = []
        for g in list(self.p.get('hab') or {}):
            info = _hab.grupo(c, g)
            if info and info['pasiva'] and _hab.usable(c, self.p, g):
                hz = _hab.hechizo_actual(c, self.p, g)
                if hz:
                    fuentes.append(hz)
        ahora = time.time()
        fuentes += [b['hz'] for b in self.p.get('buffs') or [] if b.get('hasta', 0) > ahora]
        mono = time.monotonic()
        for hz in fuentes:
            d = c.hechizo_datos(hz) or {}
            if d.get('觸發方式') != '死亡觸發' or mono < self.disparos.get(hz, 0):
                continue
            td = c.hechizo_datos(_hab._n(d.get('觸發法術'))) or {}
            if _hab._n(td.get('公式')) != 6 or td.get('對象') != '自己':
                continue
            prob = _hab._n(d.get('觸發機率'))
            if random.random() * 100 >= (prob if prob <= 100 else prob / 100):
                continue
            self.disparos[hz] = mono + max(1, _hab._n(d.get('最短觸發間隔')) or 1)
            return max(1, _hab._n(td.get('動態參數1'), 50)), _hab._n(d.get('觸發法術'))
        return 0, 0

    def morir(self):
        revive, th = self._revivir_disparado()
        self.muerto = True
        self.ruta, self.objetivo = [], None
        if getattr(self, 'asesino_mid', None):
            _logros.evento(self.sesion, 'muere_por', self.asesino_mid)     # 被指定編號怪物擊殺次數
        self.mapa.difundir({'t': 'muere', 'id': self.id})
        self.mandar({'t': 'aviso', 'texto': self.c.s(991, getattr(self, 'asesino', ''), defecto='You were defeated by %s.'),
                     'tipo': 'malo'})
        _dur.al_morir(self.sesion)
        self.sesion.al_morir()
        if revive:
            ses, mapa = self.sesion, self.mapa
            nombre = (self.c.hechizo(th) or {}).get('nombre', '')

            def volver():
                if ses.j is self and self.muerto and self.mapa is mapa and ses.revivir_aqui(revive):
                    ses.j.mapa.difundir({'t': 'efecto', 'id': ses.j.id, 'efecto': (self.c.hechizo(th) or {}).get('efecto') or 0,
                                         'hz': th})
                    ses.aviso(f'{nombre}: you rise again!', 'sistema')
            mapa.mundo.programar(self.c.regla('revivir_auto_s') or 2, volver)
        # el Statue Of Susheng Goddess (msg 31964: "when you fall to the enemy's blade ... a statue of the Goddess of
        # Resurrection will occasionally appear inside your backpack"): lleva al Hall of Valor (mapa 188). Cuanto es
        # "occasionally" no se sabe (h). Fuera de las etapas y no en el mismo Hall of Valor.
        pct = self.c.regla('estatua_valor_pct') or 0
        item = self.c.regla('estatua_valor_item')
        if pct and item and self.mapa.id != 188 and not getattr(self.mapa, 'etapa', None) and random.random() * 100 < pct \
                and self.c.item(item) and _items.agregar(self.c, self.p, item, 1) < 1:
            nm = (self.c.item(item) or {}).get('nombre', '')
            self.mandar({'t': 'aviso', 'texto': f'A {nm} appeared in your backpack...', 'tipo': 'sistema'})
            self.mandar(_items.vista(self.c, self.p))

    def mato(self, m):
        """El premio de una muerte: experiencia (y de habilidad), oro y botin. En equipo
        (equipo.py) se reparte entre los que estan cerca segun el modo del equipo."""
        import equipo as _eq
        c = self.c
        dif = getattr(m.mapa, 'dif', 0)
        exp = max(1, int(m.m['exp'] * c.regla('exp_mult') * (_etapas.mult(c, 'dif_exp', dif) if dif else 1)))
        eh = int((m.m.get('exp_skill') or 0) * c.regla('exp_hab_mult'))
        eq = _eq.de(self.sesion)
        socios = eq.cerca(self, m) if eq else [self]
        f_exp, f_botin = _eq.bonos(c, len(socios))
        # 一般掉寶 siempre; en una etapa Advanced / Excellent ademas 特殊掉寶1 / 特殊掉寶2 ("you have a chance to [extra] obtain
        # the following props": tooltips de 47003 / 47004 del libro de BOSS)
        f = f_botin * self.d.get('x_botin', 1) * (1 + _amigos.bono_botin(self.sesion) / 100)   # amigos conectados
        f *= _gsk.botin(self.sesion)                 # Exclusive Benefits (gremio_skills.py)
        import territorios as _terr
        f_terr = _terr.bono(self.sesion, m.mapa.id)   # en un territorio del gremio (h)
        f *= f_terr
        exp = int(exp * f_terr)
        oro, botin = _items.tirar_botin(c, m.m, f)
        especial = _hab._n(m.md.get(f'特殊掉寶{dif}')) if dif in (1, 2) else 0
        if especial:
            botin = botin + _items.tirar_botin(c, dict(m.m, botin=especial), f)[1]
        # los atributos verdes de lo que cae (verdes.py: serv_drop adv_probk de la tabla, adv.xml al nivel del monstruo),
        # con el 綠字率 del que mata
        import verdes as _ver
        mult_v = (100 + self.d.get('verde_pct', 0)) / 100
        botin = [(i, n, {'verdes': vs}) if (vs := _ver.para_drop(c, i, m.m.get('nivel') or 1, m.m.get('botin') or 0, mult_v)) else (i, n)
                 for i, n in botin]
        premios = {o: [0, 0, 0, []] for o in socios}          # exp, exp de habilidad, oro, objetos
        if eq and len(socios) > 1 and eq.modo in _eq.REPARTE_EXP:
            parte_e = max(1, -(-int(exp * f_exp) // len(socios)))
            parte_h = -(-int(eh * f_exp) // len(socios)) if eh else 0
            for o in socios:
                premios[o][0], premios[o][1] = parte_e, parte_h
        else:
            premios[self][0], premios[self][1] = exp, eh
        if eq and len(socios) > 1 and eq.modo in _eq.REPARTE_BOTIN:
            for o in socios:
                premios[o][2] = oro // len(socios)
            premios[self][2] += oro - oro // len(socios) * len(socios)
            for it in botin:
                premios[eq.siguiente(socios)][3].append(it)
        else:
            premios[self][2], premios[self][3] = oro, botin
        import amor as _amor
        _amor.al_matar(self.sesion)                   # (h) el favor del diario de amor con el amante en el equipo
        for o, (e, h, g, its) in premios.items():
            o.cobrar(e, h, g, its)
            if e:
                import mascotas as _ms
                _ms.ganar_exp(o.sesion, e)            # las mascotas sacadas de cada uno
        for o in socios:
            o.sesion.contar_muerte(m.m['id'])
            if m.md.get('王') == _hab.SI:              # el libro de BOSS (jefes.py, S->C 322)
                import jefes as _jefes
                _jefes.contar(o.sesion, m.m['id'], dif)

    def cobrar(self, exp, eh, oro, botin):
        c = self.c
        msgs = []
        exp = int(exp * self.d.get('x_exp', 1))          # los buffs de 經驗加倍 / 技能經驗加倍 de cada uno
        eh = int(eh * self.d.get('x_exp_hab', 1))
        subio = False
        if exp:
            subio = _pj.ganar_exp(c, self.p, exp)
            msgs.append(c.s(501, exp, defecto='Gained %s EXP.') or f'Gained {exp:,} EXP.')
        # 技能經驗 de monster.xml (string 503 "Gain %s skill experience points.")
        eh = _hab.ganar_exp(c, self.p, eh) if eh else 0
        if eh:
            msgs.append(c.s(503, eh, defecto='Gained %s skill experience.'))
        if oro:
            self.p['oro'] += oro
            msgs.append(f'Gained {oro:,} silver.')
        ganado = []                                                # (REMAO) para el aviso de botin de la interfaz moderna
        for item, cant, *extra in botin:
            _logros.evento(self.sesion, 'botin', item, cant)       # 打到指定物品和數量
            info = _items.info(c, item) or {}
            nm = info.get('nombre', item)
            if extra and extra[0]:                                 # con verdes: entra entero en su casilla
                ok = _items.colocar(c, self.p, {'item': item, 'cant': cant, **extra[0]})
                msgs.append(f"Obtained {nm}." if ok else 'Your backpack is full.')
            else:
                ok = _items.agregar(c, self.p, item, cant) < cant
                msgs.append(f"Obtained {nm}{f' x{cant}' if cant > 1 else ''}." if ok else 'Your backpack is full.')
            if ok and not _items.oculto(c, item):
                ganado.append({'id': item, 'nombre': nm, 'icono': info.get('icono'), 'cant': cant, 'verde': bool(extra and extra[0])})
        for t in msgs:
            self.mandar({'t': 'aviso', 'texto': t, 'tipo': 'sistema'})
        if exp or oro or ganado:
            self.mandar({'t': 'ganancia', 'exp': exp, 'oro': oro, 'items': ganado})
        if subio:
            _logros.revisar(self.sesion, [_logros.NIVEL])
            self.recalcular()
            self.p['hp'], self.p['mp'] = self.d['hp_max'], self.d['mp_max']
            self.mapa.difundir({'t': 'efecto', 'id': self.id, 'efecto': 'nivel'})
            self.mandar({'t': 'aviso', 'texto': f"Congratulations! You have reached level {self.p['nivel']}.", 'tipo': 'nivel'})
            self.mandar({'t': 'ficha', **_pj.ficha(c, self.p, self.d)})
        if exp or eh or oro or botin:
            self.yo()
        if eh or exp:
            self.mandar(_hab.vista(c, self.p))
        if botin:
            self.mandar(_items.vista(c, self.p))

    # ---------------------------------------------------------------- habilidades
    def lanzar(self, grupo, tgt=None, x=None, y=None):
        """Usa la habilidad `grupo` (su nivel aprendido). Devuelve un texto de
        error o None. Si el objetivo esta lejos, camina y la usa al llegar."""
        c, R = self.c, self.c.regla
        if self.muerto:
            return None
        hz = _hab.hechizo_actual(c, self.p, grupo)
        info = _hab.grupo(c, grupo)
        if not hz or not info or info['pasiva']:
            return 'You have not learned that skill.'
        if not _hab.usable(c, self.p, grupo):
            return ('Put that secret skill in a Mysteries slot first.' if info['secreta']
                    else 'Your class cannot use that skill.')
        d = c.hechizo_datos(hz) or {}
        ahora = time.monotonic()
        if ahora < self.cds.get(int(grupo), 0):
            return 'That skill is not ready yet.'
        if ahora < self.prox_hab:
            return None
        err = _hab.arma_ok(c, self.p, d)
        if err:
            return err
        bs = self.bits()
        if bs & {_hab.B_INMOVIL, _hab.B_SILENCIO, _hab.B_SELLO}:
            return 'You cannot use skills right now.'
        mp = _hab.costo_mp(d, self.d['mp_max'])
        if self.p['mp'] < mp:
            return 'Not enough MP.'
        costo_hp = _hab._n(d.get('消耗HP'))
        if costo_hp and d.get('消耗HP定義') in ('最大值百分比', '百分比'):
            costo_hp = self.d['hp_max'] * costo_hp // 100
        if costo_hp and self.p['hp'] <= costo_hp:
            return 'Not enough HP.'
        if _hab.sp_interno(c, _hab._n(d.get('消耗SP燈'))) > self.p.get('sp', 0):
            return 'Not enough SP (fill your lamps by fighting).'
        if _hab._n(d.get('消耗BP')) > self.p.get('bp', 0):
            return 'Not enough BP.'
        obj = d.get('對象', '')
        ataque = d.get('攻擊型') == _hab.SI
        t, punto = None, None
        if obj == '角色':
            o = self.mapa.ents.get(int(tgt)) if tgt else None
            if ataque:
                o = o if es_blanco(self, o) else (self.objetivo if es_blanco(self, self.objetivo) else None)
                if not o or o.muerto:
                    return 'Select a target first.'
                t = o
            else:
                t = o if isinstance(o, Jugador) and not o.muerto else self
        elif obj == '只有寵物':
            # Pet Breeding (公式 32): una mascota propia sacada (la elegida o, si hay una sola, esa)
            mias = [e for e in (getattr(self.sesion, 'mascotas', None) or {}).values() if e is not None and not e.muerto]
            o = self.mapa.ents.get(int(tgt)) if tgt else None
            t = o if o in mias else (mias[0] if len(mias) == 1 else None)
            if t is None:
                return 'Select one of your pets first.' if mias else 'Summon a pet first.'
        elif obj == '屍體':
            # Revival (公式 6): un jugador caido
            o = self.mapa.ents.get(int(tgt)) if tgt else None
            if not isinstance(o, Jugador) or not o.muerto or o is self:
                return 'Select a fallen player.'
            t = o
        elif obj.startswith('地面'):
            if x is not None and y is not None:
                punto = (float(x), float(y))
            elif isinstance(self.objetivo, Ent) and not self.objetivo.muerto:
                punto = (self.objetivo.x, self.objetivo.y)
            else:
                return 'Choose a spot on the ground (point at it and press the key).'
        else:
            t = self
        rango = _hab._n(d.get('射程'))
        movil = obj.startswith('地面') and _hab._n(d.get('公式')) in (7, 24)       # Rush, Swiftness: se mueve hasta ahi
        if t is not None and t is not self:
            lejos = dist(self, t) > max(1, rango) + 0.5
        elif punto and not movil:
            lejos = max(abs(punto[0] - self.x), abs(punto[1] - self.y)) > max(1, rango) + 0.6
        else:
            lejos = False
        if lejos:
            self.hab_pend = (int(grupo), t.id if t is not None else None, x, y)
            self._prox_pend = 0
            self.objetivo = None
            return None
        self.hab_pend = None
        self._ejecutar(int(grupo), hz, d, t, punto, mp, ahora)
        return None

    def usar_hechizo(self, hz, tgt=None, x=None, y=None, clave=None):
        """El 常駐法術 de un objeto (使用公式 27 y los que no traen 使用公式): Angel Wings, los pergaminos de
        ciudad (公式 16), Burden Bash del pergamino de secreto, Chick Missile, los cojines... Se lanza como una
        habilidad (casteo, 命中時間, efecto de magic.so) sin aprenderla; gasta lo que diga (消耗MP, 消耗SP燈).
        El enfriamiento es por 高權位 (h: "Life Crystal and Red Potion share CD"). Devuelve un error o None."""
        c = self.c
        if self.muerto:
            return 'You cannot do that now.'
        d = c.hechizo_datos(hz) or {}
        h = c.hechizo(hz) or {}
        if not d:
            return 'Nothing happens.'
        ahora = time.monotonic()
        clave = clave or ('item', _hab._n(d.get('高權位')) or -int(hz))
        if ahora < self.cds.get(clave, 0):
            return 'That item is not ready yet.'
        if ahora < self.prox_hab:
            return 'You are busy.'
        if self.bits() & {_hab.B_INMOVIL, _hab.B_SILENCIO, _hab.B_SELLO} and _hab._n(d.get('公式')) != 2:
            return 'You cannot use that right now.'
        mp = _hab.costo_mp(d, self.d['mp_max'])
        if self.p['mp'] < mp:
            return 'Not enough MP.'
        if _hab.sp_interno(c, _hab._n(d.get('消耗SP燈'))) > self.p.get('sp', 0):
            return 'Not enough SP (fill your lamps by fighting).'
        obj = d.get('對象', '')
        ataque = d.get('攻擊型') == _hab.SI
        t, punto = None, None
        if obj == '角色':
            o = self.mapa.ents.get(int(tgt)) if tgt else None
            if ataque:
                o = o if es_blanco(self, o) else (self.objetivo if es_blanco(self, self.objetivo) else None)
                if not o or o.muerto:
                    return 'Select a target first.'
                t = o
            else:
                t = o if isinstance(o, Jugador) and not o.muerto else self
        elif obj.startswith('地面'):
            punto = (float(x), float(y)) if x is not None and y is not None else (self.x, self.y)
        else:
            t = self
        rango = max(1, _hab._n(d.get('射程')))
        if t is not None and t is not self and dist(self, t) > rango + 0.5:
            return 'Too far away.'
        self.cds[clave] = ahora + max(c.regla('hab_cd_min_ms'), _hab._n(d.get('後置時間'))) / 1000
        self._ejecutar(clave, hz, d, t, punto, mp, ahora, cd_cliente=False)
        return None

    def teletransportar(self, h, d):
        """公式 16 (Angel Wings, los pergaminos de ciudad, las piedras de teletransporte): 動態參數1 = el mapa
        (0 = el punto de reaparicion guardado) y 動態參數2 = el punto de ese mapa (Athenian Sanctuary Scroll:
        1 y 2, el mismo punto 2 de SET_REBORN_POINT de Athens)."""
        s = self.sesion
        mid, pid = _hab._n(d.get('動態參數1')), _hab._n(d.get('動態參數2'))
        if not mid:
            r = self.p.get('revivir') or {}
            mid = r.get('mapa') or self.c.regla('mapa_revivir')
            if r.get('x') is not None:
                return s.entrar_mapa(mid, r['x'], r['y'])
            pid = self.c.regla('punto_revivir')
        if not self.c.mapa(mid):
            return s.aviso('That area is not available yet.', 'malo')
        pts = self.c.punto(mid, pid) or self.c.punto(mid, 1) or []
        x, y = random.choice(pts) if pts else (None, None)
        s.entrar_mapa(mid, x, y)

    def _seguir_pendiente(self, ahora):
        g, tid, x, y = self.hab_pend
        t = self.mapa.ents.get(tid) if tid else None
        if tid and (t is None or t.muerto):
            self.hab_pend = None
            return
        hz = _hab.hechizo_actual(self.c, self.p, g)
        d = self.c.hechizo_datos(hz) if hz else None
        if not d:
            self.hab_pend = None
            return
        rango = max(1, _hab._n(d.get('射程')))
        cx, cy = (t.x, t.y) if t else (float(x), float(y))
        if max(abs(cx - self.x), abs(cy - self.y)) <= rango + 0.6:
            if self.ruta:
                self.parar()
            self.hab_pend = None
            err = self.lanzar(g, tid, x, y)
            if err:
                self.sesion.aviso(err, 'malo')
        elif ahora >= getattr(self, '_prox_pend', 0):
            self._prox_pend = ahora + 0.5
            ruta = self.mapa.camino(self.casilla(), (int(round(cx)), int(round(cy))), limite=4000, parar_a=int(rango))
            if ruta:
                self.ir(ruta)
            elif ruta is None:
                self.hab_pend = None

    def _ejecutar(self, g, hz, d, t, punto, mp, ahora, cd_cliente=True):
        c, R = self.c, self.c.regla
        h = c.hechizo(hz) or {}
        self.p['mp'] -= mp
        costo_hp = _hab._n(d.get('消耗HP'))
        if costo_hp and d.get('消耗HP定義') in ('最大值百分比', '百分比'):
            costo_hp = self.d['hp_max'] * costo_hp // 100
        self.p['hp'] = max(1, self.p['hp'] - costo_hp)
        self.p['sp'] = max(0, self.p.get('sp', 0) - _hab.sp_interno(c, _hab._n(d.get('消耗SP燈'))))
        self.p['bp'] = max(0, self.p.get('bp', 0) - _hab._n(d.get('消耗BP')))
        if _hab._n(d.get('BP')) > 0:
            self.sumar_bp(_hab._n(d.get('BP')))           # el medidor del Berserker / Fighter se llena al usarla
        cd = max(R('hab_cd_min_ms'), _hab._n(d.get('後置時間'))) / 1000
        pre = _hab._n(d.get('前置時間')) / 1000
        impacto = _hab._n(d.get('命中時間')) / 1000
        self.cds[g] = max(self.cds.get(g, 0), ahora + cd)
        self.prox_hab = ahora + max(R('hab_global_ms') / 1000, pre)
        self.prox_golpe = max(self.prox_golpe, ahora + pre + 0.4)
        if self.sentado:
            self.sentado = False
            self.mapa.difundir({'t': 'sentado', 'id': self.id, 'si': False})
        if self.ruta:
            self.parar()
        cx, cy = (t.x, t.y) if t is not None else punto if punto else (self.x, self.y)
        if (cx, cy) != (self.x, self.y):
            self.dir = direccion(cx - self.x, cy - self.y)
        ataque = d.get('攻擊型') == _hab.SI
        if ataque:
            self.ultimo_combate = time.monotonic()
            if isinstance(t, Monstruo):
                self.objetivo = t          # despues sigue con el golpe normal
        acc = {'att': 'att', 'cast': 'cast', 'sht': 'shoot'}.get(h.get('accion') or '', None)
        self.mapa.difundir({'t': 'lanza', 'id': self.id, 'tgt': t.id if t is not None and t is not self else 0,
                            'x': round(cx, 2), 'y': round(cy, 2), 'accion': acc, 'efecto': h.get('efecto') or 0,
                            'ms': int(pre * 1000), 'hechizo': hz, 'hz': hz, 'proyectil': d.get('射出型') == _hab.SI,
                            'impacto_ms': int(impacto * 1000)})
        if cd_cliente:
            self.mandar({'t': 'cd', 'grupo': g, 'ms': int(cd * 1000)})
        self.yo()
        mapa = self.mapa
        self.mapa.mundo.programar(pre + impacto, lambda: self._efecto(hz, d, h, t, (cx, cy), mapa))

    def _efecto(self, hz, d, h, t, centro, mapa, vez=1):
        if self.muerto or self.mapa is not mapa:
            return
        c = self.c
        obj = d.get('對象', '')
        formula = _hab._n(d.get('公式'))
        if formula == 16:
            return self.teletransportar(h, d)
        if formula == 18 and isinstance(self, Jugador):
            import amor as _amor                   # Love Call (6421): el conyuge viene si acepta
            return _amor.llamar(self.sesion)
        if formula == 6 and obj == '屍體':
            # Revival I..: 動態參數1 = el % de vida con que vuelve (h: "the higher the level, the more HP")
            if isinstance(t, Jugador) and t.muerto and t.mapa is mapa:
                t.sesion.revivir_aqui(max(1, _hab._n(d.get('動態參數1'), 5)))
                mapa = t.mapa
                t.sesion.j.mapa.difundir({'t': 'efecto', 'id': t.sesion.j.id, 'src': self.id, 'efecto': h.get('efecto') or 0,
                                          'hz': hz})
            return
        if obj.startswith('地面') and formula in (7, 24):
            return self._saltar(centro, max(1, _hab._n(d.get('射程'))), h)
        if formula == 14 and isinstance(t, Monstruo) and not t.muerto and dist(self, t) > 1.5:
            # Charge (公式 14, 射程 12): se lanza hasta quedar al lado del blanco (h)
            dx, dy = self.x - t.x, self.y - t.y
            n = max(abs(dx), abs(dy)) or 1
            self._saltar((t.x + dx / n, t.y + dy / n), max(1, _hab._n(d.get('射程'))) + 1, h)
        if d.get('攻擊型') == _hab.SI:
            area = _hab._n(d.get('範圍'))
            maxn = max(1, _hab._n(d.get('影響數量'), 1))
            if obj == '自己':
                centro = (self.x, self.y)
            blancos = [t] if (isinstance(t, Monstruo) or hostiles(self, t)) and not t.muerto else []
            if area > 0:
                # los monstruos (no las invocaciones ni los aliados de un campo de batalla) y los jugadores enemigos
                otros = [e for e in mapa.ents.values() if not e.muerto and e is not t
                         and ((isinstance(e, Monstruo) and not isinstance(e, Invocacion) and es_blanco(self, e))
                              or hostiles(self, e))
                         and max(abs(e.x - centro[0]), abs(e.y - centro[1])) <= area + 0.5]
                otros.sort(key=lambda e: abs(e.x - centro[0]) + abs(e.y - centro[1]))
                blancos += otros[:max(0, maxn - len(blancos))]
            for b in blancos:
                aplicar(self, b, hz, mapa, principal=True)
            if not blancos and obj.startswith('地面'):
                mapa.difundir({'t': 'efecto_suelo', 'src': self.id, 'x': centro[0], 'y': centro[1],
                               'efecto': h.get('efecto') or 0, 'hz': hz})
            # 連續發動: la habilidad se descarga otra vez (Addiction I = 2, Freezing Rain I = 4)
            veces = max(1, _hab._n(d.get('連續發動'), 1))
            if vez < veces and blancos:
                mapa.mundo.programar(0.35, lambda: self._efecto(hz, d, h, t if t and not t.muerto else None,
                                                                 centro, mapa, vez + 1))
            return
        if d.get('召喚型') == _hab.SI:
            return invocar(self, d, h, centro if obj.startswith('地面') else (self.x, self.y), mapa)
        if obj == '隊伍':
            # 對象 隊伍 (1128 hechizos): uno mismo y los companeros de equipo vivos en la misma copia, a
            # 範圍 casillas (h: sin 範圍, a equipo_radio)
            import equipo as _eq
            eq = _eq.de(self.sesion)
            r = _hab._n(d.get('範圍')) or c.regla('equipo_radio')
            destinos = [self] + [x.j for x in (eq.miembros if eq else []) if x.j is not None and x.j is not self
                                 and x.j.mapa is mapa and not x.j.muerto and dist(self, x.j) <= r + 0.5]
            hizo = False
            for b in destinos:
                hizo = aplicar(self, b, hz, mapa, principal=True) or hizo
            if not hizo:
                self.sesion.aviso(f"{h.get('nombre', 'That skill')}: its effect is not implemented yet.", 'malo')
            return
        destino = t if isinstance(t, Jugador) else self
        if not aplicar(self, destino, hz, mapa, principal=True):
            log.info('habilidad %s (%s) sin efecto implementado (公式 %s)', hz, h.get('nombre'), formula)
            self.sesion.aviso(f"{h.get('nombre', 'That skill')}: its effect is not implemented yet.", 'malo')

    def _saltar(self, centro, rango, h):
        """Rush / Swiftness (公式 24 / 7, 地面順發): hasta el punto, sin pasar paredes."""
        dx, dy = centro[0] - self.x, centro[1] - self.y
        lejos = max(abs(dx), abs(dy))
        if lejos > rango:
            dx, dy = dx * rango / lejos, dy * rango / lejos
        desde = self.casilla()
        mejor = desde
        pasos = int(max(abs(dx), abs(dy)) * 2) or 1
        for k in range(1, pasos + 1):
            q = (int(round(self.x + dx * k / pasos)), int(round(self.y + dy * k / pasos)))
            if not self.mapa.libre(*q) or not self.mapa.linea_libre(desde, q):
                break
            mejor = q
        self.ruta = []
        self.x, self.y = float(mejor[0]), float(mejor[1])
        self.mapa.difundir({'t': 'pos', 'id': self.id, 'x': self.x, 'y': self.y})
        self.mapa.difundir({'t': 'efecto_suelo', 'src': self.id, 'x': self.x, 'y': self.y, 'efecto': h.get('efecto') or 0,
                            'hz': h.get('id')})
        self.sesion.en_casilla(*mejor)

    def _tick_buffs(self):
        disparar(self, self.objetivo if isinstance(self.objetivo, Monstruo) and not self.objetivo.muerto
                 and dist(self, self.objetivo) <= 4 else None, ('常態觸發',))
        self._n_vence = getattr(self, '_n_vence', 0) + 1
        if self._n_vence % 10 == 3:               # los logros de estado (nivel, plata, stats, sentado, buffs)
            _logros.revisar(self.sesion, list(_logros.ESTADO) + ['被施放指定編號buff次數'])
        if self._n_vence % 6 == 1:                # la saciedad de las mascotas sacadas
            import mascotas as _ms
            _ms.tick(self.sesion, time.time())
        if self._n_vence % 5 == 0:                # lo que vence (有效期限 del mall), cada 5 s
            fuera, eq = _items.vencer(self.c, self.p)
            for nom in fuera:                     # (h) el texto: no se encontro el string del original
                self.sesion.aviso(f'{nom} has expired and disappeared.', 'sistema')
            if eq:
                self.sesion._equipo_cambio()
            elif fuera:
                self.sesion.mandar(_items.vista(self.c, self.p))
                self.sesion._mall_bolsa()
        bs = self.p.get('buffs') or []
        if not bs:
            return
        ahora = time.time()
        vencidos = [b for b in bs if b.get('hasta', 0) <= ahora]
        for b in bs:
            if b.get('cada') and b not in vencidos and ahora >= b.get('prox', 0):
                b['prox'] = ahora + b['cada']
                if b.get('hp') and self.p['hp'] < self.d['hp_max']:
                    self.curar(hp=b['hp'], efecto=0, src=self)
                if b.get('sp'):
                    self.sumar_sp(b['sp'])
        if vencidos:
            self.p['buffs'] = [b for b in bs if b not in vencidos]
            if any((self.c.hechizo_datos(b['hz']) or {}).get('變身型') == _hab.SI for b in vencidos):
                self.sesion.actualizar_apariencia()
            self.recalcular()
            self.yo()
            self.mandar({'t': 'ficha', **_pj.ficha(self.c, self.p, self.d)})
            self._mandar_buffs()

    def _mandar_buffs(self):
        self.mapa.difundir({'t': 'efectos', 'id': self.id, 'lista': _hab.buffs_vista(self.c, self.p)})


# ======================================================================== combate
def bono_jefe(a, b, dano):
    """El premio del libro de BOSS (string 2455): matado 9 / 99 / 999 veces, -5 / 10 / 15 % del dano que hace ese jefe
    y +5 / 10 / 15 % del dano que se le hace."""
    import jefes as _jefes
    if isinstance(a, Jugador) and type(b) is Monstruo and b.md.get('王') == _hab.SI:
        return int(dano * (100 + _jefes.bono(a.p, b.m['id'])) / 100)
    if isinstance(b, Jugador) and type(a) is Monstruo and a.md.get('王') == _hab.SI:
        return int(dano * (100 - _jefes.bono(b.p, a.m['id'])) / 100)
    return dano


def hostiles(a, b):
    """Jugador contra jugador: solo en los campos de batalla, entre bandos distintos (rojoblanco.py)."""
    return (isinstance(a, Jugador) and isinstance(b, Jugador) and a is not b and a.mapa is b.mapa
            and not b.muerto and (_rb.enemigos(a, b) or _as.enemigos(a, b) or _dota.enemigos(a, b)))


def es_blanco(a, o):
    """A quien se le puede pegar: monstruos (no los protegidos) y los jugadores enemigos del campo de batalla."""
    if isinstance(o, Monstruo):
        return not getattr(o, 'protegido', False) and not (isinstance(a, Jugador) and _bandos.aliados(o, a))
    return hostiles(a, o)


def golpe(a, b):
    """Un golpe normal. (h) La formula del original no se conoce: tirada de
    ataque +- variacion menos la mitad de la defensa, acierto por precision
    contra bloqueo (格擋), critico por crit_rate."""
    if b.muerto or a.muerto:
        return
    c = a.mapa.mundo.c
    prec = max(1, a.stat('precision') or 50)
    bloq = max(0, b.stat('bloqueo'))
    p_acierto = max(0.25, min(0.97, prec / (prec + bloq * 0.6)))
    if isinstance(a, Jugador):
        a.ultimo_combate = time.monotonic()
        if a.sentado:
            a.sentado = False
            a.mapa.difundir({'t': 'sentado', 'id': a.id, 'si': False})
    if random.random() > p_acierto:
        a.mapa.difundir({'t': 'golpe', 'src': a.id, 'tgt': b.id, 'dano': 0, 'fallo': True,
                         'hp': round(100 * max(0, b.hp_actual()) / max(1, b.hp_max_()))})
        if isinstance(b, Monstruo):
            b.trabar(a)
        if isinstance(a, Jugador):
            disparar(a, b, ('目標閃躲觸發',))
        if isinstance(b, Jugador):
            disparar(b, a, ('閃躲觸發', '格擋觸發'))     # (h) el fallo cuenta como esquive / bloqueo (格擋 es la defensa)
        return
    var = a.stat('atk_var')
    tirada = a.stat('atk') + random.randint(-var, var)
    dano = max(1, int(tirada - b.stat('def') * 0.5))
    crit = random.random() * 100 < (a.stat('critico') or 0)
    if crit:
        dano = int(dano * c.regla('critico_mult'))
    if isinstance(a, Monstruo):
        dano += _hab._n(a.md.get('直接傷害'))             # (h) 直接傷害 de monster.xml: fijo, sin defensa (Loire 500)
    if isinstance(a, Jugador):
        dano += a.stat('directo')                        # 直接傷害 de las gemas
        dano += _hab.dano_elemental(a, b, None)          # 火傷.. de las gemas y los buffs (Fire Sword) contra res_* del blanco
    if isinstance(a, Monstruo) and not isinstance(a, Invocacion):
        # el ataque elemental del monstruo (火焰攻擊 / 火焰機率 de monster.xml) contra res_* del jugador (h)
        for e, (ca, cp) in _hab.MONSTRUO_ELEM.items():
            atk = _hab._n(a.md.get(ca))
            if atk > 0 and random.random() * 100 < _hab._n(a.md.get(cp), 100):
                dano += max(0, atk - b.stat('res_' + e))
    if isinstance(b, Jugador) and _hab.B_INMUNE_FISICO in b.bits():
        dano = 0                                           # Iron wall: inmune a lo fisico
    dano = bono_jefe(a, b, dano)
    if isinstance(a, Jugador):
        a.sumar_sp(c.regla('sp_al_pegar'))
    b.recibir(a, dano)
    a.mapa.difundir({'t': 'golpe', 'src': a.id, 'tgt': b.id, 'dano': dano, 'crit': crit,
                     'hp': round(100 * max(0, b.hp_actual()) / max(1, b.hp_max_()))})
    if isinstance(a, Jugador):
        disparar(a, b, (('普攻觸發', '攻擊觸發') + (('爆擊觸發', '重擊觸發') if crit else ())) if not b.muerto else ('目標死亡觸發',))
        if a.sesion is not None:
            _dur.al_pegar(a.sesion)


# ======================================================================== hechizos
def _cumple_consumo(src, b, d):
    """消耗法術 X: con 消耗法術數量 0 el lanzador tiene que saber X (las tacticas
    pasivas que habilitan los derivados: Stage 2-Horizontal Chop pide Sweep
    Tactics I, 1311) o tenerlo puesto; con N > 0 el estado X tiene que estar
    sobre el blanco (o el lanzador) y se gasta (las marcas de Pursuit Tactics)."""
    x = _hab._n(d.get('消耗法術'))
    if not x:
        return True
    n = _hab._n(d.get('消耗法術數量'))
    c = src.mapa.mundo.c

    def estado_en(e):
        if isinstance(e, Monstruo):
            return e.tiene_estado(x)
        if isinstance(e, Jugador):
            return any(bb.get('hz') == x and bb.get('hasta', 0) > time.time() for bb in e.p.get('buffs') or [])
        return False
    if n == 0:
        return (isinstance(src, Jugador) and _hab.sabe(c, src.p, x)) or estado_en(src) or estado_en(b)
    for e in (b, src):
        if estado_en(e):
            if isinstance(e, Monstruo):
                e.quitar_estado(x)
            else:
                e.p['buffs'] = [bb for bb in e.p['buffs'] if bb.get('hz') != x]
            return True
    return False


def _destino_derivado(td, src, b):
    """(h) A quien va un 轉嫁法術: los de ataque, los que restan algo (Movement
    speed -25%, 4461, dice 對象 自己 pero frena al blanco) y los 百分百命中, al
    blanco; los demas con 對象 自己 (Add 4 BP, las marcas de las tacticas), al
    lanzador."""
    if td.get('攻擊型') == _hab.SI or td.get('百分百命中') == _hab.SI:
        return b
    mods = {}
    _hab._mods_de(td, mods)
    if any(v < 0 for v in mods.values()):
        return b
    return src if td.get('對象') == '自己' else b


def alrededor(src, hz, d, mapa, prof):
    """Un hechizo de ataque con 對象 自己 y 範圍: pega a los monstruos alrededor
    del lanzador (Fury Attack 3961, Deadly Claw 11261)."""
    area = _hab._n(d.get('範圍'))
    cerca = [e for e in mapa.ents.values() if ((isinstance(e, Monstruo) and not isinstance(e, Invocacion) and es_blanco(src, e))
                                                or hostiles(src, e)) and not e.muerto
             and max(abs(e.x - src.x), abs(e.y - src.y)) <= area + 0.5]
    cerca.sort(key=lambda e: dist(src, e))
    hecho = False
    for e in cerca[:max(1, _hab._n(d.get('影響數量'), 1))]:
        hecho = aplicar(src, e, hz, mapa, prof, principal=True) or hecho
    return hecho


def alrededor_jugadores(src, hz, d, mapa, centro):
    """Un hechizo de ataque de monstruo con 範圍: a los jugadores alrededor de centro
    (el monstruo si 對象 自己, si no su blanco), hasta 影響數量 (h: sin el, todos)."""
    area = _hab._n(d.get('範圍'))
    h = mapa.mundo.c.hechizo(hz) or {}
    mapa.difundir({'t': 'efecto_suelo', 'src': src.id, 'x': centro.x, 'y': centro.y, 'efecto': h.get('efecto') or 0, 'hz': hz})
    cerca = [j for j in mapa.jugadores() if not j.muerto and max(abs(j.x - centro.x), abs(j.y - centro.y)) <= area + 0.5]
    cerca.sort(key=lambda j: dist(centro, j))
    maxn = _hab._n(d.get('影響數量')) or len(cerca)
    hecho = False
    for j in cerca[:maxn]:
        hecho = aplicar(src, j, hz, mapa, 1, principal=True) or hecho
    return hecho


def aplicar(src, b, hz, mapa, prof=0, principal=False):
    """Lo que hace el hechizo hz de src sobre b: dano, estado, buff, cura y sus
    derivados (轉嫁法術 1..4 con su 轉嫁機率, 轉嫁施法者法術). Devuelve si hizo algo."""
    c = mapa.mundo.c
    d = c.hechizo_datos(hz)
    if not d or prof > 4 or b is None or src.muerto:
        return False
    if (d.get('不能對NPC施放') == _hab.SI and isinstance(b, Monstruo) and b.m.get('npc')
            and getattr(mapa, 'dota', None) is not None):
        return False                                     # las habilidades de los heroes del DotA: solo a heroes
    if not principal and not _cumple_consumo(src, b, d):
        return False
    h = c.hechizo(hz) or {}
    if _hab._n(d.get('公式')) == 32 and isinstance(b, Mascota) and isinstance(src, Jugador):
        # Pet Breeding I-X (對象 只有寵物): "For a time, absorb stats from your pet" -> (h) 動態參數1 % de las stats de la
        # mascota se suman al dueño mientras dura (持續時間)
        pct = _hab._n(d.get('動態參數1'))
        extra = {k: int(b.stat(k) * pct / 100) for k in ('atk', 'def', 'matk', 'mdef', 'precision', 'agilidad', 'bloqueo')}
        extra['hp_max'] = int(b.hp_max_() * pct / 100)
        _hab.poner_buff(c, src.p, hz, d)
        for bb in src.p.get('buffs') or []:
            if bb.get('hz') == int(hz):
                bb['extra'] = {k: v for k, v in extra.items() if v}
        mapa.difundir({'t': 'efecto', 'id': b.id, 'src': src.id, 'efecto': h.get('efecto') or 0, 'hz': hz})
        src.recalcular()
        src.yo()
        return True
    ataque = d.get('攻擊型') == _hab.SI
    if ataque and b is src and _hab._n(d.get('範圍')):
        if principal or _cumple_consumo(src, b, d):
            mapa.difundir({'t': 'efecto', 'id': src.id, 'src': src.id, 'efecto': h.get('efecto') or 0, 'hz': hz})
            return alrededor(src, hz, d, mapa, prof) or True
        return False
    hp = _hab._n(d.get('hp'))
    defin = d.get('HP定義')
    dur = _hab._n(d.get('持續時間'))
    cada = _hab._n(d.get('作用間隔'))
    efecto = h.get('efecto') or 0
    hecho = False
    if isinstance(b, Monstruo):
        if b.muerto or not (ataque or _destino_derivado(d, None, b) is b):
            return False
        if d.get('清除類型') == '任何buff':
            # Dispel (清除類型 任何buff, 清除機率): saca los estados buenos del monstruo (los que no son de ataque)
            prob = _hab._n(d.get('清除機率'), 100)
            for k, e in list(b.estados.items()):
                if (c.hechizo_datos(e['hz']) or {}).get('攻擊型') != _hab.SI and random.random() * 100 < prob:
                    del b.estados[k]
            b._vel_estados()
            b._avisar_estados()
            mapa.difundir({'t': 'efecto', 'id': b.id, 'src': src.id, 'efecto': efecto, 'hz': hz})
            hecho = True
        dana = (hp > 0 and defin in ('百分比', '數值')) or _hab._n(d.get('平均傷害')) > 0
        if dana and not (dur and cada):
            for _ in range(max(1, _hab._n(d.get('連擊次數'), 1))):
                if b.muerto:
                    break
                valor, crit = _hab.dano(c, src, b, d)
                valor = bono_jefe(src, b, valor)
                b.recibir(src, valor)
                mapa.difundir({'t': 'golpe', 'src': src.id, 'tgt': b.id, 'dano': valor, 'crit': crit, 'hz': hz,
                               'efecto': efecto, 'hp': round(100 * max(0, b.hp_actual()) / max(1, b.hp_max_()))})
            hecho = True
            if isinstance(src, Jugador) and prof == 0:
                tipo = '物理技能觸發' if d.get('物理型') == _hab.SI else '法術技能觸發'
                disparar(src, b, ('物理或法術技能觸發', '攻擊觸發', tipo) + (('爆擊觸發',) if crit else ())
                         if not b.muerto else ('目標死亡觸發',))
        if dur and not b.muerto:
            b.poner_estado(src, hz, d)
            hecho = True
        if _hab._n(d.get('公式')) == 8 and not b.muerto and b.md.get('免疫無法移動') != _hab.SI:
            # Knocked back N squares (公式 8, 動態參數1 = casillas): lejos del lanzador, sin pasar paredes
            dx, dy = b.x - src.x, b.y - src.y
            n = max(abs(dx), abs(dy)) or 1
            x, y = b.x, b.y
            for _ in range(max(1, _hab._n(d.get('動態參數1'), 1))):
                q = (int(round(x + dx / n)), int(round(y + dy / n)))
                if not mapa.libre(*q):
                    break
                x, y = float(q[0]), float(q[1])
            if (x, y) != (b.x, b.y):
                b.ruta = []
                b.x, b.y = x, y
                mapa.difundir({'t': 'pos', 'id': b.id, 'x': b.x, 'y': b.y})
            hecho = True
    elif isinstance(b, Jugador) and ataque and (isinstance(src, Monstruo) or hostiles(src, b)):
        # el hechizo de ataque de un monstruo (攻擊法術 / simpleai 使用攻擊法術): dano y lo que deja puesto
        if b.muerto:
            return False
        dana = (hp > 0 and defin in ('百分比', '數值')) or _hab._n(d.get('平均傷害')) > 0
        if dana:
            for _ in range(max(1, _hab._n(d.get('連擊次數'), 1))):
                if b.muerto:
                    break
                valor, crit = _hab.dano(c, src, b, d)
                valor = bono_jefe(src, b, valor)
                if d.get('物理型') == _hab.SI and _hab.B_INMUNE_FISICO in b.bits():
                    valor = 0
                b.recibir(src, valor)
                mapa.difundir({'t': 'golpe', 'src': src.id, 'tgt': b.id, 'dano': valor, 'crit': crit, 'hz': hz,
                               'efecto': efecto, 'hp': round(100 * max(0, b.hp_actual()) / max(1, b.hp_max_()))})
            hecho = True
        if dur and not b.muerto:
            _hab.poner_buff(c, b.p, hz, d)               # (h) lo que baja / ata / envenena queda como buff del jugador
            b.recalcular()
            b.yo()
            b._mandar_buffs()
            hecho = True
    elif isinstance(b, Jugador) and _hab._n(d.get('公式')) == 43 and _hab._n(d.get('動態參數1')):
        # Change Stance (公式 43): alterna entre las dos posturas de 動態參數1 / 2 (Tiger / Crane)
        p1, p2 = _hab._n(d.get('動態參數1')), _hab._n(d.get('動態參數2'))
        tiene = {bb.get('hz') for bb in b.p.get('buffs') or [] if bb.get('hasta', 0) > time.time()}
        nueva = p2 if p1 in tiene else p1
        b.p['buffs'] = [bb for bb in b.p.get('buffs') or [] if bb.get('hz') not in (p1, p2)]
        _hab.poner_buff(c, b.p, nueva, c.hechizo_datos(nueva) or {})
        b.recalcular()
        b.mandar({'t': 'aviso', 'texto': f"{(c.hechizo(nueva) or {}).get('nombre', 'Stance')}.", 'tipo': 'sistema'})
        mapa.difundir({'t': 'efecto', 'id': b.id, 'src': src.id, 'efecto': efecto, 'hz': hz})
        b._mandar_buffs()
        hecho = True
    elif isinstance(b, Jugador) and d.get('清除類型') in ('任何debuff', '任何buff'):
        # Purification (清除類型 任何debuff, 清除機率 40): saca los estados malos (los que dejan los hechizos de
        # ataque) o los buenos, cada uno con su probabilidad (h: por estado)
        malos = d['清除類型'] == '任何debuff'
        prob = _hab._n(d.get('清除機率'), 100)
        ahora = time.time()
        antes = len(b.p.get('buffs') or [])
        b.p['buffs'] = [bb for bb in b.p.get('buffs') or [] if not (
            bb.get('hasta', 0) > ahora and ((c.hechizo_datos(bb['hz']) or {}).get('攻擊型') == _hab.SI) == malos
            and (c.hechizo_datos(bb['hz']) or {}).get('隱藏狀態') != _hab.SI and random.random() * 100 < prob)]
        if len(b.p['buffs']) != antes:
            b.recalcular()
            b.yo()
            b._mandar_buffs()
        mapa.difundir({'t': 'efecto', 'id': b.id, 'src': src.id, 'efecto': efecto, 'hz': hz})
        hecho = True
    elif isinstance(b, Jugador):
        if _hab.es_buff(d) or (dur and not hp):
            _hab.poner_buff(c, b.p, hz, d)
            b.recalcular()
            b.yo()
            b.mandar({'t': 'ficha', **_pj.ficha(c, b.p, b.d)})
            if prof == 0 or efecto:
                mapa.difundir({'t': 'efecto', 'id': b.id, 'src': src.id, 'efecto': efecto, 'hz': hz})
            b._mandar_buffs()
            if d.get('變身型') == _hab.SI:
                b.sesion.actualizar_apariencia()          # Killing Wolf: el sprite de 動態參數1
            hecho = True
        elif _hab._n(d.get('SP')) > 0 and not ataque and not hp:
            b.sumar_sp(_hab.sp_interno(c, _hab._n(d.get('SP'))))   # los pergaminos de SP (4742..4746)
            mapa.difundir({'t': 'efecto', 'id': b.id, 'src': src.id, 'efecto': efecto, 'hz': hz})
            hecho = True
        elif hp and not ataque:
            cura = (b.d['hp_max'] * hp // 100 if defin == '最大值百分比'
                    else src.stat('matk') * hp // 100 if defin == '百分比' else hp)      # (h) 百分比 = % del ataque magico
            b.curar(hp=cura, efecto=efecto, src=src)
            hecho = True
    # 公式 20 (558 hechizos: Treatment -> 14339 "Therapeutic response", Heart to Heart -> 6361, los cojines de pareja
    # 6091 -> 6092): ademas del efecto sobre el blanco, el lanzador recibe 動態參數2 con 動態參數1 % (h: de los datos)
    if principal and prof == 0 and _hab._n(d.get('公式')) == 20 and isinstance(src, Jugador) and not src.muerto:
        p2 = _hab._n(d.get('動態參數2'))
        d2 = c.hechizo_datos(p2) if p2 else None
        if d2 and random.random() * 100 < (_hab._n(d.get('動態參數1')) or 100):
            _hab.poner_buff(c, src.p, p2, d2)
            src.recalcular()
            src.yo()
            src._mandar_buffs()
            hecho = True
    # derivados
    for suf in ('', '2', '3', '4'):
        th = _hab._n(d.get('轉嫁法術' + suf))
        if th and random.random() * 100 < _hab._n(d.get('轉嫁機率' + suf)):
            hecho = aplicar(src, _destino_derivado(c.hechizo_datos(th) or {}, src, b), th, mapa, prof + 1) or hecho
    th = _hab._n(d.get('轉嫁施法者法術'))
    if th and random.random() * 100 < _hab._n(d.get('轉嫁施法者機率')):
        hecho = aplicar(src, src, th, mapa, prof + 1) or hecho
    return hecho


def disparar(j, blanco, tipos):
    """Los disparadores (觸發方式 / 觸發法術 / 觸發機率 / 最短觸發間隔) de las
    pasivas usables y los buffs del jugador: 普攻觸發 al golpear, 攻擊觸發 al
    golpear o pegar con habilidad, 物理或法術技能觸發 al pegar con habilidad,
    受擊觸發 al recibir, 目標死亡觸發 al matar, 常態觸發 cada tanto."""
    if j.muerto:
        return
    c = j.c
    fuentes = []
    import conjuntos as _set
    if j.p.get('dota'):
        fuentes = _dota.pasivas(c, j.p)   # el heroe: sus pasivas aprendidas (no las del personaje)
    else:
        for g in list(j.p.get('hab') or {}):
            info = _hab.grupo(c, g)
            if info and info['pasiva'] and _hab.usable(c, j.p, g):
                hz = _hab.hechizo_actual(c, j.p, g)
                if hz:
                    fuentes.append(hz)
        fuentes += _set.pasivas(c, j.p)   # los 使用裝備觸發 permanentes (Double Dragon Strike: sus 觸發法術)
    ahora_t = time.time()
    pasivas = set(fuentes)
    fuentes += [bb['hz'] for bb in j.p.get('buffs') or [] if bb.get('hasta', 0) > ahora_t]
    ahora = time.monotonic()
    for hz in fuentes:
        d = c.hechizo_datos(hz) or {}
        if d.get('觸發方式') not in tipos:
            continue
        th = _hab._n(d.get('觸發法術'))
        espera = max(0.5, _hab._n(d.get('最短觸發間隔')) or (1 if d.get('觸發方式') == '常態觸發' else 0.5))
        if not th or ahora < j.disparos.get(hz, 0):
            continue
        prob = _hab._n(d.get('觸發機率'))
        if random.random() * 100 >= (prob if prob <= 100 else prob / 100):
            continue
        j.disparos[hz] = ahora + espera
        td = c.hechizo_datos(th) or {}
        area = _hab._n(td.get('範圍'))
        if td.get('攻擊型') == _hab.SI and td.get('對象') == '自己' and area and (blanco is not None or hz not in pasivas):
            # alrededor del jugador (Deadly Claw de Killing Wolf: "damage to surrounding enemies")
            alrededor(j, th, td, j.mapa, 1)
            continue
        dest = blanco if td.get('攻擊型') == _hab.SI else j
        if dest is not None:
            aplicar(j, dest, th, j.mapa, prof=1)
    # el equipo y los bonos de set (item.xml: 常駐法術 + 觸發方式 + 施展機率 % + 最短觸發間隔 s; conjuntos.py); en el
    # DotA, los objetos de las 6 casillas del heroe
    for d, hz in (_dota.fuentes_objetos(c, j.p) if j.p.get('dota') else _set.fuentes(c, j.p)):
        if d.get('觸發方式') not in tipos or j.muerto:
            continue
        clave = ('eq', hz)
        if ahora < j.disparos.get(clave, 0):
            continue
        if random.random() * 100 >= _hab._n(d.get('施展機率')):
            continue
        j.disparos[clave] = ahora + max(0.5, _hab._n(d.get('最短觸發間隔')) or 0.5)
        td = c.hechizo_datos(hz) or {}
        if td.get('攻擊型') == _hab.SI and td.get('對象') == '自己' and _hab._n(td.get('範圍')):
            alrededor(j, hz, td, j.mapa, 1)
            continue
        dest = blanco if td.get('攻擊型') == _hab.SI else j
        if dest is not None and not getattr(dest, 'muerto', False):
            aplicar(j, dest, hz, j.mapa, prof=1)


# ======================================================================== mapa
_NPC_LUZ = None


def npc_luz():
    """Los sprites de npc.obd con SP_ATTRIB_WHITELIGHT."""
    global _NPC_LUZ
    if _NPC_LUZ is None:
        try:
            _NPC_LUZ = {s for s, o in assets.objetos_obd().items() if o['archivo'] == 'npc' and 'WHITELIGHT' in o['flags']}
        except Exception:
            _NPC_LUZ = set()
    return _NPC_LUZ


class Mapa:
    def __init__(self, mundo, mid, clave=None, dueno=None, dificultad=0):
        self.mundo, self.id = mundo, int(mid)
        self.dif = int(dificultad or 0)          # la de la corrida (etapas.py): los monstruos salen mas fuertes
        self.clave = clave if clave is not None else int(mid)    # las etapas: una copia por jugador ('2#17')
        c = mundo.c
        self.etapa = None
        self.estaticos = {}             # TAG -> objeto (EVENT_ACT_CHANGE_STATICOBJ)
        self.barreras = _etapas.barreras(c, self.id)        # TAG -> casillas tapadas por las columnas de luz
        self.bloqueadas = set().union(*self.barreras.values()) if self.barreras else set()
        self.info = c.mapa(mid) or {'id': mid, 'nombre': f'Map {mid}'}
        try:
            im = assets.info_mapa(self.id)
            self.ancho, self.alto = im['ancho'], im['alto']
            self.paso = assets.banderas_mapa(self.id)
        except Exception as e:
            log.warning('mapa %s sin grilla (%s)', mid, e)
            self.ancho = self.info.get('ancho') or 500
            self.alto = self.info.get('alto') or 500
            self.paso = None
        self.ents = {}
        self._jugadores = {}                     # los Jugador de ents (jugadores() se llama por monstruo y por tic)
        self.vacio_desde = None
        self.portales = []
        for p in c.portales(self.id):
            if p['dx'] is None or p['destino'] is None:
                continue
            self.portales.append(p)
        # objetos con evento (puertas, carteles, el piso que abre el mapa del mundo)
        self.objetos_ev = [o for o in c.objetos_evento(self.id)
                           if not any(p['x'] == o['x'] and p['y'] == o['y'] for p in self.portales)]
        for s in c.spawns(self.id):
            d = s.get('datos') or {}
            if s['tipo'] == 'npc':
                if d.get('por_evento'):
                    continue
                b = _bandos.de_spawn(self, s)
                if b is not None:                       # un soldado del campo de batalla: pelea (bandos.py)
                    for _ in range(_bandos.cuantos(self, s)):
                        self.reaparecer(_bandos.como_monstruo(s, b), avisar=False)
                    continue
                for _ in range(max(1, s['cantidad'] or 1) if s['origen'] == 'mpc:gen' else 1):
                    self.poner(Npc(self, s), avisar=False)
            elif s['tipo'] == 'monstruo' and not d.get('por_evento'):
                for _ in range(max(1, s['cantidad'] or 1)):
                    self.reaparecer(s, avisar=False)
            elif s['tipo'] == 'recurso':
                self.poner(Recurso(self, s), avisar=False)
        if dueno is not None and _etapas.es_etapa(c, self.id):
            self.etapa = _etapas.Corrida(self, dueno, self.dif)
        self._vida_objetos()
        if self.id == _rb.MAPA:
            _rb.al_despertar(self)
        log.info('mapa %s (%s) despierto: %d entidades, %d portales', self.clave, self.info.get('nombre'), len(self.ents),
                 len(self.portales))

    def _vida_objetos(self):
        """Disparador 10 物件建立後 con EVENT_ACT_SET_TARGET_LIFE [s] (44): el NPC se va a
        los s segundos (Iron Meow de Celestial Yard: [1], aparece solo con la MAKE_NPC)."""
        for e in list(self.ents.values()):
            self._vida_de(e)

    def _vida_de(self, e):
        ev = self.mundo.c.eventos(self.id)
        eid = getattr(e, 'evento', 0)
        dd = ev.ev.get(int(eid or 0)) if ev and eid else None
        if not dd:
            return
        for t, _o, conds, accs in dd['disparadores']:
            if t == 10 and not conds:
                for cod, a in accs:
                    if cod in (38, 44) and a and a[0] > 0:
                        self.mundo.programar(max(0.1, a[0]), lambda e=e: self.quitar(e) if self.ents.get(e.id) is e else None)

    def cambiar_estatico(self, tag, obj):
        """EVENT_ACT_CHANGE_STATICOBJ [tag, objeto]: los objetos de ese TAG pasan a ser
        `obj`; con NULLSHP (61000) las columnas de luz se apagan y dejan pasar."""
        tag, obj = int(tag), int(obj)
        self.estaticos[tag] = obj
        antes = set(self.bloqueadas)
        geom = _etapas.geometria(self.mundo.c, self.id).get(tag)
        if geom is not None:
            if _etapas.bloquea(obj):
                self.barreras[tag] = set(geom)          # se cierra (la columna vuelve: 52 [71, 60997])
            else:
                self.barreras.pop(tag, None)
            self.bloqueadas = set().union(*self.barreras.values()) if self.barreras else set()
        libres = sorted(antes - self.bloqueadas)
        tapadas = sorted(self.bloqueadas - antes)
        self.difundir({'t': 'estatico', 'tag': tag, 'obj': obj, 'libres': [list(c) for c in libres],
                       'tapadas': [list(c) for c in tapadas]})
        if tapadas:
            # quien quedo adentro de una columna que se cerro sale a la casilla libre mas cercana
            for e in list(self.ents.values()):
                if isinstance(e, (Jugador, Monstruo)) and (int(e.x), int(e.y)) in self.bloqueadas:
                    e.ruta = []
                    e.x, e.y = map(float, self.libre_cerca(int(e.x), int(e.y), 6))
                    self.difundir({'t': 'pos', 'id': e.id, 'x': e.x, 'y': e.y})

    # ---- grilla
    def libre(self, x, y):
        if x < 0 or y < 0 or x >= self.ancho or y >= self.alto:
            return False
        if self.bloqueadas and (x, y) in self.bloqueadas:
            return False                 # una columna de luz de la etapa que todavia no se abrio
        return self.paso is None or not (self.paso[y * self.ancho + x] & BLOQUEA)

    def alcanzables(self, desde, limite=300000):
        """Las casillas a las que se llega caminando desde `desde` (con las barreras de ahora)."""
        x0, y0 = desde
        if not self.libre(x0, y0):
            x0, y0 = self.libre_cerca(x0, y0, 4)
        vistos = {(x0, y0)}
        pila = [(x0, y0)]
        while pila and len(vistos) < limite:
            x, y = pila.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q not in vistos and self.libre(*q) and (not (dx and dy) or (self.libre(x + dx, y) and self.libre(x, y + dy))):
                        vistos.add(q)
                        pila.append(q)
        return vistos

    def linea_libre(self, a, b):
        """Se va en linea recta de a a b sin pisar nada que tape ni cortar esquinas: un paso en
        diagonal pide libres las dos casillas de al lado (como el A*; si no, se colaba entre una
        columna de luz y la pared)."""
        n = max(abs(b[0] - a[0]), abs(b[1] - a[1])) * 2
        ant = (int(round(a[0])), int(round(a[1])))
        for k in range(1, int(n) + 1):
            q = (int(round(a[0] + (b[0] - a[0]) * k / n)), int(round(a[1] + (b[1] - a[1]) * k / n)))
            if q == ant:
                continue
            if not self.libre(*q):
                return False
            if q[0] != ant[0] and q[1] != ant[1] and (not self.libre(q[0], ant[1]) or not self.libre(ant[0], q[1])):
                return False
            ant = q
        return True

    def libre_cerca(self, x, y, r=8):
        if self.libre(x, y):
            return x, y
        for rr in range(1, r + 1):
            for dy in range(-rr, rr + 1):
                for dx in range(-rr, rr + 1):
                    if self.libre(x + dx, y + dy):
                        return x + dx, y + dy
        return x, y

    def camino(self, a, b, limite=4000, parar_a=0):
        """A* con 8 vecinos. Devuelve tramos rectos (lista de casillas)."""
        a, b = tuple(a), tuple(b)
        if a == b:
            return []
        if self.linea_libre(a, b) and not parar_a:
            return [list(b)]
        abiertos = [(0, a)]
        g = {a: 0}
        de = {}
        h = lambda p: max(abs(p[0] - b[0]), abs(p[1] - b[1]))
        fin = None
        pasos = 0
        while abiertos and pasos < limite:
            pasos += 1
            _, p = heapq.heappop(abiertos)
            if h(p) <= parar_a:
                fin = p
                break
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    if not dx and not dy:
                        continue
                    q = (p[0] + dx, p[1] + dy)
                    if not self.libre(*q) or (dx and dy and (not self.libre(p[0] + dx, p[1]) or not self.libre(p[0], p[1] + dy))):
                        continue
                    ng = g[p] + (1.414 if dx and dy else 1)
                    if ng < g.get(q, 1e9):
                        g[q] = ng
                        de[q] = p
                        heapq.heappush(abiertos, (ng + h(q), q))
        if fin is None:
            return None
        ruta = []
        p = fin
        while p != a:
            ruta.append(p)
            p = de[p]
        ruta.reverse()
        out, ant, i = [], a, 0
        while i < len(ruta):
            j = len(ruta) - 1
            while j > i and not self.linea_libre(ant, ruta[j]):
                j -= 1
            out.append(list(ruta[j]))
            ant = ruta[j]
            i = j + 1
        return out

    def validar_ruta(self, desde, ruta):
        """Recorta la ruta que manda el cliente donde atraviese algo."""
        out, ant = [], desde
        for p in (ruta[:64] if isinstance(ruta, list) else []):
            try:
                q = (int(round(float(p[0]))), int(round(float(p[1]))))
            except (TypeError, ValueError, IndexError, KeyError, OverflowError):
                break
            if not self.libre(*q):
                break
            if not self.linea_libre(ant, q):
                if out or max(abs(q[0] - ant[0]), abs(q[1] - ant[1])) > 3:
                    break
            out.append(list(q))
            ant = q
        return out

    # ---- entidades
    def poner(self, e, avisar=True):
        self.ents[e.id] = e
        if isinstance(e, Jugador):
            self._jugadores[e.id] = e
            e.llego = time.monotonic()              # ia.py: aggro_gracia_s mientras carga el mapa
        if avisar:
            self.difundir({'t': 'aparece', 'e': e.vista()}, excepto=e)

    def quitar(self, e):
        if self._jugadores.get(e.id) is e:
            del self._jugadores[e.id]
        if self.ents.pop(e.id, None):
            self.difundir({'t': 'desaparece', 'id': e.id})
            if isinstance(e, Jugador) and not self.jugadores():
                self.vacio_desde = time.monotonic()

    def reaparecer(self, s, avisar=True, donde=None):
        """Saca un monstruo del generador `s`: alrededor del TAG 位置 del generador (u16[17]) si lo
        tiene, si no alrededor del generador (`donde` lo fuerza: GENERATE en el objeto que dispara)."""
        m = self.mundo.c.monstruo_npc(s['ref']) if s.get('npc') else self.mundo.c.monstruo(s['ref'])
        if not m or self.mundo.mapas.get(self.clave) is not self and avisar:
            return
        if donde is None and self._bandera(s, m, avisar):
            return
        cx, cy = donde or self._centro_generador(s)
        cx, cy = int(cx), int(cy)
        r = max(1, min(10, s.get('radio') or 3))
        # al azar dentro del radio, pero solo en casillas unidas caminando al centro (con las barreras
        # de ahora): antes ~0,4% salia del otro lado de una columna o de una pared fina y trababa la
        # cadena (Dark cave: la estatua del 123 detras de la barrera 55 una de cada 7 veces)
        ini = self.libre_cerca(cx, cy, 4)
        if self.libre(*ini):
            x, y = random.choice(self._caja_conexa(ini, (cx, cy), r))
        else:
            x, y = self.lugar_valido(cx, cy)
        self.poner(Monstruo(self, s, m, x, y), avisar=avisar)

    def _bandera(self, s, m, avisar):
        """(h) Un generador cuyo TAG 位置 cae entero en pared o fuera del mapa saca un monstruo
        "bandera": el estado de la etapa en un monstruo escondido que nadie alcanza (Hyakki Festival
        287: Strawman 173 / Gourmet 174 / 175 en los TAG 73/74, adentro de la pared de la esquina;
        los eventos piden GENERATOR_ALIVE 174/175 al morir el jefe). Se queda ahi, quieto."""
        c = self.mundo.c
        d = s.get('datos') or {}
        pos = d.get('pos')
        if pos is None:
            pos = c.pos_generador(self.id, d.get('i'))
        pts = (c.puntos_marca(self.id, pos) or c.punto(self.id, pos)) if pos else []
        if not pts or any(self.libre(x, y) for x, y in pts):
            return False
        x, y = random.choice(pts)
        e = Monstruo(self, s, m, x, y)
        e.inmovil = True
        e.bandera = True
        self.poner(e, avisar=avisar)
        return True

    def _caja_conexa(self, ini, centro, r):
        """Las casillas libres a `r` o menos del centro a las que se llega caminando desde `ini`."""
        cx, cy = centro
        vistos, pila = {ini}, [ini]
        while pila:
            x, y = pila.pop()
            for dx in (-1, 0, 1):
                for dy in (-1, 0, 1):
                    q = (x + dx, y + dy)
                    if q in vistos or abs(q[0] - cx) > r or abs(q[1] - cy) > r:
                        continue
                    if self.libre(*q) and (not (dx and dy) or (self.libre(x + dx, y) and self.libre(x, y + dy))):
                        vistos.add(q)
                        pila.append(q)
        return list(vistos)

    def _centro_generador(self, s):
        """Las olas de Protoss battlefield tienen el generador en la sala del jefe y el 位置 en la
        entrada: salen en una casilla al azar del TAG."""
        c = self.mundo.c
        d = s.get('datos') or {}
        pos = d.get('pos')
        if pos is None:
            pos = c.pos_generador(self.id, d.get('i'))
        pts = (c.puntos_marca(self.id, pos) or c.punto(self.id, pos)) if pos else []
        if pts:
            return random.choice(pts)
        return s['x'], s['y']

    def _zona_juego(self):
        """En una etapa: las casillas a las que se llega caminando desde la entrada (sin columnas)."""
        if not hasattr(self, '_zona'):
            self._zona = None
            c = self.mundo.c
            if _etapas.es_etapa(c, self.id):
                ex, ey = _etapas.entrada(c, self.id)
                if ex is not None:
                    tapadas, self.bloqueadas = self.bloqueadas, set()
                    try:
                        self._zona = self.alcanzables((int(ex), int(ey)))
                    finally:
                        self.bloqueadas = tapadas
        return self._zona

    def lugar_valido(self, x, y, r=90):
        """(h) Un generador fuera del mapa (bit 2 de la grilla) o metido en una pared: el monstruo sale
        en la casilla libre mas cercana; en una etapa, de la zona a la que se llega desde la entrada
        (Albert, el jefe de Emerald Lake, tiene el generador en 81,4, adentro del lago)."""
        zona = self._zona_juego()
        x = max(0, min(self.ancho - 1, int(x)))          # el de Liangshan esta en 526,165, fuera del mapa
        y = max(0, min(self.alto - 1, int(y)))
        libre_sin_zona = None
        for rr in range(1, r + 1):
            for dy in range(-rr, rr + 1):
                for dx in ((-rr, rr) if abs(dy) != rr else range(-rr, rr + 1)):
                    q = (x + dx, y + dy)
                    if self.libre(*q):
                        if zona is None or q in zona:
                            return q
                        libre_sin_zona = libre_sin_zona or q
        return libre_sin_zona or (x, y)

    def despertar_grupo(self, grupo, donde=None):
        """Accion 31 GENERATE [grupo, 位置]: saca los generadores de evento de ese grupo. 位置
        (ComboGenPos): 0 donde dice el generador, 1 donde esta el objeto que dispara (`donde`),
        2 lo del generador (max) (h: igual que 0)."""
        import parches
        if grupo in parches.CONTADORES.get(self.id, ()):
            return self._contador(grupo)
        n = 0
        otro = (self.__dict__.get('gen_set') or {}).get(grupo)       # SET_GENERATOR (32): que y cuantos
        for s in self.mundo.c.spawns(self.id):
            d = s.get('datos') or {}
            if otro and d.get('grupo') == grupo and s['tipo'] == 'monstruo':
                s = dict(s, ref=otro['ref'] if self.mundo.c.monstruo(otro['ref']) else s['ref'],
                         cantidad=otro['cantidad'] if otro['cantidad'] > 0 else s['cantidad'])
            if grupo and s['tipo'] == 'monstruo' and not d.get('por_evento') and d.get('grupo') == grupo:
                # GENERATE sobre un generador fijo ya muerto lo vuelve a sacar (Dark cave: al morir el
                # 136 vuelven las olas 118-122, despues 115-117; tambien 149 y 176)
                if not any(isinstance(e, Monstruo) and not e.muerto and (e.s or {}).get('id') == s['id'] for e in self.ents.values()):
                    for _ in range(max(1, s['cantidad'] or 1)):
                        self.reaparecer(s, donde=donde)
                        n += 1
                continue
            if s['tipo'] == 'npc' and s.get('origen') == 'mpc:gen' and d.get('por_evento') and grupo and d.get('grupo') == grupo \
                    and _bandos.de_spawn(self, s) is not None:
                sm = _bandos.como_monstruo(s, _bandos.de_spawn(self, s))
                if not any(isinstance(e, Monstruo) and not e.muerto and e.s is sm for e in self.ents.values()):
                    for _ in range(_bandos.cuantos(self, s)):
                        self.reaparecer(sm, donde=donde)
                        n += 1
                continue
            if s['tipo'] == 'npc' and s.get('origen') == 'mpc:gen' and d.get('por_evento') and grupo and d.get('grupo') == grupo:
                # generador de NPC (Scorched Area: al morir Hughes sale "Dying hughes", el del marcador)
                if not any(isinstance(e, Npc) and getattr(e, 's', None) is s for e in self.ents.values()):
                    for _ in range(max(1, s['cantidad'] or 1)):
                        npc = Npc(self, s)
                        if donde:
                            npc.x, npc.y = self.libre_cerca(donde[0], donde[1], 3)
                        self.poner(npc)
                        self._vida_de(npc)
                        n += 1
                continue
            if s['tipo'] != 'monstruo' or not d.get('por_evento') or (grupo and d.get('grupo') != grupo):
                continue
            if any(isinstance(e, Monstruo) and not e.muerto and (e.s or {}).get('id') == s['id'] for e in self.ents.values()):
                continue
            for _ in range(max(1, s['cantidad'] or 1)):
                self.reaparecer(s, donde=donde)
                n += 1
        hechos = self.__dict__.setdefault('_tras_hechos', set())
        for g, demora in (parches.tras_grupo(self.id, grupo) if n else ()):
            if g in hechos:
                continue                     # una vez por copia: pisar de nuevo la linea no lo revive
            hechos.add(g)
            self.mundo.programar(demora, lambda g=g: self.despertar_grupo(g)
                                 if self.mundo.mapas.get(self.clave) is self else None)
        return n

    def _contador(self, grupo):
        """(h) parches.CONTADORES: cada GENERATE agrega un monstruo quieto en la casilla del generador
        (adentro de la roca, sin moverlo): las condiciones cuentan cuantos hay vivos."""
        for s in self.mundo.c.spawns(self.id):
            d = s.get('datos') or {}
            if s['tipo'] == 'monstruo' and d.get('por_evento') and d.get('grupo') == grupo:
                m = self.mundo.c.monstruo(s['ref'])
                if m:
                    mo = Monstruo(self, s, m, int(s['x']), int(s['y']))
                    mo.inmovil = True
                    self.poner(mo)
                    return 1
        return 0

    def vivos_grupo(self, grupo):
        """GENERATOR_ALIVE: cuenta tambien los NPC de generador (Burning Purgatory 262: el marcador
        pide los grupos 16 y 20, que son NPC)."""
        return sum(1 for e in self.ents.values()
                   if ((isinstance(e, Monstruo) and not e.muerto) or type(e) is Npc)
                   and ((getattr(e, 's', None) or {}).get('datos') or {}).get('grupo') == grupo)

    def jugadores(self):
        return list(self._jugadores.values())

    def difundir(self, msg, excepto=None):
        for j in self.jugadores():
            if j is not excepto:
                j.mandar(msg)

    def tick(self, ahora, dt):
        _gm.tick(self, ahora)                    # relojes 計時器 y tiempo limite
        if self.id == _guard.MAPA and getattr(self, 'gremio', None):
            g = _guard.de(self)
            if g is not None:
                try:
                    g.tick(ahora)
                except Exception:
                    log.exception('guardian')
        for e in list(self.ents.values()):
            if isinstance(e, (Monstruo, Jugador)):
                try:
                    e.tick(ahora, dt)
                except Exception:
                    log.exception('tick de %s', e.nombre)
            elif getattr(e, 'patrulla', None):
                e.patrullar(ahora)
                if e.ruta:
                    e.avanzar(dt)

    def portal_en(self, x, y, r=1.5):
        for p in self.portales:
            if abs(p['x'] - x) <= r and abs(p['y'] - y) <= r:
                return p
        return None

    def objeto_en(self, x, y, r=1.5):
        for o in self.objetos_ev:
            if abs(o['x'] - x) <= r and abs(o['y'] - y) <= r:
                return o
        return None


# ======================================================================== mundo
class Mundo:
    def __init__(self, contenido, partidas):
        self.c, self.partidas = contenido, partidas
        self.mapas = {}
        self._programados = []
        self._n = itertools.count()
        self.debug = False
        self.A = assets
        self.vars_mapa = {}
        import equipo as _eq
        _eq.instalar(self)                        # equipos de jugadores (party)
        import preguntas as _preg
        _preg.instalar(self)                      # el horario del Verdadero / Falso (server__questioncontrol)
        import campo as _campo
        _campo.instalar(self)                     # los campos de batalla con horario (campo.py, rojoblanco.py)
        import territorios as _terr
        _terr.instalar(self)                      # la liquidacion semanal de los territorios de gremio

    # variables de mapa (EVENT_COND_MAPVAR 29, EVENT_ACT_SET_MAPVAR 56 / ADD_MAPVAR 57)
    # la clave es la del mapa (o la de la copia de la etapa: '142#17'), asi cada corrida cuenta desde 0
    def var_mapa(self, mid, k):
        return self.vars_mapa.get((mid if isinstance(mid, str) else int(mid), int(k)), 0)

    def poner_var_mapa(self, mid, k, v):
        self.vars_mapa[(mid if isinstance(mid, str) else int(mid), int(k))] = int(v)

    def olvidar_vars(self, clave):
        for k in [k for k in self.vars_mapa if k[0] == clave]:
            del self.vars_mapa[k]

    @staticmethod
    def clave_var(mapa, mid):
        """[mapa, ...] de 29/56/57: 0 o el mismo mapa = el que se esta jugando (su copia)."""
        return mapa.clave if not mid or int(mid) == mapa.id else int(mid)

    def mapa(self, mid):
        mid = int(mid)
        if mid not in self.mapas:
            self.mapas[mid] = Mapa(self, mid)
        return self.mapas[mid]

    def etapa(self, mid, dueno, dificultad=None, publica=False, nombre=''):
        """La copia de la etapa `mid` del jugador `dueno` (una corrida nueva si la anterior
        termino o se cerro)."""
        clave = f'{int(mid)}#{dueno}'
        m = self.mapas.get(clave)
        if m is None or (m.etapa and m.etapa.fin is not None and not m.jugadores()):
            self.olvidar_vars(clave)
            m = self.mapas[clave] = Mapa(self, mid, clave=clave, dueno=dueno, dificultad=dificultad or 0)
            m.publica, m.dueno_nombre = bool(publica), nombre      # ventana 31500: Public instance Yes / No
        return m

    def copia_gremio(self, mid, gid):
        """La copia del mapa `mid` del gremio `gid` (el Guardian, mapa 155: cada gremio con su progreso)."""
        clave = f'{int(mid)}#g{int(gid)}'
        m = self.mapas.get(clave)
        if m is None:
            m = self.mapas[clave] = Mapa(self, mid, clave=clave)
            m.gremio = int(gid)
        return m

    def copia_viva(self, mid, dueno):
        """La copia propia de la etapa sin terminar (o terminada con gente adentro), o None."""
        m = self.mapas.get(f'{int(mid)}#{dueno}')
        if m is None or (m.etapa and m.etapa.fin is not None and not m.jugadores()):
            return None
        return m

    def copias(self, mid):
        """Las copias vivas de la etapa `mid` (las de todos)."""
        return [m for k, m in self.mapas.items() if isinstance(k, str) and m.id == int(mid) and m.etapa
                and (m.etapa.fin is None or m.jugadores())]

    def cerrar_copia(self, m):
        self.mapas.pop(m.clave, None)
        self.olvidar_vars(m.clave)

    def programar(self, segundos, f):
        heapq.heappush(self._programados, (time.monotonic() + segundos, next(self._n), f))

    def jugadores(self):
        for m in self.mapas.values():
            yield from m.jugadores()

    async def correr(self):
        ultimo = time.monotonic()
        guardar = ultimo + GUARDAR_S
        while True:
            await asyncio.sleep(TICK)
            ahora = time.monotonic()
            dt, ultimo = ahora - ultimo, ahora
            while self._programados and self._programados[0][0] <= ahora:
                _, _, f = heapq.heappop(self._programados)
                try:
                    f()
                except Exception:
                    log.exception('tarea programada')
            for mid, m in list(self.mapas.items()):
                if m.jugadores():
                    try:
                        m.tick(ahora, dt)
                    except Exception:                # un mapa con un error no puede tirar el servidor entero
                        log.exception('tick del mapa %s', mid)
                elif m.vacio_desde and ahora - m.vacio_desde > (self.c.regla('etapa_vacia_s') if m.etapa else DORMIR_S):
                    del self.mapas[mid]          # se duerme: la proxima vez se despierta entero (una etapa, de cero)
                    if isinstance(mid, str):
                        self.olvidar_vars(mid)
            if ahora >= guardar:
                guardar = ahora + GUARDAR_S
                for j in list(self.jugadores()):
                    try:
                        j.sesion.guardar()
                    except Exception:
                        log.exception('guardar %s', j.nombre)
