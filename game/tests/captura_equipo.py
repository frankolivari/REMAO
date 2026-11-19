"""Captura (privada, no se publica: tiene graficos del juego) de los equipos: la invitacion
(ventana 304), los marcos de los companeros (35200) y la ventana Team (59680).

    python3 game/tests/captura_equipo.py --url http://127.0.0.1:8095 --salida /tmp
Necesita el servidor corriendo con --debug.
"""
import argparse
import asyncio
import random

from playwright.async_api import async_playwright


async def entrar(nav, url, pref, errores):
    ctx = await nav.new_context(viewport={'width': 1280, 'height': 800})
    pag = await ctx.new_page()
    pag.on('pageerror', lambda e: errores.append(f'{pref}: {e}'))
    await pag.goto(url)
    await pag.wait_for_timeout(1000)
    await pag.fill('input[autocomplete=username]', f'{pref}{random.randint(10000, 99999)}')
    await pag.fill('input[type=password]', 'clave123')
    await pag.click('text=Create account')
    await pag.wait_for_timeout(800)
    await pag.click('text=New character')
    await pag.wait_for_timeout(1000)
    nombre = pref.capitalize() + ''.join(random.choice('abcdefghij') for _ in range(5))
    await pag.fill('.crear input', nombre)
    await pag.click('.clases-botones >> text=Warrior')
    await pag.click('.crear >> text=Create')
    await pag.wait_for_timeout(1200)
    await pag.click('.pj >> text=Play')
    await pag.wait_for_function('window.E && E.pantalla === "juego" && !E.cargando', timeout=60000)
    await pag.wait_for_timeout(1500)
    return pag, nombre


async def main(url, salida):
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        errores = []
        a, na = await entrar(nav, url, 'eqa', errores)
        b, nb = await entrar(nav, url, 'eqb', errores)
        # el cartel de reclutamiento de B, visto por A (con la informacion al pasar el raton)
        await b.evaluate('() => window.__mandar({ t: "reclutar", si: true, modo: 0, dificultad: 1, nivel: 20, personas: 3, mensaje: "Celestial Yard" })')
        await a.wait_for_timeout(1500)
        pos = await a.evaluate('''() => { const e = [...E.ents.values()].find((x) => x.reclutando); const c = window.__escena.cam;
            return e ? [e.x * 32 - c.x, (e.techoEtiquetas ?? e.y * 32 - 80) - 20 - c.y] : null; }''')
        print('cartel en', pos)
        if pos:
            await a.mouse.move(pos[0], pos[1])
            await a.wait_for_timeout(600)
            await a.screenshot(path=f'{salida}/equipo_cartel.png')
            await a.mouse.click(pos[0], pos[1])
            await b.wait_for_timeout(1200)
            await b.screenshot(path=f'{salida}/equipo_pedido.png')
            await b.click('.eq-invitacion >> text=Accept')
            await b.wait_for_timeout(1200)
            await a.evaluate('() => window.__mandar({ t: "equipo_salir" })')
            await a.wait_for_timeout(800)
        await b.evaluate(f'() => window.__mandar({{ t: "equipo_invitar", nombre: "{na}", modo: 0 }})')
        await a.wait_for_timeout(1200)
        await a.screenshot(path=f'{salida}/equipo_invitacion.png')
        await a.click('.eq-invitacion >> text=Accept')
        await a.wait_for_timeout(1500)
        await a.keyboard.press('p')
        await a.wait_for_timeout(1200)
        await a.screenshot(path=f'{salida}/equipo_ventana.png')
        marcos = await a.evaluate('() => document.querySelectorAll(".eq-marco").length')
        lider = await a.evaluate('() => E.equipo && E.equipo.lider')
        print('marcos', marcos, 'capitan', lider, 'esperado', nb)
        await b.screenshot(path=f'{salida}/equipo_b.png')
        print('errores js', errores[:5])
        await nav.close()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='http://127.0.0.1:8095')
    ap.add_argument('--salida', default='/tmp')
    a = ap.parse_args()
    asyncio.run(main(a.url, a.salida))
