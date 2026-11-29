"""MAO en el navegador: servidor HTTP + WebSocket (solo libreria estandar).

    python3 game/server/main.py                # http://127.0.0.1:8095
    python3 game/server/main.py --puerto 9000 --host 0.0.0.0

  GET /                      el cliente (game/web/)
  GET /api/...               graficos y datos del cliente de MAO (los decodifica
                             server/assets.py, del juego de AO, en modo 'mao')
  WS  /ws                    el juego: mensajes JSON {t: ...} (session.py)

Los graficos salen del cliente de MAO instalado en esta maquina (MAO_CLIENTE,
o ~/Downloads/MAO) y se guardan decodificados en web_cache/. No se publica
nada: por defecto escucha solo en 127.0.0.1.
"""
import argparse
import asyncio
import base64
import hashlib
import json
import time
import logging
import mimetypes
import os
import pathlib
import re
import struct
import sys
import urllib.parse

AQUI = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AQUI))
import mao  # noqa: E402  deja `assets` apuntado al cliente de MAO
import assets  # noqa: E402
import doll as _doll  # noqa: E402
import fx as _fx  # noqa: E402  los efectos de magic.so / effect.so (server/fx.py, de AO)
from content import Contenido  # noqa: E402
from saves import Partidas, DATOS  # noqa: E402
from session import Sesion  # noqa: E402
from world import Mundo  # noqa: E402
from cms import CMS  # noqa: E402
import rutas_web  # noqa: E402

log = logging.getLogger('web')
WEB = AQUI.parent / 'web'
GUID = '258EAFA5-E914-47DA-95CA-C5AB0DC85B11'
CABECERAS_MAX = 64
CUERPO_MAX = 2 << 20
PAGINAS = {'/': '/site/index.html', '/news': '/site/news.html', '/rankings': '/site/rankings.html',
           '/database': '/site/database.html', '/account': '/site/account.html', '/play': '/index.html',
           '/cms': '/cms/index.html'}


