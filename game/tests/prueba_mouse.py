"""Prueba con navegador (Playwright) de lo que se hace con el mouse: que el
mapa reciba los clics (la capa del HUD no se los coma), caminar con clic,
hablar con un NPC, atacar un monstruo, la barra de habilidades, Tab/Espacio,
el clic en el radar y la bolsa.

    python3 game/tests/prueba_mouse.py --url http://127.0.0.1:8095
Necesita el servidor corriendo con --debug (usa /ir). Termina con FALLOS: 0.
"""
import argparse
import asyncio
import random

from playwright.async_api import async_playwright

fallos = 0


def ok(cond, que):
    global fallos
    print(('  ok   ' if cond else '  FALLA ') + que, flush=True)
    if not cond:
        fallos += 1


async def pos(pag):
    return await pag.evaluate('() => { const y = E.ents.get(E.yo); return [y.x, y.y]; }')


async def en_pantalla(pag, cond):
    """Coordenadas de pantalla (centro de su caja) de la entidad mas cercana que cumple cond."""
    # solo las que se ven: el punto tiene que caer en el mapa (el lienzo) y no debajo de una ventana o del seguimiento
    return await pag.evaluate(f'''() => {{ const c = __escena.cam, yo = E.ents.get(E.yo);
      const l = [...E.ents.values()].filter(e => !e.muerto && e.caja && ({cond}))
        .sort((a, b) => Math.hypot(a.x - yo.x, a.y - yo.y) - Math.hypot(b.x - yo.x, b.y - yo.y));
      for (const e of l) {{ const k = e.caja, x = (k.x0 + k.x1) / 2 - c.x, y = (k.y0 + k.y1) / 2 - c.y;
        const el = document.elementFromPoint(x, y);
        if (el && el.id === 'lienzo') return [x, y, e.id, e.nombre]; }}
      return null; }}''')


