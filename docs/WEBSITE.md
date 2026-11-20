# Website

[← README](../README.md) · [CMS](CMS.md) · [Gameplay](GAMEPLAY.md)

The game server also serves the public website:

![The REMAO landing page](img/website.png)

| Path | Page |
|---|---|
| `/` | Landing page: full-screen painted key art (the marble plaza of Celestial Athens with cherry trees, and the Warrior, Priest and Mage), the six classes with portrait tabs, the world, the week of scheduled battles as a day grid (Holy Battlefield, city wars, True or False; `/api/site/eventos`) with the guild that holds each city, a Hall of Fame preview, the latest news and a closing banner with all six heroes |
| `/news` | All news posts (written in the [CMS](CMS.md), Markdown) |
| `/rankings` | Top characters by level, wealth and achievements, and top guilds |
| `/database` | Search every item, monster and map; item pages show attributes and where to get it (Item Mall, NPC shops, monsters); monster pages show stats, drops and maps |
| `/account` | Sign in or create an account, see your characters and balances, change your password, jump into the game or the CMS |
| `/play` | The game |
| `/cms` | The [CMS](CMS.md) |

## Design

The site looks like an official Angels Online page: painted, full-screen key art and a fine interface on top.

- **Art**: six original heroes, one per starting class, each with a full armour set and a weapon (winged helm, plate and
  greatsword; ranger cap, leather and bow; star hat, robe and moon staff; halo, wings, vestments and holy staff; long coat
  and crystal sword; martial vest, gauntlets and spear), plus painted backgrounds: the plaza at day and at night, and a
  shorter sky for the inner pages. Style: warm brown line art, airbrushed and cel shading, glossy metal, rim light,
  bloom, drifting cherry petals.
- **Type**: Cormorant Garamond for titles and the logo (gold gradient), Plus Jakarta Sans for text.
- **Colour**: sky blue, cherry pink, halo gold and a plum ink on a pale sky white; the dark theme swaps in the night art.
- **Controls**: gold gradient primary buttons with an inner highlight, glass secondary buttons over the art, tabs with
  the gold pill, round class portraits.
- **Motion**: petals falling over the hero and the Priest floating; everything stops with `prefers-reduced-motion`.

All the art is original (drawn in SVG code in `game/web/site/arte/`, rendered to `game/web/site/img/*.webp` with
`tools/arte_render.py`); **the website ships no asset from the game client**. Item icons on the database pages are
served by the game server from your local resource store, like the game itself.

To change the art, edit the drawing modules and re-render (a static server on `game/web` is enough):

```
python3 -m http.server 8096 --bind 127.0.0.1 --directory game/web &
python3 tools/arte_render.py              # everything, or: warrior mage portada_dia ...
```

The renderer paints each drawing in Chromium at 2x, adds the finish (outer contour, rim light, bloom, colour grade)
and writes the figure (900 x 1440), the class portrait and the backgrounds as WebP.

The theme follows the system unless the visitor picks one with the moon button.

## Files

```
game/web/site/
  arte/          the drawings: pintura.js (painting helper), partes.js (face, hair, metal, cloth), one module per
                 class (guerrero, cazadora, maga, sacerdotisa, espadachin, luchador), escenas.js (backgrounds)
  img/           the rendered WebP files the pages use
  site.css       design tokens (light + dark), components, hero, class panel, week grid, inner pages
  site.js        header, footer, theme, parallax, inner-page headers, class portraits, session helpers, tiny Markdown
  portada.js     the landing page: hero, classes, world, week grid, Hall of Fame, news, closing banner
  index.html  news.html  rankings.html  database.html  account.html
```

The data comes from the JSON routes in `game/server/rutas_web.py` (`/api/site/*`, `/api/auth/*`, `/api/cuenta`).
Signing in on the website also signs you in to the game: `/play` reuses the same token and goes straight to character
selection.
