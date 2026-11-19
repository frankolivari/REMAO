"""
Servidor web del cliente en navegador. Solo libreria estandar.

  GET  /                          el cliente (web/index.html y sus archivos)
  GET  /api/mapa/<stage>.json     datos del mapa (tamano, nombre, musica)
  GET  /api/mapa/<stage>/fondo.png
  GET  /api/mapa/<stage>/suelo.bin  pincel de cada casilla (u16 LE)
  GET  /api/pincel/<n>.png        textura de un pincel del suelo
  GET  /api/mapa/<stage>/objetos.json   arboles, casas, estatuas... [seq, x, y, plano]
  GET  /api/objeto/<seq>.png | .json    grafico de un objeto y su ancla
  GET  /api/sprite/<id>/<accion>.json | .png   hoja de animacion y sus cuadros
  GET  /api/musica/<NN>.ogg       musica del cliente
  WS   /ws                        el juego (ver gateway.py)

Escucha en 127.0.0.1 por defecto: los graficos salen del cliente instalado en
esta maquina y no se publican. AO_WEB_HOST=0.0.0.0 para abrirlo en la red local.
"""
import asyncio
import base64
import hashlib
import json
import logging
import mimetypes
import os
import pathlib
import re
import struct
import urllib.parse

import assets
from gateway import Pasarela

log = logging.getLogger('web')
RAIZ = pathlib.Path(__file__).resolve().parent.parent
WEB = RAIZ / 'web'
GUID = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11'


