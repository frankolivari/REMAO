"""Renderiza el arte del sitio (game/web/site/arte/*.js) a WebP para las paginas.

Cada dibujo se pinta en Chromium (Playwright) con fondo transparente al doble de tamano y despues se le da el acabado
de los splash: un borde de luz (rim light) del lado contrario a la luz principal y un resplandor suave (bloom) en las
zonas mas claras. El resultado queda en game/web/site/img/<nombre>.webp.

Uso:
  python3 tools/arte_render.py                  # todos
  python3 tools/arte_render.py warrior mage     # solo esos
  python3 tools/arte_render.py --vista warrior  # ademas una vista sobre cielo en /tmp para revisar

Necesita un servidor estatico sobre game/web (por ejemplo python3 -m http.server 8096 --bind 127.0.0.1) o el del juego;
la URL base se cambia con REMAO_ARTE_URL.
"""
import asyncio
import io
import os
import pathlib
import sys

from PIL import Image, ImageChops, ImageFilter

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SALIDA = RAIZ / 'game' / 'web' / 'site' / 'img'
URL = os.environ.get('REMAO_ARTE_URL', 'http://127.0.0.1:8096/site/index.html')

# nombre -> (modulo, expresion JS que devuelve el svg, ancho, alto)
DIBUJOS = {k: ('personajes.js', f"m.personaje('{k}')", 600, 960)
           for k in ('warrior', 'hunter', 'mage', 'priest', 'spellsword', 'fighter')}
# los fondos: (modulo, expresion, ancho, alto, escala) sin acabado de personaje
FONDOS = {
    'portada_dia': ('escenas.js', "m.fondoPortada('dia')", 1920, 1080),
    'portada_noche': ('escenas.js', "m.fondoPortada('noche')", 1920, 1080),
    'interior_dia': ('escenas.js', "m.fondoInterior('dia')", 1920, 520),
    'interior_noche': ('escenas.js', "m.fondoInterior('noche')", 1920, 520),
}
DIBUJOS.update(FONDOS)


def acabado(im: Image.Image) -> Image.Image:
    """Rim light y bloom sobre un RGBA con fondo transparente."""
    im = im.convert('RGBA')
    a = im.getchannel('A')
    # contorno exterior: el alfa dilatado menos el propio, en marron oscuro (linea gruesa afuera, finas adentro)
    duro = a.point(lambda v: 255 if v > 90 else 0)
    contorno = ImageChops.subtract(duro.filter(ImageFilter.MaxFilter(5)), duro).filter(ImageFilter.GaussianBlur(0.6))
    tinta = Image.new('RGBA', im.size, (74, 44, 40, 0))
    tinta.putalpha(contorno.point(lambda v: int(v * 0.9)))
    im = Image.alpha_composite(tinta, im)
    a = im.getchannel('A')
    # borde de luz: lo que queda del alfa al correrlo hacia abajo-izquierda (la luz principal viene de arriba-izquierda,
    # el contraluz ilumina el borde derecho y superior)
    corrido = ImageChops.offset(a, -5, 4)
    borde = ImageChops.subtract(a, corrido).filter(ImageFilter.GaussianBlur(2.2))
    luz = Image.new('RGBA', im.size, (236, 248, 255, 0))
    luz.putalpha(borde.point(lambda v: int(v * 0.55)))
    im = Image.alpha_composite(im, luz)
    # bloom: las zonas claras, desenfocadas, sumadas en modo pantalla y recortadas al dibujo
    rgb = im.convert('RGB')
    claro = rgb.point(lambda v: max(0, (v - 200) * 4)).filter(ImageFilter.GaussianBlur(14))
    pantalla = ImageChops.screen(rgb, claro.point(lambda v: int(v * 0.35)))
    out = Image.merge('RGBA', (*pantalla.split(), a))
    # gradacion de color: sombras un poco mas frias y luces un poco mas calidas, y un grano finisimo de pintura
    import numpy as np
    px = np.asarray(out, dtype=np.float32)
    rgb = px[..., :3] / 255.0
    lum = (rgb @ np.array([0.299, 0.587, 0.114], dtype=np.float32))[..., None]
    rgb += (1 - lum) ** 2 * np.array([-0.02, -0.012, 0.035], dtype=np.float32)
    rgb += lum ** 3 * np.array([0.025, 0.012, -0.02], dtype=np.float32)
    rgb += (np.random.default_rng(7).standard_normal(rgb.shape[:2])[..., None] * 0.008).astype(np.float32)
    px[..., :3] = np.clip(rgb, 0, 1) * 255
    out = Image.fromarray(px.astype(np.uint8), 'RGBA')
    a = out.getchannel('A')
    # sin bruma en los bordes: el alfa muy bajo se borra y se desvanece cerca del marco (los halos desenfocados que
    # tocan el borde dejaban un rectangulo visible sobre fondos lisos)
    a = a.point(lambda v: 0 if v < 10 else v)
    marco = Image.new('L', im.size, 0)
    m = 24
    marco.paste(255, (m, m, im.size[0] - m, im.size[1] - m))
    marco = marco.filter(ImageFilter.GaussianBlur(m / 2))
    a = ImageChops.multiply(a, marco)
    out.putalpha(a)
    return out


async def renderizar(nombres, vista=False):
    from playwright.async_api import async_playwright
    SALIDA.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch()
        for n in nombres:
            mod, expr, w, h = DIBUJOS[n]
            fondo = n in FONDOS
            pg = await b.new_page(viewport={'width': w, 'height': h}, device_scale_factor=1 if fondo else 2)
            await pg.goto(URL)
            await pg.evaluate(f"""async () => {{ const m = await import('/site/arte/{mod}?v=' + Date.now());
              document.head.innerHTML = '<style>html,body{{margin:0;background:transparent}} svg{{display:block;width:{w}px;height:{h}px}}</style>';
              document.body.innerHTML = {expr}; }}""")
            await pg.wait_for_timeout(200)
            png = await pg.screenshot(omit_background=True)
            await pg.close()
            im = Image.open(io.BytesIO(png))
            if fondo:
                im = im.convert('RGB')
                im.save(SALIDA / f'{n}.webp', 'WEBP', quality=84, method=6)
                print(n, im.size, (SALIDA / f'{n}.webp').stat().st_size // 1024, 'KB')
                if vista:
                    im.save(f'/tmp/claude-0/cap/vista_{n}.png')
                continue
            im = acabado(im)
            # la figura a 1,5x (900 x 1440) y el retrato de la cara (para pestanas, rankings y la cuenta)
            im.resize((im.size[0] * 3 // 4, im.size[1] * 3 // 4), Image.LANCZOS).save(SALIDA / f'{n}.webp', 'WEBP', quality=88, method=6)
            cara = im.crop((150 * 2, (60 + 96) * 2, 450 * 2, (60 + 396) * 2)).resize((320, 320), Image.LANCZOS)
            cara.save(SALIDA / f'retrato_{n}.webp', 'WEBP', quality=88, method=6)
            print(n, im.size, (SALIDA / f'{n}.webp').stat().st_size // 1024, 'KB')
            if vista:
                fondo = Image.new('RGBA', im.size, (0, 0, 0, 255))
                for y in range(im.size[1]):
                    t = y / im.size[1]
                    fondo.paste((int(110 + 120 * t), int(190 + 50 * t), 255, 255), (0, y, im.size[0], y + 1))
                Image.alpha_composite(fondo, im).convert('RGB').save(f'/tmp/claude-0/cap/vista_{n}.png')
        await b.close()


if __name__ == '__main__':
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    asyncio.run(renderizar(args or list(DIBUJOS), vista='--vista' in sys.argv))
