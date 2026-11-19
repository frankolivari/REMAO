"""Captura (privada, no se publica: tiene graficos del juego) de la ventana del mapa del
mundo y del HUD de una etapa en dificultad Hard.

    python3 game/tests/captura_mapsel.py --url http://127.0.0.1:8095 --salida /tmp
Necesita el servidor corriendo con --debug.
"""
import argparse
import asyncio
import random

from playwright.async_api import async_playwright


async def main(url, salida):
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        pag = await nav.new_page(viewport={'width': 1280, 'height': 800})
        errores = []
        pag.on('pageerror', lambda e: errores.append(str(e)))
        await pag.goto(url)
        await pag.wait_for_timeout(1000)
        await pag.fill('input[autocomplete=username]', f'mp{random.randint(10000, 99999)}')
        await pag.fill('input[type=password]', 'clave123')
        await pag.click('text=Create account')
        await pag.wait_for_timeout(800)
        await pag.click('text=New character')
        await pag.wait_for_timeout(1000)
        await pag.fill('.crear input', 'Mp' + ''.join(random.choice('abcdefghij') for _ in range(6)))
        await pag.click('.clases-botones >> text=Warrior')
        await pag.click('.crear >> text=Create')
        await pag.wait_for_timeout(1200)
        await pag.click('.pj >> text=Play')
        await pag.wait_for_function('window.E && E.pantalla === "juego" && !E.cargando', timeout=60000)
        await pag.wait_for_timeout(1500)
        await pag.evaluate('() => window.__mandar({ t: "chat", texto: "/mapsel 1" })')
        await pag.wait_for_timeout(2500)
        await pag.screenshot(path=f'{salida}/mapsel1.png')
        marcas = await pag.evaluate('() => document.querySelectorAll(".mapsel-marca").length')
        print('marcadores', marcas)
        # elegir Celestial Yard, dificultad Hard, entrar
        await pag.click('.mapsel-marca[title="Celestial Yard"]')
        await pag.wait_for_timeout(300)
        await pag.click('.mapsel-dif >> text=Hard')
        await pag.wait_for_timeout(300)
        await pag.screenshot(path=f'{salida}/mapsel2.png')
        await pag.click('.mapsel-entrar')
        await pag.wait_for_timeout(1500)
        await pag.wait_for_function('!E.cargando', timeout=60000)
        await pag.wait_for_timeout(2500)
        await pag.screenshot(path=f'{salida}/etapa_hard.png')
        et = await pag.evaluate('() => E.etapa && [E.etapa.nombre, E.etapa.dificultad_nombre]')
        print('etapa', et)
        print('errores js', errores[:5])
        await nav.close()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='http://127.0.0.1:8095')
    ap.add_argument('--salida', default='/tmp')
    a = ap.parse_args()
    asyncio.run(main(a.url, a.salida))
