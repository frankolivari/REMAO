"""Genera el arte del sitio (splash de clases y key art de la portada) con la API de imagenes de Gemini.

Es arte nuevo: se le pasa una imagen de referencia solo para el estilo (linea marron, sombreado suave, cielo, cerezos,
destellos) y una descripcion de cada personaje. Los resultados quedan en arte_generado/ (fuera de git); despues
tools/arte_render.py --generado los recorta y los pasa a game/web/site/img/.

Uso (desde la raiz del repo, sin dependencias):
  python3 tools/generar_arte.py                 # todo lo que falte
  python3 tools/generar_arte.py clase_mage      # solo ese (lo rehace aunque exista)
  python3 tools/generar_arte.py --lista         # que piezas hay
  python3 tools/generar_arte.py --variantes 3   # 3 versiones de cada una, para elegir

La clave: variable GEMINI_API_KEY o el archivo .clave_gemini en la raiz del repo (esta en .gitignore).
La imagen de referencia de estilo: arte_generado/referencia.png (opcional, pero mejora mucho el resultado).
"""
import base64
import json
import os
import pathlib
import sys
import time
import urllib.error
import urllib.request

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SALIDA = RAIZ / 'arte_generado'
API = 'https://generativelanguage.googleapis.com/v1beta'
# en orden de preferencia; se usa el primero que la cuenta tenga
MODELOS = ['gemini-3-pro-image', 'gemini-3-pro-image-preview', 'gemini-3.1-flash-image', 'gemini-2.5-flash-image']

ESTILO = (
    'Official key art illustration for the anime fantasy MMORPG Angels Online / Myth Angels Online, in the exact '
    'painting style of the attached reference image: polished anime splash art, warm dark-brown line art, soft '
    'airbrushed cel shading, glossy metal with bright specular highlights, big expressive eyes with detailed irises, '
    'cute but heroic characters about three to four heads tall, saturated pastel palette, bright sky blue, cherry '
    'blossom pink, cream and gold, sparkles and drifting petals, soft bloom light. High detail, clean, professional '
    'game splash art. Original characters: do not copy any character from the reference. No text, no logo, no '
    'watermark, no UI, no frame.'
)

# las clases, como en el sitio (set completo y arma de cada una)
CLASES = {
    'warrior': 'a cheerful young knight boy with spiky sky-blue hair and blue eyes, a silver winged helmet with gold '
               'trim, polished silver plate armour with gold edges, big golden gauntlets, a red cape blowing in the '
               'wind, holding a large silver greatsword with a gold winged crossguard and a blue gem',
    'hunter': 'an energetic ranger girl with a long auburn ponytail and green eyes, a blue explorer cap with round '
              'brass goggles and a feather, a short green jacket with gold trim over a leather corset, a brown '
              'leather skirt, tall laced leather boots, a quiver of arrows on her back, drawing a wooden recurve bow '
              'with gold tips, winking',
    'mage': 'a gentle mage girl with very long lavender hair and violet eyes, a tall indigo witch hat with gold stars '
            'and a pink band, layered indigo and white robes with gold embroidery and star patterns, a pink sash with '
            'a gem, holding a wooden staff topped with a golden crescent moon and a purple crystal, casting a glowing '
            'magic circle from her other hand',
    'priest': 'a serene priestess girl with long golden-blonde hair and sky-blue eyes, a glowing golden halo, large '
              'white feathered angel wings, white and sky-blue vestments with gold embroidery, a blue jewel brooch, '
              'holding a white holy staff topped with a golden ring, small wings and a blue orb, soft holy light',
    'spellsword': 'a cool spellsword boy with silver-lavender hair and teal eyes, a long violet coat with turquoise '
                  'trim and silver buttons, a crystal shoulder guard, holding aloft a glowing translucent cyan crystal '
                  'sword, a turquoise rune circle glowing behind him, confident smirk',
    'fighter': 'a lively martial artist boy with spiky pink hair and brown eyes, a red headband with long ribbons, a '
               'navy sleeveless martial arts vest with red trim over a cream shirt, a red sash belt, loose cream '
               'trousers, golden gauntlets with fist blades, a red-tasseled spear across his back, winking and making '
               'a peace sign, dynamic pose',
}

PIEZAS = {
    'portada': {
        'aspecto': '16:9',
        'texto': ESTILO + ' Wide hero key art for a game website. Six heroes together in a dynamic diagonal '
                 'composition on the right two thirds of the image, overlapping in depth, the knight in front and '
                 'largest: ' + '; '.join(f'{k}: {v}' for k, v in CLASES.items()) + '. Setting: the white marble '
                 'plaza of a floating sky city of Greek temples (Celestial Athens) with blooming cherry trees, '
                 'floating islands and fluffy clouds in a bright blue sky. Keep the left third of the image calm '
                 'and bright (sky, soft clouds, plaza) with no characters, so a title can be placed there.',
    },
    'portada_noche': {
        'aspecto': '16:9', 'base': 'portada',
        'texto': 'Repaint this exact illustration at night: same characters, poses and composition, a deep indigo '
                 'starry sky with a crescent moon, glowing lanterns and magical light on the characters, cherry '
                 'blossoms lit by moonlight. Keep the left third calm with no characters. ' + ESTILO,
    },
    'interior': {
        'aspecto': '21:9',
        'texto': ESTILO + ' Wide panoramic background with no characters: a bright blue sky with fluffy clouds, '
                 'small floating islands with white Greek temples, blooming cherry trees at the left edge, drifting '
                 'petals and sparkles. Calm and bright, suitable behind a page title.',
    },
}
for k, v in CLASES.items():
    PIEZAS[f'clase_{k}'] = {
        'aspecto': '3:4',
        'texto': ESTILO + f' Full-body character splash art of {v}. One character only, centred, full body visible '
                 'from head to feet with some space around, heroic dynamic pose. Simple soft background: a bright '
                 'sky with clouds, light rays and a few cherry petals, kept light and uncluttered.',
    }


