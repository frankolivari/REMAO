"""Lectura de la base de contenido (game/content/content.db, la arma
game/content/import_mao.py). Se abre de solo lectura y lo leido queda en
memoria. Las reglas que la data no dice estan en REGLAS (y se pueden pisar con
<datos>/reglas.json): cada una dice de donde salio o que es una hipotesis.
"""
import html
import json
import os
import pathlib
import re
import sqlite3
import threading
import traducciones as _tr

RUTA = pathlib.Path(os.environ.get('MAO_CONTENIDO') or pathlib.Path(__file__).resolve().parents[1] / 'content' / 'content.db')

# Numeros que no estan en los xml de MAO. (h) = hipotesis nuestra, a ajustar
# cuando haya capturas del servidor real.
REGLAS = {
    'al2tw_activo': False,                       # la capa AL2 TW (import_al2tw.py): sus mapas, misiones, logros, tienda
    'escudo_mp_div': 10,                         # (h) Mana Shield: MP por punto absorbido = 護盾參數 / esto (10 -> 1 MP)
    'revivir_auto_s': 2,                         # (h) cuanto tarda el revivir de un 死亡觸發 (Consciousness, Automatic Resurrection)
    'pisar_radio': 1,               # (h) radio en casillas de las marcas que se pisan (1 = 3 x 3; el cliente: 1 casilla)
    # Celestial Athens. Punto 1 del .mpc: las 5 casillas en cruz alrededor de (101, 76),
    # al lado del Beginner Guide (el 255 era la casilla del NPC Portal, en el cantero)
    'mapa_inicial': 1, 'punto_inicial': 1,
    # el punto 2 es el de SET_REBORN_POINT (2, 1) del guion de Athens: "reborn next to the
    # entrance to Athens" (msg 5009), junto al portal de la salida
    'mapa_revivir': 1, 'punto_revivir': 2,
    'vel_puntos_jugador': 130,                   # (h) px/s a pie; los monstruos usan move_speed de monster.xml
    'vel_casillas_por_punto': 1 / 32,            # 1 punto = 1 px/s, la casilla mide 32 px
    # la mochila: "up to 50 squares (25 base squares + 25 expansion squares)" (item 3901, Low Grade Backpack
    # Expander); las llaves 道具格鑰匙 de 動態資料2 = 1 la llevan de 51 a 75 y las de 2 de 76 a 100
    'ranuras_bolsa': 25, 'ranuras_bolsa_max': 100,
    'oro_inicial': 100,                          # (h)
    'nivel_max': 300,                            # level.xml llega a 301
    'personajes_max': 3,                         # save/ del cliente: el login muestra 3 personajes (FUN_0049f930: 3 ranuras)
    'hp_base': 120, 'hp_por_nivel': 22,          # (h) por clase se multiplica por CLASE_HP
    'mp_base': 60, 'mp_por_nivel': 9,            # (h)
    'atk_base': 8, 'atk_por_nivel': 3,           # (h) ataque sin arma
    'def_por_nivel': 1,                          # (h)
    'precision_base': 80, 'precision_por_nivel': 2,   # (h)
    'regen_cada_s': 4, 'regen_hp_pct': 2.0, 'regen_mp_pct': 2.0, 'regen_fuera_combate_s': 6,
    'regen_sentado_mult': 3.0,
    'exp_mult': 1.0, 'oro_mult': 1.0, 'drop_mult': 1.0,
    'reaparicion_min_s': 20,                     # (h) generadores de 0 s
    'reaparicion_una_vez_s': 90,                 # (h) los de 99999 (関卡 de una vez) en el mundo abierto
    'radio_aggro': 6, 'radio_correa': 18,
    'monstruo_intervalo_min_ms': 1100,
    'ataque_base_ms': 1100,                      # (h) golpe sin arma
    'critico_mult': 1.6,                         # (h)
    'muerte_exp_pct': 0,                         # (h)
    # habilidades (ver habilidades.py)
    'puntos_hab_por_nivel': 1,                   # (h) "Passive skills gain skill points as their levels increase" (msg 10125): cuantos, no se sabe
    'exp_hab_mult': 1.0,
    'hab_div_fijo_magico': 100,                  # (h) 平均傷害 de los hechizos magicos (Magic Missile I = 800) leido en centesimas
    'hab_cd_min_ms': 400,                        # (h) ningun hechizo se repite antes
    'hab_global_ms': 500,                        # (h) entre un hechizo y otro cualquiera
    'hab_buff_permanente_s': 1800,               # (h) 持續時間 -1 en un hechizo activo (las espadas del Spellsword)
    'hab_vel_por_punto_pct': 10,                 # (h) move_speed de los buffs (On The Run I = 1)
    'hab_gasolinera_precio': 5,
    # SP (las lamparas de 消耗SP燈): medido en las capturas de AO (AngelsOnlinePreservation,
    # fight.py r37): +100 por golpe dado (uno por lanzamiento de hechizo), +70 por golpe
    # recibido, 1000 por lampara. Las lamparas iniciales de MAO no se midieron (h: las de AO).
    'sp_al_pegar': 100, 'sp_al_recibir': 70, 'sp_por_lampara': 1000, 'lamparas_base': 2,
    'lamparas_extra_max': 5,                     # (h) cuantas veces sirve el SP Energy Expansion Scroll (881)
    # item mall (mall.py): 1 "1 Bonus Point" (18600) cada 100 AG gastados (su descripcion); regalar pide
    # nivel 35 (string 3141); favoritos hasta 100 (la lista del cliente en +0x27b00, 100 enteros)
    'mall_bonus_cada_ag': 100, 'mall_regalo_nivel': 35, 'mall_fav_max': 100,
    'mall_compra_max': 99,                       # (h) las flechitas de 59901 (changemallbuynum)
    # los altavoces (strings 844 / 845: el canal publico pide un Broadcasting, la difusion un Super Broadcasting).
    # Cuales son de cual (h, por el nombre): publico -> [Public] a todos; difusion -> el cartel arriba a todos;
    # amor -> el cartel con corazones (Love Broadcaster); anonimo -> [Public] sin nombre.
    'altavoces': {'publico': [875, 1222, 5323, 20952], 'difusion': [876, 5324, 10699, 10700],
                  'amor': [1925, 5325, 5326, 5327, 5328, 5329, 5330, 6517, 6518, 6519, 6520, 6521, 22546],
                  'anonimo': [2959]},
    'estatua_valor_item': 11615, 'estatua_valor_pct': 5,   # (h) chance de la estatua que lleva al Hall of Valor al morir (msg 31964)
    'mascota_ini_hambre': 1,                     # (h) intimidad que pierde una mascota sacada con hambre (saciedad 0), cada tic de saciedad
    'mascota_amuleto_items': [5402, 6523],      # Pet Amulet: se gasta solo y la mascota que muere vuelve con la vida llena
    'mascota_proteccion_hz': [4625],             # (h) los buffs de Pet Protection Scroll: la mascota muere sin perder intimidad
    # herencia de refuerzo (herencia.py): dif. de 物品等級 maxima (3980), +N minimo del original (3979); las cartas y
    # auxiliares estan en herencia.LIBROS / AUX (las que no tienen descripcion son (h))
    'herencia_dif_nivel': 20, 'herencia_min': 3,
    # el deposito del gremio (almacen_gremio.py): desde que nivel (msg 5449: 3) y cuantas casillas sin las habilidades
    # 6013 / 6014 Bank Expansion (+5 / +10) (h)
    'gremio_almacen_nivel': 3,
    # las pasivas del gremio (gremio_skills.py) (h): el "member reward ratio" %, la carga por miembro conectado de
    # Weight Sharing, y cuanto de la proporcion de conectados cubre Group Insurance I / II
    'gremio_reparto_pct': 100,
    'gremio_carga_por_miembro': 100,
    'gremio_seguro_pct': [50, 100],
    'gremio_almacen_base': 20,
    'mall_vencidos': 1,                          # (h) 1 = lo de 限時 con el 下架時間 pasado se sigue vendiendo como normal
    # REMAO: lo que el mall original no vendia y aca si (Options del CMS). Las ampliaciones del primer tramo (hasta
    # 50 casillas de mochila / el primer tramo del deposito) salian de quests y drops; precio (h) siguiendo la escala
    # del mall (Bag 843: 100 AG, 844: 250; Bank 846: 150 .. 849: 600). id = id de mall propio (90000+).
    'mall_extra': [
        {'id': 90001, 'item': 842, 'categoria': '特殊擴充', 'cant': 1, 'precio': 50},
        {'id': 90002, 'item': 842, 'categoria': '特殊擴充', 'cant': 5, 'precio': 250},
        {'id': 90003, 'item': 845, 'categoria': '特殊擴充', 'cant': 1, 'precio': 75},
        {'id': 90004, 'item': 845, 'categoria': '特殊擴充', 'cant': 5, 'precio': 375},
    ],
    'bp_base': 10,                             # (h) el medidor del Berserker y del Fighter (BP最大值 de las pasivas lo sube)                  # ventana 66002: "Every 5 silver can increase 1 skill experience point" ((h) silver = la moneda)
}
# Multiplicador de vida por clase base (h): guerreros mas, magos menos.
CLASE_HP = {0: 1.0, 1: 1.35, 2: 1.1, 3: 0.85, 4: 0.95, 13: 1.0, 16: 1.15}
CLASE_MP = {0: 1.0, 1: 0.6, 2: 0.8, 3: 1.45, 4: 1.35, 13: 1.1, 16: 0.8}