class Servidor:
    def __init__(self, mundo, host='127.0.0.1', puerto=8095):
        self.mundo, self.host, self.puerto = mundo, host, puerto
        self._emotes = None

    async def correr(self):
        srv = await asyncio.start_server(self._atender, self.host, self.puerto)
        log.info('REMAO is running: open http://%s:%s/ in your browser (close this window to stop it)', self.host, self.puerto)
        async with srv:
            await srv.serve_forever()

    # ------------------------------------------------------------- HTTP
    async def _atender(self, r, w):
        try:
            linea = await asyncio.wait_for(r.readline(), 30)
            if not linea:
                return w.close()
            metodo, ruta, _ = linea.decode('latin1').split(' ', 2)
            cab = {}
            for _ in range(CABECERAS_MAX):
                l = await r.readline()
                if l in (b'\r\n', b'\n', b''):
                    break
                k, _, v = l.decode('latin1').partition(':')
                cab[k.strip().lower()] = v.strip()
            ruta, _, consulta = ruta.partition('?')
            ruta = urllib.parse.unquote(ruta)
            q = urllib.parse.parse_qs(consulta)
            if ruta == '/ws' and cab.get('upgrade', '').lower() == 'websocket':
                return await self._websocket(r, w, cab)
            if metodo not in ('GET', 'POST', 'HEAD'):
                return await self._resp(w, 405, b'metodo no permitido')
            cuerpo = b''
            n = int(cab.get('content-length') or 0)
            if n > CUERPO_MAX:
                return await self._resp(w, 413, b'demasiado grande')
            if n:
                cuerpo = await asyncio.wait_for(r.readexactly(n), 30)
            # el sitio, las cuentas y el CMS (rutas_web.py / cms.py)
            res = rutas_web.manejar(self.cms, metodo, ruta, q, cuerpo, cab)
            if res is not None:
                codigo, obj = res
                return await self._resp(w, codigo, json.dumps(obj, ensure_ascii=False).encode(), 'application/json')
            if metodo == 'POST':
                return await self._resp(w, 404, b'no encontrado')
            await self._get(w, ruta, q)
        except (ConnectionResetError, asyncio.IncompleteReadError, BrokenPipeError, asyncio.TimeoutError, ValueError):
            pass
        except Exception:
            log.exception('web: error atendiendo')
            try:
                await self._resp(w, 500, b'error interno')
            except Exception:
                pass

    async def _resp(self, w, codigo, cuerpo: bytes, tipo='text/plain; charset=utf-8', cache=False):
        estado = {200: 'OK', 400: 'Bad Request', 401: 'Unauthorized', 403: 'Forbidden', 404: 'Not Found',
                  405: 'Method Not Allowed', 413: 'Payload Too Large', 500: 'Internal Server Error'}.get(codigo, 'OK')
        cab = (f'HTTP/1.1 {codigo} {estado}\r\nContent-Type: {tipo}\r\nContent-Length: {len(cuerpo)}\r\n'
               f'Cache-Control: {"max-age=86400" if cache else "no-cache"}\r\nConnection: close\r\n\r\n')
        w.write(cab.encode() + cuerpo)
        await w.drain()
        w.close()

    async def _png_json(self, w, f, args, ext):
        loop = asyncio.get_running_loop()
        try:
            png, meta = await loop.run_in_executor(None, f, *args)
        except (KeyError, ValueError, FileNotFoundError, IndexError, OSError):
            return await self._resp(w, 404, b'no existe')
        if ext == 'png':
            return await self._resp(w, 200, png, 'image/png', cache=True)
        return await self._resp(w, 200, json.dumps(meta).encode(), 'application/json', cache=True)

    async def _json(self, w, d, cache=False):
        return await self._resp(w, 200, json.dumps(d, ensure_ascii=False).encode(), 'application/json', cache=cache)

    async def _get(self, w, ruta, q):
        loop = asyncio.get_running_loop()
        ex = lambda f, *a: loop.run_in_executor(None, f, *a)
        m = re.fullmatch(r'/api/mapa/(\d+)\.json', ruta)
        if m:
            try:
                return await self._json(w, await ex(assets.info_mapa, int(m.group(1))))
            except (KeyError, OSError):
                return await self._resp(w, 404, b'sin mapa')
        m = re.fullmatch(r'/api/gremio/logo/(\d+)\.png', ruta)
        if m:                                       # el logo propio de un gremio (gremio.subir_logo; logo 0)
            import gremio as _gremio
            datos = _gremio.logo_png(int(m.group(1)))
            return await (self._resp(w, 200, datos, 'image/png') if datos else self._resp(w, 404, b'sin logo'))
        m = re.fullmatch(r'/api/mapa/(\d+)/fondo\.png', ruta)
        if m:
            return await self._png_json(w, assets.fondo_mapa, (int(m.group(1)),), 'png')
        m = re.fullmatch(r'/api/mapa/(\d+)/(suelo|paso)\.bin', ruta)
        if m:
            f = assets.suelo_mapa if m.group(2) == 'suelo' else assets.banderas_mapa
            try:
                return await self._resp(w, 200, await ex(f, int(m.group(1))), 'application/octet-stream', cache=True)
            except (KeyError, OSError):
                return await self._resp(w, 404, b'sin mapa')
        m = re.fullmatch(r'/api/mapa/(\d+)/objetos\.json', ruta)
        if m:
            try:
                return await self._json(w, await ex(assets.objetos_mapa, int(m.group(1))))
            except (KeyError, OSError):
                return await self._resp(w, 404, b'sin mapa')
        m = re.fullmatch(r'/api/pincel/mascaras\.(png|json)', ruta)
        if m:
            return await self._png_json(w, assets.mascaras_png, (), m.group(1))
        m = re.fullmatch(r'/api/pincel/(\d+)\.png', ruta)
        if m:
            return await self._png_json(w, assets.pincel_png, (int(m.group(1)),), 'png')
        m = re.fullmatch(r'/api/objeto/(\d+)\.(png|json)', ruta)
        if m:
            return await self._png_json(w, assets.objeto_png, (int(m.group(1)),), m.group(2))
        m = re.fullmatch(r'/api/sprite/(\d+)/([a-z0-9_]+)\.(png|json)', ruta)
        if m:
            tintes = None
            if 't' in q:
                crudo = q['t'][0]
                try:
                    tintes = [] if crudo == '-' else [tuple(int(x, 0) for x in t.split(',')[:3]) for t in crudo.split(';') if t]
                except ValueError:
                    tintes = None
            return await self._png_json(w, assets.hoja_sprite, (int(m.group(1)), m.group(2), tintes), m.group(3))
        m = re.fullmatch(r'/api/sprite_acciones/(\d+)\.json', ruta)
        if m:
            return await self._json(w, sorted((assets.sprites().get(int(m.group(1))) or {}).keys()), cache=True)
        m = re.fullmatch(r'/api/icono/(\d+)\.png', ruta)
        if m:
            return await self._png_json(w, assets.icono_png, (int(m.group(1)),), 'png')
        m = re.fullmatch(r'/api/icono_skill/(\d+)\.png', ruta)
        if m:
            return await self._png_json(w, assets.icono_skill_png, (int(m.group(1)),), 'png')
        m = re.fullmatch(r'/api/(cursor|font|emot|face|wndbao|picwords|comm|combo|smap)/([a-z0-9_]+)\.(png|json)', ruta)
        if m:
            return await self._png_json(w, assets.imagen_shp, (f'shape/{m.group(1)}/{m.group(2)}.shp',), m.group(3))
        m = re.fullmatch(r'/api/emotphiz/(\d{3}_\d+)\.(png|json)', ruta)      # los emotes de Mao Gu (tarjetas)
        if m:
            return await self._png_json(w, assets.imagen_shp, (f'shape/emot/phiz/{m.group(1)}.shp',), m.group(2))
        m = re.fullmatch(r'/api/efecto/(\d+)\.(png|json)', ruta)
        if m:
            return await self._png_json(w, assets.efecto_png, (int(m.group(1)),), m.group(2))
        m = re.fullmatch(r'/api/musica/([0-9a-z_]+)\.ogg', ruta)
        if m and assets.existe(f'music/{m.group(1)}.ogg'):
            try:
                datos = await ex(assets.leer, f'music/{m.group(1)}.ogg')
            except FileNotFoundError:           # copia solo-cache, sin music.pak
                return await self._resp(w, 404, b'sin musica', 'text/plain')
            return await self._resp(w, 200, datos, 'audio/ogg', cache=True)
        # los efectos armados por los scripts del cliente (script/magic.so y effect.so, server/fx.py):
        # el bytecode, la info de cada objeto (Sequence de m01..m03.obd / effect.obd) y sus hojas
        m = re.fullmatch(r'/api/script/([a-z]+)\.so', ruta)
        if m and m.group(1) in ('magic', 'effect'):
            try:
                return await self._resp(w, 200, await ex(_fx.script, m.group(1)), 'application/octet-stream', cache=True)
            except (KeyError, OSError, FileNotFoundError):
                return await self._resp(w, 404, b'sin script')
        m = re.fullmatch(r'/api/fx/(\d+)\.json', ruta)
        if m:
            try:
                return await self._json(w, await ex(_fx.info, int(m.group(1))), cache=True)
            except (KeyError, FileNotFoundError):
                return await self._resp(w, 404, b'sin fx')
        m = re.fullmatch(r'/api/fx/(\d+)/([A-Za-z0-9_]+)/(\d+)\.(png|json)', ruta)
        if m:
            tintes = assets.tintes_de(q['t'][0]) if 't' in q else None
            return await self._png_json(w, _fx.hoja, (int(m.group(1)), m.group(2), int(m.group(3)), tintes), m.group(4))
        m = re.fullmatch(r'/api/sonido/([A-Za-z0-9_\-]+)\.wav', ruta)
        if m:
            # MAO trae los sonidos en .ogg (sound/axe_hit.ogg); el script los pide por nombre
            for ext, tipo in (('wav', 'audio/wav'), ('ogg', 'audio/ogg')):
                r = f'sound/{m.group(1).lower()}.{ext}'
                if assets.existe(r):
                    try:
                        return await self._resp(w, 200, await ex(assets.leer, r), tipo, cache=True)
                    except (KeyError, OSError, FileNotFoundError):
                        break
            return await self._resp(w, 404, b'sin sonido')
        # las ventanas del cliente (wnd01..08.xml + wndtext) y sus iconos: el HUD y las ventanas (wnd.js)
        if ruta == '/api/ui.json':
            try:
                d = await ex(assets.ui)
            except (KeyError, OSError, ValueError):
                d = None
            if not d or not d.get('ventanas'):
                return await self._resp(w, 404, b'sin ui')
            import traducciones as _tr                  # la capa de textos (glosario y correcciones de los GMs)
            return await self._json(w, await ex(_tr.ui, d), cache=False)
        m = re.fullmatch(r'/api/ui/icono/(\d+)/(normal|focus|down|disable)\.(png|json)', ruta)
        if m:
            return await self._png_json(w, assets.ui_icono, (int(m.group(1)), m.group(2)), m.group(3))
        if ruta == '/api/doll.json':
            d = await ex(_doll.chardef, assets)
            d = dict(d, muestras={'pelo': [_doll.muestra(assets, b, 0x9492) for b in d['color_pelo']],
                                  'piel': [_doll.muestra(assets, b, 0xfe53) for b in d['piel']]})
            return await self._json(w, d, cache=True)
        if ruta == '/api/emotes.json':
            return await self._json(w, await ex(self.emotes), cache=True)
        if ruta == '/api/mundo.json':
            return await self._json(w, mao.perfil(self.mundo.c), cache=False)
        if ruta == '/api/clases.json':
            return await self._json(w, self.mundo.c.clases())
        # estaticos
        # el sitio en /, el juego en /play, el CMS en /cms
        ruta = PAGINAS.get(ruta.rstrip('/') or '/', ruta)
        f = (WEB / ruta.lstrip('/')).resolve()
        if WEB.resolve() in f.parents and f.is_file():
            tipo = mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
            if f.suffix in ('.js', '.mjs'):
                tipo = 'application/javascript'
            if tipo.startswith('text/') or tipo == 'application/javascript':
                tipo += '; charset=utf-8'
            return await self._resp(w, 200, f.read_bytes(), tipo)
        await self._resp(w, 404, b'no encontrado')

    def emotes(self):
        if self._emotes is None:
            cuadros, phiz = {}, {}
            for r in assets.indice():
                m = re.fullmatch(r'shape/emot/(em|phiz/)(\d+)_(\d+)\.shp', r)
                if m:
                    d = cuadros if m.group(1) == 'em' else phiz
                    n, k = int(m.group(2)), int(m.group(3))
                    d[n] = max(d.get(n, 0), k)
            self._emotes = {'cuadros': cuadros, 'phiz': phiz}
        return self._emotes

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
                lote = [txt]
                while not cola.empty() and len(lote) < 200:
                    x = cola.get_nowait()
                    if x is None:
                        cola.put_nowait(None)
                        break
                    lote.append(x)
                try:
                    w.write(_frame_ws(('[' + ','.join(lote) + ']').encode(), 1))
                    await w.drain()
                except (ConnectionResetError, BrokenPipeError):
                    break

        tarea = asyncio.create_task(emisor())
        peer = (w.get_extra_info('peername') or ('?',))[0]
        s = Sesion(self.mundo, mandar, peer)
        s.expulsar = w.close                  # el CMS puede desconectar a alguien (cms.expulsar)
        try:
            while True:
                op, datos = await _leer_ws(r)
                if op == 8 or op is None:
                    break
                if op == 9:
                    w.write(_frame_ws(datos, 10))
                    continue
                if op != 1:
                    continue
                try:
                    m = json.loads(datos.decode('utf-8'))
                except ValueError:
                    continue
                s.manejar(m)
        except (ConnectionResetError, asyncio.IncompleteReadError, BrokenPipeError):
            pass
        finally:
            try:
                s.cerrar()
            except Exception:
                log.exception('cerrar sesion')
            cola.put_nowait(None)
            await asyncio.sleep(0)
            tarea.cancel()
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