class ServidorWeb:
    def __init__(self, juego, host='127.0.0.1', puerto=8080):
        self.juego, self.host, self.puerto = juego, host, puerto

    async def correr(self):
        srv = await asyncio.start_server(self._atender, self.host, self.puerto)
        log.info(f'cliente WEB en http://{self.host}:{self.puerto}/')
        # el indice de los paks tarda un momento la primera vez: se arma ya
        await asyncio.get_running_loop().run_in_executor(None, assets.precalentar)
        async with srv:
            await srv.serve_forever()

    # ------------------------------------------------------------- HTTP
    async def _atender(self, r, w):
        try:
            linea = await r.readline()
            if not linea:
                return w.close()
            metodo, ruta, _ = linea.decode('latin1').split(' ', 2)
            cab = {}
            while True:
                l = await r.readline()
                if l in (b'\r\n', b'\n', b''):
                    break
                k, _, v = l.decode('latin1').partition(':')
                cab[k.strip().lower()] = v.strip()
            try:
                w.cabeceras = cab          # para saber si vino por un proxy (CMS solo local)
            except AttributeError:
                pass
            ruta, _, consulta = ruta.partition('?')
            ruta = urllib.parse.unquote(ruta)
            self._consulta = urllib.parse.parse_qs(consulta)
            if ruta == '/ws' and cab.get('upgrade', '').lower() == 'websocket':
                return await self._websocket(r, w, cab)
            if metodo != 'GET':
                return await self._resp(w, 405, b'metodo no permitido')
            await self._get(w, ruta, self._consulta)
        except (ConnectionResetError, asyncio.IncompleteReadError, BrokenPipeError):
            pass
        except Exception:
            log.exception('web: error atendiendo')
            try:
                await self._resp(w, 500, b'error interno')
            except Exception:
                pass

    async def _resp(self, w, codigo, cuerpo: bytes, tipo='text/plain; charset=utf-8', cache=False):
        estado = {200: 'OK', 404: 'Not Found', 405: 'Method Not Allowed', 500: 'Internal Server Error'}.get(codigo, 'OK')
        cab = (f'HTTP/1.1 {codigo} {estado}\r\nContent-Type: {tipo}\r\nContent-Length: {len(cuerpo)}\r\n'
               f'Cache-Control: {"max-age=86400" if cache else "no-cache"}\r\nConnection: close\r\n\r\n')
        w.write(cab.encode() + cuerpo)
        await w.drain()
        w.close()

    async def _get(self, w, ruta, consulta=None):
        consulta = consulta or {}
        loop = asyncio.get_running_loop()
        m = re.fullmatch(r'/api/mapa/(\d+)\.json', ruta)
        if m:
            d = await loop.run_in_executor(None, assets.info_mapa, int(m.group(1)))
            return await self._resp(w, 200, json.dumps(d).encode(), 'application/json')
        m = re.fullmatch(r'/api/mapa/(\d+)/fondo\.png', ruta)
        if m:
            try:
                png, _ = await loop.run_in_executor(None, assets.fondo_mapa, int(m.group(1)))
                return await self._resp(w, 200, png, 'image/png', cache=True)
            except KeyError:
                return await self._resp(w, 404, b'sin fondo')
        m = re.fullmatch(r'/api/icono_skill/(\d+)\.png', ruta)
        if m:
            try:
                png, _ = await loop.run_in_executor(None, assets.icono_skill_png, int(m.group(1)))
                return await self._resp(w, 200, png, 'image/png', cache=True)
            except KeyError:
                return await self._resp(w, 404, b'sin icono')
        # cursores (shape/cursor/c01_1...) y numeros (shape/font/w016_01...) del cliente
        m = re.fullmatch(r'/api/(cursor|font|emot)/([a-z0-9_]+)\.(png|json)', ruta)
        if m:
            try:
                png, meta = await loop.run_in_executor(None, assets.imagen_shp, f'shape/{m.group(1)}/{m.group(2)}.shp')
            except (KeyError, ValueError, FileNotFoundError):
                return await self._resp(w, 404, b'no existe')
            if m.group(3) == 'png':
                return await self._resp(w, 200, png, 'image/png', cache=True)
            return await self._resp(w, 200, json.dumps(meta).encode(), 'application/json', cache=True)
        m = re.fullmatch(r'/api/icono/(\d+)\.png', ruta)
        if m:
            try:
                png, _ = await loop.run_in_executor(None, assets.icono_png, int(m.group(1)))
                return await self._resp(w, 200, png, 'image/png', cache=True)
            except KeyError:
                return await self._resp(w, 404, b'sin icono')
        if ruta == '/api/ui.json':
            d = await loop.run_in_executor(None, assets.ui)
            return await self._resp(w, 200, json.dumps(d, ensure_ascii=False).encode(), 'application/json', cache=True)
        m = re.fullmatch(r'/api/ui/icono/(\d+)/(normal|focus|down|disable)\.(png|json)', ruta)
        if m:
            try:
                png, meta = await loop.run_in_executor(None, assets.ui_icono, int(m.group(1)), m.group(2))
            except KeyError:
                return await self._resp(w, 404, b'sin icono')
            if m.group(3) == 'png':
                return await self._resp(w, 200, png, 'image/png', cache=True)
            return await self._resp(w, 200, json.dumps(meta).encode(), 'application/json', cache=True)
        if ruta == '/api/chardef.json':
            d = await loop.run_in_executor(None, assets.chardef)
            return await self._resp(w, 200, json.dumps(d).encode(), 'application/json')
        if ruta == '/api/apariencia.json':
            # vista previa de la ventana de creacion
            q = {k: v[0] for k, v in consulta.items()}
            items = [int(x) for x in q.get('items', '26').split(',') if x.isdigit()]
            kw = {k: int(q[k]) for k in ('pelo', 'color_pelo', 'piel') if q.get(k, '').isdigit()}
            d = await loop.run_in_executor(None, lambda: assets.apariencia(items, q.get('genero', 'b'), **kw))
            return await self._resp(w, 200, json.dumps(d).encode(), 'application/json')
        if ruta == '/api/habilidades.json':
            d = await loop.run_in_executor(None, assets.habilidades)
            return await self._resp(w, 200, json.dumps(d, ensure_ascii=False).encode(), 'application/json')
        m = re.fullmatch(r'/api/mapa/(\d+)/suelo\.bin', ruta)
        if m:
            try:
                d = await loop.run_in_executor(None, assets.suelo_mapa, int(m.group(1)))
                return await self._resp(w, 200, d, 'application/octet-stream', cache=True)
            except KeyError:
                return await self._resp(w, 404, b'sin mapa')
        m = re.fullmatch(r'/api/pincel/mascaras\.(png|json)', ruta)
        if m:
            try:
                png, meta = await loop.run_in_executor(None, assets.mascaras_png)
            except (KeyError, OSError, ValueError):
                return await self._resp(w, 404, b'sin mascaras')
            if m.group(1) == 'png':
                return await self._resp(w, 200, png, 'image/png', cache=True)
            return await self._resp(w, 200, json.dumps(meta).encode(), 'application/json', cache=True)
        m = re.fullmatch(r'/api/mapa/(\d+)/objetos\.json', ruta)
        if m:
            d = await loop.run_in_executor(None, assets.objetos_mapa, int(m.group(1)))
            # sin cache del navegador: cambia con cada arreglo de orden (r26 no llegaba)
            return await self._resp(w, 200, json.dumps(d).encode(), 'application/json')
        m = re.fullmatch(r'/api/objeto/(\d+)\.(png|json)', ruta)
        if m:
            try:
                png, meta = await loop.run_in_executor(None, assets.objeto_png, int(m.group(1)))
            except (KeyError, ValueError):
                return await self._resp(w, 404, b'sin objeto')
            if m.group(2) == 'png':
                return await self._resp(w, 200, png, 'image/png', cache=True)
            return await self._resp(w, 200, json.dumps(meta).encode(), 'application/json', cache=True)
        m = re.fullmatch(r'/api/mapa/(\d+)/paso\.bin', ruta)
        if m:
            try:
                d = await loop.run_in_executor(None, assets.banderas_mapa, int(m.group(1)))
                return await self._resp(w, 200, d, 'application/octet-stream', cache=True)
            except KeyError:
                return await self._resp(w, 404, b'sin mapa')
        m = re.fullmatch(r'/api/pincel/(\d+)\.png', ruta)
        if m:
            try:
                png, _ = await loop.run_in_executor(None, assets.pincel_png, int(m.group(1)))
                return await self._resp(w, 200, png, 'image/png', cache=True)
            except KeyError:
                return await self._resp(w, 404, b'sin pincel')
        m = re.fullmatch(r'/api/sprite/(\d+)/([a-z0-9]+)\.(png|json)', ruta)
        if m:
            # ?t=p1,p2,p3;p1,p2,p3  tintes en lugar de los del .obd ("-" = ninguno)
            # r41: un 4o campo 'm' tine la capa Mask (la paleta 0..N-1) en vez de la Base
            tintes = None
            if 't' in consulta:
                crudo = consulta['t'][0]
                try:
                    tintes = [] if crudo == '-' else [
                        tuple(int(x, 0) for x in t.split(',')[:3]) + (('mascara',) if t.split(',')[3:4] == ['m'] else ())
                        for t in crudo.split(';') if t]
                except ValueError:
                    tintes = None
            try:
                png, meta = await loop.run_in_executor(None, assets.hoja_sprite, int(m.group(1)), m.group(2), tintes)
            except KeyError:
                return await self._resp(w, 404, b'sprite inexistente')
            if m.group(3) == 'png':
                return await self._resp(w, 200, png, 'image/png', cache=True)
            return await self._resp(w, 200, json.dumps(meta).encode(), 'application/json', cache=True)
        m = re.fullmatch(r'/api/musica/([0-9a-z_]+)\.ogg', ruta)
        if m and assets.existe(f'music/{m.group(1)}.ogg'):
            d = await loop.run_in_executor(None, assets.leer, f'music/{m.group(1)}.ogg')
            return await self._resp(w, 200, d, 'audio/ogg', cache=True)
        # estaticos
        if ruta in ('', '/'):
            ruta = '/index.html'
        f = (WEB / ruta.lstrip('/')).resolve()
        if WEB.resolve() in f.parents and f.is_file():
            tipo = mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
            if tipo.startswith('text/') or tipo in ('application/javascript',):
                tipo += '; charset=utf-8'
            return await self._resp(w, 200, f.read_bytes(), tipo)
        await self._resp(w, 404, b'no encontrado')

    # ------------------------------------------------------------- WebSocket
    async def _websocket(self, r, w, cab):
        clave = cab.get('sec-websocket-key', '')
        acepta = base64.b64encode(hashlib.sha1((clave + GUID).encode()).digest()).decode()
        w.write(('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                 f'Sec-WebSocket-Accept: {acepta}\r\n\r\n').encode())
        await w.drain()
        cola = asyncio.Queue()

        def mandar(obj):
            cola.put_nowait(json.dumps(obj, ensure_ascii=False))

        async def emisor():
            while True:
                txt = await cola.get()
                if txt is None:
                    break
                # se juntan los que esten esperando en un solo frame (array)
                lote = [txt]
                while not cola.empty() and len(lote) < 200:
                    x = cola.get_nowait()
                    if x is None:
                        cola.put_nowait(None); break
                    lote.append(x)
                datos = ('[' + ','.join(lote) + ']').encode()
                w.write(_frame_ws(datos, 0x1))
                await w.drain()

        pas = Pasarela(self.juego, mandar)
        tarea_em = asyncio.create_task(emisor())
        log.info(f'web: navegador conectado ({pas.addr[0]})')
        try:
            while True:
                op, datos = await _leer_frame_ws(r)
                if op == 0x8:
                    break
                if op == 0x9:
                    w.write(_frame_ws(datos, 0xA)); continue
                if op == 0x1:
                    try:
                        await pas.comando(json.loads(datos.decode('utf-8')))
                    except Exception:
                        log.exception('web: comando con error')
        except (asyncio.IncompleteReadError, ConnectionResetError):
            pass
        finally:
            pas.cerrar()
            cola.put_nowait(None)
            await asyncio.sleep(0)
            tarea_em.cancel()
            log.info(f'web: navegador desconectado ({pas.addr[0]})')
            try:
                w.close()
            except Exception:
                pass


def _frame_ws(datos: bytes, op: int) -> bytes:
    n = len(datos)
    if n < 126:
        cab = struct.pack('!BB', 0x80 | op, n)
    elif n < 65536:
        cab = struct.pack('!BBH', 0x80 | op, 126, n)
    else:
        cab = struct.pack('!BBQ', 0x80 | op, 127, n)
    return cab + datos


async def _leer_frame_ws(r):
    """Devuelve (opcode, datos) de un mensaje completo (junta fragmentos)."""
    partes, op0 = [], None
    while True:
        b0, b1 = await r.readexactly(2)
        fin, op = b0 & 0x80, b0 & 0x0F
        n = b1 & 0x7F
        if n == 126:
            n = struct.unpack('!H', await r.readexactly(2))[0]
        elif n == 127:
            n = struct.unpack('!Q', await r.readexactly(8))[0]
        if n > 1 << 20:
            raise ConnectionResetError('frame demasiado grande')
        mascara = await r.readexactly(4) if b1 & 0x80 else b'\0\0\0\0'
        d = bytearray(await r.readexactly(n))
        for i in range(n):
            d[i] ^= mascara[i & 3]
        if op >= 0x8:                        # control: no se fragmenta
            return op, bytes(d)
        if op0 is None:
            op0 = op
        partes.append(bytes(d))
        if fin:
            return op0, b''.join(partes)
