"""Captura (privada, no se publica: tiene graficos del juego) del HUD con las ventanas del
cliente (hud.js) y de las ventanas que se pidan, para compararlo con las capturas de MAO.

    python3 game/tests/captura_hud.py --url http://127.0.0.1:8095 --salida /tmp [--ancho 1600 --alto 900]
                                      [--abrir bolsa,ficha,habilidades,quests,equipo]
Necesita el servidor corriendo con --debug. Dice los errores de JS que hubo.
"""
import argparse
import asyncio
import random

from playwright.async_api import async_playwright


async def main(url, salida, ancho, alto, abrir, js='', espera=1500):
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        ctx = await nav.new_context(viewport={'width': ancho, 'height': alto})
        pag = await ctx.new_page()
        errores = []
        pag.on('pageerror', lambda e: errores.append(str(e)))
        pag.on('console', lambda m: m.type == 'error' and 'Failed to load resource' not in m.text and errores.append('console: ' + m.text))
        faltan = set()
        pag.on('response', lambda r: r.status == 404 and faltan.add(r.url.split('8095')[-1]))
        await pag.goto(url)
        await pag.wait_for_timeout(1000)
        await pag.fill('input[autocomplete=username]', f'hud{random.randint(10000, 99999)}')
        await pag.fill('input[type=password]', 'clave123')
        await pag.click('text=Create account')
        await pag.wait_for_timeout(800)
        await pag.click('text=New character')
        await pag.wait_for_timeout(1000)
        await pag.fill('.crear input', 'Hud' + ''.join(random.choice('abcdefghij') for _ in range(5)))
        await pag.click('.clases-botones >> text=Warrior')
        await pag.click('.crear >> text=Create')
        await pag.wait_for_timeout(1200)
        await pag.click('.pj >> text=Play')
        await pag.wait_for_function('window.E && E.pantalla === "juego" && !E.cargando', timeout=60000)
        await pag.wait_for_timeout(3000)
        await pag.evaluate('() => window.__mandar && window.__mandar({ t: "chat", texto: "Hello from the HUD test", canal: "general" })')
        await pag.wait_for_timeout(800)
        hud = await pag.evaluate('() => document.querySelectorAll(".hud-wnd").length')
        print('hud con ventanas:', bool(hud))
        await pag.screenshot(path=f'{salida}/hud.png')
        if js:
            r = await pag.evaluate(js)
            if r is not None:
                print("js:", r)
            await pag.wait_for_timeout(espera)
            await pag.screenshot(path=f'{salida}/hud_js.png')
        for v in [x for x in abrir.split(',') if x]:
            await pag.evaluate(f'() => {{ const m = window.__abrir || null; if (m) m("{v}", true); }}')
            await pag.wait_for_timeout(1200)
            await pag.screenshot(path=f'{salida}/hud_{v}.png')
            await pag.evaluate(f'() => {{ const m = window.__abrir || null; if (m) m("{v}", false); }}')
        print('errores js', errores[:8])
        print('404:', len(faltan), sorted(faltan)[:15])
        await nav.close()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='http://127.0.0.1:8095')
    ap.add_argument('--salida', default='/tmp')
    ap.add_argument('--ancho', type=int, default=1600)
    ap.add_argument('--alto', type=int, default=900)
    ap.add_argument('--abrir', default='')
    ap.add_argument('--js', default='', help='codigo para evaluar antes de la captura hud_js.png')
    ap.add_argument('--espera', type=int, default=1500, help='ms despues del --js')
    a = ap.parse_args()
    asyncio.run(main(a.url, a.salida, a.ancho, a.alto, a.abrir, a.js, a.espera))
