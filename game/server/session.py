"""Una sesion por conexion WebSocket: login, personajes y el juego.

Cada mensaje del cliente {t: 'x', ...} llama a c_x(m). Lo que se le manda al
cliente lleva 't' (ver docs/03_PROTOCOLO_WEB.md).
"""
import json
import logging
import random
import re
import time

import character as _pj
import doll as _doll
import habilidades as _hab
import etapas as _etapas
import equipo as _equipo
import guion_mapa as _gm
import mall as _mall
import comercio as _comercio
import banco as _banco
import almacen_gremio as _almacen
import guardian as _guard
import canje as _canje
import logros as _logros
import amigos as _amigos
import fabricar as _fabricar
import recolectar as _recolectar
import emotes as _emotes
import oro as _oro
import gremio as _gremio
import herencia as _herencia
import mascotas as _mascotas
import jefes as _jefes
import estrellas as _estrellas
import puesto as _puesto
import preguntas as _preg
import refuerzo as _refuerzo
import gemas as _gemas
import descomponer as _descomp
import verdes as _verdes
import conjuntos as _conjuntos
import formaciones as _formaciones
import mascotas_avanzado as _mav
import amor as _amor
import durabilidad as _dur
import items as _items
import campo as _campo
import rojoblanco as _rb
import asedio as _as
import runas as _runas  # noqa: F401  (registra sus REGLAS antes de armar el Contenido)
import pase as _pase_  # noqa: F401  (idem)
import dota as _dota
import usar as _usar
import script as _guion
from saves import NOMBRE_OK
from world import Jugador, Monstruo, Npc, dist, hostiles, es_blanco

log = logging.getLogger('sesion')

# acciones de eventdef.xml que viajan o abren algo: cortan el resto
VIAJE = {3, 39, 37}


