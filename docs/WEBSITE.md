# Website

[← README](../README.md) · [CMS](CMS.md) · [Gameplay](GAMEPLAY.md)

The game server also serves the public website:

![The REMAO landing page](img/website.png)

| Path | Page |
|---|---|
| `/` | Landing page: full-screen key art (the six heroes on the marble plaza of Celestial Athens), the six classes with portrait tabs, the world, the week of scheduled battles as a day grid (Holy Battlefield, city wars, True or False; `/api/site/eventos`) with the guild that holds each city, a Hall of Fame preview, the latest news and a closing banner |
| `/news` | All news posts (written in the [CMS](CMS.md), Markdown) |
| `/rankings` | Top characters by level, wealth and achievements, and top guilds |
| `/database` | Search every item, monster and map; item pages show attributes and where to get it (Item Mall, NPC shops, monsters); monster pages show stats, drops and maps |
| `/account` | Sign in or create an account, see your characters and balances, change your password, jump into the game or the CMS |
| `/play` | The game |
| `/cms` | The [CMS](CMS.md) |

## Design

The site looks like an official Angels Online page: painted key art and a fine interface on top.

- **Art**: the six heroes together on the marble plaza of Celestial Athens (day and night) as the hero and the closing
  banner, one splash per class, each with a full armour set and a weapon, in the class selector (with round portraits
  cut from the splash), a framed splash in the feature section and in each inner page header, and a panoramic sky for
  the inner pages. It is original art generated with AI (Gemini / Nano Banana) using a reference image only for the
  painting style; **the website ships no asset from the game client**. Item icons on the database pages are served by
  the game server from your local resource store, like the game itself.
- **Type**: Cormorant Garamond for titles and the logo (gold gradient), Plus Jakarta Sans for text.
- **Colour**: sky blue, cherry pink, halo gold and a plum ink on a pale sky white; the dark theme swaps in the night art.
- **Controls**: gold gradient primary buttons with an inner highlight, glass secondary buttons over the art, tabs with
  the gold pill, round class portraits.
- **Motion**: petals falling over the hero; it stops with `prefers-reduced-motion`.

To make new art:

1. Generate the images listed in `tools/arte_prompts.md` (or run `python3 tools/generar_arte.py` with a paid Gemini
   API key in `.clave_gemini`) and save them in `arte_generado/` with the names given. The folder is not in git.
2. `python3 tools/arte_render.py` converts them to `game/web/site/img/*.webp` and cuts the class portraits (face boxes
   in `tools/arte_recortes.json`). A missing night version is made by darkening the day one.

The theme follows the system unless the visitor picks one with the moon button.

## Files

```
game/web/site/
  img/           the art the pages use (WebP), made by tools/arte_render.py from arte_generado/
  site.css       design tokens (light + dark), components, hero, class panel, week grid, inner pages
  site.js        header, footer, theme, parallax, inner-page headers, class portraits, session helpers, tiny Markdown
  portada.js     the landing page: hero, classes, world, week grid, Hall of Fame, news, closing banner
  index.html  news.html  rankings.html  database.html  account.html
```

The data comes from the JSON routes in `game/server/rutas_web.py` (`/api/site/*`, `/api/auth/*`, `/api/cuenta`).
Signing in on the website also signs you in to the game: `/play` reuses the same token and goes straight to character
selection.
