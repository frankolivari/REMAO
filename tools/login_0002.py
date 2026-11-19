"""El mensaje de login c2s 0x0002 de MAO (y de AO: es el mismo codigo).

Medido en el cliente de MAO (bao.dat, FUN_0049f4c0) y verificado identico en
el Angel.exe de AO 8.5.1.0 (FUN_0051af80):

  +0x00 u16  opcode = 0x0002
  +0x02 char usuario (strcpy, hasta +0x17)
  +0x17 32 B la CONTRASENA EN CLARO, cifrada con Blowfish (clave fija ASCII
             "d593b7880791f844", 16 bytes) en 4 bloques de 8 bytes. El cliente
             primero escribe ahi el MD5 en hexa de la contrasena (FUN_004bc560)
             pero enseguida lo pisa con strcpy(+0x17, contrasena): queda la
             contrasena tal cual, terminada en 0.
  +0x38 16 B huella del cliente: MD5("WINDOWS" + una cadena de version),
             FUN_006cdfc0. Constante por instalacion.
  +0x49 u16  largo N de lo que sigue
  +0x4b N B  adaptadores de red (GetAdaptersInfo, solo Ethernet): 16 bytes por
             cada uno = MAC (6) + IPv4 (4) + 6 en cero, cifrados con Blowfish de
             clave "8#49-!)032$2+5$mv8932uyeA@+_0A1=" (FUN_0065be00).

El Blowfish es el estandar (P = 0x243F6A88..., las mismas tablas en
0x0083BD40 / 0x0083BD88 de bao.dat) pero cada mitad de 32 bits del bloque se
lee little-endian de la memoria (FUN_00420030): es el Blowfish de siempre con
los bytes de cada mitad dados vuelta.

Uso:
  python3 tools/login_0002.py --prueba               # ida y vuelta, sin cliente
  python3 tools/login_0002.py --hex <payload>        # descifra un 0x0002 capturado
"""
import argparse
import hashlib
import struct

CLAVE_PASS = b'd593b7880791f844'
CLAVE_MAC = b'8#49-!)032$2+5$mv8932uyeA@+_0A1='


def _pi_hex(n):
    """Los primeros n digitos hexadecimales de pi (para las tablas de Blowfish
    sin depender de ninguna libreria): espiga de Gibbons en base 16."""
    q, r, t, k, m, x = 1, 0, 1, 1, 3, 3
    out = []
    while len(out) < n + 1:
        if 4 * q + r - t < m * t:
            out.append(m)
            q, r, m = 16 * q, 16 * (r - m * t), (16 * (3 * q + r)) // t - 16 * m
        else:
            q, r, t, k, m, x = q * k, (2 * q + r) * x, t * x, k + 1, (q * (7 * k + 2) + r * x) // (t * x), x + 2
    return out[1:]          # sin el 3 de la parte entera


_TABLAS = None


def _tablas():
    global _TABLAS
    if _TABLAS is None:
        d = _pi_hex(8 * (18 + 1024))
        w = [int(''.join('%x' % v for v in d[i:i + 8]), 16) for i in range(0, len(d), 8)]
        _TABLAS = (w[:18], [w[18 + 256 * k: 18 + 256 * (k + 1)] for k in range(4)])
    return _TABLAS


