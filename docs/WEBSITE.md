# Website

[← README](../README.md) · [CMS](CMS.md) · [Gameplay](GAMEPLAY.md)

The game server also serves the public website:

![The REMAO landing page](img/website.png)

| Path | Page |
|---|---|
| `/` | Landing page: the sky with parallax clouds, floating islands and hanging cloud signs, features, live numbers, the battle calendar (next Holy Battlefield, city wars with the guild that holds each city, True or False; `/api/site/eventos`), latest news |
| `/news` | All news posts (written in the [CMS](CMS.md), Markdown) |
| `/rankings` | Top characters by level, wealth and achievements, and top guilds |
| `/database` | Search every item, monster and map; item pages show attributes and where to get it (Item Mall, NPC shops, monsters); monster pages show stats, drops and maps |
| `/account` | Sign in or create an account, see your characters and balances, change your password, jump into the game or the CMS |
| `/play` | The game |
| `/cms` | The [CMS](CMS.md) |

## Design

The design follows the same line as the RE:AO website: minimal, two inks that swap between light and dark (white and an
almost-black grey), Poppins, pill buttons and generous spacing. On top of that it is decorated in the cartoony style of
Angels Online: a sky with clouds in three parallax depths (they follow the scroll and, slightly, the mouse), a sun by day and
a moon with twinkling stars by night, floating islands, and the section links as cloud signs hanging from ropes that
sway. Grey bands get a cloud edge.

All the art is original SVG drawn in code; **the website ships no asset from the game client**. Item icons on the
database pages are served by the game server from your local resource store, like the game itself.

Motion respects `prefers-reduced-motion`, and the theme follows the system unless the visitor picks one with the
moon button.

## Files

```
game/web/site/
  site.css       design tokens (light + dark), components, sky, signs
  site.js        header, footer, theme, parallax, reveal-on-scroll, session helpers, tiny Markdown
  portada.js     the landing page sky and live data
  index.html  news.html  rankings.html  database.html  account.html
```

The data comes from the JSON routes in `game/server/rutas_web.py` (`/api/site/*`, `/api/auth/*`, `/api/cuenta`).
Signing in on the website also signs you in to the game: `/play` reuses the same token and goes straight to character
selection.
