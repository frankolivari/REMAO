"""Cliente WebSocket minimo (libreria estandar) para las pruebas."""
import base64
import json
import os
import socket
import struct
import time


class Cliente:
    def __init__(self, host='127.0.0.1', puerto=8095):
        self.s = socket.create_connection((host, puerto), timeout=10)
        clave = base64.b64encode(os.urandom(16)).decode()
        self.s.sendall((f'GET /ws HTTP/1.1\r\nHost: {host}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n'
                        f'Sec-WebSocket-Key: {clave}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        resp = b''
        while b'\r\n\r\n' not in resp:
            resp += self.s.recv(1)
        assert b' 101 ' in resp, resp
        self.buf = b''
        self.recibidos = []

    def mandar(self, obj):
        datos = json.dumps(obj).encode()
        mask = os.urandom(4)
        n = len(datos)
        cab = struct.pack('!B', 0x81)
        if n < 126:
            cab += struct.pack('!B', 0x80 | n)
        elif n < 65536:
            cab += struct.pack('!BH', 0x80 | 126, n)
        else:
            cab += struct.pack('!BQ', 0x80 | 127, n)
        self.s.sendall(cab + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(datos)))

    def _leer(self, n):
        while len(self.buf) < n:
            c = self.s.recv(65536)
            if not c:
                raise ConnectionError('cerrado')
            self.buf += c
        out, self.buf = self.buf[:n], self.buf[n:]
        return out

    def recibir(self, timeout=5):
        """Un mensaje (lote). El cuadro se saca del buffer solo cuando esta entero: si el timeout
        cortaba a mitad de un cuadro, la cabecera ya leida se perdia y lo siguiente salia corrido."""
        self.s.settimeout(timeout)
        while True:
            b = self.buf
            if len(b) >= 2:
                n, cab = b[1] & 0x7F, 2
                if n == 126 and len(b) >= 4:
                    n, cab = struct.unpack('!H', b[2:4])[0], 4
                elif n == 127 and len(b) >= 10:
                    n, cab = struct.unpack('!Q', b[2:10])[0], 10
                if (b[1] & 0x7F) < 126 or cab > 2:
                    if len(b) >= cab + n:
                        datos, self.buf = b[cab:cab + n], b[cab + n:]
                        break
            c = self.s.recv(65536)
            if not c:
                raise ConnectionError('cerrado')
            self.buf += c
        lote = json.loads(datos.decode())
        self.recibidos.extend(lote)
        return lote

    def esperar(self, tipo, timeout=8, cond=None):
        fin = time.time() + timeout
        for m in self.recibidos:
            if m.get('t') == tipo and (cond is None or cond(m)):
                self.recibidos.remove(m)
                return m
        while time.time() < fin:
            try:
                lote = self.recibir(max(0.1, fin - time.time()))
            except socket.timeout:
                break
            for m in lote:
                if m.get('t') == tipo and (cond is None or cond(m)):
                    self.recibidos.remove(m)
                    return m
        return None

    def todos(self, tipo):
        out = [m for m in self.recibidos if m.get('t') == tipo]
        for m in out:
            self.recibidos.remove(m)
        return out

    def drenar(self, segundos=0.5):
        fin = time.time() + segundos
        while time.time() < fin:
            try:
                self.recibir(max(0.05, fin - time.time()))
            except socket.timeout:
                break