class Blowfish:
    def __init__(self, clave):
        P0, S0 = _tablas()
        assert P0[0] == 0x243F6A88 and S0[0][0] == 0xD1310BA6
        self.P = list(P0)
        self.S = [list(s) for s in S0]
        j = 0
        for i in range(18):
            v = 0
            for _ in range(4):
                v = (v << 8) | clave[j]
                j = (j + 1) % len(clave)
            self.P[i] ^= v
        l = r = 0
        for i in range(0, 18, 2):
            l, r = self._enc(l, r)
            self.P[i], self.P[i + 1] = l, r
        for s in self.S:
            for i in range(0, 256, 2):
                l, r = self._enc(l, r)
                s[i], s[i + 1] = l, r

    def _f(self, x):
        S = self.S
        return ((((S[0][x >> 24] + S[1][(x >> 16) & 255]) & 0xFFFFFFFF) ^ S[2][(x >> 8) & 255]) + S[3][x & 255]) & 0xFFFFFFFF

    def _enc(self, l, r):
        for i in range(16):
            l ^= self.P[i]
            r ^= self._f(l)
            l, r = r, l
        l, r = r, l
        return l ^ self.P[17], r ^ self.P[16]

    def _dec(self, l, r):
        for i in range(17, 1, -1):
            l ^= self.P[i]
            r ^= self._f(l)
            l, r = r, l
        l, r = r, l
        return l ^ self.P[0], r ^ self.P[1]

    # bloques como los lee el cliente: dos u32 little-endian
    def cifrar(self, datos):
        out = bytearray()
        for i in range(0, len(datos), 8):
            l, r = struct.unpack_from('<II', datos, i)
            out += struct.pack('<II', *self._enc(l, r))
        return bytes(out)

    def descifrar(self, datos):
        out = bytearray()
        for i in range(0, len(datos), 8):
            l, r = struct.unpack_from('<II', datos, i)
            out += struct.pack('<II', *self._dec(l, r))
        return bytes(out)


def leer_login(payload: bytes) -> dict:
    """payload = el sub-mensaje desde el opcode (u16 0x0002) en adelante."""
    op = struct.unpack_from('<H', payload, 0)[0]
    usuario = payload[2:0x17].split(b'\0')[0].decode('latin1')
    clave = Blowfish(CLAVE_PASS).descifrar(payload[0x17:0x37]).split(b'\0')[0].decode('latin1')
    huella = payload[0x38:0x48].hex()
    n = struct.unpack_from('<H', payload, 0x49)[0] if len(payload) >= 0x4b else 0
    crudo = payload[0x4b:0x4b + n]
    adapt = []
    if crudo and len(crudo) % 8 == 0:
        plano = Blowfish(CLAVE_MAC).descifrar(crudo)
        for i in range(0, len(plano) - 15, 16):
            adapt.append({'mac': plano[i:i + 6].hex(':'), 'ip': '.'.join(str(b) for b in plano[i + 6:i + 10])})
    return {'opcode': op, 'usuario': usuario, 'clave': clave, 'huella': huella, 'adaptadores': adapt}


def armar_login(usuario: str, clave: str, adaptadores=()) -> bytes:
    """Arma un 0x0002 como el cliente (para pruebas)."""
    b = bytearray(0x4b)
    struct.pack_into('<H', b, 0, 2)
    u = usuario.encode()[:20]
    b[2:2 + len(u)] = u
    c = clave.encode()[:31] + b'\0'
    blk = bytearray(32)
    blk[:len(c)] = c
    b[0x17:0x37] = Blowfish(CLAVE_PASS).cifrar(bytes(blk))
    b[0x38:0x48] = hashlib.md5(b'WINDOWS').digest()
    ad = bytearray()
    for mac, ip in adaptadores:
        ad += bytes.fromhex(mac.replace(':', '')) + bytes(int(x) for x in ip.split('.')) + bytes(6)
    if ad:
        ad = Blowfish(CLAVE_MAC).cifrar(bytes(ad))
    struct.pack_into('<H', b, 0x49, len(ad))
    return bytes(b) + bytes(ad)


def _prueba():
    # vector conocido del Blowfish estandar (Schneier): clave 0x00*8, texto 0x00*8 -> 4EF997456198DD78
    bf = Blowfish(bytes(8))
    l, r = bf._enc(0, 0)
    assert '%08X%08X' % (l, r) == '4EF997456198DD78', '%08X%08X' % (l, r)
    p = armar_login('karma', 'secreto123', [('00:11:22:33:44:55', '192.168.0.10')])
    d = leer_login(p)
    assert d['usuario'] == 'karma' and d['clave'] == 'secreto123', d
    assert d['adaptadores'][0]['ip'] == '192.168.0.10', d
    print('ok:', d)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--prueba', action='store_true')
    ap.add_argument('--hex')
    a = ap.parse_args()
    if a.hex:
        print(leer_login(bytes.fromhex(a.hex)))
    else:
        _prueba()