def clave():
    k = os.environ.get('GEMINI_API_KEY')
    f = RAIZ / '.clave_gemini'
    if not k and f.exists():
        k = f.read_text().strip()
    if not k:
        sys.exit('Falta la clave: GEMINI_API_KEY o el archivo .clave_gemini en la raiz del repo.')
    return k


def pedir(url, cuerpo=None, k=None, intentos=4):
    for i in range(intentos):
        req = urllib.request.Request(url, data=json.dumps(cuerpo).encode() if cuerpo else None,
                                     headers={'Content-Type': 'application/json', 'x-goog-api-key': k})
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            txt = e.read().decode(errors='replace')[:600]
            if e.code in (429, 500, 503) and i < intentos - 1:
                print(f'  {e.code}, reintento en {20 * (i + 1)} s'); time.sleep(20 * (i + 1)); continue
            sys.exit(f'Error {e.code} de la API: {txt}')
        except urllib.error.URLError as e:
            sys.exit(f'No se pudo conectar con la API ({e.reason}). Si corre dentro de Claude, el dominio '
                     'generativelanguage.googleapis.com tiene que estar permitido.')


def modelo(k):
    if os.environ.get('GEMINI_MODELO'):
        return os.environ['GEMINI_MODELO']
    nombres = set()
    url = f'{API}/models?pageSize=200'
    while url:
        r = pedir(url, k=k)
        nombres |= {m['name'].split('/')[-1] for m in r.get('models', [])}
        t = r.get('nextPageToken')
        url = f'{API}/models?pageSize=200&pageToken={t}' if t else None
    for m in MODELOS:
        if m in nombres:
            return m
    imagen = sorted(n for n in nombres if 'image' in n)
    if imagen:
        return imagen[-1]
    sys.exit('La cuenta no tiene ningun modelo de imagenes de Gemini disponible.')


def imagen_parte(ruta):
    mime = 'image/png' if ruta.suffix.lower() == '.png' else 'image/jpeg' if ruta.suffix.lower() in ('.jpg', '.jpeg') else 'image/webp'
    return {'inlineData': {'mimeType': mime, 'data': base64.b64encode(ruta.read_bytes()).decode()}}


def generar(nombre, k, mod, variante=0):
    p = PIEZAS[nombre]
    partes = [{'text': p['texto']}]
    if p.get('base'):
        base = SALIDA / f"{p['base']}.png"
        if not base.exists():
            print(f'  {nombre}: falta {base.name}, se salta'); return
        partes.append(imagen_parte(base))
    ref = SALIDA / 'referencia.png'
    if ref.exists():
        partes.append({'text': 'Style reference (match this painting style only):'})
        partes.append(imagen_parte(ref))
    cuerpo = {'contents': [{'parts': partes}],
              'generationConfig': {'responseModalities': ['IMAGE'], 'imageConfig': {'aspectRatio': p['aspecto']}}}
    r = pedir(f'{API}/models/{mod}:generateContent', cuerpo, k)
    for c in r.get('candidates', []):
        for parte in c.get('content', {}).get('parts', []):
            datos = parte.get('inlineData') or parte.get('inline_data')
            if datos:
                fin = SALIDA / (f'{nombre}.png' if not variante else f'{nombre}.v{variante}.png')
                fin.write_bytes(base64.b64decode(datos['data']))
                print(f'  {nombre}: {fin.name} ({fin.stat().st_size // 1024} KB)')
                return
    print(f'  {nombre}: la API no devolvio imagen: {json.dumps(r)[:400]}')


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--lista' in sys.argv:
        print('\n'.join(PIEZAS)); return
    SALIDA.mkdir(exist_ok=True)
    k = clave()
    mod = modelo(k)
    print('modelo:', mod)
    n = int(sys.argv[sys.argv.index('--variantes') + 1]) if '--variantes' in sys.argv else 1
    if '--variantes' in sys.argv and sys.argv[sys.argv.index('--variantes') + 1] in args:
        args.remove(sys.argv[sys.argv.index('--variantes') + 1])
    nombres = args or [x for x in PIEZAS if not (SALIDA / f'{x}.png').exists()]
    # la portada de dia antes que la de noche (la de noche se pinta encima)
    nombres.sort(key=lambda x: (x == 'portada_noche', x))
    for nombre in nombres:
        if nombre not in PIEZAS:
            print('no existe:', nombre); continue
        for v in range(n):
            generar(nombre, k, mod, v if n > 1 else 0)


if __name__ == '__main__':
    main()
