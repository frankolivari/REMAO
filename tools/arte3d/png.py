"""PNG RGBA sin filtro (filtro 0 en cada fila): asi game/server/propio.py lo puede leer y tenir sin librerias."""
import struct
import zlib

import numpy as np


def png_bytes(rgba_u8: np.ndarray) -> bytes:
    h, w = rgba_u8.shape[:2]
    filas = np.concatenate([np.zeros((h, 1), np.uint8), np.ascontiguousarray(rgba_u8, dtype=np.uint8).reshape(h, w * 4)], 1)
    ch = lambda t, d: struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    return (b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6, 0, 0, 0))
            + ch(b'IDAT', zlib.compress(filas.tobytes(), 9)) + ch(b'IEND', b''))


def a_u8(rgba_f):
    """float 0..1 (alfa recto) -> uint8, con el color de los pixeles transparentes en 0."""
    a = np.clip(rgba_f, 0, 1)
    out = (a * 255 + 0.5).astype(np.uint8)
    out[out[..., 3] == 0] = 0
    return out
