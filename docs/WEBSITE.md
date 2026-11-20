# Website

[← README](../README.md) · [CMS](CMS.md) · [Gameplay](GAMEPLAY.md)

The game server also serves the public website:

![The REMAO landing page](img/website.png)

| Path | Page |
|---|---|
| `/` | Landing page: the hero (a floating island with a warrior, a priest and a mage, their pets and the section links as hanging cloud signs), the six classes with a portrait selector, the world, the week of scheduled battles as a day grid (Holy Battlefield, city wars, True or False; `/api/site/eventos`) with the guild that holds each city, a Hall of Fame preview and the latest news |
| `/news` | All news posts (written in the [CMS](CMS.md), Markdown) |
| `/rankings` | Top characters by level, wealth and achievements, and top guilds |
| `/database` | Search every item, monster and map; item pages show attributes and where to get it (Item Mall, NPC shops, monsters); monster pages show stats, drops and maps |
| `/account` | Sign in or create an account, see your characters and balances, change your password, jump into the game or the CMS |
| `/play` | The game |
| `/cms` | The [CMS](CMS.md) |

## Design

The site is drawn like an illustrated storybook of the Angels Online sky at dawn. The characters carry it:
**six original chibi angels, one per starting class** (Warrior, Hunter, Mage, Priest, Spellsword, Fighter), plus three
pets (a winged cloud puff, a star bunny and a baby dragon) and floating islands with a small temple. They appear in the
hero, in the class selector (big figure plus round portraits), in the Hall of Fame and the account page (each character
gets the portrait of its base class), at the top of every inner page and in the closing banner.

- **Type**: Marcellus (classical, like the inscriptions on a temple of the gods) for titles, M PLUS Rounded 1c for text.
- **Colour**: indigo ink `#2f2a55` (the same line as the drawings), halo gold `#f4c24e`, dawn rose, lilac and sky blue.
  The dark theme turns the sky into a night with stars and a moon.
- **Ink line**: buttons, tabs, portraits and the search field share the characters' ink outline and a short drop,
  like stickers, so the interface and the art read as one.
- **Motion**: one orchestrated moment (the three heroes drop onto the island in turn), then only gentle idling: wings
  flap, the priest levitates, the signs sway, clouds drift with parallax. Everything stops with `prefers-reduced-motion`.

All the art is original SVG drawn in code (`arte.js`); **the website ships no asset from the game client**. Item icons
on the database pages are served by the game server from your local resource store, like the game itself.

The theme follows the system unless the visitor picks one with the moon button.

## Files

```
game/web/site/
  arte.js        the art: angel(class), portrait crops, pets, the floating island, the cloud edge
  site.css       design tokens (light + dark), components, sky, signs, class stage, week grid
  site.js        header, footer, theme, parallax, inner-page skies, class portraits, session helpers, tiny Markdown
  portada.js     the landing page: hero scene, class selector, world, week grid, Hall of Fame, news
  index.html  news.html  rankings.html  database.html  account.html
```

The data comes from the JSON routes in `game/server/rutas_web.py` (`/api/site/*`, `/api/auth/*`, `/api/cuenta`).
Signing in on the website also signs you in to the game: `/play` reuses the same token and goes straight to character
selection.