class Sesion:
    def __init__(self, mundo, mandar, ip='?'):
        self.mundo, self._mandar, self.ip = mundo, mandar, ip
        self.c = mundo.c
        self.usuario = None
        self.p = None
        self.j = None
        self.dlg = None
        self.mapsel = None
        self.tienda_abierta = None
        self.ultimo = time.monotonic()

    # ---------------------------------------------------------------- utiles
    def mandar(self, msg):
        self._mandar(msg)

    def aviso(self, texto, tipo='info'):
        if texto:
            self.mandar({'t': 'aviso', 'texto': texto, 'tipo': tipo})

    def manejar(self, m):
        if not isinstance(m, dict):
            return
        t = str(m.get('t', ''))
        if not re.fullmatch(r'[a-z_]{1,24}', t):
            return
        if t not in ('entrar', 'ping') and not self.usuario:
            return
        if t in JUEGO and not self.j:
            return
        if t in SIN_DOTA and self.p and self.p.get('dota'):
            # (65231) en el DotA solo valen los objetos y las habilidades del heroe: nada del personaje
            return self.aviso(SIN_DOTA[t], 'malo')
        f = getattr(self, f'c_{t}', None)
        if f:
            try:
                f(m)
            except Exception:
                log.exception('mensaje %s', t)

    def cerrar(self):
        _almacen.soltar(self)
        if self.j and self.j.mapa.id == _rb.MAPA:
            _rb.al_salir(self)
        try:
            _dota.al_desconectar(self)
        except Exception:
            log.exception('dota al salir')
        _comercio.salir(self)
        _puesto.cerrar(self, avisar=False)
        _preg.al_salir(self)
        if self.p and self.j:
            j, self.j = self.j, None                 # que los amigos ya lo vean desconectado
            try:
                _amigos.avisar_a_amigos(self)
            finally:
                self.j = j
        if getattr(self, 'reclutando', None):
            _equipo.sacar_cartel(self)
        if self.j:
            try:
                _mascotas.retirar(self, 0, avisar=False)     # la vida de las sacadas queda en el objeto
            except Exception:
                log.exception('mascotas al salir')
            self.guardar()
            self.j.mapa.quitar(self.j)
            self.j = None
            try:
                _gremio.conectado(self, False)       # 2482 a los del gremio (ya fuera del mundo)
            except Exception:
                log.exception('gremio al salir')
        eq = _equipo.de(self)
        if eq:
            # (h) una desconexion espera equipo_desconexion_s antes de sacarlo del equipo
            eq.difundir(forzar=True)
            self.mundo.programar(self.c.regla('equipo_desconexion_s'),
                                 lambda: self.j is None and _equipo.de(self) is eq and eq.salir(self))

    def guardar(self):
        if self.p and self.p.get('id'):
            if self.j:
                self.p['mapa'], self.p['x'], self.p['y'] = self.j.mapa.id, int(round(self.j.x)), int(round(self.j.y))
            self.mundo.partidas.guardar(self.p)

    # ---------------------------------------------------------------- cuenta
    def c_ping(self, m):
        self.mandar({'t': 'pong', 'n': m.get('n')})

    def c_entrar(self, m):
        cms = getattr(self.mundo, 'cms', None)
        if m.get('token') and cms:                   # la sesion del sitio web (Play desde /account o la portada)
            u = cms.usuario(str(m['token']))
            if not u:
                return self.mandar({'t': 'login', 'ok': False, 'texto': '', 'token': False})
            self.usuario = u
            self.mandar({'t': 'login', 'ok': True, 'texto': '', 'usuario': u})
            return self.c_personajes({})
        ok, msg = self.mundo.partidas.entrar(m.get('usuario'), m.get('clave'), crear=bool(m.get('crear')))
        if not ok:
            return self.mandar({'t': 'login', 'ok': False, 'texto': msg})
        self.usuario = str(m.get('usuario')).strip().lower()
        self.mandar({'t': 'login', 'ok': True, 'texto': msg, 'usuario': self.usuario})
        self.c_personajes({})

    def c_personajes(self, m):
        lista = []
        for p in self.mundo.partidas.lista(self.usuario):
            lista.append({'id': p['id'], 'nombre': p['nombre'], 'nivel': p.get('nivel', 1), 'clase': p.get('clase', 0),
                          'mapa': (self.c.mapa(p.get('mapa')) or {}).get('nombre', ''),
                          'capas': _doll.capas(self.mundo.A, self.c, p.get('equipo'), p.get('genero'), p.get('pelo'),
                                               p.get('color_pelo'), p.get('piel'))})
        cl = {k['id']: k for k in self.c.clases()}
        self.mandar({'t': 'personajes', 'lista': lista, 'max': self.c.regla('personajes_max'),
                     'clases': {k['id']: k['nombre'] for k in self.c.clases()},
                     # las 6 de la pantalla de creacion (FUN_0044bc80), con el help de class.xml
                     'iniciales': [{'id': k, 'nombre': cl[k]['nombre'], 'descripcion': cl[k]['descripcion'],
                                    'arma': [(_items.info(self.c, i) or {}).get('nombre', '') for i in ARMA_INICIAL.get(k, [])],
                                    'habilidades': [_hab.grupo(self.c, g)['nombre'] for g in _hab.iniciales(self.c, k)]}
                                   for k in _pj.CLASES_INICIALES if k in cl]})

    def c_crear_pj(self, m):
        nombre = str(m.get('nombre', '')).strip()
        if not NOMBRE_OK.match(nombre):
            return self.aviso('Name: 3-16 letters, numbers or _', 'malo')
        if len(self.mundo.partidas.lista(self.usuario)) >= self.c.regla('personajes_max'):
            return self.aviso('You cannot create more characters.', 'malo')
        if self.mundo.partidas.existe_nombre(nombre):
            return self.aviso('That name is already taken.', 'malo')
        try:
            clase = int(m.get('clase') or 0)
        except (TypeError, ValueError):
            clase = 0
        if clase not in _pj.CLASES_INICIALES:
            return self.aviso('Choose a class.', 'malo')
        p = _pj.nuevo(self.c, nombre, m.get('genero'), m.get('pelo'), m.get('color_pelo'), m.get('piel'), clase)
        R = self.c.regla
        for item, cant in (R('kit_inicial') or KIT_INICIAL):
            if self.c.item(item):
                _items.agregar(self.c, p, item, cant)
        armas = R('arma_inicial') or ARMA_INICIAL
        for item in (R('ropa_inicial') or ROPA_INICIAL) + (armas.get(clase) or armas.get(str(clase)) or []):  # puestos (h)
            it = self.c.item(item)
            if it and it.get('ranura'):
                p['equipo'][it['ranura']] = {'item': item, 'cant': 1}
        if R('emote_barra_inicial'):            # la barra de emotes ya cargada (el mundo propio; en MAO arranca vacia)
            p['emote_barra'] = [int(e) for e in R('emote_barra_inicial')][:10]
        d = _pj.derivados(self.c, p)            # con la ropa puesta: vida y MP llenos
        p['hp'], p['mp'] = d['hp_max'], d['mp_max']
        if self.mundo.partidas.crear(self.usuario, p) is None:
            return self.aviso('That name is already taken.', 'malo')
        self.c_personajes({})

    def c_borrar_pj(self, m):
        self.mundo.partidas.borrar(self.usuario, int(m.get('id', 0)))
        self.c_personajes({})

    def c_jugar(self, m):
        p = self.mundo.partidas.cargar(self.usuario, int(m.get('id', 0)))
        if not p:
            return
        for j in list(self.mundo.jugadores()):
            if j.p.get('id') == p['id']:
                j.sesion.mandar({'t': 'expulsado', 'texto': 'This character entered from another place.'})
                j.sesion.cerrar()
        self.p = _pj.asegurar(self.c, p)
        mid = p.get('mapa') or self.c.regla('mapa_inicial')
        if not self.c.mapa(mid):
            mid = self.c.regla('mapa_inicial')
        x, y = p.get('x'), p.get('y')
        _equipo.reconectar(self)
        dota_copia = None
        vd = _dota.al_conectar(self)               # su partida de DotA sigue: vuelve; si no, deja de ser heroe
        if vd:
            mid, x, y, dota_copia = vd
        copia = p.get('copia')
        cm = self.mundo.mapas.get(copia) if copia else None
        volver = (_etapas.es_etapa(self.c, mid) and cm is not None and cm.id == int(mid) and cm.etapa is not None
                  and cm.etapa.fin is None)
        if volver:
            pass                                    # su copia (o la del equipo) sigue abierta: vuelve ahi
        elif _etapas.es_etapa(self.c, mid) and self.mundo.copia_viva(mid, p.get('id')) is None:
            # su copia ya se cerro: a la entrada de la etapa (副本入口 / 副本入口tag)
            d = _etapas.datos(self.c, mid)
            mid = _etapas._n(d.get('副本入口')) or self.c.regla('mapa_inicial')
            pts = self.c.punto(mid, _etapas._n(d.get('副本入口tag'))) or self.c.punto(mid, 1)
            x, y = pts[0] if pts else (None, None)
        if not self.entrar_mapa(mid, x, y, llave=False, copia=copia if volver else None, dota=dota_copia) and self.j is None:
            self.entrar_mapa(self.c.regla('mapa_revivir') or self.c.regla('mapa_inicial'), None, None, llave=False)
        self.mandar({'t': 'ficha', **_pj.ficha(self.c, self.p, self.j.d)})
        self.mandar(_items.vista(self.c, self.p))
        self.mandar(_hab.vista(self.c, self.p))
        self.j._mandar_buffs()
        self.mandar_quests()
        self.aviso(f"Welcome to {self.c.mapa(mid)['nombre']}, {p['nombre']}!", 'sistema')
        self.mandar(_fabricar.vista(self.c, p))       # las recetas aprendidas (op 2 +0xc1d)
        self.mandar(_amigos.vista(self))              # 0x28 / 0x41: los amigos y la lista negra
        self.mandar(_emotes.vista(self.c, p))         # S->C 93 (comprados) + 30 tipo 6 (la barra)
        _gremio.conectado(self, True)                 # S->C 86 / 87 y 2481 a los demas
        _mascotas.mandar(self)                        # la cuenta n / max de la formacion
        _formaciones.mandar(self)                     # las formaciones de mascotas (pet_array.xml)
        _amor.mandar(self)                            # S->C 113: el diario de amor
        _amor.conectado(self)                         # 1846 al conyuge
        self.mandar(_jefes.vista(p))                  # S->C 322: las muertes de cada jefe (libro de BOSS)
        self.mandar(_estrellas.vista(self))           # S->C 395: el estado de los nucleos estelares
        _campo.avisar_activos(self)                   # los campos de batalla abiertos ahora (campo.js)
        _amigos.avisar_a_amigos(self)
        import pase as _pase
        _pase.evento(self, 'login')                   # 登入遊戲類 (el pase de AL2 TW)
        if _pase.temporada(self.c):
            self.mandar({'t': 'pase_hay', 'nombre': _pase.nombre_temporada(_pase.temporada(self.c))})
        n = self.mundo.partidas.correos_no_leidos(p['id'])
        if n:
            self.mandar({'t': 'correo_nuevo', 'no_leidos': n})      # 0x40: el icono 3351

    # ---------------------------------------------------------------- mapas
    def llave_etapa(self, mid):
        """Las BOSS關卡 piden una llave (stage.xml 進入需求物品, se gastan 刪除數量) para
        empezar una corrida; volver a la propia sin terminar no la pide. Sin ella: string 2390."""
        d = _etapas.datos(self.c, mid)
        item, cant = _etapas._n(d.get('進入需求物品')), max(1, _etapas._n(d.get('刪除數量'), 1))
        if not item:
            return True
        m = self.mundo.mapas.get(f"{int(mid)}#{self.p.get('id')}")
        if m is not None and m.etapa and m.etapa.fin is None:
            return True
        if _items.cuantos(self.p, item) < cant:
            it = self.c.item(item) or {}
            self.aviso(self.c.s(2390, it.get('nombre', 'A key'), (self.c.mapa(mid) or {}).get('nombre', ''),
                                defecto='%s is required to enter %s.'), 'malo')
            return False
        _items.quitar(self.c, self.p, item, cant)
        self.mandar(_items.vista(self.c, self.p))
        return True

    def entrar_mapa(self, mid, x=None, y=None, llave=True, dificultad=None, copia=None, publica=False, dota=None):
        """Pone al personaje en el mapa `mid`. Las etapas (動態空間) son copias: la propia (se crea si no
        hay: llave, tope de entradas) o la publica de otro (`copia` = su clave)."""
        etapa = _etapas.es_etapa(self.c, mid)
        otra = None
        eq = _equipo.de(self)
        _comercio.salir(self)                    # cambiar de mapa corta el comercio
        _puesto.cerrar(self)                     # (h) y el puesto
        self.puesto_viendo = None
        if self.j and int(mid) == 446 and self.j.mapa.id != 446:     # el mercado: de donde vino (LEAVE_MARKET 83)
            self.p['mercado_vuelta'] = [self.j.mapa.id, round(self.j.x), round(self.j.y)]
        _fabricar.parar(self, avisar=False)
        _recolectar.parar(self)
        self.banco_abierto = False
        self.banco_modo = None
        _almacen.soltar(self)
        self.canje_grupo = None
        if etapa and copia:
            otra = self.mundo.mapas.get(copia)
            if (otra is None or otra.id != int(mid) or not otra.etapa or otra.etapa.fin is not None
                    or not (getattr(otra, 'publica', False) or copia == f"{int(mid)}#{self.p.get('id')}"
                            or (eq and getattr(otra, 'equipo', None) == eq.id)
                            or copia == self.p.get('copia'))):
                self.aviso('That instance is no longer available.', 'malo')
                return False
        if etapa and otra is None and eq:
            # 隊伍或個人: el equipo comparte la copia que abrio cualquiera de ellos
            otra = self._copia_equipo(mid)
            if otra is not None and len(otra.jugadores()) >= _equipo.MAX_MIEMBROS and self.j not in otra.jugadores():
                self.aviso(self.c.s(2448, defecto='Unable to enter the dungeon, the team is full.'), 'malo')
                return False
        gremio_copia = None
        if int(mid) == _dota.MAPA and dota is None:
            self.aviso('The DotA map can only be entered from a match (DotA Master, Battlefront Area).', 'malo')
            return False
        if int(mid) == _guard.MAPA:                 # el Guardian: cada gremio en su copia (msg 57659)
            g = _gremio.de(self)
            if not g:
                self.aviso(self._msg(57659) or 'You need a guild to enter.', 'malo')
                return False
            gremio_copia = g['id']
        nueva = etapa and otra is None and self.mundo.copia_viva(mid, self.p.get('id')) is None
        if nueva and llave and self.j:
            if _etapas.entradas_recientes(self.c, self.p, mid) >= self.c.regla('inst_entradas_max'):
                self.aviso(self.c.s(1929, defecto='You cannot enter the same instance more than 4 times within 2 hours!'), 'malo')
                return False
            if not self.llave_etapa(mid):
                return False
        if self.j:
            if self.j.mapa.id == _rb.MAPA and int(mid) != _rb.MAPA:
                _rb.al_salir(self)                  # el cristal que llevaba vuelve a su campamento
            self.j.mapa.quitar(self.j)
        if etapa:
            if dificultad is None:
                dificultad = getattr(self, 'dif_pend', 0)
            if otra is not None:
                mapa = otra
            else:
                mapa = self.mundo.etapa(mid, self.p.get('id'), dificultad, publica, self.p.get('nombre', ''))
                if eq and mapa.etapa and mapa.etapa.fin is None:
                    mapa.equipo = eq.id                    # los companeros que entren van a esta
                if nueva and llave:
                    _etapas.contar_entrada(self.c, self.p, mid)
        elif gremio_copia is not None:
            mapa = self.mundo.copia_gremio(mid, gremio_copia)
        elif dota is not None and self.mundo.mapas.get(dota) is not None:
            mapa = self.mundo.mapas[dota]                  # la copia de la partida de DotA
        else:
            mapa = self.mundo.mapa(mid)
        if (x is None or y is None) and mapa.etapa:
            x, y = _etapas.entrada(self.c, mid)            # la entrada de la etapa (TAG del mapa del mundo / 2)
        if x is None or y is None:
            pts = self.c.punto(mid, 1) or [(mapa.ancho // 2, mapa.alto // 2)]
            x, y = pts[0]
        x, y = mapa.libre_cerca(int(x), int(y), 12)
        self.p['mapa'], self.p['x'], self.p['y'] = mapa.id, x, y
        self.p['copia'] = mapa.clave if mapa.etapa else None     # para volver a la misma al reconectar
        self.j = Jugador(mapa, self, self.p)
        self.actualizar_apariencia(avisar=False)
        self.dlg = self.mapsel = self.tienda_abierta = None
        info = mapa.info
        self.mandar({'t': 'mapa', 'id': mapa.id, 'nombre': info.get('nombre'), 'yo': self.j.id,
                     'ancho': mapa.ancho, 'alto': mapa.alto, 'musica': info.get('musica'), 'tipo': info.get('tipo'),
                     'portales': [{'x': p['x'], 'y': p['y'], 'destino': p['destino'],
                                   'nombre': (self.c.mapa(p['destino']) or {}).get('nombre', '')}
                                  for p in _salidas(mapa.portales)],
                     'objetos_ev': [{'x': o['x'], 'y': o['y']} for o in mapa.objetos_ev],
                     'casas': self.c.casas(mapa.id),
                     'barreras': [list(c) for c in sorted(mapa.bloqueadas)],
                     'estaticos': {str(k): v for k, v in mapa.estaticos.items()}})
        mapa.poner(self.j)
        self.mandar({'t': 'entidades', 'lista': [e.vista() for e in mapa.ents.values()]})
        self.j.yo()
        _mascotas.recolocar(self)                    # las mascotas sacadas vienen con el dueño
        if mapa.etapa:
            mapa.etapa.entradas.setdefault(self.p['nombre'], (x, y))
            mapa.etapa.avisar(self.j)
            if mapa.etapa.resultado:
                self.mandar({'t': 'etapa_fin', **mapa.etapa.resultado})
        else:
            self.mandar({'t': 'etapa', 'nada': True})
        # 進入地圖 (14): eventos al entrar al mapa
        self._eventos_de_tipo(14)
        _gm.al_entrar(self)
        if mapa.id == _rb.MAPA:
            _rb.al_entrar(self)
        elif _as.es_mapa(mapa.id):
            _as.al_entrar(self)
        elif _dota.al_entrar(self):
            pass
        else:
            self.mandar({'t': 'campo_marcador', 'nada': True})
            self.mandar({'t': 'pvp', 'zona': None})
        import territorios as _terr
        _terr.al_entrar(self, mapa.id)                 # 2766 "Entering territory of %s."
        return True

    def _eventos_de_tipo(self, tipo):
        evs = self.c.eventos(self.j.mapa.id)
        if not evs:
            return
        for eid, e in evs.ev.items():
            if any(d[0] == tipo for d in e['disparadores']):
                self.evento(eid, tipo)

    def actualizar_apariencia(self, avisar=True):
        p = self.p
        self.j.capas = _doll.capas(self.mundo.A, self.c, p.get('equipo'), p.get('genero'), p.get('pelo'),
                                   p.get('color_pelo'), p.get('piel'))
        self.j.arma = _doll.tipo_arma(self.c, p.get('equipo'))
        self.j.snd = _doll.sonido_arma(self.mundo.A, self.c, p.get('equipo'))      # chardef 攻擊音效1 / 擊中音效1
        ahora = time.time()
        heroe = _dota.capas_heroe(self)               # el heroe del DotA: su sprite de hero.xml
        if heroe:
            self.j.capas, self.j.arma = heroe, ''
        for b in p.get('buffs') or []:            # transformado (變身型): un solo sprite, el de 動態參數1
            d = self.c.hechizo_datos(b['hz']) or {}
            if b.get('hasta', 0) > ahora and d.get('變身型') == _hab.SI and _hab._n(d.get('動態參數1')):
                self.j.capas, self.j.arma = [_hab._n(d.get('動態參數1'))], ''
        if avisar:
            self.j.mapa.difundir({'t': 'apariencia', 'id': self.j.id, 'capas': self.j.capas, 'arma': self.j.arma,
                                  'snd': self.j.snd, **_dota.vista_jugador(self.j)})

    # ---------------------------------------------------------------- movimiento
    def c_mover(self, m):
        j = self.j
        if j.muerto:
            return
        if j.bits() & {_hab.B_INMOVIL, _hab.B_ATADO}:
            return self.aviso('You cannot move right now.', 'malo')
        if _puesto.abierto(self) and self.c.regla('puesto_inmovil'):    # (h) el que monta el puesto no camina
            return self.aviso(self.c.s(340), 'malo')
        _fabricar.parar(self)                    # (h) moverse corta la fabricacion y la recoleccion
        _recolectar.parar(self)
        ruta = j.mapa.validar_ruta(j.casilla(), m.get('ruta'))
        j.objetivo = None
        j.pendiente = None
        j.hab_pend = None
        if j.sentado:
            j.sentado = False
            j.mapa.difundir({'t': 'sentado', 'id': j.id, 'si': False})
        if not ruta:
            return j.parar()
        j.ir(ruta)

    def c_parar(self, m):
        self.j.objetivo = None
        self.j.pendiente = None
        if self.j.ruta:
            self.j.parar()

    def c_sentarse(self, m):
        j = self.j
        if j.muerto:
            return
        if j.ruta:
            j.parar()
        j.objetivo = None
        j.sentado = not j.sentado
        self.sentado_desde = time.time() if j.sentado else None       # 角色原地坐著 (logros.py)
        j.mapa.difundir({'t': 'sentado', 'id': j.id, 'si': j.sentado})

    def en_casilla(self, x, y):
        """Llego al final de su ruta: lo pendiente (hablar con alguien) y lo que pisa."""
        j = self.j
        pend = getattr(j, 'pendiente', None)
        if pend:
            j.pendiente = None
            que, o = pend
            if que == 'hablar' and o.mapa is j.mapa and dist(j, o) <= 6:
                return self.dialogo(o)
            if que == 'recolectar' and o.mapa is j.mapa and o.id in j.mapa.ents:
                return _recolectar.empezar(self, o)
        p = j.mapa.portal_en(x, y)
        if p and getattr(self, '_pisado', None) != (x, y, id(p)):
            return self.evento(p['evento'], p['disparo'], p)
        o = j.mapa.objeto_en(x, y)
        if o:
            ya = getattr(self, '_pisado', None) == (o['x'], o['y'], id(o))
            for t in ((2, 3) if ya else (1, 2, 3)):     # al final de la ruta: pisar, apretar, chocar
                if self.evento(o['evento'], t, o):
                    break

    def pisar(self, x, y):
        """Paso por una casilla (sin parar): el 踏入 (1) de lo que esta justo ahi."""
        p = self.j.mapa.portal_en(x, y, r=0.6)
        if p and p.get('disparo') == 1:
            self._pisado = (x, y, id(p))
            if self.evento(p['evento'], 1, p):
                return
        # (h, Franco) las marcas que se pisan (los secretos de cada mapa: libros, filosofos, logros de Explore) toman
        # 3 x 3 casillas en vez de 1: pasar al lado tambien las dispara. Regla 'pisar_radio' (0.6 = solo la casilla).
        o = self.j.mapa.objeto_en(x, y, r=self.c.regla('pisar_radio'))
        if o and o.get('evento') and getattr(self, '_pisado', None) != (o['x'], o['y'], id(o)):
            self._pisado = (o['x'], o['y'], id(o))
            self.evento(o['evento'], 1, o)
        elif not o and not p:
            self._pisado = None                      # salio de la marca: la proxima vez que la pise vuelve a contar

    def _acercar(self, o, a=1):
        j = self.j
        ruta = j.mapa.camino(j.casilla(), o.casilla(), limite=60000, parar_a=a)   # (antes 4000: los NPC lejos no se alcanzaban)
        if ruta:
            j.ir(ruta)
        return ruta

    # ---------------------------------------------------------------- combate
    def c_atacar(self, m):
        j = self.j
        o = j.mapa.ents.get(int(m.get('id', 0)))
        if j.muerto or o is None or o.muerto:
            return
        if isinstance(o, Jugador):                    # PvP: solo en el campo de batalla, contra la otra legion
            if hostiles(j, o):
                j.objetivo, j.pendiente = o, None
            return
        if not isinstance(o, Monstruo) or getattr(o, 'dueno', None) is not None or not es_blanco(j, o):
            return
        if j.sentado:
            j.sentado = False
            j.mapa.difundir({'t': 'sentado', 'id': j.id, 'si': False})
        ev = ((o.s or {}).get('datos') or {}).get('evento')
        if ev and dist(j, o) <= 3 and self.evento(ev, 2, o):
            return                                     # 按下: el monstruo con evento se aprieta (Pandora trigger)
        j.objetivo = o
        j.pendiente = None

    def al_morir(self):
        if _dota.heroe_murio(self):                  # el heroe del DotA: renace en su base
            return
        if self.j.mapa.etapa:
            self.j.mapa.etapa.caida(self.j)
        if _as.es_mapa(self.j.mapa.id):              # guerra de ciudades: (h) revive en la base de su lado a los 5 s
            _as.al_morir(self)
            j = self.j

            def volver():
                if self.j is j and j.muerto:
                    pts = _as.entrada(self, j.mapa.id)
                    self.p['hp'], self.p['mp'] = j.d['hp_max'], j.d['mp_max']
                    x, y = random.choice(pts) if pts else (None, None)
                    self.entrar_mapa(j.mapa.id, x, y)
                    self.mandar({'t': 'revivio'})
            self.mundo.programar(5, volver)
            return self.mandar({'t': 'muerte', 'texto': 'You fall back to your camp in a few seconds.', 'auto': True})
        if self.j.mapa.id == _rb.MAPA:               # Holy Battlefield: "...resurrecting after three seconds" (2626)
            _rb.al_morir(self)
            return self.mandar({'t': 'muerte', 'texto': self.c.s(2626), 'auto': True})
        if self.j.mapa.id == _guard.MAPA:            # Guardian: "automatically resurrected here after 5 seconds" (57627)
            j = self.j
            def volver():
                if self.j is j and j.muerto:
                    self.revivir_aqui(50)
            self.mundo.programar(5, volver)
        self.mandar({'t': 'muerte', 'texto': 'You have fallen. Return to the revival point?'})

    def c_revivir(self, m):
        j = self.j
        if not j.muerto:
            return
        et = j.mapa.etapa
        if et and et.fin is None:
            # (h) en la corrida de una etapa se revive donde se entro, sin perder la vuelta
            x, y = et.entradas.get(self.p['nombre'], (None, None))
            self.p['hp'] = max(1, j.d['hp_max'] // 2)
            self.p['mp'] = max(0, j.d['mp_max'] // 2)
            self.entrar_mapa(j.mapa.id, x, y)
            return self.mandar({'t': 'revivio'})
        r = self.p.get('revivir') or {}
        mid = r.get('mapa') or self.c.regla('mapa_revivir')
        if r.get('x') is not None:
            x, y = r['x'], r['y']
        else:
            pts = self.c.punto(mid, self.c.regla('punto_revivir')) or self.c.punto(mid, 1) or [(None, None)]
            x, y = random.choice(pts)
        self.p['hp'] = max(1, j.d['hp_max'] // 2)
        self.p['mp'] = max(0, j.d['mp_max'] // 2)
        self.entrar_mapa(mid, x, y)
        self.mandar({'t': 'revivio'})

    def revivir_aqui(self, pct=100, buffs=()):
        """Revive donde cayo (los objetos de 使用公式 10 y Revival, 公式 6 sobre un 屍體): con pct % de vida y MP
        (h) y los buffs que deje. Se vuelve a poner en el mismo mapa (y la misma copia de la etapa)."""
        j = self.j
        if not j or not j.muerto:
            return False
        pct = max(1, min(100, int(pct)))
        self.p['hp'] = max(1, j.d['hp_max'] * pct // 100)
        self.p['mp'] = max(self.p.get('mp', 0), j.d['mp_max'] * pct // 100)
        for hz in buffs:
            dh = self.c.hechizo_datos(hz) if hz else None
            if dh:
                _hab.poner_buff(self.c, self.p, hz, dh)
        mapa, (cx, cy) = j.mapa, (round(j.x), round(j.y))
        self.entrar_mapa(mapa.id, cx, cy, llave=False, copia=mapa.clave if mapa.etapa else None)
        self.mandar({'t': 'revivio'})
        self.j._mandar_buffs()
        return True

    # ---------------------------------------------------------------- NPC y guiones
    def c_hablar(self, m):
        j = self.j
        o = j.mapa.ents.get(int(m.get('id', 0)))
        if not isinstance(o, Npc) or j.muerto:
            return
        if dist(j, o) > 4:
            j.pendiente = ('hablar', o)
            return self._acercar(o, 2)
        self.dialogo(o)

    def c_buscar_npc(self, m):
        """Auto-tracking (como el "Go" 450 del diario, quest.lua OnFindQuestNpc / game.findnpc, y el autowalk del
        rastreador de misiones): c2s {nombre, lugar?} -> s2c 'ruta_npc' con donde esta el NPC y, si esta en otro mapa,
        la salida de este mapa por la que se llega (BFS por los portales; el mapa del mundo no cuenta, h)."""
        nombre = str(m.get('nombre') or '').strip().lower()
        lugar = str(m.get('lugar') or '').strip().lower()
        if not nombre:
            return
        aca = self.j.mapa.id
        # tambien los monstruos de los pasos "Defeat ..." (承接 = el monstruo): se camina hasta el mas cercano
        vivos = [e for e in self.j.mapa.ents.values() if isinstance(e, (Npc, Monstruo)) and (e.nombre or '').lower() == nombre
                 and not getattr(e, 'oculto', False) and not getattr(e, 'muerto', False)]
        if vivos:
            e = min(vivos, key=lambda e: (not isinstance(e, Npc), dist(self.j, e)))
            return self.mandar({'t': 'ruta_npc', 'nombre': e.nombre, 'mapa': aca, 'x': e.x, 'y': e.y, 'id': e.id,
                                'npc': isinstance(e, Npc)})
        filas = self.c.q("select mapa, x, y, nombre from spawns where lower(nombre)=? order by tipo != 'npc'", (nombre,))
        if not filas:
            return self.mandar({'t': 'ruta_npc', 'nombre': m.get('nombre'), 'falta': True})
        grafo = self.c.grafo_portales()
        mejor = None
        for f in filas:
            camino = _items_ruta_mapas(grafo, aca, f['mapa'])
            nom = (self.c.mapa(f['mapa']) or {}).get('nombre', '')
            clave = (0 if lugar and lugar in nom.lower() else 1, len(camino) if camino is not None else 999)
            if mejor is None or clave < mejor[0]:
                mejor = (clave, f, camino, nom)
        _, f, camino, nom = mejor
        out = {'t': 'ruta_npc', 'nombre': f['nombre'], 'mapa': f['mapa'], 'mapa_nombre': nom, 'x': f['x'], 'y': f['y']}
        if camino:
            out['salida'] = {'x': camino[0][1], 'y': camino[0][2], 'a': camino[0][0], 'pasos': len(camino)}
        elif camino is None:
            out['lejos'] = True
        self.mandar(out)

    def dialogo(self, o):
        g = self.c.guion(self.j.mapa.id)
        if g and o.entrada and o.entrada in g.nodos:
            return self.guion_abrir(o, o.entrada)
        if getattr(o, 'evento', 0) and (self.evento(o.evento, 2, o) or self.evento(o.evento, 3, o)):
            return                                  # 按下 / 碰撞: el evento del NPC (el Portal: 82)
        self.dlg = None
        nm = o.nombre or 'NPC'
        self.mandar({'t': 'dialogo', 'npc': o.id, 'nombre': nm, 'sprite': o.sprite,
                     'texto': f"Hello, I'm {nm}.", 'opciones': [{'id': 'cerrar', 'texto': 'Goodbye.'}]})

    def guion_abrir(self, o, nid):
        g = self.c.guion(self.j.mapa.id)
        acciones = []
        self._premios = None
        n = _guion.Interprete(self).resolver(g, nid, acciones) if g else None
        if self.acciones(o, acciones):
            return
        if not n or not (n.msg or n.opciones or n.sig):
            # nodo vacio (p. ej. el Portal decorativo de Celestial Athens, entrada 50):
            # HIPOTESIS: el cliente no abre ninguna ventana
            self.dlg = None
            return self.mandar({'t': 'dialogo_fin'})
        nombre = self.p['nombre']
        ops, validos = [], set()
        for msg, destino in n.opciones:
            if destino:
                validos.add(destino)
            ops.append({'id': f'g:{destino}' if destino else 'cerrar',
                        'texto': self._msg(msg, nombre) or ('...' if destino else 'Goodbye.')})
        if not n.opciones and n.sig:
            validos.add(n.sig)
            ops.append({'id': f'g:{n.sig}', 'texto': 'Next'})
        if not ops:
            ops.append({'id': 'cerrar', 'texto': 'Goodbye.'})
        self.dlg = {'npc': o.id, 'validos': validos}
        if not o.id:
            self.dlg['suelto'] = o                  # piso / cartel: el cliente contesta con npc 0
        msg = {'t': 'dialogo', 'npc': o.id, 'nombre': o.nombre, 'sprite': getattr(o, 'sprite', 0), 'cara': n.cara,
               'texto': self._msg(n.msg, nombre) if n.msg else '', 'opciones': ops}
        pr = getattr(self, '_premios', None)
        if pr:
            msg['premios'] = [dict(_items.info(self.c, it) or {}, cant=k) for it, k in pr]
        self.mandar(msg)

    def c_dialogo(self, m):
        j = self.j
        d = self.dlg
        try:
            nid = int(m.get('npc', 0) or 0)
        except (TypeError, ValueError):
            nid = -1
        o = d.get('suelto') if d and nid == 0 else j.mapa.ents.get(nid)
        op = str(m.get('opcion', ''))
        if not o or not d or d['npc'] != o.id or dist(j, o) > 7:
            self.dlg = None
            return self.mandar({'t': 'dialogo_fin'})
        if op.startswith('g:') and op[2:].isdigit() and int(op[2:]) in d['validos']:
            return self.guion_abrir(o, int(op[2:]))
        self.dlg = None
        self.mandar({'t': 'dialogo_fin'})

    # acciones que solo tocan al personaje: las que les corren a los companeros de equipo en una muerte
    # de equipo (disparador 4): pasos y objetos de mision, propiedades, notas, CAST (como en AO)
    ACCIONES_PERSONALES = {4, 7, 9, 10, 12, 13, 19, 30, 41, 42, 47, 48, 51, 54}

    def evento(self, ev_id, tipo, o=None, personal=False):
        """Corre los disparadores `tipo` de un evento del .mpc del mapa actual.
        True si alguno hizo algo. personal: solo las acciones sobre el personaje."""
        evs = self.c.eventos(self.j.mapa.id)
        e = evs and evs.ev.get(int(ev_id or 0))
        if not e:
            return False
        it = _guion.Interprete(self)
        hizo = False
        for t, o_flag, conds, accs in e['disparadores']:
            if t != tipo or not it.cumple(o_flag, conds):
                continue
            if personal:
                accs = [a for a in accs if a[0] in self.ACCIONES_PERSONALES]
                if not accs:
                    continue
            hizo = True
            if self.acciones(o, accs):
                break
        return hizo

    def _msg(self, i, nombre=''):
        """Un texto de dialogo con %1 = nombre y los %n que puso SET_MSGARGByID (112)."""
        t = self.c.msg(i, '\x00')
        for k, v in (getattr(self, 'msg_args', None) or {}).items():
            t = t.replace(f'%{k}', v)
        return t.replace('\x00', nombre)

    def acciones(self, o, acciones):
        """Hace las acciones (setting/eventdef.xml, EVENT_ACT_*). True si el
        dialogo termina aca (viaje, tienda, ventana)."""
        p, c = self.p, self.c
        inv = yo = misiones = False
        dialogo_pend = None
        for cod, a in acciones:
            pares = [(a[i], a[i + 1]) for i in range(0, len(a) - 1, 2) if a[i] and a[i + 1]]
            if cod == 1:                                   # STOP
                break
            elif cod == 3 and a:                           # CHANGE_MAP [mapa, punto]
                if a[0] in (0, self.j.mapa.id) and len(a) > 1:
                    # al mismo mapa: un salto adentro (los pisos de las etapas), sin recargar el mapa
                    _gm.accion(self, 53, [a[1]], o)
                    continue
                return self.viajar(a[0], a[1] if len(a) > 1 else 0)
            elif cod == 37 and a:                          # CHANGE_PARA_MAP [mapa, espacio, punto]
                return self.viajar(a[0], a[2] if len(a) > 2 else 0)
            elif cod == 121:                               # LEAVE_TF: sale del Verdadero / Falso (mapa 173)
                self.mandar({'t': 'dialogo_fin'})
                return _preg.tf_salir(self) or True
            elif cod == 83:                                # LEAVE_MARKET [tag]: vuelve a donde estaba antes del mercado (h)
                v = p.get('mercado_vuelta')
                if v and v[0] != 446:
                    self.mandar({'t': 'dialogo_fin'})
                    self.entrar_mapa(v[0], v[1], v[2])
                    return True
                r = p.get('revivir') or {}
                if r.get('mapa'):
                    self.mandar({'t': 'dialogo_fin'})
                    self.entrar_mapa(r['mapa'], r.get('x'), r.get('y'))
                    return True
                return self.viajar(c.regla('mapa_revivir'), c.regla('punto_revivir'))
            elif cod == 39:                                # TO_REBORN_POINT
                r = p.get('revivir') or {}
                if r.get('mapa'):
                    self.mandar({'t': 'dialogo_fin'})
                    self.entrar_mapa(r['mapa'], r.get('x'), r.get('y'))
                    return True
                return self.viajar(c.regla('mapa_revivir'), c.regla('punto_revivir'))
            elif cod == 84 and len(a) >= 3:                # GOTO_BATTLEFIELD [mapa, TAG, equipo] (campo.py)
                return _campo.ir(self, a[0], a[1], a[2])
            elif cod == 97 and len(a) >= 3:                # GOTO_BATTLEFIELD_AUTO_TEAMID [mapa, TAG 1, TAG 2]
                return _campo.ir_auto(self, a[0], a[1], a[2])
            elif cod == 103 and len(a) >= 2:               # BATTLEFIELD4_SIGN_GUILD [mapa, lado] (asedio.py)
                _as.firmar(self, a[0], a[1])
            elif cod == 104 and len(a) >= 2:               # BATTLEFIELD4_ADD_SCORE [lado, puntos]
                _as.sumar(self, a[0], a[1])
            elif cod == 90:                                # BATTLE_GOT_CRYSTAL (rojoblanco.py)
                _rb.tomo_cristal(self)
            elif cod == 86:                                # BATTLE_GIVE_CRYSTAL
                _rb.entrego_cristal(self)
            elif cod == 89 and a:                          # BATTLE_INFUSION_MAT_WALL [puerta]
                _rb.poner_material(self, a[0])
                inv = True
            elif cod == 4 and len(a) >= 2:                 # SET_STEP [mision, paso]
                self.quest_paso(a[0], a[1])
                misiones = True
            elif cod == 7 and len(a) >= 2:                 # ADD_PROPERTY [32 exp | 0 HP | 2 MP, n]
                if a[0] == 32 and a[1] > 0:
                    self.dar_exp(a[1])
                    yo = True
                elif a[0] == 0:
                    self.j.curar(hp=a[1])
                elif a[0] == 2:
                    self.j.curar(mp=a[1])
                elif a[0] == 49:                           # 功勳: los creditos de guerra (el canje 功勳兌換, canje.py)
                    p['creditos'] = max(0, int(p.get('creditos') or 0) + a[1])
            elif cod in (9, 98):                           # REMOVE_ITEM [item, n] x5
                for item, n in pares:
                    _items.quitar(c, p, item, n)
                inv = misiones = True
            elif cod in (10, 51, 94):                      # CREATE_ITEM [item, n] x5
                for item, n in pares:
                    _items.agregar(c, p, item, n)
                    self._avisar_item(item, n)
                inv = misiones = True
            elif cod in (12, 13, 47, 71, 72, 73):          # LIST / SELECT_QUEST_REWARD: se muestran
                q = c.quest(a[0]) if cod in (71, 72, 73) and a else None
                lista = q['premios'] if q else _guion.pares(a)
                if lista:
                    self._premios = lista[:6]
            elif cod in (48, 74, 75, 120) and a:           # GIVE_QUEST_REWARD_EX2/3 [mision]
                self.dar_premio_quest(a[0])
                inv = yo = misiones = True
            elif cod == 14:                                # OPEN_SHOP [n]
                if a and self.p.get('dota') and _dota.abrir_tienda(self, a[0], o):
                    return True                            # las tiendas del DotA: oro de DotA y las 6 casillas
                if a and c.tienda(a[0]):
                    return self.abrir_tienda(o, a[0])
            elif cod == 115:                               # OPEN_DOTALOBBY
                self.mandar({'t': 'dialogo_fin'})
                _dota.abrir_lobby(self)
                return True
            elif cod == 17 and a:                          # SET_REBORN_POINT [punto, mapa]
                mid = a[1] if len(a) > 1 and a[1] else self.j.mapa.id
                cas = c.punto(mid, a[0])
                if cas:
                    x, y = min(cas, key=lambda q: (q[0] - self.j.x) ** 2 + (q[1] - self.j.y) ** 2)
                    p['revivir'] = {'mapa': mid, 'x': x, 'y': y}
                    self.aviso(c.s(988, defecto='Set the place for your revival.') or 'Revival point set.')
            elif cod == 19 and a and a[0] > 0:             # GIVE_MONEY
                p['oro'] += a[0]
                self.aviso(f'Gained {a[0]:,} silver.')
                yo = True
            elif cod == 20 and a:                          # TAKE_MONEY
                p['oro'] = max(0, p['oro'] - a[0])
                yo = True
            elif cod == 25 and a:                          # BEGIN_MESSAGE [dialogo]: se abre al final (las
                dialogo_pend = a[0]                        # acciones de despues tambien corren: el pilar de Longqi Garden)
            elif cod == 30 and a:                          # SENDNOTE [string]
                self.aviso(c.texto(a[0], 'string') or c.msg(a[0], p['nombre']), 'malo')
            elif cod == _etapas.ACC_CAMBIAR_ESTATICO and a:  # CHANGE_STATICOBJ [tag, objeto]: abre las columnas de luz
                self.j.mapa.cambiar_estatico(a[0], a[1] if len(a) > 1 else 0)
            elif cod in (_etapas.ACC_CARTEL, _etapas.ACC_CARTEL2) and a:   # SHOW_PIC_SP / SP2 [objeto, tipo]
                m = {'t': 'cartel', 'obj': a[0], 'tipo': a[1] if len(a) > 1 else 0}
                (self.mandar if cod == _etapas.ACC_CARTEL2 else self.j.mapa.difundir)(m)
            elif cod == _etapas.ACC_PUNTAJE:              # SHOW_SCORE_BOARD: termina la etapa
                if self.j.mapa.etapa:
                    self.j.mapa.etapa.terminar()
            elif cod in (41, 42) and len(a) >= 5:          # [mision, paso, objeto, n, prob(, tope)]: se lo lleva
                if random.random() * 100 < a[4]:
                    tope = a[5] if len(a) > 5 and a[5] else 0
                    if cod == 41:                          # 41: el objeto oculto (la condicion 7 QUESTITEM)
                        oc = p.setdefault('ocultos', {})
                        if not tope or oc.get(str(a[2]), 0) < tope:
                            oc[str(a[2])] = oc.get(str(a[2]), 0) + a[3]
                    elif not tope or _items.cuantos(p, a[2]) < tope:
                        _items.agregar(c, p, a[2], a[3])
                        self._avisar_item(a[2], a[3])
                    inv = misiones = True
            elif cod == 31 and a:                          # GENERATE [grupo, 位置]
                donde = None
                if len(a) > 1 and a[1] == 1 and o is not None:     # 1: donde esta el objeto que dispara
                    ox = o.get('x') if isinstance(o, dict) else getattr(o, 'x', None)
                    oy = o.get('y') if isinstance(o, dict) else getattr(o, 'y', None)
                    if ox is not None and oy is not None:
                        donde = (int(ox), int(oy))
                self.j.mapa.despertar_grupo(a[0], donde=donde)
            elif cod == 55 and len(a) >= 2:                # CHAT [canal, mensajes]
                for mid in [x for x in a[1:] if x]:
                    t = c.msg(mid, p['nombre'])
                    for jj in self.j.mapa.jugadores():
                        jj.mandar({'t': 'chat', 'canal': 'sistema', 'de': '', 'texto': t})
            elif cod in (56, 57) and len(a) >= 3:          # SET_MAPVAR / ADD_MAPVAR
                mid = self.mundo.clave_var(self.j.mapa, a[0])
                v = a[2] + (self.mundo.var_mapa(mid, a[1]) if cod == 57 else 0)
                self.mundo.poner_var_mapa(mid, a[1], v)
            elif cod == 66 and a:                          # OPEN_PARAMAP_SELECT [pagina]
                return self.abrir_mapselect(a[0])
            elif cod == 82:                                # PORTAL_ENTER (h): el mapa del mundo de esta zona
                pag = self._pagina_mapselect(self.j.mapa.id)
                if pag:
                    return self.abrir_mapselect(pag)
            elif cod == 110 and a:                         # SETJOB [clase]
                self.cambiar_clase(a[0])
                yo = True
            elif cod == 92 and a:                          # NPC_CAST [hechizo, ...]: el NPC le lanza un hechizo
                import world as _w
                h = self.c.hechizo(a[0]) or {}
                if h.get('efecto'):
                    self.j.mapa.difundir({'t': 'efecto', 'id': self.j.id, 'src': o.id if o is not None and hasattr(o, 'id') else self.j.id,
                                          'efecto': h['efecto'], 'hz': a[0]})
                _w.aplicar(self.j, self.j, a[0], self.j.mapa, prof=1)
            elif cod == 109:                               # GETACHREWARD: el tasador da los premios de los logros
                if _logros.cobrar(self):
                    inv = True
            elif cod in (108, 119) and a:                  # SETACHIEVEMENT [logro] (119: _SAME_MAP, todos los del mapa)
                for x in ([j.sesion for j in self.j.mapa.jugadores()] if cod == 119 else [self]):
                    _logros.dar(x, a[0])
            elif cod == 79:                                # OPEN_FEED_PET: la ventana 58600 (mascotas.py)
                self.comida_abierta = True
                self.mandar({'t': 'dialogo_fin'})
                self.mandar({'t': 'mascotas_comida', 'lista': _mascotas.lista_comida(self)})
                return True
            elif cod == 58:                                # MARRY [婚禮動作]: 0 / 1 boda, 2 divorcio, 3 repetir (amor.py)
                self.mandar({'t': 'dialogo_fin'})
                _amor.accion(self, a[0] if a else 0)
                return True
            elif cod == 131:                               # OPEN_REINFORCEMENT_INHERIT: la ventana 71830 (herencia.py)
                self.mandar({'t': 'dialogo_fin'})
                self.mandar({'t': 'herencia', 'abrir': True})
                return True
            elif cod == 28:                                # OPEN_REPAIR: la ventana 2900 (durabilidad.py; 修理費用 1 = gratis)
                self.mandar({'t': 'dialogo_fin'})
                _dur.abrir(self, gratis=bool(a and a[0] == 1))
                return True
            elif cod == 46:                                # PET_RESURRECT: la ventana 2963 (S->C 103)
                self.revivir_abierto = True
                self.mandar({'t': 'dialogo_fin'})
                self.mandar({'t': 'mascotas_muertas', 'lista': _mascotas.lista_muertas(self)})
                return True
            elif cod == 106 and a:                         # CAST_TO_SAMEALIGN [hechizo]: a los del mismo bando en el mapa
                import world as _w
                h = c.hechizo(a[0]) or {}
                for x in list(self.j.mapa.jugadores()):
                    if not x.muerto and x.p.get('faccion', 5) == p.get('faccion', 5):
                        if h.get('efecto'):
                            x.mapa.difundir({'t': 'efecto', 'id': x.id, 'src': x.id, 'efecto': h['efecto'], 'hz': a[0]})
                        _w.aplicar(x, x, a[0], x.mapa, prof=1)
            elif cod == 117 and a:                         # DELETE_QUEST [mision]: la saca (en curso o hecha)
                _guion.quests(p).pop(str(a[0]), None)
                self.mandar_quests()
            elif cod == 113 and a and a[0] > 0:            # ADD_POINTS [puntos]: AG del item mall ("點數(不能負)")
                self.mundo.partidas.sumar_ag(self.usuario, int(a[0]))
                self.mandar(self._mall_saldos())
                self.aviso(c.s(3076, f'{int(a[0]):,}', defecto='Received %s Angel Gold.'), 'sistema')
            elif cod == 91 and a:                          # NPC_CHAT [msg1..5]: el NPC habla en el canal general
                de = getattr(o, 'nombre', '') if o is not None else ''
                for mid in a[:5]:
                    t = c.msg(mid, p['nombre']) if mid else ''
                    if t:
                        self.j.mapa.difundir({'t': 'chat', 'canal': 'general', 'de': de, 'id': getattr(o, 'id', 0), 'texto': t})
            elif cod == 34:                                # OPEN_CREATE_GUILD: la ventana 674 (gremio.py)
                self.mandar({'t': 'dialogo_fin'})
                _gremio.abrir_crear(self)
                return True
            elif cod == 77:                                # GUILD_LEVELUP (tras las condiciones 44 / 45 / 46)
                _gremio.subir(self)
            elif cod == 99 and a:                          # GIVE_GUILDEXP [reputacion]
                g = _gremio.de(self)
                if g:
                    _gremio.sumar_rep(self, g, int(a[0]), self)
            elif cod == 111 and len(a) >= 3:               # SET_WORLDVAR_INT [nombre, indice, sumar] (saves.vars_mundo)
                self.mundo.partidas.sumar_var_mundo(a[0], a[1], a[2])
            elif cod == 114 and a:                         # BF5_ACTION [1 continuar / 2 de nuevo]: el Guardian
                g = _guard.de(self.j.mapa)
                if g is not None:
                    g.accion(a[0])
            elif cod == 100 and a:                         # CAST_TO_GUILDMEMBER [hechizo]: a los del gremio en el mapa
                g = _gremio.de(self)
                if g:
                    import world as _w
                    h = self.c.hechizo(a[0]) or {}
                    for x in _gremio.en_linea(self, g):
                        if x.j and x.j.mapa is self.j.mapa and not x.j.muerto:      # como NPC_CAST, a cada uno
                            if h.get('efecto'):
                                x.j.mapa.difundir({'t': 'efecto', 'id': x.j.id, 'src': x.j.id, 'efecto': h['efecto'], 'hz': a[0]})
                            _w.aplicar(x.j, x.j, a[0], x.j.mapa, prof=1)
            elif cod == 80 and a:                          # OPEN_WORD [grupo]: canje de fichas (canje.py)
                self.canje_grupo = int(a[0])
                self.mandar({'t': 'dialogo_fin'})
                self.mandar(_canje.vista(c, p, a[0]))
                return True
            elif cod == 22:                                # OPEN_BANK [0]: el deposito (banco.py)
                self.banco_abierto = True
                self.banco_modo = None
                self.mandar({'t': 'dialogo_fin'})
                self.mandar(dict(_banco.vista(c, p), pestanas=_almacen.disponible(self)[0]))
                self.mandar(_items.vista(c, p))
                return True
            elif cod in (67, 70) and a:                    # SHOW_PIC_SP / SHOW_PIC_SP2 [dibujo, ?]: el dibujo es un
                # magicNNN de magic.so (771 y 803 son los de casi todas las misiones: 2550 [771, 7] y 1890 [803, 4]);
                # (h) el segundo numero no se sabe (posicion o duracion) y se manda solo al jugador
                self.mandar({'t': 'efecto', 'id': self.j.id, 'efecto': int(a[0]), 'src': self.j.id})
            elif cod == 116:                               # OPEN_JOBEXP_STATION: la estacion de experiencia de habilidad
                self.mandar({'t': 'dialogo_fin'})
                self.mandar({'t': 'gasolinera'})
                return True
            elif cod == 65 and a:                          # CHECK_ORDER [tipo, ...] (canje.entregar)
                hechas = _canje.entregar(self, a[0])
                if hechas:
                    cr = sum(o['creditos'] for o in hechas)
                    self.aviso(f'Delivered {len(hechas)} order(s): +{cr} credits.', 'sistema')     # (h) el texto
                    inv = yo = True
                else:
                    self.aviso('You have nothing to deliver.', 'malo')                            # (h)
            elif cod in (40, 45):                          # DRAW_VITEM / DRAW_RITEM: los "tesoros virtuales" del sitio
                # web (msg 5373 "open your backpack and see if there are virtual treasures that you can redeem"):
                # no hay cuenta del sitio; (h) el mensaje: 864 "There are no return items to claim."
                self.mandar({'t': 'dialogo_fin'})
                self.aviso(c.s(864, defecto='There are no return items to claim.'), 'sistema')
                return True
            elif cod in SIN_SISTEMA:                       # abre un sistema que todavia no esta
                self.mandar({'t': 'dialogo_fin'})
                self.aviso(f'{SIN_SISTEMA[cod]} is not available yet.', 'malo')
                return True
            elif _gm.accion(self, cod, a, o) is True:      # guion_mapa.py: 21, 33, 53, 54, 60, 76, 85, 102...
                return True
        if inv:
            self.mandar(_items.vista(c, p))
        if misiones:
            self.mandar_quests()
        if yo or inv:
            self.mandar({'t': 'ficha', **_pj.ficha(c, p, self.j.d)})
            self.j.yo()
        if dialogo_pend:
            if o is not None and isinstance(o, Npc):
                self.guion_abrir(o, dialogo_pend)
            else:
                self._dialogo_suelto(dialogo_pend, o)
            return True
        return False

    def _tocar(self, todo=False):
        """GM /tocar (recorrer_etapas.py): pisa / aprieta / choca los objetos con evento a los que
        llega caminando (pisos, totems, cristales, marcas) y aprieta los monstruos con evento. De
        los saltos (GOTO_TAG / CHANGE_MAP al mismo mapa) toma uno solo: el que lleva a la zona con
        mas monstruos vivos y objetos por tocar, como haria un jugador."""
        m = self.j.mapa
        al = None if todo else m.alcanzables(self.j.casilla())
        evs = self.c.eventos(m.id)
        cerca = lambda x, y: al is None or any((x + i, y + k) in al for i in (-2, -1, 0, 1, 2) for k in (-2, -1, 0, 1, 2))

        it = _guion.Interprete(self)

        def destino(o):
            """El TAG al que salta el objeto, si alguno de sus disparadores se cumple ahora (Protoss
            battlefield: el piso del ev12 pide la variable >= 7 y estaba antes que el del ev9)."""
            e = evs.ev.get(o['evento']) if evs else None
            for _t, _f, _cs, accs in (e or {}).get('disparadores', []):
                if not it.cumple(_f, _cs):
                    continue
                for cod, aa in accs:
                    if cod == 53 and aa:
                        return aa[0]
                    if cod == 3 and len(aa) > 1 and aa[0] in (0, m.id):
                        return aa[1]
            return None
        saltos, otros = [], []
        objs = list(m.objetos_ev) + [p for p in m.portales if p['destino'] == m.id]   # los pisos que son portales
        for o in objs:
            if cerca(o['x'], o['y']):
                (saltos if destino(o) is not None else otros).append(o)
        tocados = self.__dict__.setdefault('_tocados', set())
        for o in otros:
            if self.j.mapa is not m:
                return
            tocados.add((m, o['x'], o['y']))
            for t in (1, 2, 3):
                if self.evento(o['evento'], t, o):
                    break
            if self.dlg is not None:
                self._seguir_dialogo()          # el piso que pregunta "Sure?" (Convoluted Hill)
            if al is not None and self.j.casilla() not in al:
                return                          # un salto (GOTO_TAG del dialogo): la proxima vuelta sigue de ahi
        for e in [e for e in m.ents.values() if type(e) is Monstruo and not e.muerto and ((e.s or {}).get('datos') or {}).get('evento')]:
            if cerca(int(e.x), int(e.y)):
                self.evento(e.s['datos']['evento'], 2, e)
        # los NPC que puso un evento y cuyo dialogo hace algo (Theseus en Crete Dungeon): se les
        # habla una vez por copia del mapa
        g = self.c.guion(m.id)
        hablados = self.__dict__.setdefault('_hablados', set())
        for e in list(m.ents.values()):
            if self.j.mapa is not m:
                return
            if type(e) is not Npc or not g or not e.entrada or (m, e.id) in hablados:
                continue
            marcador = _etapas.llega_a(g, e.entrada, (_etapas.ACC_PUNTAJE,))
            # al del marcador (2246) se le habla desde cualquier lado: sus condiciones dicen si ya se
            # termino (The abyss of eternal night: la grieta opcional deja al jugador en un bolsillo)
            if (not marcador and not cerca(int(e.x), int(e.y))) or self._distancia_util(g, e.entrada) is None:
                continue
            if not marcador:
                hablados.add((m, e.id))     # el del marcador se prueba cada vuelta
            self.dlg = None
            self.guion_abrir(e, e.entrada)
            if self.dlg is not None:
                self._seguir_dialogo()
            if al is not None and self.j.casilla() not in al:
                return
        if self.j.mapa is not m or not saltos or al is None:
            return
        if getattr(self, '_vaciado', None) is not m and self._matables(m, al):
            return          # /tocar va antes que /vaciar: no se va de una zona que todavia no se limpio (Cursed forest)
        # los vivos que importan: ni los "trigger" (no se matan) ni los de esta zona (si siguen vivos
        # despues de /vaciar no se pueden matar): si no, se va y vuelve entre dos zonas (Convoluted Hill)
        vivos = {(int(e.x), int(e.y)) for e in m.ents.values() if type(e) is Monstruo and not e.muerto
                 and not _etapas.es_disparador(e)
                 and (int(e.x), int(e.y)) not in al}
        # busqueda por el grafo de saltos: las zonas (a N saltos) con algo que hacer: monstruos vivos
        # u objetos con evento que todavia no se tocaron. Se toma el primer salto del camino; entre
        # las candidatas, la menos visitada y despues la mas cercana (si no, se va y vuelve entre dos
        # zonas que regeneran su monstruo de evento: Convoluted Hill)
        visitas = self.__dict__.setdefault('_visitas_salto', {})
        pend = [o for o in objs if (m, o['x'], o['y']) not in tocados and destino(o) is None]

        def algo_en(nz):
            return any(p in nz for p in vivos) or any(
                any((o['x'] + i, o['y'] + k) in nz for i in (-2, 0, 2) for k in (-2, 0, 2)) for o in pend)
        cola = [(al, None)]
        vistos_z = [al]
        candidatas = []
        prof = 0
        while cola and prof < 8:
            prof += 1
            siguiente = []
            for z, primero in cola:
                for o in objs:
                    if not any((o['x'] + i, o['y'] + k) in z for i in range(-2, 3) for k in range(-2, 3)):
                        continue
                    tag = destino(o)
                    pts = self.c.punto(m.id, tag) if tag is not None else []
                    if not pts:
                        continue
                    q = m.libre_cerca(pts[0][0], pts[0][1], 3)
                    if any(q in vz for vz in vistos_z):
                        continue
                    nz = m.alcanzables(q, limite=80000)
                    vistos_z.append(nz)
                    hop = primero or o
                    if algo_en(nz):
                        candidatas.append((visitas.get((m, hop['x'], hop['y']), 0), prof, hop))
                    siguiente.append((nz, hop))
            cola = siguiente
        if candidatas:
            _v, _p, mejor = min(candidatas, key=lambda x: (x[0], x[1]))
            visitas[(m, mejor['x'], mejor['y'])] = _v + 1
            self._vaciado = None
            for t in (1, 2, 3):
                if self.evento(mejor['evento'], t, mejor):
                    break

    @staticmethod
    def _matables(m, al):
        """Los monstruos que /vaciar mata: los que se alcanzan caminando (a 2 casillas), sin los
        "trigger" (AI 2 y vida 99999: no se matan, llaman al jefe)."""
        return [e for e in m.ents.values() if type(e) is Monstruo and not e.muerto
                and not (e.md.get('AI') == '2' and e.hp_max >= 99999)
                and (al is None or any((int(e.x) + i, int(e.y) + k) in al for i in (-2, -1, 0, 1, 2) for k in (-2, -1, 0, 1, 2)))]

    UTILES = (53, 3, 31, 33, 21, 68)   # GOTO_TAG, CHANGE_MAP, GENERATE, ENABLE_GENERATOR, MAKE_NPC, SHOW_SCORE_BOARD

    def _distancia_util(self, g, nid, tope=8):
        """Cuantos nodos hay desde `nid` hasta uno que hace algo de UTILES (None si ninguno)."""
        vistos, cola = {nid}, [(nid, 0)]
        while cola:
            x, d = cola.pop(0)
            n = g.nodos.get(x)
            if not n or d > tope:
                continue
            sig = [n.sig] + [dd for _m, dd in n.opciones]
            for p in n.pasos:
                if p[0] == 'hacer':
                    if any(cod in self.UTILES for cod, _a in p[1]):
                        return d
                else:
                    sig.append(p[3])
            for s in sig:
                if s and s not in vistos:
                    vistos.add(s)
                    cola.append((s, d + 1))
        return None

    def _seguir_dialogo(self):
        """GM /tocar: contesta el dialogo abierto eligiendo la opcion que lleva antes a una accion
        util (salto, generador); si ninguna lleva a nada, lo cierra."""
        g = self.c.guion(self.j.mapa.id)
        for _ in range(8):
            d = self.dlg
            if not d or not g:
                break
            o = d.get('suelto') or self.j.mapa.ents.get(d['npc'])
            mejor = None
            for v in d['validos']:
                k = self._distancia_util(g, v)
                if k is not None and (mejor is None or k < mejor[0]):
                    mejor = (k, v)
            if o is None or mejor is None:
                break
            mapa_antes = self.j.mapa
            self.dlg = None
            self.guion_abrir(o, mejor[1])
            if self.j.mapa is not mapa_antes:
                break
        self.dlg = None
        self.mandar({'t': 'dialogo_fin'})

    def _dialogo_suelto(self, nid, origen=None):
        """Un dialogo del guion del mapa que no sale de un NPC (un piso, un cartel, un arbol).
        El cliente contesta con npc 0: se guarda el objeto de origen para poder seguir el
        dialogo (Convoluted Hill: el piso que pregunta y lleva a la cueva de la Quimera)."""
        class Suelto:
            id = 0
            nombre = ''
            sprite = 0
        s = Suelto()
        s.x = getattr(origen, 'x', self.j.x)
        s.y = getattr(origen, 'y', self.j.y)
        self.guion_abrir(s, nid)

    def viajar(self, mid, punto=0, dificultad=None):
        if not self.c.mapa(mid):
            self.aviso('That area is not available yet.', 'malo')
            return True
        cas = self.c.punto(mid, punto) if punto else []
        if not cas and _as.es_mapa(mid):
            cas = _as.entrada(self, mid)               # la guerra de ciudades: cada lado a su base (el TAG 2 no esta)
        x, y = random.choice(cas) if cas else (None, None)
        self.mandar({'t': 'dialogo_fin'})
        self.entrar_mapa(mid, x, y, dificultad=dificultad)
        return True

    def abrir_mapselect(self, pagina):
        ms = self.c.mapselect(pagina)
        if not ms:
            return False
        self.mapsel = pagina
        dest = []
        for k, d in enumerate(ms['destinos']):
            m = self.c.mapa(d['mapa'])
            if m:
                dest.append({'k': k, 'mapa': d['mapa'], 'nombre': m['nombre'], 'tipo': m.get('tipo') or '',
                             'x': d['x'], 'y': d['y'], 'cerrada': _etapas.cerrada(self.c, d['mapa'], self.p),
                             **_etapas.ficha(self.c, d['mapa'], self.p, self.mundo)})
        self.mandar({'t': 'dialogo_fin'})
        self.mandar({'t': 'mapselect', 'pagina': pagina, 'imagen': ms['imagen'], 'destinos': dest,
                     'dificultades': [_etapas.nombre_dif(self.c, k) for k in range(3)]})
        return True

    def _pagina_mapselect(self, mid):
        """La pagina de mapselect.xml de este lugar: la que lo nombra o, si no (las ciudades de
        Water City en adelante: su 傳送門 corre PORTAL_ENTER y no estan en ninguna), la que mas
        etapas tiene que salen a esta ciudad (副本入口)."""
        filas = [(r['id'], json.loads(r['destinos'])) for r in self.c.q('select id, destinos from mapselect order by id')]
        for pid, ds in filas:
            if any(d.get('mapa') == mid for d in ds):
                return pid
        mejor, n = None, 0
        for pid, ds in filas:
            k = sum(1 for d in ds if _etapas._n(_etapas.datos(self.c, d['mapa']).get('副本入口')) == mid)
            if k > n:
                mejor, n = pid, k
        return mejor

    def c_mapselect(self, m):
        if self.mapsel is None:
            return
        ms = self.c.mapselect(self.mapsel)
        k = int(m.get('k', -1))
        self.mapsel = None
        if not ms or not 0 <= k < len(ms['destinos']):
            return
        d = ms['destinos'][k]
        if _etapas.cerrada(self.c, d['mapa'], self.p):
            return self.aviso(self.c.s(835, defecto='The conditions are not met and you cannot enter this map.'), 'malo')
        try:
            dif = max(0, min(2, int(m.get('dif') or 0)))
        except (TypeError, ValueError):
            dif = 0
        return self.viajar(d['mapa'], d['punto'], dif)

    def c_instancia(self, m):
        """La ventana 30000 "Instance" (mapselect.lua / group.lua): Quick entry (netcommand2 36, -1),
        New Instance (game.paramapcreate: publica + modo Easy/Medium/Hard), entrar a una de la lista
        (netcommand2 36, la elegida) y Reset Instance (netcommand2 43)."""
        accion = m.get('accion')
        try:
            mid = int(m.get('mapa') or 0)
            dif = max(0, min(2, int(m.get('dif') or 0)))
        except (TypeError, ValueError):
            return
        if not mid or not _etapas.es_etapa(self.c, mid):
            return
        if accion != 'reset' and self.mapsel is not None:
            ms = self.c.mapselect(self.mapsel)
            if not ms or not any(d['mapa'] == mid for d in ms['destinos']):
                return                                     # solo lo que muestra la ventana abierta
        if accion != 'reset' and _etapas.cerrada(self.c, mid, self.p):
            return self.aviso(self.c.s(835, defecto='The conditions are not met and you cannot enter this map.'), 'malo')
        pid = self.p.get('id')
        mia = self.mundo.copia_viva(mid, pid)
        nombre = (self.c.mapa(mid) or {}).get('nombre', '')
        if accion == 'reset':
            if mia is None:
                return self.aviso(f'You have no instance of {nombre}.', 'sistema')
            if mia.jugadores():
                return self.aviso(self.c.s(2252, nombre, defecto='Map %s cannot be reset, there are still players in it.'), 'malo')
            self.aviso(self.c.s(2253, defecto='Resetting instance...'), 'sistema')
            self.mundo.cerrar_copia(mia)
            self.aviso(self.c.s(2251, nombre, defecto='Map %s has been reset.'), 'sistema')
            if self.mapsel is not None:
                self.abrir_mapselect(self.mapsel)
            return
        self.mapsel = None
        self.mandar({'t': 'dialogo_fin'})
        x, y = _etapas.entrada(self.c, mid)
        if accion == 'entrar' and m.get('clave'):
            return self.entrar_mapa(mid, x, y, copia=str(m['clave']))
        if accion == 'nueva':
            if mia is not None and mia.etapa and mia.etapa.fin is None:
                return self.aviso(f'You already have an instance of {nombre}. Enter it or reset it first.', 'malo')
            return self.entrar_mapa(mid, x, y, dificultad=dif, publica=bool(m.get('publica')))
        # Quick entry: la propia (o la del equipo), o una publica de otro, o una nueva
        if mia is None and self._copia_equipo(mid) is None:
            otras = [c for c in self.mundo.copias(mid) if getattr(c, 'publica', False) and c.etapa.fin is None]
            if otras:
                return self.entrar_mapa(mid, x, y, copia=max(otras, key=lambda c: len(c.jugadores())).clave)
        return self.entrar_mapa(mid, x, y, dificultad=dif)

    # ---------------------------------------------------------------- habilidades
    def habilidad_cambio(self):
        self.j.recalcular()
        self.j.yo()
        self.mandar({'t': 'ficha', **_pj.ficha(self.c, self.p, self.j.d)})
        self.mandar(_hab.vista(self.c, self.p))

    def c_habilidades(self, m):
        self.mandar(_hab.vista(self.c, self.p))

    def c_subir_hab(self, m):
        try:
            g = int(m.get('grupo', 0))
        except (TypeError, ValueError):
            return
        ok, texto = _hab.subir(self.c, self.p, g)
        self.aviso(texto, 'sistema' if ok else 'malo')
        if ok:
            self.j.mapa.difundir({'t': 'efecto', 'id': self.j.id, 'efecto': 'nivel_habilidad'})
            self.habilidad_cambio()

    def c_barra(self, m):
        """Pone una habilidad activa aprendida en la casilla k de la barra (o la vacia)."""
        try:
            k = int(m.get('k', -1))
            g = m.get('grupo')
            g = int(g) if g is not None else None
        except (TypeError, ValueError):
            return
        b = self.p['barra']
        if not 0 <= k < len(b):
            return
        if g is not None:
            info = _hab.grupo(self.c, g)
            if not info or info['pasiva'] or not _hab.nivel(self.p, g):
                return
            if g in b:
                b[b.index(g)] = b[k]       # si ya estaba en otra casilla, se intercambian
        b[k] = g
        self.mandar(_hab.vista(self.c, self.p))

    def c_misterio(self, m):
        """Pone un secreto en una casilla Mysteries: {pasivo, k, grupo|null}."""
        try:
            k = int(m.get('k', -1))
            g = m.get('grupo')
            g = int(g) if g is not None else None
        except (TypeError, ValueError):
            return
        ok, texto = _hab.poner_misterio(self.c, self.p, bool(m.get('pasivo')), k, g)
        if texto:
            self.aviso(texto, 'malo')
        if ok:
            self.habilidad_cambio()

    def c_gasolinera(self, m):
        try:
            n = int(m.get('puntos', 0))
        except (TypeError, ValueError):
            return
        ok, texto = _hab.gasolinera(self.c, self.p, n)
        if texto:
            self.aviso(texto, 'sistema' if ok else 'malo')
        if ok:
            self.j.yo()
            self.mandar(_items.vista(self.c, self.p))
            self.mandar(_hab.vista(self.c, self.p))

    def c_lanzar(self, m):
        try:
            g = int(m.get('grupo', 0))
            tgt = int(m['id']) if m.get('id') else None
            x = float(m['x']) if m.get('x') is not None else None
            y = float(m['y']) if m.get('y') is not None else None
        except (TypeError, ValueError):
            return
        err = self.j.lanzar(g, tgt, x, y)
        if err:
            self.aviso(err, 'malo')

    # ---------------------------------------------------------------- misiones
    def quest_paso(self, q, paso):
        qs = _guion.quests(self.p)
        d = self.c.quest(q)
        n = len(d['pasos']) if d else 1
        e = qs.setdefault(str(q), {'paso': 0, 'hecha': False})
        e['paso'] = int(paso)
        if d and paso >= n:
            e['hecha'] = True
            self.aviso(f"Quest completed: {d['nombre']}", 'mision')
        elif d and paso == 0:
            self.aviso(f"New quest: {d['nombre']}", 'mision')

    def dar_premio_quest(self, q):
        d = self.c.quest(q)
        if not d:
            return
        e = _guion.quests(self.p).setdefault(str(q), {'paso': 0, 'hecha': False})
        if e.get('premiada'):
            return
        e['premiada'] = True
        for item, n in d['quitar']:
            _items.quitar(self.c, self.p, item, n)
        if d['oro']:
            self.p['oro'] += d['oro']
            self.aviso(f"Gained {d['oro']:,} silver.")
        if d['exp']:
            self.dar_exp(d['exp'])
        premios = d['premios'][:1] if d['elegir'] else d['premios']      # (h) 擇一: el primero
        for item, n in premios:
            _items.agregar(self.c, self.p, item, n)
            self._avisar_item(item, n)

    def mandar_quests(self):
        out = []
        for q, e in _guion.quests(self.p).items():
            d = self.c.quest(int(q))
            if not d or e.get('hecha'):
                continue
            out.append({'id': int(q), 'nombre': d['nombre'], 'nivel': d.get('nivel') or 0, 'intro': d.get('intro') or '',
                        'oro': d.get('oro') or 0, 'exp': d.get('exp') or 0, 'elegir': bool(d.get('elegir')),
                        'premios': [dict(_items.info(self.c, it) or {}, cant=k) for it, k in d.get('premios') or []][:4],
                        'pasos': _guion.pasos_texto(self.c, self.p, int(q)) or []})
        self.mandar({'t': 'quests', 'lista': out, 'disponibles': _guion.disponibles(self.c, self.p)})

    def contar_muerte(self, mid):
        """Las misiones de "matar N": el paso dice 'Defeat the revengeful Warrior
        Brute %7891% / 30' (quest.xml 步驟0N, con 承接0N = el monstruo). (h) Cada
        muerte del monstruo suma uno del objeto oculto y al llegar a N el paso
        avanza (la mision 470 del Berserker no tiene otro mecanismo en los
        datos del cliente). Si un evento del mapa ya da ese objeto, no se suma."""
        m = self.c.monstruo(mid)
        if not m:
            return
        nombres = _nombres_monstruo(self.c, mid)
        _logros.evento(self, 'mata', mid)
        xml_ev = (self.c.q1('select xml from eventos where mapa=?', (self.j.mapa.id,)) or {}).get('xml') or ''
        cambio = False
        for q, e in list(_guion.quests(self.p).items()):
            for item, n, nombre in _guion.contadores(self.c, self.p, int(q)):
                if not any(_guion.nombre_coincide(nombre, x) for x in nombres) or f'數值="{item}"' in xml_ev:
                    continue
                if _items.cuantos(self.p, item) < n:
                    _items.agregar(self.c, self.p, item, 1)
                    cambio = True
                if all(_items.cuantos(self.p, it) >= nn for it, nn, _ in _guion.contadores(self.c, self.p, int(q))):
                    self.quest_paso(int(q), e.get('paso', 0) + 1)
                    cambio = True
                break
        if cambio:
            self.mandar_quests()

    def dar_exp(self, n):
        ab = _estrellas.abiertas(self.c, self.p)
        subio = _pj.ganar_exp(self.c, self.p, n)
        if subio and _estrellas.abiertas(self.c, self.p) != ab:   # una casilla nueva del astrolabio: aviso 70005
            self.j.recalcular()
            self.mandar(dict(_estrellas.vista(self), aviso=1))
        self.aviso(f'Gained {n:,} EXP.', 'sistema')
        if subio:
            self.j.recalcular()
            self.p['hp'], self.p['mp'] = self.j.d['hp_max'], self.j.d['mp_max']
            self.j.mapa.difundir({'t': 'efecto', 'id': self.j.id, 'efecto': 'nivel'})
            self.aviso(f"Congratulations! You have reached level {self.p['nivel']}.", 'nivel')
            self.mandar_quests()                      # la pestaña Available depende del nivel

    def cambiar_clase(self, k):
        if not any(x['id'] == k for x in self.c.clases()):
            return
        if _hab.es_avanzada(self.p.get('clase')) and int(k) != int(self.p.get('clase') or 0):
            _hab.olvidar_segunda(self.c, self.p)        # "all original career change skills will be forgotten"
        self.p['clase'] = int(k)
        nuevas = _hab.dar_por_nivel(self.c, self.p)
        if nuevas:
            self.aviso('New skills: ' + ', '.join(nuevas), 'nivel')
        self.j.recalcular()
        self.actualizar_apariencia()
        nombre = next(x['nombre'] for x in self.c.clases() if x['id'] == k)
        self.aviso(f'You are now a {nombre}!', 'nivel')
        self.habilidad_cambio()

    def _avisar_item(self, item, cant):
        it = _items.info(self.c, item) or {}
        if _items.oculto(self.c, item):
            return
        self.aviso(f"Obtained {it.get('nombre', item)}{f' x{cant}' if cant > 1 else ''}.", 'sistema')

    # ---------------------------------------------------------------- objetos
    def c_equipar(self, m):
        de = m.get('cont') if m.get('cont') in ('pd', 'pd2') else 'bolsa'
        ok, msg = _items.equipar(self.c, self.p, int(m.get('k', -1)), de)
        if not ok:
            return self.aviso(msg, 'malo')
        self._equipo_cambio()

    def c_desequipar(self, m):
        ok, msg = _items.desequipar(self.c, self.p, str(m.get('r', '')))
        if not ok:
            return self.aviso(msg, 'malo')
        self._equipo_cambio()

    def _equipo_cambio(self):
        self.j.recalcular()
        self.actualizar_apariencia()
        self.mandar(_items.vista(self.c, self.p))
        self.mandar({'t': 'ficha', **_pj.ficha(self.c, self.p, self.j.d)})
        self.j.yo()

    def c_usar(self, m):
        x = None
        try:
            x = dict(self.p['bolsa'][int(m.get('k', -1))] or {})
        except (TypeError, ValueError, IndexError):
            pass
        if x and _puesto.bloqueado(self, self.p['bolsa'][int(m.get('k', -1))]):
            return
        antes = _items.cuantos(self.p, x['item']) if x else 0
        _usar.usar(self, m)
        if x and _items.cuantos(self.p, x['item']) < antes:          # se gasto: 使用物品編號和數量 (logros.py)
            _logros.evento(self, 'usa', x['item'], antes - _items.cuantos(self.p, x['item']))

    def c_tirar(self, m):
        k = int(m.get('k', -1))
        lista = _items.lista_de(self.p, m.get('cont') if m.get('cont') in ('pd', 'pd2') else 'bolsa')
        if 0 <= k < len(lista) and lista[k] and _mascotas.en_uso(self, lista[k]):
            return self.aviso(self.c.s(615), 'malo')
        if 0 <= k < len(lista) and lista[k] and _puesto.bloqueado(self, lista[k]):
            return
        if 0 <= k < len(lista) and lista[k]:
            lista[k] = None
            self.mandar(_items.vista(self.c, self.p))

    def c_mover_item(self, m):
        """c2s 'mover_item': {de, a, cde?, ca?} (cde / ca: 'bolsa' | 'pd' | 'pd2'; C->S FUN_005c9dc0(src, dst))."""
        if _puesto.abierto(self):                    # 376: con el puesto abierto no se mueve lo que esta en venta
            bol = self.p['bolsa']
            for k in (int(m.get('de', -1)), int(m.get('a', -1))):
                if (m.get('cde') or 'bolsa') == 'bolsa' and 0 <= k < len(bol) and _puesto.bloqueado(self, bol[k]):
                    return self.mandar(_items.vista(self.c, self.p))
        ok, msg = _items.mover(self.c, self.p, int(m.get('de', -1)), int(m.get('a', -1)),
                               str(m.get('cde') or 'bolsa'), str(m.get('ca') or 'bolsa'),
                               int(m['n']) if str(m.get('n') or '').isdigit() else None)
        if msg:
            self.aviso(msg, 'malo')
        if ok:
            self.mandar(_items.vista(self.c, self.p))

    def abrir_tienda(self, o, tid):
        t = self.c.tienda(tid)
        if not t:
            return False
        self.tienda_abierta = int(tid)
        self.tienda_npc = getattr(o, 'ref', None)
        lista = [_items.info(self.c, i) for i in t['items']]
        self.mandar({'t': 'dialogo_fin'})
        self.mandar({'t': 'tienda', 'id': int(tid), 'npc': getattr(o, 'id', 0), 'nombre': getattr(o, 'nombre', ''),
                     'items': [x for x in lista if x]})
        return True

    def c_comprar(self, m):
        tid = self.tienda_abierta
        t = self.c.tienda(tid) if tid else None
        item, cant = int(m.get('item', 0)), max(1, min(999, int(m.get('cant', 1))))
        if not t or item not in t['items']:
            return
        it = self.c.item(item)
        unidad = it['precio'] or 0
        if _items.datos(it).get('不打折扣') != '是':          # 6033 / 6034 del gremio (gremio.descuento_npc)
            import territorios as _terr               # y el de los territorios propios (0x561000: x0,90 / x0,95)
            unidad = -(-int(unidad * _gremio.descuento_npc(self) * _terr.descuento(self) * 1000) // 1000)
        costo = unidad * cant
        if self.p['oro'] < costo:
            return self.aviso(self.c.s(379, defecto='Not enough money') or 'Not enough money', 'malo')
        if _items.caben_por_peso(self.c, self.p, item, cant) < cant:      # (h) el peso de la mochila (50022)
            return self.aviso('You are carrying too much weight.', 'malo')
        sobra = _items.agregar(self.c, self.p, item, cant)
        cant -= sobra
        if cant <= 0:
            return self.aviso('Your backpack is full.', 'malo')
        self.p['oro'] -= unidad * cant
        if getattr(self, 'tienda_npc', None):        # 與指定npc採購金額 (logros.py)
            _logros.evento(self, 'compra_npc', self.tienda_npc, unidad * cant)
        self.aviso(f"You bought {(_items.info(self.c, item) or {}).get('nombre')} x{cant}.")
        self.mandar(_items.vista(self.c, self.p))
        self.j.yo()

    def c_vender(self, m):
        k = int(m.get('k', -1))
        s = self.p['bolsa'][k] if 0 <= k < len(self.p['bolsa']) else None
        if not s or not self.tienda_abierta:
            return
        if _puesto.bloqueado(self, s):
            return
        if _mascotas.en_uso(self, s):
            return self.aviso(self.c.s(616), 'malo')
        it = self.c.item(s['item'])
        if not it or it.get('intransferible'):
            return self.aviso('This item cannot be sold.', 'malo')
        cant = max(1, min(s['cant'], int(m.get('cant', s['cant']))))
        oro = (it['venta'] or 0) * cant
        s['cant'] -= cant
        if s['cant'] <= 0:
            self.p['bolsa'][k] = None
        self.p['oro'] += oro
        self.aviso(f'Sold for {oro:,} silver.')
        self.mandar(_items.vista(self.c, self.p))
        self.j.yo()

    # ---------------------------------------------------------------- chat
    def _enlaces(self, t):
        """Los enlaces de objetos del chat: el cliente manda {i:id:ref} por cada objeto que enlaza (Shift+clic en la
        mochila); aca quedan {i:id:ref:Nombre} si el que habla tiene ese objeto (en la mochila o puesto) y se borran si
        no. Los que ya traen nombre se borran (no se puede inventar uno)."""
        import re
        t = re.sub(r'\{i:\d+:\d+:[^}]*\}', '', t)
        tiene = [x for x in list(self.p.get('bolsa') or []) + list((self.p.get('equipo') or {}).values()) if x]

        def uno(mm):
            iid, ref = int(mm.group(1)), int(mm.group(2))
            if not any(int(x.get('item') or 0) == iid and int(x.get('ref') or 0) == ref for x in tiene):
                return ''
            nom = ((self.c.item(iid) or {}).get('nombre') or f'Item {iid}').replace('}', ')')
            return '{i:%d:%d:%s%s}' % (iid, ref, nom, f' +{ref}' if ref else '')
        return re.sub(r'\{i:(\d+):(\d+)\}', uno, t)[:400]

    def c_item_info(self, m):
        """El tooltip de un objeto enlazado en el chat (lo que diria la mochila de un objeto asi)."""
        try:
            iid, ref = int(m.get('id')), max(0, min(30, int(m.get('ref') or 0)))
        except (TypeError, ValueError):
            return
        if not self.c.item(iid):
            return
        x = {'item': iid, 'cant': 1}
        if ref:
            x['ref'] = ref
        info = _items.vista(self.c, {'bolsa': [x], 'oro': 0, 'equipo': {}})['bolsa'][0]
        self.mandar({'t': 'item_info', 'id': iid, 'ref': ref, 'info': info})

    def c_chat(self, m):
        t = str(m.get('texto', ''))[:200].strip()
        if '{i:' in t:
            t = self._enlaces(t).strip()
        if not t:
            return
        canal = m.get('canal')
        low = t.lower()
        for pref in ('/t ', '/p ', '/team ', '/party '):        # (h) atajo del canal [Team]
            if low.startswith(pref):
                canal, t = 'equipo', t[len(pref):].strip()
                break
        if not t:
            return
        for pref in ('/w ', '/tell ', '/whisper '):            # (h) atajo del susurro: /w Nombre texto
            if low.startswith(pref) and len(t.split(None, 2)) == 3:
                _, a_quien, t = t.split(None, 2)
                return _amigos.susurrar(self, a_quien, t)
        for pref, k in (('/shout ', 'difusion'), ('/love ', 'amor'), ('/anon ', 'anonimo'), ('/world ', 'publico')):
            if low.startswith(pref):
                canal, t = k, t[len(pref):].strip()
                break
        if canal in ('publico', 'difusion', 'amor', 'anonimo') and t:
            return self._altavoz(canal, t)
        if canal == 'susurro' and m.get('a'):
            return _amigos.susurrar(self, m.get('a'), t)
        if canal == 'pareja' and t:                              # Lover (habla 5, C->S 0x126 tipo 13)
            return _amor.chat(self, t)
        for pref in ('/g ', '/guild '):                          # (h) atajo del canal [Guild]
            if low.startswith(pref):
                canal, t = 'gremio', t[len(pref):].strip()
                break
        if canal == 'gremio' and t:
            return _gremio.chat(self, t)
        if canal == 'equipo':
            eq = _equipo.de(self)
            if not eq:
                return self.aviso(self.c.s(2378, defecto="You are not in a team."), 'malo')
            # string 187 "[Team]%s>%s": el cliente lo arma con el canal
            return eq.a_todos({'t': 'chat', 'canal': 'equipo', 'de': self.p['nombre'], 'id': self.j.id, 'texto': t})
        if t.startswith('/'):
            return self.comando(t)
        self.j.mapa.difundir({'t': 'chat', 'canal': 'general', 'de': self.p['nombre'], 'id': self.j.id, 'texto': t})

    def c_renombrar(self, m):
        """Angel Name Change Book (改名道具): el personaje pasa a llamarse `nombre` y se gasta el libro."""
        try:
            k = int(m.get('k', -1))
        except (TypeError, ValueError):
            return
        b = self.p['bolsa']
        x = b[k] if 0 <= k < len(b) else None
        it = self.c.item(x['item']) if x else None
        if not it or it.get('categoria') != '改名道具':
            return
        nuevo = str(m.get('nombre', '')).strip()
        if not NOMBRE_OK.match(nuevo):
            return self.aviso('Name: 3-16 letters, numbers or _', 'malo')
        viejo = self.p['nombre']
        if nuevo == viejo:
            return
        otro = nuevo.lower() != viejo.lower()        # solo cambiar mayusculas no choca consigo mismo
        if (otro and self.mundo.partidas.existe_nombre(nuevo)) or not self.mundo.partidas.renombrar(self.p['id'], nuevo):
            return self.aviso('That name is already taken.', 'malo')
        self.p['nombre'] = nuevo
        if self.j:
            self.j.nombre = nuevo
        g = _gremio.de(self)
        if g and str(self.p['id']) in g['miembros']:
            g['miembros'][str(self.p['id'])]['nombre'] = nuevo
            _gremio._mundo_gremios(self).guardar(g)
        x['cant'] -= 1
        if x['cant'] <= 0:
            b[k] = None
        self.guardar()
        self.mandar(_items.vista(self.c, self.p))
        if self.j:
            self.j.mapa.difundir({'t': 'renombrado', 'id': self.j.id, 'nombre': nuevo})
            self.j.yo()
        self.aviso(f'{viejo} is now called {nuevo}.', 'sistema')

    def _altavoz(self, tipo, t):
        """El canal publico y las difusiones: gastan un altavoz de la mochila (REGLAS['altavoces']) y llegan a todos."""
        ids = (self.c.regla('altavoces') or {}).get(tipo) or []
        item = next((i for i in ids if _items.cuantos(self.p, i)), None)
        if item is None:
            if tipo == 'publico':
                return self.aviso(self.c.s(844, defecto='You must have a broadcaster to use the public frequency.'), 'malo')
            return self.aviso(self.c.s(845, defecto='You must have a super broadcaster to broadcast.'), 'malo')
        _items.quitar(self.c, self.p, item, 1)
        self.guardar()
        self.mandar(_items.vista(self.c, self.p))
        de = '' if tipo == 'anonimo' else self.p['nombre']
        msg = {'t': 'chat', 'canal': 'publico' if tipo == 'anonimo' else tipo, 'de': de, 'texto': t[:120]}
        for j in self.mundo.jugadores():
            j.sesion.mandar(msg)

    # ---------------------------------------------------------------- equipo (equipo.py)
    def _en_linea(self, nombre):
        nombre = str(nombre or '').strip().lower()
        return next((j.sesion for j in self.mundo.jugadores() if j.nombre.lower() == nombre), None)

    def c_equipo(self, m):
        """Pide el estado del equipo (al abrir la ventana 59680)."""
        eq = _equipo.de(self)
        if eq:
            eq.difundir(forzar=True)
        else:
            self.mandar({'t': 'equipo', 'miembros': []})

    def c_equipo_invitar(self, m):
        """Invite team (clic en un jugador, CURSOR_MODE_GROUPINVITE) o Send invitation (310: por nombre).
        group.lua game.groupinvite(nombre, GROUP_DROPITEM_TYPE)."""
        c = self.c
        if m.get('id'):
            try:
                o = self.j.mapa.ents.get(int(m['id']))
            except (TypeError, ValueError):
                o = None
            otro = o.sesion if isinstance(o, Jugador) else None
        else:
            otro = self._en_linea(m.get('nombre'))
        if otro is None or otro.j is None:
            return self.aviso(c.s(2982, defecto='That player is not online.'), 'malo')
        if otro is self:
            return
        eq = _equipo.de(self)
        if eq and eq.lider is not self:
            return self.aviso(c.s(2913, defecto='When there is a team, only the leader can recruit.'), 'malo')
        if eq and len(eq.miembros) >= _equipo.MAX_MIEMBROS:
            return self.aviso('Your team is full.', 'malo')
        if otro.j.mapa.id != self.j.mapa.id:
            return self.aviso(c.s(711, defecto='Only players from the same map can be invited.'), 'malo')
        if _equipo.de(otro):
            return self.aviso(c.s(185, otro.p['nombre'], defecto='%s already has a team!'), 'malo')
        inv = otro.__dict__.setdefault('invitaciones', {})
        ahora = time.monotonic()
        for k, (q, vence, _m) in list(inv.items()):
            if vence < ahora:
                inv.pop(k)
        if inv and self.p['nombre'].lower() not in inv:
            return self.aviso(c.s(2979, otro.p['nombre'], defecto='%s is already being invited by others.'), 'malo')
        try:
            modo = int(m.get('modo', _equipo.MODO_DEFECTO))
        except (TypeError, ValueError):
            modo = _equipo.MODO_DEFECTO
        modo = eq.modo if eq else (modo if modo in _equipo.MODOS else _equipo.MODO_DEFECTO)
        inv[self.p['nombre'].lower()] = (self, ahora + c.regla('equipo_invitacion_s'), modo)
        otro.mandar({'t': 'invitacion_equipo', 'de': self.p['nombre'], 'modo': modo,
                     'texto': _equipo.invitacion_texto(c, self.p['nombre'], modo)})
        self.aviso(c.s(194, otro.p['nombre'], defecto='You invited %s to the team.'), 'equipo')

    def c_equipo_responder(self, m):
        """La ventana 304: Accept (game.groupjoin) / Decline (game.groupdeny)."""
        c = self.c
        de = str(m.get('de', '')).lower()
        s, vence, modo = self.__dict__.setdefault('invitaciones', {}).pop(de, (None, 0, 1))
        if s is None:
            return
        if not m.get('si'):
            if s.j:
                s.aviso(c.s(172, self.p['nombre'], defecto='%s declined your invitation.'), 'equipo')
            return
        if vence < time.monotonic() or s.j is None:
            return self.aviso('That invitation has expired.', 'malo')
        if _equipo.de(self):
            return self.aviso(c.s(2925, defecto="You are already in a team."), 'malo')
        eq = _equipo.de(s)
        if eq and eq.lider is not s:
            return self.aviso(c.s(2926, defecto='Only the team leader can accept you.'), 'malo')
        if eq and len(eq.miembros) >= _equipo.MAX_MIEMBROS:
            return self.aviso(c.s(2927, defecto="That team is full."), 'malo')
        if eq is None:
            eq = _equipo.Equipo(self.mundo, s, modo)
        eq.entrar(self)

    def _mi_equipo_lider(self):
        eq = _equipo.de(self)
        if not eq:
            self.aviso(self.c.s(2378, defecto="You are not in a team."), 'malo')
            return None
        if eq.lider is not self:
            return None
        return eq

    def _miembro(self, eq, m):
        if m.get('nombre'):
            n = str(m['nombre']).lower()
            return next((x for x in eq.miembros if eq.nombre(x).lower() == n), None)
        try:
            i = int(m.get('i', -1))
        except (TypeError, ValueError):
            return None
        return eq.miembros[i] if 0 <= i < len(eq.miembros) else None

    def c_equipo_salir(self, m):
        eq = _equipo.de(self)
        if not eq:
            return self.aviso(self.c.s(2378, defecto="You are not in a team."), 'malo')
        eq.salir(self)

    def c_equipo_echar(self, m):
        eq = self._mi_equipo_lider()
        otro = eq and self._miembro(eq, m)
        if otro and otro is not self:
            eq.salir(otro, echado=True)

    def c_equipo_lider(self, m):
        eq = self._mi_equipo_lider()
        otro = eq and self._miembro(eq, m)
        if otro and otro is not self and otro.j:
            eq.ascender(otro)

    def c_equipo_disolver(self, m):
        eq = self._mi_equipo_lider()
        if eq:
            eq.disolver()

    def c_equipo_modo(self, m):
        """El capitan cambia el reparto (OnGroupChangeDropType: Equal Split / Solo Mode / EXP Share /
        Loot Share) (h: tambien con el equipo armado)."""
        eq = self._mi_equipo_lider()
        try:
            modo = int(m.get('modo'))
        except (TypeError, ValueError):
            return
        if eq and modo in _equipo.MODOS and modo != eq.modo:
            eq.modo = modo
            eq.aviso(f"Team mode: {self.c.s(_equipo.MODOS[modo], defecto=_equipo.NOMBRE_MODO[modo])}.")
            eq.difundir(forzar=True)

    def c_equipo_ajustes(self, m):
        """Lo de la ventana 59680 para reclutar: dificultad, nivel, personas, clave, mensaje."""
        eq = self._mi_equipo_lider()
        if not eq:
            return
        a = eq.ajustes
        try:
            if 'dificultad' in m:
                a['dificultad'] = max(0, min(2, int(m['dificultad'])))
            if 'nivel' in m:
                a['nivel'] = max(1, min(110, int(m['nivel'])))
            if 'personas' in m:
                a['personas'] = max(2, min(_equipo.MAX_MIEMBROS, int(m['personas'])))
        except (TypeError, ValueError):
            return
        if 'clave' in m:
            a['clave'] = str(m['clave'] or '')[:8]
            a['abierto'] = not a['clave']                      # netcommand2 44: 1 abierto / 2 con clave
        if 'mensaje' in m:
            a['mensaje'] = str(m['mensaje'] or '')[:16]
        eq.difundir(forzar=True)
        _equipo.revisar_cartel(eq)

    # ---------------------------------------------------------------- reclutamiento (el cartel, equipo.py)
    def c_reclutar(self, m):
        """Recruit / Stop recruiting (59710 / 59718: game.openfascia). Sin equipo, los ajustes vienen
        de la ventana (modo, dificultad, nivel, personas, clave, mensaje)."""
        if not m.get('si'):
            return _equipo.sacar_cartel(self)
        eq = _equipo.de(self)
        if eq and eq.lider is not self:
            return self.aviso(self.c.s(2913, defecto='When there is a team, only the leader can recruit.'), 'malo')
        if eq and len(eq.miembros) >= _equipo.MAX_MIEMBROS:
            return self.aviso('Your team is full.', 'malo')
        aj = {}
        if not eq:
            try:
                modo = int(m.get('modo', _equipo.MODO_DEFECTO))
                aj = {'modo': modo if modo in _equipo.MODOS else _equipo.MODO_DEFECTO,
                      'dificultad': max(0, min(2, int(m.get('dificultad') or 0))),
                      'nivel': max(1, min(110, int(m.get('nivel') or 1))),
                      'personas': max(2, min(_equipo.MAX_MIEMBROS, int(m.get('personas') or 2)))}
            except (TypeError, ValueError):
                return
            aj['clave'] = str(m.get('clave') or '')[:8]
            aj['mensaje'] = str(m.get('mensaje') or '')[:16]
        _equipo.poner_cartel(self, aj)
        self.mandar({'t': 'reclutando', 'si': True})

    def c_reclutar_pedir(self, m):
        """Clic en el cartel de otro (OnPartyFasciaRequire -> netcommand2 75, 0): pide entrar. Con clave
        (59669) la manda."""
        c = self.c
        try:
            o = self.j.mapa.ents.get(int(m.get('id', 0)))
        except (TypeError, ValueError):
            return
        lider = o.sesion if isinstance(o, Jugador) else None
        if lider is None or lider is self or not getattr(lider, 'reclutando', None):
            return self.aviso('That player is not recruiting.', 'malo')
        if _equipo.de(self):
            return self.aviso(c.s(2925, defecto="You are already in a team."), 'malo')
        eq = _equipo.de(lider)
        if eq and eq.lider is not lider:
            return self.aviso(c.s(2926, defecto='Only the team leader can accept you.'), 'malo')
        if eq and len(eq.miembros) >= _equipo.MAX_MIEMBROS:
            return self.aviso(c.s(2927, defecto="That team is full."), 'malo')
        clave = (eq.ajustes if eq else lider.reclutando).get('clave') or ''
        if clave and str(m.get('clave') or '') != clave:
            return self.aviso(c.s(2916, defecto='The team password is wrong.'), 'malo')
        pedidos = lider.__dict__.setdefault('pedidos_equipo', {})
        pedidos[self.p['nombre'].lower()] = (self, time.monotonic() + c.regla('equipo_invitacion_s'))
        lider.mandar({'t': 'pedido_equipo', 'de': self.p['nombre'], 'nivel': self.p.get('nivel', 1),
                      'texto': c.s(2912, self.p['nombre'], defecto='%s wants to join your team.')})
        self.aviso(f"You asked {lider.p['nombre']} to join the team.", 'equipo')

    def c_reclutar_responder(self, m):
        """La ventana 59655: Accept (netcommand2 75, 1) / Decline (75, 2)."""
        c = self.c
        de = str(m.get('de', '')).lower()
        s, vence = self.__dict__.setdefault('pedidos_equipo', {}).pop(de, (None, 0))
        if s is None:
            return
        if not m.get('si'):
            if s.j:
                s.aviso(c.s(2911, self.p['nombre'], defecto='%s has rejected your request to form a team.'), 'malo')
            return
        if vence < time.monotonic() or s.j is None:
            return self.aviso('That request has expired.', 'malo')
        if _equipo.de(s):
            return self.aviso(c.s(185, s.p['nombre'], defecto='%s already has a team!'), 'malo')
        eq = _equipo.de(self)
        if eq and eq.lider is not self:
            return self.aviso(c.s(2913, defecto='When there is a team, only the leader can recruit.'), 'malo')
        if eq and len(eq.miembros) >= _equipo.MAX_MIEMBROS:
            return self.aviso('Your team is full.', 'malo')
        if eq is None:
            r = getattr(self, 'reclutando', None) or {}
            eq = _equipo.Equipo(self.mundo, self, r.get('modo', _equipo.MODO_DEFECTO))
            for k in ('dificultad', 'nivel', 'personas', 'clave', 'mensaje'):
                if k in r:
                    eq.ajustes[k] = r[k]
            eq.ajustes['abierto'] = not eq.ajustes.get('clave')
        eq.entrar(s)

    def c_reiniciar_copias(self, m):
        """Level reset (ventana 59680, OnResetParaMaps -> netcommand2 43): cierra las copias propias
        (las que abrio uno) que no tienen a nadie adentro."""
        pid = self.p.get('id')
        suf = f'#{pid}'
        propias = [cm for k, cm in list(self.mundo.mapas.items()) if isinstance(k, str) and k.endswith(suf) and cm.etapa]
        if not propias:
            return self.aviso('You have no instances to reset.', 'sistema')
        for cm in propias:
            nombre = cm.info.get('nombre', '')
            if cm.jugadores():
                self.aviso(self.c.s(2252, nombre, defecto='Map %s cannot be reset, there are still players in it.'), 'malo')
                continue
            self.mundo.cerrar_copia(cm)
            self.aviso(self.c.s(2251, nombre, defecto='Map %s has been reset.'), 'sistema')

    def salir_de_etapa(self):
        """Fuera de una copia (837, o Castle sin terminar): a la entrada de la etapa (副本入口)."""
        et = self.j.mapa.etapa if self.j else None
        if not et:
            return
        d = et.d
        self.viajar(_etapas._n(d.get('副本入口')) or self.c.regla('mapa_revivir'), _etapas._n(d.get('副本入口tag')))

    def _copia_equipo(self, mid):
        """La copia viva de la etapa `mid` que es del equipo (la abrio alguien del equipo)."""
        eq = _equipo.de(self)
        if not eq:
            return None
        for cm in self.mundo.copias(mid):
            if getattr(cm, 'equipo', None) == eq.id and cm.etapa and cm.etapa.fin is None:
                return cm
        return None

    # ---------------------------------------------------------------- item mall (mall.py)
    def _mall_saldos(self):
        pt = self.mundo.partidas
        return {'t': 'ag', 'ag': pt.ag(self.usuario), 'bonus': pt.bonus(self.usuario)}

    def _mall_bolsa(self):
        self.mandar({'t': 'mall_bolsa', 'bolsa': _mall.vista_bolsa(self.c, self.p),
                     'fav': list(self.p.get('mall_fav') or [])})

    def c_mall(self, m):
        """Abre el Item Mall (CreateMallWnd: inititemmall): el catalogo, los saldos, el Mall Inventory y los
        favoritos."""
        self.mandar({'t': 'mall', **_mall.catalogo(self.c), 'genero': self.p.get('genero')})
        self.mandar(self._mall_saldos())
        self._mall_bolsa()

    def _mall_cobrar(self, e, n):
        """Cobra n veces la entrada e (AG o, en la pestana de bonus, puntos de bonus). (ok, total)."""
        total = _mall.precio(e) * n
        pt = self.mundo.partidas
        if e['cod'] == _mall.BONUS:
            if pt.bonus(self.usuario) < total or pt.sumar_bonus(self.usuario, -total) is None:
                self.aviso(self.c.s(3249, defecto="Not enough bonus points."), 'malo')
                return False, total
            self.aviso(self.c.s(3613, f'{total:,}', defecto='Spent %s Angel Gold.'), 'sistema')
            return True, total
        if pt.ag(self.usuario) < total or pt.sumar_ag(self.usuario, -total) is None:
            self.aviso(self.c.s(839, defecto="Not enough Angel Gold."), 'malo')
            return False, total
        self.aviso(self.c.s(3077, f'{total:,}', defecto='Spent %s Angel Gold.'), 'sistema')
        return True, total

    def _mall_pedido(self, m):
        try:
            e = _mall.entrada(self.c, int(m.get('id', 0)))
            n = max(1, min(self.c.regla('mall_compra_max'), int(m.get('n', 1) or 1)))
        except (TypeError, ValueError):
            return None, 0
        if not e or e['cod'] == _mall.VIDRIERA or e['precio'] <= 0:
            self.aviso(self.c.s(3081, defecto='That product is no longer available.'), 'malo')
            return None, 0
        return e, n

    def _mall_bonus_por(self, p, e, total):
        """La compra con AG da un "1 Bonus Point" (18600) cada 100 AG (su descripcion) en el Mall Inventory."""
        cada = self.c.regla('mall_bonus_cada_ag')
        k = total // cada if e['cod'] != _mall.BONUS and cada else 0
        if k and self.c.item(18600):
            _mall.bolsa_mall(p).append({'item': 18600, 'cant': int(k)})

    def c_mall_comprar(self, m):
        """MallBuy (59901 "Set purchase quantity" -> mallbuy): lo comprado va al Mall Inventory (12541)."""
        e, n = self._mall_pedido(m)
        if not e:
            return
        ok, total = self._mall_cobrar(e, n)
        if not ok:
            return
        _mall.a_bolsa_mall(self.c, self.p, e, n)
        self._mall_bonus_por(self.p, e, total)
        self.guardar()
        self.mandar(self._mall_saldos())
        self._mall_bolsa()

    def c_mall_regalar(self, m):
        """OnMallGiveCheckAgain (59911: nombre y cantidad) -> mallgive: lo paga uno y le llega al Mall Inventory
        del otro ("Gift from %s", string 928)."""
        if self.p['nivel'] < self.c.regla('mall_regalo_nivel'):
            return self.aviso(self.c.s(3141, defecto='You cannot give gifts to others if your level is less than 35.'), 'malo')
        nombre = str(m.get('nombre') or '').strip()
        dest = self.mundo.partidas.buscar(nombre) if nombre else None
        if not dest or dest[1] == self.p.get('id'):
            return self.aviso(self.c.s(927, defecto='This person is not found. Please check the name of the person '
                                                     'you are giving the gift to.'), 'malo')
        e, n = self._mall_pedido(m)
        if not e:
            return
        ok, total = self._mall_cobrar(e, n)
        if not ok:
            return
        de = self.p['nombre']
        otro = next((j.sesion for j in self.mundo.jugadores() if j.sesion.p and j.sesion.p.get('id') == dest[1]), None)
        if otro:
            _mall.a_bolsa_mall(self.c, otro.p, e, n, de=de)
            otro.guardar()
            otro.aviso(self.c.s(928, de, defecto='Gift from %s.'), 'sistema')
            otro._mall_bolsa()
        else:
            self.mundo.partidas.modificar(dest[1], lambda p: _mall.a_bolsa_mall(self.c, p, e, n, de=de))
        self._mall_bonus_por(self.p, e, total)
        self.guardar()
        self.aviso(self.c.s(926, defecto='Gift sent! It arrives within a few minutes.'),
                   'sistema')
        self.mandar(self._mall_saldos())
        self._mall_bolsa()

    def c_mall_sacar(self, m):
        """Del Mall Inventory a la bolsa: arrastrado a una casilla (dropmallitem: tiene que estar vacia, 1989)
        o con doble clic a la primera libre (getmallbagitem, 1988)."""
        b = _mall.bolsa_mall(self.p)
        if m.get('todo'):                            # (REMAO) "Take all": de a uno mientras haya lugar
            n = 0
            while b:
                x = {kk: v for kk, v in b[0].items() if kk != 'de'}
                if x.get('minutos') and not x.get('vence'):
                    x['vence'] = int(time.time() + x['minutos'] * 60)
                x.pop('minutos', None)
                if not _items.colocar(self.c, self.p, x, None):
                    self.aviso(self.c.s(1988, defecto='Could not claim it: free up a backpack slot.'), 'malo')
                    break
                b.pop(0)
                n += 1
                self._avisar_item(x['item'], x['cant'])
            if n:
                self.guardar()
                self.mandar(_items.vista(self.c, self.p))
            return self._mall_bolsa()
        try:
            k = int(m.get('k', -1))
            a = m.get('a')
            a = None if a is None else int(a)
        except (TypeError, ValueError):
            return
        if not (0 <= k < len(b)):
            return
        x = {kk: v for kk, v in b[k].items() if kk != 'de'}
        if x.get('minutos') and not x.get('vence'):   # sin 立即計時: corre desde que se saca (h)
            x['vence'] = int(time.time() + x['minutos'] * 60)
        x.pop('minutos', None)
        if not _items.colocar(self.c, self.p, x, a):
            if a is not None and 0 <= a < len(self.p['bolsa']) and self.p['bolsa'][a] is not None:
                return self.aviso(self.c.s(1989, defecto='Could not claim it: pick an empty backpack slot.'), 'malo')
            return self.aviso(self.c.s(1988, defecto='Could not claim it: free up a backpack slot.'), 'malo')
        b.pop(k)
        self._avisar_item(x['item'], x['cant'])
        self.guardar()
        self.mandar(_items.vista(self.c, self.p))
        self._mall_bolsa()

    def c_mall_contenido(self, m):
        """(REMAO) Lo que trae una caja / un lucky bag del mall, con la probabilidad de cada cosa."""
        try:
            e = _mall.entrada(self.c, int(m.get('id', 0)))
        except (TypeError, ValueError):
            return
        if e:
            self.mandar({'t': 'mall_contenido', 'id': e['id'], 'caja': _mall.contenido(self.c, e['item'])})

    def c_mall_fav(self, m):
        """malladdmyfavorites / malldelmyfavorites (12443 / 12437)."""
        fav = self.p.setdefault('mall_fav', [])
        try:
            mid = int(m.get('id', 0))
        except (TypeError, ValueError):
            return
        if m.get('quitar'):
            if mid in fav:
                fav.remove(mid)
        elif mid not in fav and _mall.entrada(self.c, mid):
            if len(fav) >= self.c.regla('mall_fav_max'):
                return self.aviso(self.c.s(625, defecto='Your list is full.'), 'malo')
            fav.append(mid)
        self._mall_bolsa()

    def c_mall_probar(self, m):
        """El probador (12601 / 12610: mallfitting / resetmallfitting): el personaje con la ropa elegida puesta.
        mallfittingchecksex: solo se prueba lo del propio sexo."""
        eq = dict(self.p.get('equipo') or {})
        for i in (m.get('items') or [])[:8]:
            it = self.c.item(int(i)) if str(i).lstrip('-').isdigit() else None
            if not it or not it.get('ranura'):
                continue
            g = it.get('genero') or ''
            if '男' in g and self.p.get('genero') != 'b' or '女' in g and self.p.get('genero') != 'g':
                continue
            eq[_items.ranura_destino({'equipo': eq}, it)] = {'item': it['id'], 'cant': 1}
        p = self.p
        self.mandar({'t': 'mall_probador', 'capas': _doll.capas(self.mundo.A, self.c, eq, p.get('genero'), p.get('pelo'),
                                                                p.get('color_pelo'), p.get('piel'))})

    # ---------------------------------------------------------------- comercio (comercio.py)
    def c_comercio_invitar(self, m):
        """tradeinvite: al jugador elegido (id de entidad en el mapa) o por nombre."""
        if _puesto.abierto(self):
            return self.aviso(self.c.s(895), 'malo')
        otro = None
        if m.get('id') is not None:
            e = self.j.mapa.ents.get(m.get('id')) if self.j else None
            otro = getattr(e, 'sesion', None)
        elif m.get('nombre'):
            otro = self._en_linea(m.get('nombre'))
            if otro and (not otro.j or otro.j.mapa is not self.j.mapa):
                otro = None
        if otro is None:
            return self.aviso('Select a player to trade with.', 'malo')        # (h) el texto
        _comercio.invitar(self, otro)

    def c_comercio_responder(self, m):
        _comercio.responder(self, bool(m.get('ok')))

    def c_comercio(self, m):
        _comercio.mensaje(self, m)

    # ---------------------------------------------------------------- amigos, lista negra, correo (amigos.py)
    def c_amigos(self, m):
        self.mandar(_amigos.vista(self))

    def c_amigo_invitar(self, m):
        nombre = m.get('nombre')
        if m.get('id') is not None and self.j:          # 2308: el cursor sobre un jugador
            e = self.j.mapa.ents.get(m.get('id'))
            nombre = getattr(e, 'nombre', None) if getattr(e, 'tipo', '') == 'jugador' else None
        _amigos.invitar(self, nombre)

    def c_amigo_responder(self, m):
        _amigos.responder(self, bool(m.get('ok')))

    def c_amigo_borrar(self, m):
        try:
            _amigos.borrar(self, int(m.get('id')))
        except (TypeError, ValueError):
            pass

    def c_amigo_estado(self, m):
        try:
            _amigos.estado(self, int(m.get('estado', 0)))
        except (TypeError, ValueError):
            pass

    def c_negra(self, m):
        (_amigos.negra_quitar if m.get('quitar') else _amigos.negra_poner)(self, m.get('nombre'))

    def c_correo(self, m):
        a = m.get('accion')
        try:
            if a == 'lista':
                _amigos.correo_lista(self)
            elif a == 'leer':
                _amigos.correo_leer(self, int(m.get('id')))
            elif a == 'borrar':
                _amigos.correo_borrar(self, int(m.get('id')))
            elif a == 'enviar':
                _amigos.correo_enviar(self, m.get('para'), m.get('asunto'), m.get('cuerpo'), m.get('cc') or [])
        except (TypeError, ValueError):
            pass

    # ---------------------------------------------------------------- logros (logros.py)
    def c_logros(self, m):
        self.mandar(_logros.vista(self))

    def c_logro_titulo(self, m):
        try:
            _logros.elegir_titulo(self, int(m.get('id', 0)))
        except (TypeError, ValueError):
            pass

    # ---------------------------------------------------------------- recoleccion (recolectar.py)
    def c_recolectar(self, m):
        e = self.j.mapa.ents.get(m.get('id')) if self.j else None
        if e is None or getattr(e, 'tipo', '') != 'recurso' or self.j.muerto:
            return
        if dist(self.j, e) > 2.6:                   # caminar hasta el nodo y recolectar al llegar
            self.j.pendiente = ('recolectar', e)
            return self._acercar(e, 1)
        _recolectar.empezar(self, e)

    # ---------------------------------------------------------------- fabricacion (fabricar.py)
    def c_fabricar(self, m):
        """{accion: recetas | empezar id (0x36) | parar (0x37)}."""
        a = m.get('accion')
        if a == 'recetas':
            self.mandar(_fabricar.vista(self.c, self.p))
        elif a == 'empezar':
            try:
                _fabricar.empezar(self, int(m.get('id', 0)))
            except (TypeError, ValueError):
                pass
        elif a == 'parar':
            _fabricar.parar(self)

    # ---------------------------------------------------------------- canjes (canje.py)
    def c_canje(self, m):
        """wordbuyconfirm: {filas: [{id, n}]} (op 308 por cada una) o {cerrar: true}."""
        if m.get('cerrar'):
            self.canje_grupo = None
            return
        hizo = False
        for f in (m.get('filas') or [])[:50]:
            try:
                ok, r = _canje.hacer(self, int(f.get('id', 0)), int(f.get('n', 0)))
            except (TypeError, ValueError, AttributeError):
                continue
            if not ok:
                if r:
                    self.aviso(r, 'malo')
                continue
            hizo = True
            fila = self.c.canje(int(f['id']))
            self._avisar_item(fila['premio'], r)
        if hizo:
            self.guardar()
            self.mandar(_items.vista(self.c, self.p))
        if self.canje_grupo is not None:
            self.mandar(_canje.vista(self.c, self.p, self.canje_grupo))

    # ---------------------------------------------------------------- deposito (banco.py)
    def c_oro(self, m):
        """c2s 'oro': {a: 1..12, b, c} (C->S 84 sub 0x4F, el Gold coin exchange). Las listas vuelven como 'oro_lista'
        (S->C 348) y el saldo de AG como 'ag' (S->C 99); el resultado de 10 / 11 como 'oro_hecho' (S->C 30 tipo 87)."""
        a, b, c = int(m.get('a', 0)), m.get('b', 0), m.get('c', 0)
        if not 0 <= a <= 12:
            return
        pt = self.mundo.partidas
        if a == 0:                                  # initgoldexchangepage: C->S 22 sub 0x15 (el saldo de AG)
            return self.mandar(self._mall_saldos())
        lista = lambda a, b=0: dict(_oro.lista(pt, self.p['id'], a, b), textos={
            i: self.c.texto(i, 'string') for i in (3117, 3118, 3119, 3122, 3123, 3127, 3128, 3129, 3184)})
        try:
            if 2 <= a <= 9:
                self.mandar(lista(a, b))
                self.mandar(self._mall_saldos())
                return
            if a == 1:
                ok, msg = _oro.publicar(self, b, c)
                if ok:
                    self.mandar(lista(2))
            elif a == 10:
                ok, msg = _oro.comprar(self, b)
                if ok:
                    self.mandar({'t': 'oro_hecho', 'a': 10, 'b': 1})
            elif a == 11:
                ok, msg = _oro.retirar(self, b)
                if ok:
                    self.mandar({'t': 'oro_hecho', 'a': 11, 'b': 1})
                    self.mandar(lista(2))
            else:
                ok, msg = _oro.sacar(self, b)
                self.mandar(lista(3))
        except (TypeError, ValueError):
            return
        if ok:
            self.mandar(_items.vista(self.c, self.p))
        self.mandar(self._mall_saldos())
        if msg:
            self.aviso(msg, 'sistema' if ok else 'malo')

    # ---------------------------------------------------------------- gremio (gremio.py)
    def c_gremio_crear(self, m):
        """c2s 'gremio_crear': {nombre, logo} (C->S 0x41)."""
        _gremio.crear(self, m.get('nombre'), m.get('logo', 1))

    def c_gremio_invitar(self, m):
        """c2s 'gremio_invitar': {nombre} (C->S 0x42)."""
        _gremio.invitar(self, m.get('nombre'))

    def c_gremio(self, m):
        """c2s 'gremio': {ev, a, b, texto} (C->S 0x43)."""
        try:
            _gremio.comando(self, int(m.get('ev', 0)), int(m.get('a') or 0), int(m.get('b') or 0), str(m.get('texto') or ''))
        except (TypeError, ValueError):
            pass

    def c_gremio_presi(self, m):
        """c2s 'gremio_presi': {id} (las del presidente, gremio_skills.usar_presi)."""
        import gremio_skills as _gsk
        _gsk.usar_presi(self, m.get('id', 0))

    def c_pase(self, m):
        """c2s 'pase': el pase de temporada de AL2 TW (pase.py). {a: 'ver' | 'reclamar' (nivel, pago) | 'premium' |
        'nivel'}"""
        import pase as _pase
        a = m.get('a') or 'ver'
        if a == 'reclamar':
            return _pase.reclamar(self, m.get('nivel', 0), bool(m.get('pago')))
        if a in ('premium', 'nivel'):
            return _pase.comprar(self, a)
        _pase.ventana(self)

    def c_runas(self, m):
        """c2s 'runas': la ventana 62000 (script/rune.l). {a: 'ver' | 'crear' (k: casilla de la bolsa, el equipo) |
        'energia' (k: el traje) | 'poner' (clave 'nivel:tipo'; otra vez la saca) | 'quitar' (clave o todas)}"""
        import runas as _runas
        a = m.get('a') or 'ver'
        if a == 'ver':
            return _runas.ventana(self)
        if a == 'crear':
            return _runas.crear(self, m.get('k'))
        if a == 'energia':
            return _runas.energia(self, m.get('k'))
        if a == 'poner' and m.get('clave'):
            return _runas.equipar(self, str(m['clave']))
        if a == 'quitar':
            return _runas.quitar(self, str(m['clave']) if m.get('clave') else None)

    def c_inspeccionar(self, m):
        """Ver el equipo de otro jugador del mapa (clic derecho en el jugador -> View equipment; el NPC de Glory City lo
        menciona, msg 15436): su aspecto, su clase y nivel, su gremio y las piezas puestas con sus tooltips."""
        o = self.j.mapa.ents.get(int(m.get('id', 0) or 0))
        if not isinstance(o, Jugador) or o is self.j:
            return
        if dist(self.j, o) > 30:
            return self.aviso('That player is too far away.', 'malo')
        v = _items.vista(self.c, o.p)
        f = _pj.ficha(self.c, o.p, o.d)
        self.mandar({'t': 'inspeccion', 'id': o.id, 'nombre': o.p.get('nombre', ''), 'nivel': o.p.get('nivel', 1),
                     'clase_nombre': f.get('clase_nombre', ''), 'titulo': o.p.get('titulo') or '', 'capas': o.capas,
                     'gremio': o.vista().get('liga') or '', 'equipo': v['equipo']})
        o.sesion.aviso(f"{self.p.get('nombre', '')} is looking at your equipment.", 'sistema')

    def c_dota(self, m):
        """c2s 'dota': el lobby (65250 / 65201 / 65350), la eleccion del heroe (65400) y la partida (32500, 34100,
        65490): dota.accion."""
        _dota.accion(self, m)

    def c_asedio(self, m):
        """c2s 'asedio': la ventana 46000 de la guerra de ciudades (netcommand2 68 abrir; 70 / 71 mejorar la formacion
        / un muro, 72 / 73 reparar, 74 construir). {a: 'ver' | 'mejorar' | 'reparar' | 'construir', que: 'f' | i, n, mapa}"""
        a = m.get('a') or 'ver'
        if a == 'ver':
            return _as.ventana(self, m.get('mapa'))
        if a in ('mejorar', 'reparar', 'construir'):
            _as.accion(self, a, m.get('que', 'f'), m.get('n', 1), m.get('mapa'))

    def c_territorios(self, m):
        """c2s 'territorios': {} la lista (S->C 0x13F / 0x140 / 0x141) / {renunciar: mapa} (evento 33 GIVEUP_OCCUPY)."""
        import territorios as _terr
        if m.get('renunciar'):
            return _terr.renunciar(self, m.get('renunciar'))
        _terr.mandar(self)

    def c_gremio_logo(self, m):
        """c2s 'gremio_logo': {png} sube el logo propio / {quitar: true} (gremio.subir_logo)."""
        _gremio.subir_logo(self, None if m.get('quitar') else m.get('png'))

    def c_gremio_mist(self, m):
        """c2s 'gremio_mist': {slot, hz} poner (C->S 47 sub 0x3c) / {slot, k} quitar con el Remove Crystal 6830."""
        import gremio_skills as _gsk
        if m.get('k') is not None:
            return _gsk.mist_quitar(self, m.get('k'), m.get('slot'))
        _gsk.mist_poner(self, m.get('slot'), m.get('hz'))

    def c_gremio_bajar(self, m):
        """c2s 'gremio_bajar': {k, id} (Wash Some Crystals sobre una habilidad del gremio)."""
        import gremio_skills as _gsk
        _gsk.bajar(self, m.get('k'), m.get('id'))

    def c_gremio_skill(self, m):
        """c2s 'gremio_skill': {id} (C->S 47 sub 0x30)."""
        _gremio.subir_skill(self, m.get('id', 0))

    def c_gremio_donar(self, m):
        """c2s 'gremio_donar': {lista: [{id, n}]} (C->S 0x4B); sin lista manda la tabla guild_contrib."""
        if m.get('lista') is None:
            return self.mandar({'t': 'gremio_donaciones', 'lista': _gremio.donaciones(self.c)})
        _gremio.donar(self, m.get('lista'))

    # ---------------------------------------------------------------- mascotas (mascotas.py)
    def c_mascota_sacar(self, m):
        """c2s 'mascota_sacar': {k, pos} (C->S 47 sub 47)."""
        _mascotas.sacar(self, m.get('k', -1), m.get('pos', -1))

    def c_mascota(self, m):
        """c2s 'mascota': {uid (0 = todas), cmd} (C->S 62)."""
        _mascotas.comando(self, m.get('uid', 0), m.get('cmd', -1))

    def c_mascota_nombre(self, m):
        """c2s 'mascota_nombre': {uid, nombre} (C->S 61)."""
        _mascotas.nombrar(self, m.get('uid', 0), m.get('nombre'))

    def c_mascota_modo_exp(self, m):
        """c2s 'mascota_modo_exp': {modo} 0 exclusiva / 1 repartida (C->S 47 sub 69; S->C 30 tipo 77)."""
        self.p['mascota_modo_exp'] = 1 if int(m.get('modo', 0)) else 0
        _mascotas.mandar(self)

    def c_mascota_alimentar(self, m):
        """c2s 'mascota_alimentar': {uid} (C->S 79; 0 = todas: C->S 80); 'cerrar' la ventana."""
        if m.get('cerrar'):
            self.comida_abierta = False
            return
        _mascotas.alimentar(self, m.get('uid', 0))
        self.mandar({'t': 'mascotas_comida', 'lista': _mascotas.lista_comida(self)})

    def c_manteca_lista(self, m):
        """c2s 'manteca_lista': {k: la mantequilla, destino: {cont: 'bolsa', k}} -> 59410 con las secundarias (2790 si no
        tiene fusiones)."""
        x, y = self._manteca(m)
        if y is None:
            return
        l = _mascotas.lista_fusion(self.c, y)
        if not l:
            return self.aviso(self.c.s(2790), 'malo')
        self.mandar({'t': 'manteca', 'k': int(m.get('k')), 'destino': m.get('destino'), 'lista': l})

    def c_manteca(self, m):
        """c2s 'manteca': {k, destino, i} (C->S 46 [slotMantequilla][slotMascota][idSecundaria])."""
        x, y = self._manteca(m)
        if y is None or not _mascotas.quitar_fusion(self.c, y, int(m.get('i', -1))):
            return
        x['cant'] -= 1
        if x['cant'] <= 0:
            self.p['bolsa'][int(m['k'])] = None
        self.aviso('The secondary pet has been removed.', 'sistema')
        self.mandar(_items.vista(self.c, self.p))
        _mascotas.mandar(self)

    def c_evo_sec(self, m):
        """c2s 'evo_sec': {k: el alimento (使用公式 50), destino: la mascota principal, i?}. Sin i: el menu de 3637 (el
        original lo armaba el servidor); con i: sube una etapa esa secundaria (3636)."""
        x, y = self._manteca(m, '50')
        if y is None:
            return
        tope = _mascotas._n(_items.datos(self.c.item(x['item']) or {}).get('動態資料1'), 9)
        if not _mascotas.datos(self.c, y).get('fus'):
            return self.aviso(self.c.s(2790), 'malo')
        if m.get('i') is None:
            return self.mandar({'t': 'evo_sec', 'k': int(m.get('k')), 'destino': m.get('destino'),
                                'titulo': self.c.s(3637).replace('  ', ' '), 'lista': _mascotas.evo_sec_lista(self.c, y, tope)})
        r = _mascotas.evo_sec(self.c, y, int(m.get('i', -1)), tope)
        if r is None:
            return
        if isinstance(r, str):
            return self.aviso(r, 'malo')
        x['cant'] -= 1
        if x['cant'] <= 0:
            self.p['bolsa'][int(m['k'])] = None
        principal = _mascotas.datos(self.c, y).get('nombre') or (self.c.item(y['item']) or {}).get('nombre', '')
        self.aviso(self.c.s(3636, r[0], principal, r[1], r[2]), 'nivel')
        self.mandar(_items.vista(self.c, self.p))
        _mascotas.mandar(self)

    def _manteca(self, m, formula='34'):
        bol = self.p['bolsa']
        try:
            k, kd = int(m.get('k')), int((m.get('destino') or {}).get('k'))
        except (TypeError, ValueError):
            return None, None
        if not (0 <= k < len(bol) and 0 <= kd < len(bol)) or not bol[k] or not bol[kd]:
            return None, None
        if _items.datos(self.c.item(bol[k]['item']) or {}).get('使用公式') != formula:
            return None, None
        if not _mascotas.es_mascota(self.c, bol[kd]):
            self.aviso(self.c.s(2790), 'malo')
            return None, None
        return bol[k], bol[kd]

    def c_renacer(self, m):
        """c2s 'renacer': {k, pocion, mezcla} (C->S 0x54 [105]) / {k, reencarnar: true} (0x16 [106]) / {k} ver."""
        try:
            k = int(m.get('k'))
            if m.get('reencarnar'):
                return _mav.reencarnar(self, k)
            if m.get('pocion'):
                return _mav.inyectar(self, k, int(m['pocion']), int(m.get('mezcla') or 0))
            v = _mav.vista_renacer(self, k)
            if v:
                self.mandar(v)
        except (TypeError, ValueError):
            pass

    def c_secreto(self, m):
        """c2s 'secreto': {uid} ver (68150) / {uid, casilla, hz} poner (0x54 [107]; hz 0 = quitar)."""
        try:
            uid = int(m.get('uid') or 0)
            if 'casilla' in m:
                return _mav.poner_secreto(self, uid, int(m['casilla']), int(m.get('hz') or 0))
            _, _, x = _mascotas.buscar(self.p, uid)
            if x is not None:
                _mav.secretos_mandar(self, x['m'])
        except (TypeError, ValueError):
            pass

    def c_crianza(self, m):
        """c2s 'crianza': {huevo, mascota} (0x2F [91]) / {huevo, despertar: true} (0x16 [93]) / {huevo} ver."""
        try:
            kh = int(m.get('huevo'))
            if m.get('despertar'):
                return _mav.despertar(self, kh)
            if m.get('mascota') is not None:
                return _mav.invertir(self, kh, int(m['mascota']))
            v = _mav.vista_crianza(self, kh)
            if v:
                self.mandar(v)
        except (TypeError, ValueError):
            pass

    def c_amor(self, m):
        """c2s 'amor': {cod, nombre, arg} (C->S 0x52 lovecommand): 1 invitar, 2 / 3 responder, 5 subir, 6 romper,
        8 proponer, 9 / 10 responder la propuesta, 11 cancelar."""
        try:
            cod, arg = int(m.get('cod')), int(m.get('arg') or 0)
        except (TypeError, ValueError):
            return
        nombre = str(m.get('nombre') or '')[:16]
        if cod == 1:
            _amor.invitar(self, nombre)
        elif cod in (2, 3):
            _amor.responder(self, cod == 2)
        elif cod == 5:
            _amor.subir(self, arg)
        elif cod == 6:
            _amor.romper(self, arg)
        elif cod == 8:
            _amor.proponer(self, nombre)
        elif cod in (9, 10):
            _amor.responder_boda(self, cod == 9)
        elif cod == 24:
            _amor.responder_llamada(self, bool(arg))     # Love Call: netcommand(24, 1 | 0)
        elif cod == 0:
            _amor.mandar(self)

    def c_formacion(self, m):
        """c2s 'formacion': {poner: id (0 = quitar)} (C->S 0x14a sub 2) / {pos, bit} (sub 4)."""
        try:
            if 'poner' in m:
                _formaciones.poner(self, int(m['poner'] or 0))
            elif 'pos' in m:
                _formaciones.tipo(self, int(m['pos']), int(m['bit']))
        except (TypeError, ValueError):
            pass

    def c_conjunto(self, m):
        """c2s 'conjunto': {id} -> el bloque del set para el tooltip (conjuntos.py)."""
        try:
            v = _conjuntos.vista(self.c, self.p, int(m.get('id') or 0))
        except (TypeError, ValueError):
            v = None
        if v:
            self.mandar(v)

    def c_robot_servicios(self, m):
        """c2s 'robot_servicios': los NPC del mapa que venden, reparan o guardan (robot.py, el paseo del Angel Baby)."""
        import robot as _robot
        self.mandar({'t': 'robot_servicios', 'mapa': self.j.mapa.id if self.j else 0, 'lista': _robot.lista(self)})

    def c_robot_npc(self, m):
        """c2s 'robot_npc': {npc, que}: abre esa funcion del NPC sin ventana (robot.npc)."""
        import robot as _robot
        self.mandar({'t': 'robot_npc', 'npc': m.get('npc'), 'que': m.get('que'), 'ok': _robot.npc(self, m.get('npc'), m.get('que'))})

    def c_reparar(self, m):
        """c2s 'reparar': {donde, k} una (C->S 0x3B) / {todo: true} lo puesto (C->S 0x3C) / {cerrar: true}."""
        if m.get('cerrar'):
            self.reparar_abierto = False
            return
        if m.get('todo'):
            return _dur.reparar(self, _dur.todo_puesto(self), ventana=not m.get('robot'))
        if m.get('donde') in ('equipo', 'bolsa'):
            _dur.reparar(self, [(m['donde'], m.get('k'))])

    def c_herencia_ver(self, m):
        """c2s 'herencia_ver': {libro, aux?, origen, destino} (cada uno {cont, k} o {cont: 'equipo', r}) -> la confirmacion."""
        ok, texto, d = _herencia.revisar(self, m)
        self.mandar({'t': 'herencia', 'conf': ok, 'texto': texto, **({'pct': d['pct']} if d else {})})

    def c_herencia(self, m):
        """c2s 'herencia': lo mismo, confirmado (OnOpenConfirmWndAndCheck -> heredar)."""
        _herencia.heredar(self, m)

    def c_grabar(self, m):
        """c2s 'grabar': {k: el cuchillo, destino, texto?} (C->S 0x53; amor.grabar)."""
        _amor.grabar(self, m.get('k'), m.get('destino'), m.get('texto'))

    def c_mender(self, m):
        """c2s 'mender': {k: el mender, destino} (durabilidad.mender)."""
        _dur.mender(self, m.get('k'), m.get('destino'))

    def c_mascota_revivir(self, m):
        """c2s 'mascota_revivir': {ks: [...]} (C->S 74); 'cerrar' la ventana."""
        if m.get('cerrar'):
            self.revivir_abierto = False
            return
        try:
            _mascotas.revivir(self, [int(k) for k in (m.get('ks') or [])][:100])
        except (TypeError, ValueError):
            pass

    def c_refuerzo_tasa(self, m):
        """c2s 'refuerzo_tasa': {k: la piedra, destino: {cont: 'bolsa', k} | {cont: 'equipo', r}} (C->S 0x151)."""
        _refuerzo.pedir_tasa(self, m.get('k'), m.get('destino'))

    def c_refuerzo(self, m):
        """c2s 'refuerzo': lo mismo, confirmado (C->S 0x2E)."""
        _refuerzo.reforzar(self, m.get('k'), m.get('destino'))

    def c_gema_tasa(self, m):
        """c2s 'gema_tasa': {k: la gema, destino} -> la confirmacion 23600 con 735 (modo de cursor 12)."""
        _gemas.pedir(self, m.get('k'), m.get('destino'))

    def c_gema(self, m):
        """c2s 'gema': engarza (C->S 0x2E)."""
        _gemas.engarzar(self, m.get('k'), m.get('destino'))

    def c_gema_lista(self, m):
        """c2s 'gema_lista': {k: Gem Remover, destino} -> la ventana 59801."""
        _gemas.lista(self, m.get('k'), m.get('destino'))

    def c_gema_quitar(self, m):
        """c2s 'gema_quitar': {k, destino, i} (C->S 0x2E con el indice de la gema)."""
        _gemas.quitar(self, m.get('k'), m.get('destino'), m.get('i'))

    def c_descomp(self, m):
        """c2s 'descomp': {accion: abrir | poner k | sacar | romper | tomar} (57700 Break down; C->S 0x2F [0x31] a la
        casilla 0x1fb, 0x16 [0x33] descomponer, 0x16 [0x34] Get them all)."""
        a = m.get('accion')
        if a == 'poner':
            _descomp.poner(self, m.get('k'))
        elif a == 'sacar':
            _descomp.sacar(self)
        elif a == 'romper':
            _descomp.romper(self)
        elif a == 'tomar':
            _descomp.tomar(self)
        elif a == 'poner_f':                         # fusion: 0x2F [0x31] a 0x1f8 / 0x1f9
            _descomp.poner_f(self, m.get('k'), m.get('casilla'))
        elif a == 'sacar_f':
            _descomp.sacar_f(self, m.get('casilla'))
        elif a == 'fundir':                          # 0x16 [0x32]
            _descomp.fundir(self)
        else:
            self.mandar(_descomp.vista(self.c, self.p))
            self.mandar(_descomp.vista_f(self.c, self.p))

    def c_recast_conf(self, m):
        """c2s 'recast_conf': {k: martillo, destino} -> la ventana 57600 con los rangos (modo de cursor 28)."""
        _verdes.pedir_recast(self, m.get('k'), m.get('destino'))

    def c_recast(self, m):
        """c2s 'recast': OK de 57600 (C->S 0x2E)."""
        _verdes.recast(self, m.get('k'), m.get('destino'))

    def c_verde_lista(self, m):
        """c2s 'verde_lista': {k, destino} -> la ventana 57650 (使用公式 22, modo 32)."""
        _verdes.pedir_quitar(self, m.get('k'), m.get('destino'))

    def c_verde_quitar(self, m):
        """c2s 'verde_quitar': {k, destino, i} (C->S 0x2F [58][tipo*1000+slot])."""
        _verdes.quitar(self, m.get('k'), m.get('destino'), m.get('i'))

    def c_qa(self, m):
        """c2s 'qa' (C->S 0x2F [85] / [86]): {accion: unirse | responder {qid, b} | funcion {f} | salir | premios |
        sumar | cobrar {cual}}."""
        a = m.get('accion')
        if a == 'unirse':
            _preg.unirse(self)
        elif a == 'responder':
            _preg.responder(self, m.get('qid'), m.get('b'))
        elif a == 'funcion':
            _preg.funcion(self, m.get('f'))
        elif a == 'salir':
            _preg.salir(self)
        elif a == 'premios':
            _preg.premios(self)
        elif a == 'sumar':
            _preg.sumar(self)
        elif a == 'cobrar':
            _preg.cobrar(self, m.get('cual'))

    def c_tf(self, m):
        """c2s 'tf' (C->S 0x2F [89]): {a: 0 inscribirse | 1 O | 2 X | 3 cambiar | 4 must-win | 5 Add points | 6 cobrar}."""
        a = int(m.get('a', -1))
        if a == 0:
            _preg.inscribirse(self)
        elif a in (1, 2, 3, 4):
            _preg.tf_responder(self, a)
        elif a == 5:
            _preg.tf_sumar(self)
        elif a == 6:
            _preg.tf_cobrar(self)

    def c_puesto(self, m):
        """c2s 'puesto': {accion: estado | venta {k, cant, precio} | compra {k, cant, precio} | quitar {lista, i} |
        mensaje {texto} | abrir (C->S 0x22) | cerrar (0x23) | ver {id} (0x24) | comprar {id, filas} (0x25) |
        vender {id, filas} (0x26) | dejar}."""
        a = m.get('accion')
        if a == 'venta':
            _puesto.poner_venta(self, m.get('k'), m.get('cant'), m.get('precio'))
        elif a == 'compra':
            _puesto.poner_compra(self, m.get('k'), m.get('cant'), m.get('precio'))
        elif a == 'quitar':
            _puesto.quitar(self, m.get('lista'), m.get('i'))
        elif a == 'mensaje':
            _puesto.mensaje(self, m.get('texto'))
        elif a == 'abrir':
            _puesto.abrir(self)
        elif a == 'cerrar':
            _puesto.cerrar(self)
        elif a == 'ver':
            _puesto.ver(self, m.get('id'))
        elif a == 'comprar':
            _puesto.comprar(self, m.get('id'), m.get('filas'))
        elif a == 'vender':
            _puesto.vender(self, m.get('id'), m.get('filas'))
        elif a == 'dejar':
            _puesto.dejar_de_ver(self)
        else:
            self.mandar(_puesto.vista(self))

    def c_estrellas(self, m):
        """c2s 'estrellas': {b} = C->S 0x16 [109][b]; {mover: [accion, a, b]} = 0x14D; {canje: [grupo, indice]} = 0x14E;
        {cat: 1} el catalogo (lo que el cliente original lee de star_client.xml); sin nada, el estado."""
        if m.get('cat'):
            self.mandar({'t': 'estrellas_cat', **_estrellas.catalogo(self.c)})
        if m.get('b') is not None:
            _estrellas.comando(self, m.get('b'))
        elif isinstance(m.get('mover'), list) and len(m['mover']) == 3:
            _estrellas.mover(self, *m['mover'])
        elif isinstance(m.get('canje'), list) and len(m['canje']) == 2:
            _estrellas.canje_pedir(self, *m['canje'])
        else:
            self.mandar(_estrellas.vista(self))

    def c_jefes(self, m):
        """c2s 'jefes': el catalogo del libro de BOSS (lo que el cliente original lee de monster.xml y drop.xml)."""
        self.mandar({'t': 'jefes_catalogo', 'lista': _jefes.catalogo(self.c),
                     'textos': {i: self.c.texto(i, 'string') for i in (2443, 2455, 2505, 2963, 2964)}})
        self.mandar(_jefes.vista(self.p))

    def c_emote(self, m):
        """c2s 'emote': {e} (C->S 22 sub 1)."""
        ahora = time.time()
        if ahora - getattr(self, '_ult_emote', 0) < 0.5:     # (h) el cliente no limita; freno anti-spam
            return
        self._ult_emote = ahora
        _emotes.usar(self, int(m.get('e', -1)))

    def c_emote_barra(self, m):
        """c2s 'emote_barra': {k, e} (C->S 22 sub 6; e = -1 borra)."""
        if _emotes.poner(self.p, m.get('k', -1), m.get('e', -1)):
            self.mandar(_emotes.vista(self.c, self.p))

    def c_banco(self, m):
        """c2s 'banco': {accion: guardar k [a] | sacar b [a] | mover de a [n] | tirar b | oro n (+ guarda, - saca) |
        cerrar}. Solo con el deposito abierto por el NPC."""
        a = m.get('accion')
        if a == 'cerrar':
            self.banco_abierto = False
            self.banco_modo = None
            _almacen.soltar(self)
            return
        if not getattr(self, 'banco_abierto', False):
            return
        num = lambda k: None if m.get(k) is None else int(m.get(k))
        if a == 'pestana':                              # Private warehouse (684) / Guild Warehouse (685)
            if m.get('gremio'):
                ok, msg = _almacen.tomar(self)
                if not ok:
                    return self.aviso(msg, 'malo')
                self.banco_modo = 'gremio'
                return self.mandar(_almacen.vista(self))
            self.banco_modo = None
            _almacen.soltar(self)
            return self.mandar(dict(_banco.vista(self.c, self.p), pestanas=_almacen.disponible(self)[0]))
        if getattr(self, 'banco_modo', None) == 'gremio':
            if not _almacen.disponible(self)[0]:
                return
            try:
                ok, msg = _almacen.operar(self, a, num)
            except (TypeError, ValueError):
                return
            if msg:
                self.aviso(msg, 'malo')
            if ok:
                self.guardar()
                self.mandar(_almacen.vista(self))
                self.mandar(_items.vista(self.c, self.p))
                self.j.yo()
            return
        try:
            if a == 'guardar' and num('k') is not None and 0 <= num('k') < len(self.p['bolsa']) \
                    and _mascotas.en_uso(self, self.p['bolsa'][num('k')]):
                ok, msg = False, self.c.s(618)
            elif a == 'guardar':
                ok, msg = _banco.guardar(self.c, self.p, num('k'), num('a'))
            elif a == 'sacar':
                ok, msg = _banco.sacar(self.c, self.p, num('b'), num('a'))
            elif a == 'mover':
                ok, msg = _banco.mover(self.c, self.p, num('de'), num('a'), num('n'))
            elif a == 'tirar':
                ok, msg = _banco.tirar(self.p, num('b')), ''
            elif a == 'oro':
                ok, msg = _banco.oro(self.p, num('n') or 0), ''
            else:
                return
        except (TypeError, ValueError):
            return
        if msg:
            self.aviso(msg, 'malo')
        if ok:
            self.guardar()
            self.mandar(dict(_banco.vista(self.c, self.p), pestanas=_almacen.disponible(self)[0]))
            self.mandar(_items.vista(self.c, self.p))
            self.j.yo()

    # ---------------------------------------------------------------- etapas
    def c_etapa_salir(self, m):
        """Castle (ventana 32000, CloseMapPlayerScoreWnd -> netcommand 54): a la entrada,
        副本入口 + 副本入口tag de stage.xml."""
        et = self.j.mapa.etapa
        if not et:
            return
        d = et.d
        return self.viajar(_etapas._n(d.get('副本入口')) or self.c.regla('mapa_revivir'), _etapas._n(d.get('副本入口tag')))

    def c_etapa_siguiente(self, m):
        """Next (GoNextStage / OnNextStageConfigOK): a la etapa de 下一關1."""
        et = self.j.mapa.etapa
        if not et or et.fin is None:
            return
        sig = _etapas._n(et.d.get('下一關1'))
        if not sig or not self.c.mapa(sig):
            return self.aviso('There is no next level.', 'malo')
        x, y = _etapas.entrada(self.c, sig)
        self.mandar({'t': 'dialogo_fin'})
        self.entrar_mapa(sig, x, y, dificultad=et.dif)        # Next sigue en la misma dificultad

    def comando(self, t):
        partes = t[1:].split()
        if not partes:
            return
        cmd, args = partes[0].lower(), partes[1:]
        if cmd in ('quien', 'who'):
            nombres = [j.nombre for j in self.mundo.jugadores()]
            return self.aviso(f"Online ({len(nombres)}): " + ', '.join(nombres), 'sistema')
        if cmd == 'pos':
            return self.aviso(f'Map {self.j.mapa.id} ({self.j.mapa.info.get("nombre")}) at {self.j.casilla()}', 'sistema')
        gm = self.mundo.partidas.es_gm(self.usuario) or self.mundo.debug
        if not gm:
            return self.aviso('Unknown command.', 'malo')
        if cmd == 'ir' and args:
            mid = int(args[0])
            x = int(args[1]) if len(args) > 2 else None
            y = int(args[2]) if len(args) > 2 else None
            if self.c.mapa(mid):
                self.entrar_mapa(mid, x, y, llave=False)
        elif cmd == 'dota':                          # /dota tiempo N | oro N | exp N | fin [1|2]
            _dota.gm(self, args)
        elif cmd == 'nivel' and args:
            antes = self.p['nivel']
            self.p['nivel'] = max(1, min(self.c.regla('nivel_max'), int(args[0])))
            if self.p['nivel'] > antes:
                _hab.al_subir_nivel(self.c, self.p, self.p['nivel'] - antes)
            self.p['exp'] = self.c.exp_nivel(self.p['nivel'])
            self.j.recalcular()
            self.p['hp'], self.p['mp'] = self.j.d['hp_max'], self.j.d['mp_max']
            self.habilidad_cambio()
            _logros.revisar(self, [_logros.NIVEL])
        elif cmd == 'ref' and len(args) >= 2:          # /ref k n: el +N del objeto de la casilla k (pruebas)
            k = int(args[0])
            if 0 <= k < len(self.p['bolsa']) and self.p['bolsa'][k]:
                self.p['bolsa'][k]['ref'] = max(0, min(30, int(args[1])))
                self.mandar(_items.vista(self.c, self.p))
        elif cmd in ('matar_todo', 'matar_elfo'):   # pruebas: mata los monstruos del mapa (o el elfo del Guardian)
            for e in list(self.j.mapa.ents.values()):
                if getattr(e, 'tipo', '') != 'monstruo' or e.muerto or getattr(e, 'bandera', False):
                    continue
                elfo = getattr(e, 'guardia_elfo', False)
                if cmd == 'matar_elfo' and elfo:
                    e.hp = 0
                    e.morir(None)
                elif cmd == 'matar_todo' and not elfo and not e.inmovil:
                    e.hp = 0
                    e.morir(self.j)
        elif cmd == 'matar' and args:                # (pruebas) /matar id: mata a ese monstruo como si lo derribara el GM
            e = self.j.mapa.ents.get(int(args[0]))
            if isinstance(e, Monstruo) and not e.muerto:
                e.recibir(self.j, e.hp)
        elif cmd == 'campo' and args:                # /campo mapa inscripcion|combate|fin [minutos]: fuerza la fase (pruebas)
            cp = _campo.de(self.mundo, int(args[0]))
            fase = args[1] if len(args) > 1 else 'combate'
            mins = float(args[2]) if len(args) > 2 else (5 if fase == 'inscripcion' else 60)
            cp.forzado = True
            _campo.pasar(cp, None if fase == 'fin' else fase, minutos=mins)
            self.aviso(f'Battlefield {cp.id}: {cp.fase}', 'sistema')
        elif cmd == 'gnivel' and args:               # /gnivel n [sp]: el nivel (y los SP) del gremio (para probar)
            g = _gremio.de(self)
            if g:
                g['nivel'] = max(1, min(_gremio.NIVEL_MAX, int(args[0])))
                if len(args) > 1:
                    g['sp'] = int(args[1])
                _gremio._mundo_gremios(self).guardar(g)
                _gremio.refrescar(self, g, False)
        elif cmd == 'tienda' and args:               # /tienda id: abre esa tienda de NPC (para probar)
            if not self.abrir_tienda(None, int(args[0])):
                self.aviso('No such shop.', 'malo')
        elif cmd == 'item' and args:
            _items.agregar(self.c, self.p, int(args[0]), int(args[1]) if len(args) > 1 else 1)
            self.mandar(_items.vista(self.c, self.p))
        elif cmd == 'ref' and len(args) >= 2:       # (pruebas) /ref k n: el +N del objeto de la casilla k de la bolsa
            x = self.p['bolsa'][int(args[0])] if 0 <= int(args[0]) < len(self.p['bolsa']) else None
            if x:
                x['ref'] = max(0, min(10, int(args[1])))
                self.mandar(_items.vista(self.c, self.p))
        elif cmd == 'hp' and args:                  # /hp n: la vida a n (para probar pociones)
            self.p['hp'] = max(1, min(self.j.d['hp_max'], int(args[0])))
            if len(args) > 1:
                self.p['mp'] = max(0, min(self.j.d['mp_max'], int(args[1])))
            self.j.yo()
        elif cmd == 'territorio' and args:          # (pruebas) /territorio liquidar | /territorio puntos mapa n
            import territorios as _terr
            if args[0] == 'liquidar':
                self.aviso(f'Territories settled: {_terr.liquidar(self.mundo)}', 'sistema')
            elif args[0] == 'puntos' and len(args) >= 3 and _gremio.de(self):
                ts = _terr.de_mundo(self.mundo)
                x = ts.de(int(args[1]))
                gid = _gremio.de(self)['id']
                x['puntos'][gid] = x['puntos'].get(gid, 0) + int(args[2])
                ts.guardar(int(args[1]))
            _terr.mandar(self)
        elif cmd == 'dano' and args:                 # (pruebas) /dano n: recibe n de dano sin atacante (escudos, 死亡觸發)
            self.j.recibir(None, max(0, int(args[0])))
        elif cmd == 'buff' and args:                 # (pruebas) /buff hz: se pone ese buff
            d = self.c.hechizo_datos(int(args[0]))
            if d:
                _hab.poner_buff(self.c, self.p, int(args[0]), d)
                self.j.recalcular()
                self.j.yo()
                self.j._mandar_buffs()
        elif cmd == 'morir':                         # para probar los objetos de revivir
            self.p['hp'] = 0
            self.j.morir()
        elif cmd == 'oro' and args:
            self.p['oro'] += int(args[0])
            self.j.yo()
        elif cmd == 'muerte' and args:              # cuenta muertes para las misiones sin pelear
            for _ in range(max(1, min(500, int(args[1]) if len(args) > 1 else 1))):
                self.contar_muerte(int(args[0]))
            self.mandar(_items.vista(self.c, self.p))
        elif cmd == 'clase' and args:
            self.cambiar_clase(int(args[0]))
            self.mandar({'t': 'ficha', **_pj.ficha(self.c, self.p, self.j.d)})
        elif cmd == 'hab' and args:                 # aprende el hechizo como si leyera su pergamino
            hecho, texto = _hab.aprender_libro(self.c, self.p, int(args[0]))
            self.aviso(texto or ('Learned.' if hecho else 'Nothing happens.'), 'sistema' if hecho else 'malo')
            self.habilidad_cambio()
        elif cmd == 'ag' and args:                  # Angel Gold de la cuenta (item mall)
            saldo = self.mundo.partidas.sumar_ag(self.usuario, int(args[0]))
            self.mandar(self._mall_saldos())
            self.aviso(self.c.s(3076, f'{int(args[0]):,}', defecto='Received %s Angel Gold.'), 'sistema')
        elif cmd == 'receta' and args:              # aprende una receta (pruebas)
            _fabricar.aprender(self, int(args[0]))
        elif cmd == 'logro' and args:               # da un logro (pruebas)
            _logros.dar(self, int(args[0]))
        elif cmd == 'canje' and args:               # abre el canje de un grupo sin el NPC (pruebas)
            self.acciones(None, [(80, [int(args[0])])])
        elif cmd == 'mexp' and args:                # EXP a las mascotas sacadas, como si la diera una muerte (pruebas)
            _mascotas.ganar_exp(self, int(args[0]))
        elif cmd == 'msac' and args:                # la saciedad de las sacadas (pruebas)
            for u in _mascotas.afuera(self):
                _, _, x = _mascotas.buscar(self.p, u)
                if x is not None:
                    x['m']['sac'] = int(args[0])
            _mascotas.mandar(self)
        elif cmd == 'mforma' and args:              # (pruebas) /mforma pid [nivel] [potencial]: la primera mascota de la mochila
            x = next((y for y in self.p['bolsa'] if y and _mascotas.es_mascota(self.c, y)), None)
            if x is not None:
                m = _mascotas.datos(self.c, x)
                m['pid'] = int(args[0])
                if len(args) > 1:
                    m['nivel'] = int(args[1])
                if len(args) > 2:
                    m['pot'] = int(args[2])
                self.mandar(_items.vista(self.c, self.p))
        elif cmd == 'mmatar':                       # mata a las sacadas (pruebas)
            for e in list(_mascotas.afuera(self).values()):
                if e is not None:
                    e.recibir(None, e.hp + 1)
        elif cmd == 'jefe' and args:                # cuenta muertes de un jefe (pruebas): /jefe id [n] [dificultad]
            for _ in range(max(1, min(1000, int(args[1]) if len(args) > 1 else 1))):
                _jefes.contar(self, int(args[0]), int(args[2]) if len(args) > 2 else 0)
        elif cmd == 'tf':                           # (pruebas) /tf [minutos]: abre la inscripcion del T/F ya; /tf ya: empieza
            if args and args[0] == 'ya':
                _preg.empezar_juego(self.mundo)
            else:
                _preg.empezar_inscripcion(self.mundo, minutos=float(args[0]) if args else 5)
        elif cmd == 'estrellas' and len(args) >= 2:  # (pruebas) /estrellas poder N | frag N | carta ID (al almacen)
            e = _estrellas.estado(self.p)
            if args[0] in ('poder', 'frag'):
                e[args[0]] += int(args[1])
            elif args[0] in ('carta', 'temp') and 0 in e['alm' if args[0] == 'carta' else 'temp']:
                v = e['alm' if args[0] == 'carta' else 'temp']
                v[v.index(0)] = int(args[1])
            self.mandar(_estrellas.vista(self))
        elif cmd == 'verdes' and args:              # (pruebas) /verdes k n [nivel]: tira n verdes al objeto de la casilla k
            bol = self.p['bolsa']
            k = int(args[0])
            if 0 <= k < len(bol) and bol[k]:
                nv = int(args[2]) if len(args) > 2 else int((self.c.item(bol[k]['item']) or {}).get('nivel') or 1)
                bol[k]['verdes'] = _verdes.tirar(self.c, bol[k]['item'], nv, int(args[1]) if len(args) > 1 else 1)
                self.mandar(_items.vista(self.c, self.p))
        elif cmd == 'evento' and len(args) >= 2:    # (pruebas) /evento id tipo: corre un evento del mapa (con su objeto si hay)
            o = next((x for x in self.j.mapa.objetos_ev if x.get('evento_orig', x.get('evento')) == int(args[0])), None)
            self.evento(int(args[0]), int(args[1]), o)
        elif cmd == 'accion' and args:              # corre una accion de guion (pruebas): /accion 77 / /accion 99 500
            self.acciones(None, [(int(args[0]), [int(x) for x in args[1:]])])
        elif cmd == 'banco':                        # abre el deposito sin el NPC (pruebas)
            self.acciones(None, [(22, [0])])
        elif cmd == 'vence':                        # lo que vence (bolsa, equipo, mall) vence en N s (pruebas)
            t = time.time() + (int(args[0]) if args else 1)
            for x in [*self.p['bolsa'], *(self.p.get('equipo') or {}).values(), *_mall.bolsa_mall(self.p)]:
                if x and x.get('vence'):
                    x['vence'] = int(t)
        elif cmd == 'bonus' and args:               # puntos de bonus del mall
            self.mundo.partidas.sumar_bonus(self.usuario, int(args[0]))
            self.mandar(self._mall_saldos())
        elif cmd == 'etapa':                        # el estado de la corrida: grupos vivos y barreras cerradas
            m = self.j.mapa
            grupos = sorted({(e.s.get('datos') or {}).get('grupo') for e in m.ents.values()
                             if isinstance(e, Monstruo) and not e.muerto and (e.s.get('datos') or {}).get('grupo')})
            self.aviso(f"{m.clave}: alive groups {[(g, m.vivos_grupo(g)) for g in grupos]}, closed barriers "
                       f"{sorted(m.barreras)}, run {'on' if m.etapa else 'none'}", 'sistema')
        elif cmd == 'grupo' and args:               # mata (como si fuera el jugador) a todo un grupo de generadores
            g = int(args[0])
            for e in [e for e in self.j.mapa.ents.values() if isinstance(e, Monstruo) and not e.muerto
                      and (e.s.get('datos') or {}).get('grupo') == g]:
                e.recibir(self.j, e.hp)
        elif cmd in ('monstruo', 'mob') and args:   # /monstruo id [cantidad] [distancia]: aparece al lado (no reaparece)
            m = self.c.monstruo(int(args[0]))
            if not m:
                return self.aviso('No such monster.', 'malo')
            mapa, n = self.j.mapa, max(1, min(20, int(args[1]) if len(args) > 1 else 1))
            d = int(args[2]) if len(args) > 2 else 4
            ids = []
            for _ in range(n):
                x, y = mapa.libre_cerca(int(self.j.x) + d, int(self.j.y), 3)
                mo = Monstruo(mapa, {'datos': {'suelto': True}, 'radio': 2, 'ref': m['id'], 'x': x, 'y': y}, m, x, y)
                mapa.poner(mo)
                ids.append(mo.id)
            self.aviso(f"{m['nombre']} x{n}: {ids}", 'sistema')
        elif cmd == 'etapas':                       # abre todas las etapas (el candado de 開啟副本開關 / 76)
            ab = self.p.setdefault('instancias', {})
            for r in self.c.q("select id from mapas"):
                if _etapas.es_etapa(self.c, r['id']):
                    ab[str(r['id'])] = 1
            self.aviso('All stages are open.', 'sistema')
        elif cmd == 'mapsel' and args:              # abre la ventana del mapa del mundo (mapselect.xml N)
            self.abrir_mapselect(int(args[0]))
        elif cmd == 'dif' and args:                 # la dificultad de la proxima corrida que se empiece con /ir
            self.dif_pend = max(0, min(2, int(args[0])))
            self.aviso(f'Next instance difficulty: {_etapas.nombre_dif(self.c, self.dif_pend)}.', 'sistema')
        elif cmd == 'vaciar':                       # mata (como el jugador) lo que alcanza caminando ('todo': todo el mapa)
            m = self.j.mapa
            todo = bool(args and args[0] == 'todo')
            self._vaciado = m
            for _ in range(15):     # al morir un grupo su barrera abre en el acto: sigue con la zona nueva
                al = None if todo else m.alcanzables(self.j.casilla())
                blancos = self._matables(m, al)
                for e in blancos:
                    e.recibir(self.j, e.hp)
                if not blancos or todo or self.j.mapa is not m:
                    break
        elif cmd == 'tocar':                        # (pruebas) lo que haria un jugador: tocar lo que tiene a mano
            self._tocar(args and args[0] == 'todo')
        elif cmd == 'regla' and len(args) >= 2:     # /regla monstruos_agresivos 0
            try:
                v = json.loads(' '.join(args[1:])) if args[1][:1] in '[{' else float(args[1]) if '.' in args[1] else int(args[1])
            except ValueError:
                v = args[1]
            self.c.reglas[args[0]] = v
            self.aviso(f'{args[0]} = {v}', 'sistema')
        elif cmd == 'vivos':                        # los monstruos vivos, donde estan y si se llega caminando
            m = self.j.mapa
            al = m.alcanzables(self.j.casilla())
            vs = [e for e in m.ents.values() if type(e) is Monstruo and not e.muerto]
            txt = '; '.join(f"{e.nombre}@{int(e.x)},{int(e.y)}{'' if (int(e.x), int(e.y)) in al else '(x)'}"
                            f" g{((e.s or {}).get('datos') or {}).get('grupo')}" for e in vs[:25])
            self.aviso(f'me {self.j.casilla()} reach {len(al)}: {txt}', 'sistema')
        elif cmd == 'limpiar':                      # saca los monstruos de /monstruo (y lo que llamaron)
            for e in [e for e in self.j.mapa.ents.values() if isinstance(e, Monstruo) and (e.s.get('datos') or {}).get('suelto')
                      and getattr(e, 'dueno', None) is None]:
                e.muerto = True
                self.j.mapa.quitar(e)
        elif cmd in ('sp', 'bp') and args:          # llena las lamparas / el medidor
            (self.j.sumar_sp if cmd == 'sp' else self.j.sumar_bp)(int(args[0]))


# Lo que trae un personaje nuevo (h): unas pociones rojas y azules de las mas
# bajas (Low Potency: 常駐法術 4501 = +150 HP) para que el primer combate se pueda.
KIT_INICIAL = [(1002, 10), (1012, 5)]
# El arma con la que arranca cada clase (h): la de nivel 1 mas barata de
# item.xml que la clase puede usar (Ax, Short Bow, Staff, Hammer, Fist Blade) y,
# para el Spellsword, la Magic Crystal Sword ("the only weapon is a magic
# crystal sword", class.xml).
# EVENT_ACT_* que abren ventanas de sistemas que REMAO todavia no tiene (docs/SISTEMAS.md)
SIN_SISTEMA = {18: 'Crafting',
               107: 'The message board', 122: 'Equipment sacrifice',
               126: 'Clothes decomposition', 131: 'Reinforcement inheritance',
               }
ARMA_INICIAL = {1: [5], 2: [12], 3: [8], 4: [6], 13: [9871], 16: [3]}
# La ropa de principiante: Plain Uniform (17) y Cloth Shoes (18), nivel 1 y sin
# clase. Los otros dos de la serie (16 Round Hat, 19 Gloves) los da el premio
# de la mision 80 [Novice] Beginner Guide, por eso no van aca.
ROPA_INICIAL = [17, 18]
def _salidas(portales):
    """Los portales para el mapa del cliente: las casillas pegadas que llevan al mismo lugar son una sola salida
    (los del mundo propio ocupan varias casillas; se deja la del medio)."""
    grupos = []
    for p in portales:
        for g in grupos:
            if g[0]['destino'] == p['destino'] and any(abs(q['x'] - p['x']) <= 1 and abs(q['y'] - p['y']) <= 1 for q in g):
                g.append(p)
                break
        else:
            grupos.append([p])
    out = []
    for g in grupos:
        cx, cy = sum(q['x'] for q in g) / len(g), sum(q['y'] for q in g) / len(g)
        out.append(min(g, key=lambda q: (q['x'] - cx) ** 2 + (q['y'] - cy) ** 2))
    return out


def _nombres_monstruo(c, mid):
    """Los nombres con los que una mision puede nombrar al monstruo (承接 / el texto del paso): el que se ve (con la
    capa de textos), el de content.db y el original en chino de la capa AL2 TW (datos._zh)."""
    def f():
        out = set()
        m = c.monstruo(mid)
        if m and m.get('nombre'):
            out.add(m['nombre'])
        r = c.q1('select nombre, datos from monstruos where id=?', (int(mid),))
        if r:
            if r['nombre']:
                out.add(r['nombre'])
            try:
                zh = (json.loads(r['datos'] or '{}').get('_zh') or {}).get('name')
            except ValueError:
                zh = None
            if zh:
                out.add(zh)
        return tuple(out)
    return c._c(('mon_nombres', int(mid)), f)


# lo del personaje que no vale siendo heroe del DotA (65231: "only DotA items can be used in DotA")
SIN_DOTA = {'lanzar': 'In DotA you can only use your hero\'s skills.', 'usar': 'Only DotA items can be used in DotA.',
            'equipar': 'You cannot change equipment during a DotA match.', 'equipo_invitar': 'Teams are not available on the DotA map.',
            'comercio_invitar': 'Trading is not available during a DotA match.', 'mascota_sacar': 'Pets cannot join a DotA match.',
            'puesto': 'Stalls are not available during a DotA match.', 'robot': 'Angel Baby is not available in DotA.'}
JUEGO = {'dota', 'mover', 'parar', 'sentarse', 'atacar', 'revivir', 'hablar', 'dialogo', 'mapselect', 'equipar',
         'desequipar', 'usar', 'tirar', 'mover_item', 'comprar', 'vender', 'chat', 'habilidades', 'subir_hab',
         'barra', 'lanzar', 'misterio', 'gasolinera', 'etapa_salir', 'etapa_siguiente', 'mall',
         'mall_comprar', 'mall_regalar', 'mall_sacar', 'mall_fav', 'mall_probar', 'mall_contenido', 'renombrar', 'item_info', 'instancia', 'equipo', 'equipo_invitar', 'equipo_responder', 'equipo_salir',
         'equipo_echar', 'equipo_lider', 'equipo_disolver', 'equipo_modo', 'equipo_ajustes', 'reiniciar_copias',
         'reclutar', 'reclutar_pedir', 'reclutar_responder', 'comercio_invitar', 'comercio_responder', 'comercio', 'banco', 'canje', 'amigos', 'amigo_invitar', 'amigo_responder', 'amigo_borrar',
         'amigo_estado', 'negra', 'correo', 'fabricar', 'recolectar', 'logros', 'logro_titulo', 'emote', 'emote_barra', 'oro', 'gremio', 'gremio_crear', 'gremio_invitar',
         'gremio_donar', 'gremio_skill', 'gremio_presi', 'gremio_bajar', 'gremio_logo', 'gremio_mist', 'territorios', 'asedio', 'runas', 'pase', 'mascota_sacar', 'mascota', 'mascota_nombre',
         'mascota_modo_exp', 'mascota_alimentar', 'mascota_revivir', 'jefes', 'refuerzo_tasa', 'refuerzo', 'gema_tasa', 'gema',
         'gema_lista', 'gema_quitar', 'descomp', 'recast_conf', 'recast',
         'verde_lista', 'verde_quitar', 'estrellas', 'puesto', 'qa', 'tf', 'conjunto', 'reparar', 'manteca_lista', 'manteca', 'evo_sec', 'robot_servicios', 'robot_npc', 'mender', 'grabar', 'herencia_ver', 'herencia', 'formacion', 'renacer', 'secreto', 'crianza', 'amor', 'buscar_npc'}


def _items_ruta_mapas(grafo, desde, hasta):
    """BFS por los portales: [(mapa siguiente, x, y de la salida en el mapa anterior), ...]; [] si es el mismo mapa,
    None si no se llega caminando."""
    if desde == hasta:
        return []
    from collections import deque
    prev = {desde: None}
    q = deque([desde])
    while q:
        a = q.popleft()
        for b, x, y in grafo.get(a, ()):
            if b in prev:
                continue
            prev[b] = (a, x, y)
            if b == hasta:
                out = []
                k = b
                while prev[k]:
                    a0, x0, y0 = prev[k]
                    out.append((k, x0, y0))
                    k = a0
                return out[::-1]
            q.append(b)
    return None