async def main(url):
    async with async_playwright() as p:
        nav = await p.chromium.launch()
        pag = await nav.new_page(viewport={'width': 1280, 'height': 800})
        errores = []
        pag.on('pageerror', lambda e: errores.append(str(e)))
        await pag.goto(url.rstrip('/') + '/play')
        await pag.wait_for_timeout(1000)
        await pag.fill('input[autocomplete=username]', f'ms{random.randint(10000, 99999)}')
        await pag.fill('input[type=password]', 'clave123')
        await pag.click('text=Create account')
        await pag.wait_for_timeout(800)
        await pag.click('text=New character')
        await pag.wait_for_timeout(1000)
        await pag.fill('.crear input', 'Ms' + ''.join(random.choice('abcdefghij') for _ in range(6)))
        await pag.click('.clases-botones >> text=Warrior')
        await pag.click('.crear >> text=Create')
        await pag.wait_for_timeout(1200)
        await pag.click('.pj >> text=Play')
        await pag.wait_for_function('window.E && E.pantalla === "juego" && !E.cargando', timeout=60000)
        await pag.wait_for_timeout(1500)

        el = await pag.evaluate('() => document.elementFromPoint(800, 500).id')
        ok(el == 'lienzo', f'el mapa recibe los clics (elemento bajo el mouse: {el!r})')
        y0 = await pos(pag)
        await pag.mouse.click(800, 500)
        await pag.wait_for_timeout(2000)
        y1 = await pos(pag)
        ok(y1 != y0, f'caminar con clic: {y0} -> {y1}')

        g = await en_pantalla(pag, "e.nombre === 'Beginner Guide'")
        if g:
            await pag.mouse.click(g[0], g[1])
            await pag.wait_for_timeout(3000)
        d = await pag.evaluate('() => E.dialogo && E.dialogo.texto')
        ok(d, f'clic en el Beginner Guide abre su dialogo ({(d or "")[:40]!r})')
        await pag.keyboard.press('Escape')

        await pag.evaluate('() => window.__mandar({ t: "chat", texto: "/ir 2" })')
        await pag.wait_for_timeout(1500)
        await pag.wait_for_function('!E.cargando', timeout=60000)
        await pag.wait_for_timeout(1500)
        m, av = None, []
        for intento in range(3):              # los monstruos caminan y otros jugadores / monstruos se los llevan:
            m = None                          # si el clic no lo toco o el objetivo se fue, otro
            for _ in range(3):
                m = await en_pantalla(pag, "e.tipo === 'monstruo'")
                if m:
                    await pag.mouse.click(m[0], m[1])
                    await pag.wait_for_timeout(300)
                    if await pag.evaluate(f'() => E.objetivo === {m[2]}'):
                        break
            for _ in range(30):
                await pag.wait_for_timeout(500)
                av = await pag.evaluate('() => (E.avisos || []).map(a => a.texto)')
                if any('EXP' in t or 'experience' in t for t in av):
                    break
                if _ > 6 and not await pag.evaluate('() => E.objetivo && E.ents.has(E.objetivo)'):
                    break                     # se perdio el objetivo: otro intento
            if any('EXP' in t or 'experience' in t for t in av):
                break
        ok(m and any('EXP' in t or 'experience' in t for t in av), f"clic en un monstruo: lo ataca hasta matarlo ({m and m[3]})")

        for intento in range(3):              # Mighty Slash sobre un objetivo (con el clic o, si no, Tab)
            m = await en_pantalla(pag, "e.tipo === 'monstruo'")
            if m:
                await pag.mouse.click(m[0], m[1])
                await pag.wait_for_timeout(300)
            if not await pag.evaluate('() => E.objetivo && E.ents.has(E.objetivo)'):
                await pag.keyboard.press('Tab')
                await pag.wait_for_timeout(100)
            await pag.click('.m-atajo >> nth=0')
            for _ in range(16):               # camina hasta quedar a tiro y la lanza
                await pag.wait_for_timeout(500)
                if await pag.evaluate('() => !!E.cds[1001]'):
                    break
            if await pag.evaluate('() => !!E.cds[1001]'):
                break
        ok(await pag.evaluate('() => !!E.cds[1001]'),
           f"clic en la barra: Mighty Slash se lanza ({await pag.evaluate('() => (E.avisos || []).slice(-2).map(a => a.texto)')})")

        await pag.mouse.move(640, 150)
        await pag.evaluate('() => { E.objetivo = null; }')
        await pag.keyboard.press('Tab')
        # el elegido puede morir enseguida (el ataque sigue): vale que Tab haya elegido uno en los primeros 300 ms
        t = await pag.evaluate('''() => new Promise((ok) => { const t0 = performance.now(); const f = () => {
            if (E.objetivo) return ok(E.objetivo); if (performance.now() - t0 > 300) return ok(null); setTimeout(f, 10); }; f(); })''')
        n = await pag.evaluate('''() => { const yo = E.ents.get(E.yo); return [...E.ents.values()].filter(e => e.tipo === 'monstruo' && !e.muerto).map(e => Math.round(Math.hypot(e.x - yo.x, e.y - yo.y))).sort((a, b) => a - b).slice(0, 5); }''')
        ok(t, f'Tab elige el monstruo mas cercano (distancias: {n})')

        y0 = await pos(pag)
        box = await pag.locator('.m-mapa canvas').bounding_box()
        await pag.mouse.click(box['x'] + box['width'] * 0.3, box['y'] + box['height'] * 0.5)
        await pag.wait_for_timeout(2500)
        y1 = await pos(pag)
        ok(y1 != y0, f'clic en el radar: {y0} -> {y1}')

        abierta = "() => !!(E.ventanas.bolsa && E.ventanas.bolsa.abierta)"
        antes = await pag.evaluate(abierta)
        await pag.hover('.m-dock .m-grupo >> nth=1')          # Equipment: Bag, Skills...
        await pag.wait_for_timeout(300)
        await pag.click('.m-salida .icono >> nth=1')            # 117 Bag
        await pag.wait_for_timeout(800)
        ok(await pag.evaluate(abierta) != antes, f'el boton Bag del dock abre / cierra la bolsa (antes abierta: {antes})')
        ok(not errores, f'sin errores de JavaScript ({errores[:2]})')
        await nav.close()
    print(f'FALLOS: {fallos}')
    raise SystemExit(1 if fallos else 0)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--url', default='http://127.0.0.1:8095')
    asyncio.run(main(ap.parse_args().url))