async def _leer_ws(r, tope=1 << 20):
    b = await r.readexactly(2)
    op, n = b[0] & 0x0F, b[1] & 0x7F
    enmascarado = b[1] & 0x80
    if n == 126:
        n = struct.unpack('!H', await r.readexactly(2))[0]
    elif n == 127:
        n = struct.unpack('!Q', await r.readexactly(8))[0]
    if n > tope:
        return None, b''
    mascara = await r.readexactly(4) if enmascarado else b'\0\0\0\0'
    datos = bytearray(await r.readexactly(n))
    for i in range(n):
        datos[i] ^= mascara[i & 3]
    return op, bytes(datos)


async def main_async(a):
    c = Contenido(datos=DATOS)
    mundo = Mundo(c, Partidas())
    mundo.A = assets
    mundo.debug = a.debug
    # (rendimiento) lo que la primera vez tarda en armarse se arma antes de atender: si no, el primero que abre el
    # libro de BOSS o el mall frena el mundo entero un momento
    try:
        import jefes as _jefes, mall as _mall
        t0 = time.time()
        _jefes.catalogo(c)
        _mall.catalogo(c)
        log.info('catalogos listos en %.1f s', time.time() - t0)
    except Exception:
        log.exception('precalentar catalogos')
    srv = Servidor(mundo, a.host, a.puerto)
    srv.cms = mundo.cms = CMS(mundo, DATOS)
    await asyncio.gather(srv.correr(), mundo.correr())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default=os.environ.get('MAO_HOST', '127.0.0.1'))
    ap.add_argument('--puerto', type=int, default=int(os.environ.get('MAO_PUERTO', 8095)))
    ap.add_argument('--debug', action='store_true', default=bool(os.environ.get('MAO_DEBUG')))
    a = ap.parse_args()
    # a la consola y a remao_log.txt (en la carpeta del juego): si algo falla, ese archivo es lo que hay que mandar
    formato = '%(asctime)s %(name)s %(levelname)s %(message)s'
    manejadores = [logging.StreamHandler()]
    try:
        manejadores.append(logging.FileHandler(AQUI.parents[1] / 'remao_log.txt', encoding='utf-8'))
    except OSError:
        pass
    logging.basicConfig(level=logging.INFO, format=formato, handlers=manejadores, force=True)
    log.info('REMAO starting (Python %s, %s)', sys.version.split()[0], sys.platform)
    try:
        asyncio.run(main_async(a))
    except KeyboardInterrupt:
        pass
    except BaseException:
        log.exception('The server stopped because of an error. Send remao_log.txt to whoever gave you the game.')
        raise


if __name__ == '__main__':
    main()
