"""Pasa el arte del sitio de arte_generado/*.png (generado con tools/generar_arte.py o con Antigravity / la app de
Gemini a partir de arte_generado/PROMPTS.md) a game/web/site/img/*.webp: los splash de cada clase, sus retratos
(recorte de la cara segun tools/arte_recortes.json), la portada de dia y de noche y el fondo de las paginas
interiores (si falta la version de noche se arma oscureciendo la de dia).

Uso:  python3 tools/arte_render.py
"""
import json
import pathlib

from PIL import Image

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SALIDA = RAIZ / 'game' / 'web' / 'site' / 'img'


# arte_generado/<pieza>.png -> game/web/site/img/*.webp. Las clases traen fondo (son splash completos): la figura va
# a 900 de ancho y el retrato sale del recuadro de la cara de tools/arte_recortes.json (x, y, lado en fraccion de la
# imagen); sin recuadro, un cuadrado arriba al centro.
def procesar_generado():
    gen = RAIZ / 'arte_generado'
    rec = json.loads((RAIZ / 'tools' / 'arte_recortes.json').read_text()) if (RAIZ / 'tools' / 'arte_recortes.json').exists() else {}
    SALIDA.mkdir(parents=True, exist_ok=True)

    def guardar(im, nombre, ancho, q=86):
        im = im.convert('RGB')
        if im.size[0] > ancho:
            im = im.resize((ancho, round(im.size[1] * ancho / im.size[0])), Image.LANCZOS)
        im.save(SALIDA / f'{nombre}.webp', 'WEBP', quality=q, method=6)
        print(nombre, im.size, (SALIDA / f'{nombre}.webp').stat().st_size // 1024, 'KB')
        return im

    def noche(im):
        # una version nocturna a partir del dia: mas oscuro, azul y con el contraste de las luces conservado
        import numpy as np
        px = np.asarray(im.convert('RGB'), dtype=np.float32) / 255
        lum = px @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
        px = px * 0.42 + lum[..., None] ** 2 * 0.25
        px = px * np.array([0.78, 0.82, 1.25], dtype=np.float32)
        return Image.fromarray((np.clip(px, 0, 1) * 255).astype('uint8'))

    for f in sorted(gen.glob('*.png')):
        n = f.stem
        if n == 'referencia' or '.v' in n:
            continue
        im = Image.open(f)
        if n == 'portada':
            guardar(im, 'portada_dia', 2400, 84)
            if not (gen / 'portada_noche.png').exists():
                guardar(noche(im), 'portada_noche', 2400, 84)
        elif n == 'portada_noche':
            guardar(im, 'portada_noche', 2400, 84)
        elif n == 'interior':
            guardar(im, 'interior_dia', 2400, 84)
            if not (gen / 'interior_noche.png').exists():
                guardar(noche(im), 'interior_noche', 2400, 84)
        elif n == 'interior_noche':
            guardar(im, 'interior_noche', 2400, 84)
        elif n.startswith('clase_'):
            k = n[6:]
            fig = guardar(im, k, 1000, 86)
            x, y, lado = rec.get(k, (0.32, 0.06, 0.36))
            W, H = fig.size
            cara = fig.crop((round(x * W), round(y * H), round((x + lado) * W), round(y * H + lado * W))).resize((320, 320), Image.LANCZOS)
            cara.save(SALIDA / f'retrato_{k}.webp', 'WEBP', quality=88, method=6)


if __name__ == '__main__':
    procesar_generado()
