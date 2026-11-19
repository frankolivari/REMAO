"""Captura (privada, no se publica: graficos del juego) de los efectos de magic.so en el navegador: un personaje
lanza las habilidades de su barra sobre un monstruo y se sacan cuadros mientras corren castNNN / magicNNN.
Tambien usa una pocion y Angel Wings (los efectos de objetos).

    python3 game/tests/captura_fx.py --url http://127.0.0.1:8095 --salida /tmp [--clase 3]
Necesita el servidor con --debug y la cache de fx (o los .pak). Dice los errores de JS y cuantos objetos de
efecto hubo a la vez.
"""
import argparse
import asyncio
import random

from playwright.async_api import async_playwright


async def main(url, salida, clase):
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        pag = await (await nav.new_context(viewport={'width': 1280, 'height': 800})).new_page()
        errores = []
        pag.on('pageerror', lambda e: errores.append(str(e)))
        fx_ok, fx_mal = set(), set()
        pag.on('response', lambda r: '/api/fx/' in r.url and (fx_ok if r.ok else fx_mal).add(r.url.split('8095')[-1].split('?')[0]))
        await pag.goto(url)
        await pag.wait_for_timeout(800)
        await pag.fill('input[autocomplete=username]', f'fx{random.randint(10000, 99999)}')
        await pag.fill('input[type=password]', 'clave123')
        await pag.click('text=Create account')
        await pag.wait_for_timeout(700)
        await pag.click('text=New character')
        await pag.wait_for_timeout(900)
        await pag.fill('.crear input', 'Fx' + ''.join(random.choice('abcdefghij') for _ in range(5)))
        nombre = {1: 'Warrior', 2: 'Hunter', 3: 'Mage', 4: 'Priest', 13: 'Spellsword', 16: 'Fighter'}[clase]
        await pag.click(f'.clases-botones >> text={nombre}')
        await pag.click('.crear >> text=Create')
        await pag.wait_for_timeout(1000)
        await pag.click('.pj >> text=Play')
        await pag.wait_for_function('window.E && E.pantalla === "juego" && !E.cargando', timeout=60000)
        await pag.wait_for_timeout(2500)
        listo = await pag.evaluate('() => !!(window.__fx && window.__fx.listo)')
        print('magic.so cargado en el navegador:', listo)
        await pag.evaluate('() => window.__mandar({ t: "chat", texto: "/nivel 30", canal: "general" })')
        await pag.wait_for_timeout(800)
        await pag.evaluate('() => window.__mandar({ t: "chat", texto: "/monstruo 2 1 6", canal: "general" })')
        await pag.wait_for_timeout(1200)
        mid = await pag.evaluate('() => { const m = [...E.ents.values()].find((e) => e.tipo === "monstruo" && !e.muerto); if (m) E.objetivo = m.id; return m && m.id; }')
        print('monstruo', mid)
        barra = await pag.evaluate('() => (E.hab && E.hab.barra) || []')
        maxobj = 0
        for i, g in enumerate([g for g in barra if g][:3]):
            await pag.evaluate(f'() => {{ const m = E.ents.get(E.objetivo); window.__mandar({{ t: "lanzar", grupo: {g}, id: E.objetivo, x: m && m.x, y: m && m.y }}); }}')
            fotos = 0
            for k in range(40):
                await pag.wait_for_timeout(50)
                n = await pag.evaluate('() => window.__fx ? window.__fx.cuantos().objetos : -1')
                maxobj = max(maxobj, n)
                if n > 0 and fotos < 3 and k % 3 == 0:
                    await pag.screenshot(path=f'{salida}/fx_{i}_{fotos}.png')
                    fotos += 1
            await pag.wait_for_timeout(1300)
        print('objetos de efecto a la vez (max):', maxobj)
        print('avisos', await pag.evaluate('() => E.avisos.slice(-6).map((a) => a.texto)'), 'barra', barra[:4])
        print('errores js', errores[:6])
        print('graficos de efectos: bien', len(fx_ok), 'faltan', len(fx_mal), sorted(fx_mal)[:8])
        await nav.close()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='http://127.0.0.1:8095')
    ap.add_argument('--salida', default='/tmp')
    ap.add_argument('--clase', type=int, default=3)
    a = ap.parse_args()
    asyncio.run(main(a.url, a.salida, a.clase))
