"""Capturas del cliente web con Playwright (contra un servidor ya levantado).

    python3 game/tests/capturas.py --url http://127.0.0.1:8095 --salida /tmp/capturas
Crea una cuenta y un personaje nuevos, entra y saca pantallas: entrar,
personajes, Celestial Athens, la bolsa, un dialogo y Celestial Yard peleando.
"""
import argparse
import asyncio
import pathlib
import random
import time

from playwright.async_api import async_playwright


async def main(a):
    out = pathlib.Path(a.salida)
    out.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        nav = await p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pag = await nav.new_page(viewport={'width': 1440, 'height': 860})
        errores = []
        pag.on('console', lambda m: errores.append(m.text) if m.type == 'error' else None)
        pag.on('pageerror', lambda e: errores.append(str(e)))
        await pag.goto(a.url)
        await pag.wait_for_timeout(1200)
        await pag.screenshot(path=out / '01_login.png')
        usuario = f'cap{random.randint(1000, 9999)}'
        await pag.fill('input[autocomplete=username]', usuario)
        await pag.fill('input[type=password]', 'clave123')
        await pag.click('text=Create account')
        await pag.wait_for_timeout(1000)
        await pag.click('text=New character')
        await pag.wait_for_timeout(800)
        await pag.fill('.crear input', 'Karma' + ''.join(random.choice('abcdefgh') for _ in range(3)))
        await pag.click('.crear >> text=Girl')
        for _ in range(2):
            await pag.click('.crear >> text=›')
        await pag.locator('.muestra').nth(4).click()
        await pag.click('.clases-botones >> text=Warrior')
        await pag.wait_for_timeout(1500)
        await pag.screenshot(path=out / '02_crear.png')
        await pag.click('.crear >> text=Create')
        await pag.wait_for_timeout(1500)
        await pag.screenshot(path=out / '03_personajes.png')
        await pag.click('.pj >> text=Play')
        await pag.wait_for_function('window.E && E.pantalla === "juego" && !E.cargando', timeout=60000)
        await pag.wait_for_timeout(4000)
        await pag.screenshot(path=out / '04_atenas.png')
        await pag.keyboard.press('b')
        await pag.keyboard.press('c')
        await pag.wait_for_timeout(1200)
        await pag.screenshot(path=out / '05_ventanas.png')
        await pag.keyboard.press('Escape')
        await pag.keyboard.press('k')
        await pag.wait_for_timeout(2000)
        await pag.screenshot(path=out / '05b_habilidades.png')
        await pag.locator('.pestana').nth(1).click()
        await pag.wait_for_timeout(1500)
        await pag.screenshot(path=out / '05c_pasivas.png')
        await pag.locator('.pestana').nth(0).click()
        await pag.click('text=List of mysteries')
        await pag.wait_for_timeout(800)
        await pag.screenshot(path=out / '05d_misterios.png')
        await pag.click('text=List of mysteries')
        await pag.keyboard.press('Escape')
        # hablar con el NPC con nombre mas cercano
        await pag.evaluate('''() => {
            const yo = E.ents.get(E.yo);
            const n = [...E.ents.values()].filter(e => e.tipo === 'npc' && !e.oculto && e.nombre)
              .sort((a, b) => Math.hypot(a.x - yo.x, a.y - yo.y) - Math.hypot(b.x - yo.x, b.y - yo.y))[0];
            window.__npc = n && n.nombre;
            if (n) { E.objetivo = n.id; window.__mandar({ t: 'hablar', id: n.id }); }
        }''')
        await pag.wait_for_timeout(5000)
        await pag.screenshot(path=out / '06_dialogo.png')
        await pag.keyboard.press('Escape')
        # al patio con monstruos
        await pag.evaluate('() => window.__mandar({ t: "chat", texto: "/ir 2" })')
        await pag.wait_for_function('window.E && E.mapa && E.mapa.id === 2 && !E.cargando', timeout=60000)
        await pag.wait_for_timeout(3000)
        await pag.evaluate('''() => {
            const yo = E.ents.get(E.yo);
            const m = [...E.ents.values()].filter(e => e.tipo === 'monstruo' && !e.muerto)
              .sort((a, b) => Math.hypot(a.x - yo.x, a.y - yo.y) - Math.hypot(b.x - yo.x, b.y - yo.y))[0];
            if (m) { E.objetivo = m.id; }
        }''')
        await pag.keyboard.press('2')          # Defense I (buff)
        await pag.wait_for_timeout(900)
        await pag.keyboard.press('1')          # Mighty Slash I al objetivo
        await pag.wait_for_timeout(700)
        await pag.screenshot(path=out / '07_patio_pelea.png')
        await pag.wait_for_timeout(1800)
        await pag.screenshot(path=out / '07b_patio_habilidad.png')
        await pag.wait_for_timeout(5000)
        await pag.screenshot(path=out / '08_patio_despues.png')
        # Mighty Slash de cerca: el efecto (shape/magic/505) sobre el monstruo
        for intento in range(3):
            pos = await pag.evaluate('''() => {
                const yo = E.ents.get(E.yo);
                const m = [...E.ents.values()].filter(e => e.tipo === 'monstruo' && !e.muerto)
                  .sort((a, b) => Math.hypot(a.x - yo.x, a.y - yo.y) - Math.hypot(b.x - yo.x, b.y - yo.y))[0];
                if (!m) return null;
                window.__mandar({ t: 'chat', texto: `/ir 2 ${Math.round(m.x) + 1} ${Math.round(m.y)}` });
                return [m.x, m.y];
            }''')
            await pag.wait_for_timeout(2500)
            await pag.evaluate('''() => {
                const yo = E.ents.get(E.yo);
                const m = [...E.ents.values()].filter(e => e.tipo === 'monstruo' && !e.muerto)
                  .sort((a, b) => Math.hypot(a.x - yo.x, a.y - yo.y) - Math.hypot(b.x - yo.x, b.y - yo.y))[0];
                if (m) E.objetivo = m.id;
            }''')
            await pag.keyboard.press('1')
            await pag.wait_for_timeout(260)
            await pag.screenshot(path=out / f'09_mighty_slash_{intento}.png')
            await pag.wait_for_timeout(1200)
        (out / 'errores.txt').write_text('\n'.join(errores))
        print('errores de consola:', len(errores))
        for e in errores[:20]:
            print('  ', e[:300])
        await nav.close()


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='http://127.0.0.1:8095')
    ap.add_argument('--salida', default='/tmp/capturas')
    asyncio.run(main(ap.parse_args()))