class Contenido:
    def __init__(self, ruta=RUTA, datos=None):
        self.ruta = pathlib.Path(ruta)
        if not self.ruta.exists():
            raise SystemExit(f'Falta {self.ruta}. Correr: python3 game/content/import_mao.py')
        self._db = sqlite3.connect(f'{self.ruta.resolve().as_uri()}?mode=ro', uri=True, check_same_thread=False)
        self._db.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        self._cache = {}
        self.reglas = dict(REGLAS)
        # las reglas de la propia base (el mundo propio trae las suyas: mapa inicial, kit, ...); reglas.json va encima
        try:
            r = self._db.execute("select valor from meta where clave='reglas'").fetchone()
            if r and r[0]:
                self.reglas.update(json.loads(r[0]))
        except (sqlite3.Error, ValueError):
            pass
        if datos:
            f = pathlib.Path(datos) / 'reglas.json'
            if f.exists():
                try:
                    self.reglas.update(json.loads(f.read_text(encoding='utf-8')))
                except ValueError:
                    pass

    # ---------------------------------------------------------------- base
    def q(self, sql, args=()):
        with self._lock:
            return [dict(r) for r in self._db.execute(sql, args).fetchall()]

    def q1(self, sql, args=()):
        r = self.q(sql, args)
        return r[0] if r else None

    def _c(self, clave, f):
        if clave not in self._cache:
            self._cache[clave] = f()
        return self._cache[clave]

    @staticmethod
    def _json(d, *campos):
        if d:
            for c in campos:
                if isinstance(d.get(c), str):
                    try:
                        d[c] = json.loads(d[c])
                    except ValueError:
                        pass
        return d

    def regla(self, k):
        return self.reglas.get(k)

    # ---------------------------------------------------------------- la capa AL2 TW (game/content/import_al2tw.py)
    def al2(self):
        """La capa AL2 TW esta prendida (regla al2tw_activo): sus mapas, misiones, logros y la tienda se ven."""
        return bool(self.reglas.get('al2tw_activo'))

    def capa(self, tabla):
        """Los ids que agrego la capa AL2 TW en esa tabla de content.db."""
        def f():
            try:
                ts = ('mapas', 'mapa') if tabla == 'mapas' else (tabla,)      # 'mapa': el mundo de un mapa (su .mpc)
                return frozenset(int(r['id']) for r in self.q(
                    f"select id from capas where tabla in ({','.join('?' * len(ts))}) and fuente='al2tw'", ts)
                    if str(r['id']).lstrip('-').isdigit())
            except sqlite3.OperationalError:
                return frozenset()
        return self._c(('capa', tabla), f)

    def oculto(self, tabla, i):
        """(tabla, id) es de la capa AL2 TW y la capa esta apagada."""
        try:
            return not self.al2() and int(i) in self.capa(tabla)
        except (TypeError, ValueError):
            return False

    # ---------------------------------------------------------------- textos
    def texto(self, i, fuente='msg'):
        def f():
            r = self.q1('select texto from textos where fuente=? and id=?', (fuente, int(i)))
            t = html.unescape((r['texto'] if r else '').replace('\\n', '\n')).replace('\r', '')
            return _tr.texto(fuente, int(i), t)          # la capa de textos (traducciones.py)
        return self._c(('tx', fuente, int(i)), f)

    def msg(self, i, nombre=''):
        """Texto de dialogo (msg.xml) con %1 = nombre del jugador. El marcado de
        color (/c$2 ... /c*) lo dibuja el cliente."""
        return self.texto(i, 'msg').replace('%1', nombre)

    def s(self, i, *args, defecto=''):
        """Mensaje del sistema (string.xml) con %s/%d rellenados en orden."""
        t = self.texto(i, 'string') or defecto
        def uno(m, a):
            ancho, cero = m.group(2) or '', m.group(1) or ''
            try:
                return f'{int(a):{cero}{ancho}d}' if m.group(3) == 'd' and ancho else str(a)
            except (TypeError, ValueError):
                return str(a)
        for a in args:                               # %s / %d / %02d / %3d
            t = re.sub(r'%(0?)(\d*)([sd])', lambda m, a=a: uno(m, a), t, count=1)
        return re.sub(r'/[cC](\$[0-9a-fA-F]|\*|#[0-9a-fA-F]{6})', '', t).replace('%%', '%')

    # ---------------------------------------------------------------- tablas
    def item(self, i):
        def f():
            it = self._json(self.q1('select * from items where id=?', (int(i),)), 'stats', 'clases')
            if it:                                       # la capa de textos (traducciones.py)
                it['nombre'] = _tr.campo('item', i, 'nombre', it.get('nombre') or '')
                it['prefijo'] = _tr.campo('item', i, 'prefijo', it.get('prefijo') or '')
                it['descripcion'] = _tr.campo('item', i, 'descripcion', it.get('descripcion') or '', desc=True)
            return it
        return self._c(('item', int(i)), f)

    def monstruo(self, i):
        def f():
            m = self._json(self.q1(
                'select id,nombre,sprite,nivel,elemento,hp,atk,atk_var,def,matk,mdef,precision,bloqueo,critico,'
                'vel_mov,rango_mov,vel_atk,rango_atk,exp,exp_skill,botin,agresivo,hechizos from monstruos where id=?',
                (int(i),)), 'hechizos')
            if m:
                m['nombre'] = _tr.campo('monstruo', i, 'nombre', m.get('nombre') or '')
            return m
        return self._c(('mon', int(i)), f)

    def monstruo_npc(self, i):
        """Un NPC de npc.xml que pelea (bandos.py: los soldados de los campos de batalla) con las columnas de monstruo
        (npc.xml trae la misma fila que monster.xml)."""
        def f():
            r = self.q1('select datos, faccion from npcs where id=?', (int(i),))
            if not r:
                return None
            d = json.loads(r['datos'] or '{}')

            def n(v, de=0):
                try:
                    return int(float(v))
                except (TypeError, ValueError):
                    return de
            hz = [n(v) for k, v in d.items() if (k.startswith('攻擊法術') or k.startswith('物攻法術')) and n(v)]
            return {'id': int(i), 'nombre': d.get('name', ''), 'sprite': n(d.get('sprite_id')), 'nivel': n(d.get('level'), 1),
                    'elemento': d.get('element', ''), 'hp': max(1, n(d.get('hp'), 1)), 'atk': n(d.get('atk_avg')),
                    'atk_var': n(d.get('atk_var')), 'def': n(d.get('def')), 'matk': n(d.get('matk')), 'mdef': n(d.get('mdef')),
                    'precision': n(d.get('命中') or d.get('accuracy')), 'bloqueo': n(d.get('格擋') or d.get('格檔')),
                    'critico': n(d.get('crit_rate')), 'vel_mov': n(d.get('move_speed')), 'rango_mov': n(d.get('move_range'), 4),
                    'vel_atk': n(d.get('atk_speed'), 100), 'rango_atk': max(1, n(d.get('atk_range'), 1)), 'exp': 0, 'exp_skill': 0,
                    'botin': 0, 'agresivo': n(d.get('主動')), 'hechizos': hz, 'npc': True, 'faccion': r['faccion'] or ''}
        return self._c(('monnpc', int(i)), f)

    def npc_datos(self, i):
        def f():
            r = self.q1('select datos from npcs where id=?', (int(i),))
            return json.loads(r['datos']) if r else {}
        return self._c(('npcd', int(i)), f)

    def monstruo_datos(self, i):
        """La fila completa de monster.xml (inmunidades, elementos, 攻擊法術1...)."""
        def f():
            r = self.q1('select datos from monstruos where id=?', (int(i),))
            return json.loads(r['datos']) if r else {}
        return self._c(('mond', int(i)), f)

    def logros(self):
        """Los logros de achievement.xml (datos como dict), en orden de id."""
        def f():
            try:
                return [json.loads(r['datos']) for r in self.q('select id, datos from logros order by id')
                        if not self.oculto('logros', r['id'])]
            except sqlite3.OperationalError:
                return []
        return self._c(('logros', self.al2()), f)

    def logro(self, i):
        def f():
            return {int(d['id']): d for d in self.logros()}
        return self._c(('logros_por_id', self.al2()), f).get(int(i))

    def canjes(self, grupo):
        """Los canjes de word.xml de un grupo (EVENT_ACT_OPEN_WORD), en orden de id."""
        def f():
            try:
                return [dict(r, palabras=json.loads(r['palabras'] or '[]'))
                        for r in self.q('select * from canjes where grupo=? order by id', (int(grupo),))]
            except sqlite3.OperationalError:
                return []
        return self._c(('canjes', int(grupo)), f)

    def canje(self, i):
        r = self.q1('select * from canjes where id=?', (int(i),)) if self._tabla('canjes') else None
        return dict(r, palabras=json.loads(r['palabras'] or '[]')) if r else None

    def fichas(self, tipo, grupo):
        """Los 字卡 (fichas) de un grupo: categoria 字卡, 動態資料1 = tipo (字卡類別) y 動態資料2 = grupo."""
        def f():
            out = []
            for r in self.q("select id, datos from items where categoria='字卡'"):
                if self.oculto('items', r['id']):
                    continue
                d = json.loads(r['datos'] or '{}')
                try:
                    if int(d.get('動態資料1') or 0) == int(tipo) and int(d.get('動態資料2') or 0) == int(grupo):
                        out.append(r['id'])
                except ValueError:
                    pass
            return out
        return self._c(('fichas', int(tipo), int(grupo), self.al2()), f)

    def _tabla(self, t):
        return self._c(('tabla', t), lambda: bool(self.q1("select 1 from sqlite_master where type='table' and name=?", (t,))))

    def doll(self, i):
        """La fila de doll.xml (el aspecto de un 紙娃娃) o None."""
        def f():
            try:
                r = self.q1('select datos from doll where id=?', (int(i),))
            except Exception:
                return None              # content.db sin el paso doll
            return json.loads(r['datos']) if r else None
        return self._c(('doll', int(i)), f)

    def simpleai(self, i):
        """Una regla de simpleai.xml (cond_type, cond_v1/2, trigger_interval, 動作N...) o None."""
        def f():
            try:
                r = self.q1('select datos from simpleai where id=?', (int(i),))
            except Exception:
                return None              # content.db sin el paso simpleai
            return json.loads(r['datos']) if r else None
        return self._c(('sai', int(i)), f)

    def npc(self, i):
        def f():
            r = self.q1('select id,nombre,sprite,nivel,faccion from npcs where id=?', (int(i),))
            if r:
                r['nombre'] = _tr.campo('npc', i, 'nombre', r.get('nombre') or '')
            return r
        return self._c(('npc', int(i)), f)

    def hechizo(self, i):
        def f():
            h = self._json(self.q1('select * from hechizos where id=?', (int(i),)), 'clases')
            if h:                                        # la capa de textos (traducciones.py)
                h['nombre'] = _tr.campo('hechizo', i, 'nombre', h.get('nombre') or '')
                h['descripcion'] = _tr.campo('hechizo', i, 'descripcion', h.get('descripcion') or '', desc=True)
            return h
        return self._c(('hz', int(i)), f)

    def mapa(self, i):
        if i is None or self.oculto('mapas', i):
            return None
        def f():
            m = self.q1('select m.id,m.nombre,m.archivo,m.radar,m.musica,m.tipo,m.ciudad,d.ancho,d.alto from mapas m '
                        'left join mapa_dim d on d.mapa=m.id where m.id=?', (int(i),))
            if m:
                m['nombre'] = _tr.campo('mapa', i, 'nombre', m.get('nombre') or '')
            return m
        return self._c(('mapa', int(i)), f)

    def datos_mapa(self, i):
        if self.oculto('mapas', i):
            return {}

        def f():
            r = self.q1('select datos from mapas where id=?', (int(i),))
            return json.loads(r['datos']) if r else {}
        return self._c(('mapa_datos', int(i)), f)

    def _de(self, mapa):
        """El mapa del que sale la data de `mapa` (parches.PRESTADOS: el 69 usa la del 68) o el mismo."""
        import parches
        p = parches.prestado(self, mapa)
        return p[0] if p else int(mapa)

    def spawns(self, mapa):
        import parches
        def f():
            de = self._de(mapa)
            out = [self._json(d, 'datos') for d in self.q('select * from spawns where mapa=?', (de,))]
            if de != int(mapa):
                for d in out:
                    d['id'], d['mapa'] = parches.ID_PRESTADO + d['id'], int(mapa)
            for d in out:                     # el nombre corregido (traducciones.py): el del NPC o del monstruo
                if d.get('nombre') and d.get('tipo') in ('npc', 'monstruo'):
                    d['nombre'] = _tr.campo('npc' if d['tipo'] == 'npc' else 'monstruo', d['ref'], 'nombre', d['nombre'])
            return out + parches.spawns(self, mapa)
        return self._c(('spawns', int(mapa)), f)

    def pos_generador(self, mapa, i):
        """u16[17] (位置, el TAG donde salen los monstruos) del generador `i` del .mpc; para las
        bases importadas antes de que spawns.datos trajera `pos`."""
        if i is None:
            return 0
        def f():
            out = {}
            for r in self.q("select i, f from mpc_objetos where mapa=? and clase in ('generador','generador_npc')",
                            (self._de(mapa),)):
                k = json.loads(r['f'] or '[]')
                out[r['i']] = k[17] if len(k) > 17 else 0
            return out
        return self._c(('posgen', int(mapa)), f).get(i, 0)

    def puntos_marca(self, mapa, tag):
        """Las casillas de las marcas TAG-* (clase marca) con ese TAG; c.punto tambien junta otros
        objetos con el mismo byte de TAG (Protoss battlefield, TAG 21: un objeto en 191,80 lejos de
        las tres marcas TAG-棕 de la entrada)."""
        def f():
            out = {}
            for r in self.q("select x, y, f from mpc_objetos where mapa=? and clase='marca'", (self._de(mapa),)):
                k = json.loads(r['f'] or '[]')
                if len(k) > 4:
                    out.setdefault(k[4] >> 8, []).append((r['x'], r['y']))
            return out
        return self._c(('ptsmarca', int(mapa)), f).get(int(tag), [])

    def portales(self, mapa):
        def f():
            import parches
            p = parches.prestado(self, mapa)
            out = [self._json(d, 'condicion') for d in self.q('select * from portales where mapa=?', (p[0] if p else int(mapa),))]
            if p:                             # las salidas del otro mapa llevan a la ciudad de este (TAG 2)
                for d in out:
                    d['mapa'] = int(mapa)
                    if d.get('destino') in p[1]:
                        d['destino'] = p[1][d['destino']]
                        pt = self.punto(d['destino'], d.get('punto') or 2)
                        if pt:
                            d['dx'], d['dy'] = pt[0]
            return out
        return self._c(('por', int(mapa)), f)

    def grafo_portales(self):
        """{mapa: [(destino, x, y), ...]}: las salidas caminando (para el auto-tracking de NPC)."""
        def f():
            g = {}
            for r in self.q('select mapa, x, y, destino from portales where destino is not null and destino != mapa'):
                g.setdefault(r['mapa'], []).append((r['destino'], r['x'], r['y']))
            return g
        return self._c('grafo_portales', f)

    def punto(self, mapa, pid):
        return self._c(('punto', int(mapa), int(pid)), lambda: [(r['x'], r['y']) for r in self.q(
            'select x, y from puntos where mapa=? and id=? order by k', (self._de(mapa), int(pid)))])

    def ruta_patrulla(self, mapa, rid):
        return self._c(('ruta', int(mapa), int(rid)), lambda: [(r['x'], r['y']) for r in self.q(
            'select x, y from rutas where mapa=? and id=? order by k', (self._de(mapa), int(rid)))])

    def guion(self, mapa):
        def f():
            r = self.q1('select xml from guiones where mapa=?', (self._de(mapa),))
            if not r:
                return None
            import script
            import parches
            try:
                return script.Guion(parches.guion_xml(self, mapa, r['xml']))
            except Exception:
                return None
        return self._c(('guion', int(mapa)), f)

    def eventos(self, mapa):
        def f():
            r = self.q1('select xml from eventos where mapa=?', (self._de(mapa),))
            if not r:
                return None
            import script
            import parches
            try:
                return script.Eventos(parches.eventos_xml(self, mapa, r['xml']))
            except Exception:
                return None
        return self._c(('eventos', int(mapa)), f)

    def objetos_evento(self, mapa):
        """Objetos del .mpc con un evento (u16[6]) que el jugador dispara al
        tocarlos o pisarlos: [{x, y, evento, nombre}]."""
        def f():
            ev = self.eventos(mapa)
            if not ev:
                return []
            out = []
            # las marcas TAG-* tambien traen evento (Temple of Glory: la TAG-白 de 270,39 con el
            # 碰撞 que lleva al TAG 14 donde esta el Sun king)
            for r in self.q("select x, y, nombre, f, clase from mpc_objetos where mapa=? and clase in ('otro','casa','marca')",
                            (self._de(mapa),)):
                k = json.loads(r['f'] or '[]')
                e = k[6] if len(k) > 6 else 0
                if e and e in ev.ev:
                    out.append({'x': r['x'], 'y': r['y'], 'evento': e, 'nombre': r['nombre']})
            import parches                       # (h) eventos sin dueno (Ruin Cave)
            return out + [o for o in parches.objetos(self, mapa) if o['evento'] in ev.ev]
        return self._c(('objev', int(mapa)), f)

    def casas(self, mapa):
        """Casas (house.obd) con su interior: el de afuera tiene el techo."""
        def f():
            filas = self.q("select seq, nombre, x, y from mpc_objetos where mapa=? and clase='casa'", (int(mapa),))
            base = lambda nm: nm.rsplit('-', 1)[0]
            afuera = [r for r in filas if '-' in r['nombre'] and r['nombre'].rsplit('-', 1)[1].startswith(('外', '背'))]
            out = []
            for r in filas:
                if '-' not in r['nombre'] or not r['nombre'].rsplit('-', 1)[1].startswith('內'):
                    continue
                cand = [a for a in afuera if base(a['nombre']) == base(r['nombre'])
                        and abs(a['x'] - r['x']) <= 6 and abs(a['y'] - r['y']) <= 6]
                if cand:
                    a = min(cand, key=lambda a: abs(a['x'] - r['x']) + abs(a['y'] - r['y']))
                    out.append({'afuera': [a['seq'], a['x'], a['y']], 'adentro': [r['seq'], r['x'], r['y']]})
            return out
        return self._c(('casas', int(mapa)), f)

    def clases(self):
        return self._c('clases', lambda: self.q('select id, nombre, nombre_zh, base, descripcion from clases order by id'))

    def exp_nivel(self, nv):
        """Experiencia ACUMULADA para llegar al nivel nv (level.xml exp_char)."""
        tabla = self._c('niveles', lambda: {r['nivel']: r['exp'] for r in self.q('select nivel, exp from niveles')})
        nv = int(nv)
        if nv in tabla:
            return tabla[nv]
        ultimo = max(tabla)
        return tabla[ultimo] + (nv - ultimo) * (tabla[ultimo] - tabla[ultimo - 1])

    def tope_exp_hab(self, nv):
        """level.xml 技能 del nivel. (h) Lo tomamos como el tope de experiencia
        de habilidad guardada (string 3376: "Skill experience has exceeded 70%
        of the upper limit"): al 46, 393.620, y Mighty Slash X cuesta 340.952."""
        tabla = self._c('niveles_hab', lambda: {r['nivel']: r['exp_skill'] for r in self.q('select nivel, exp_skill from niveles')})
        nv = int(nv)
        return tabla.get(nv) or tabla[max(tabla)]

    def hechizo_datos(self, i):
        """La fila completa de magic.xml (columna datos) de un hechizo."""
        def f():
            r = self.q1('select datos from hechizos where id=?', (int(i),))
            d = json.loads(r['datos']) if r else None
            if d:
                if d.get('name'):
                    d['name'] = _tr.campo('hechizo', i, 'nombre', d['name'])
                if d.get('desc'):
                    d['desc'] = _tr.campo('hechizo', i, 'descripcion', d['desc'].replace('\\n', '\n'), desc=True)
            return d
        return self._c(('hzd', int(i)), f)

    def libros(self):
        """{hechizo: [items]}: los pergaminos (物品類別 卷軸) que lo ensenan (動態資料1)."""
        def f():
            out = {}
            for r in self.q("select id, datos from items where categoria='卷軸'"):
                if self.oculto('items', r['id']):
                    continue
                d = json.loads(r['datos'])
                if str(d.get('動態資料1') or '').isdigit():
                    out.setdefault(int(d['動態資料1']), []).append(r['id'])
            return out
        return self._c(('libros', self.al2()), f)

    def ramas(self):
        """skill.xml: las pestanas de la ventana de habilidades (Warrior active
        skills, Onslaught, Guard...). Vacio si el content.db es viejo."""
        def f():
            try:
                return {r['rama']: r for r in self.q('select * from ramas')}
            except sqlite3.OperationalError:
                return {}
        return self._c('ramas', f)

    def tienda(self, i):
        return self._c(('tienda', int(i)), lambda: self._json(self.q1('select * from tiendas where id=?', (int(i),)), 'items'))

    def botin(self, i):
        return self._c(('botin', int(i)), lambda: self._json(self.q1('select * from botin where id=?', (int(i),)), 'items'))

    def mapselect(self, pagina):
        return self._c(('ms', int(pagina)), lambda: self._json(self.q1('select * from mapselect where id=?', (int(pagina),)),
                                                                'destinos'))

    def quest(self, i):
        """Una mision de quest.xml: nombre, pasos (步驟01..08 con su 地點/承接),
        premios (獎勵金錢, 獎勵經驗, 獎勵報酬N; 獎勵方式 全拿 = todos, 擇一 = uno)."""
        if self.oculto('quests', i):
            return None

        def f():
            r = self.q1('select nombre, datos from quests where id=?', (int(i),))
            if not r:
                return None
            d = json.loads(r['datos'])
            limpiar = lambda t: re.sub(r'/c(\$[0-9a-fA-F]|\*|#[0-9a-fA-F]{6})', '', t or '').replace('\\n', '\n')
            pasos = []
            for k in range(1, 9):
                t = d.get(f'步驟{k:02d}')
                if t:
                    # texto_orig / npc_orig: los de quest.xml sin la capa de textos; script.contadores lee de ahi el
                    # monstruo y la cantidad de los pasos "matar N" (que no dependa de como se reescribio el paso)
                    pasos.append({'texto': _tr.campo('quest', i, f'paso{k}', limpiar(t), desc=True),
                                  'texto_orig': limpiar(t), 'npc_orig': d.get(f'承接{k:02d}', ''),
                                  'npc': self.nombre_npc(_tr.campo('quest', i, f'npc{k}', d.get(f'承接{k:02d}', ''))),
                                  'lugar': self.lugar(_tr.campo('quest', i, f'lugar{k}', d.get(f'地點{k:02d}', '')))})
            premios = [(int(d[f'獎勵報酬{k}']), int(d.get(f'獎勵報酬{k}數量') or 1)) for k in range(1, 7)
                       if str(d.get(f'獎勵報酬{k}') or '').isdigit()]
            num = lambda v: int(float(v)) if str(v or '').replace('.', '').isdigit() else 0
            return {'id': int(i), 'nombre': _tr.campo('quest', i, 'nombre', r['nombre']),
                    'pasos': pasos, 'intro': _tr.campo('quest', i, 'intro', limpiar(d.get('任務前言', '')), desc=True),
                    'oro': num(d.get('獎勵金錢')), 'exp': num(d.get('獎勵經驗')), 'premios': premios,
                    'elegir': d.get('獎勵方式') == '擇一', 'nivel': num(d.get('承接等級')),
                    'quitar': [(int(d[f'刪除道具{k:02d}']), int(d.get(f'刪除數量{k:02d}') or 1)) for k in range(1, 6)
                               if str(d.get(f'刪除道具{k:02d}') or '').isdigit()],
                    'zona': d.get('任務區域', ''), 'tipo': d.get('任務分類', ''),
                    # para la pestaña Available del diario (54100): 承接等級..最高承接等級, 前置任務1..5,
                    # 職業限制, 可否重接, 物品判斷 y donde empieza (起始地點 / 起始承接)
                    'nivel_max': num(d.get('最高承接等級')) or 999,
                    'previas': [int(d[f'前置任務{k}']) for k in range(1, 6) if str(d.get(f'前置任務{k}') or '').isdigit()],
                    'clase': d.get('職業限制', ''), 'repetible': d.get('可否重接') == '可重接',
                    'objeto': int(d['物品判斷']) if str(d.get('物品判斷') or '').isdigit() else 0,
                    'inicio_lugar': self.lugar(_tr.campo('quest', i, 'inicio_lugar', d.get('起始地點', ''))),
                    'inicio_npc': self.nombre_npc(_tr.campo('quest', i, 'inicio_npc', d.get('起始承接', '')))}
        return self._c(('quest', int(i)), f)

    def lugar(self, t):
        """Un lugar de quest.xml (地點NN, 起始地點) escrito como el nombre de un mapa ("Vixen city", "Seaside tribe
        (destroyed)") -> el nombre del mapa con la capa de traducciones ("Vixen City"); lo demas queda igual."""
        def f():
            out = {}
            for r in self.q('select id, nombre from mapas'):
                m = self.mapa(r['id'])
                if m and r['nombre']:
                    out.setdefault(r['nombre'].strip().lower(), m['nombre'])
                    out.setdefault((m['nombre'] or '').strip().lower(), m['nombre'])
            return out
        return self._c('lugares', f).get((t or '').strip().lower(), t)

    def nombre_npc(self, t):
        """Un NPC nombrado en quest.xml (承接NN, 起始承接) -> su nombre con la capa de traducciones."""
        def f():
            out = {}
            for r in self.q('select id, nombre from npcs'):
                if r['nombre']:
                    out.setdefault(r['nombre'].strip().lower(), _tr.campo('npc', r['id'], 'nombre', r['nombre']))
            return out
        return self._c('nombres_npc', f).get((t or '').strip().lower(), t)

    def quests_iniciables(self):
        """Las misiones que algun guion de NPC o evento de mapa empieza (SET_STEP [mision, 0]):
        las demas de quest.xml no las da nadie en el juego, asi que no van en Available."""
        def f():
            pat = re.compile(r'<動作 編號="4">\s*<參數 數值="(\d+)"/>\s*<參數 數值="0"/>')
            out = set()
            for t in ('guiones', 'eventos'):
                try:
                    for r in self.q(f'select xml from {t}'):
                        out.update(int(q) for q in pat.findall(r['xml'] or ''))
                except sqlite3.OperationalError:
                    pass
            return sorted(out)
        return self._c('quests_iniciables', f)

    def ocultos(self):
        """Sprites de .obd con SP_ATTRIB_HIDE (marcas, carteles invisibles)."""
        def f():
            try:
                import assets
                return {k for k, v in assets.objetos_obd().items() if 'SP_ATTRIB_HIDE' in str(v.get('flags'))}
            except Exception:
                return set()
        return self._c('ocultos', f)
