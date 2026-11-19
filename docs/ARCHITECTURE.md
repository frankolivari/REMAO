# Architecture

[← README](../README.md) · [Setup](SETUP.md) · [Assets](ASSETS.md) · [Development](DEVELOPMENT.md)

```
browser ──HTTP──▶ game/server/main.py ──▶ server/web.py      /api/* graphics (decoded on demand, cached)
        ◀─WS JSON─▶ game/server/session.py                    one Sesion per connection
                          │
                          ├─ world.py        maps, entities, movement, combat ticks, map scripts
                          ├─ content.py      read-only game data (content.db) + rules (REGLAS)
                          ├─ saves.py        accounts and characters (game/data/saves.db)
                          └─ one module per system: items, habilidades, etapas, mascotas, gremio, mall …
        ──HTTP JSON─▶ game/server/rutas_web.py ──▶ cms.py      website (/api/site), accounts (/api/auth, /api/cuenta),
                                                               CMS (/api/cms): content edits, rules, players, news
```

Pages: `/` website (`game/web/site/`), `/play` the game (`game/web/index.html`), `/cms` the CMS (`game/web/cms/`).
See [WEBSITE.md](WEBSITE.md) and [CMS.md](CMS.md).

## Server (`game/server/`)

- **Standard library only.** `main.py` is an `asyncio` HTTP + WebSocket server. It serves the web client, the
  graphics API and the game socket on one port.
- **`mao.py`** wires the asset decoder (`server/assets.py`, shared with RE:AO) to MAO: Big5 XML, MAO stage
  table, sprite folders, and the resource store.
- **`content.py`** exposes `content.db` (built by `game/content/import_mao.py`) with caching, plus `REGLAS`: every
  rule the client does not contain, each marked `(h)` (hypothesis) and overridable.
- **`world.py`** owns maps (`Mapa`), entities (`Jugador`, `Monstruo`, `Npc`, `Recurso`), A* pathing, generators,
  the 0.1 s tick, map events and instance copies.
- **`session.py`** is the protocol: every client message `{t: …}` maps to a `c_<t>` method; JSON messages go back
  the same way. The list of accepted messages is `JUEGO`.
- **`script.py`** interprets the NPC dialogue scripts (`.mpc` section 15) and **`guion_mapa.py`** the map event
  actions and conditions defined by the client's `eventdef.xml`.
- **Systems** live in their own modules (`items.py`, `habilidades.py`, `etapas.py`, `mascotas.py`, `gremio.py`,
  `mall.py`, `logros.py`, `estrellas.py`, …). See [SYSTEMS.md](SYSTEMS.md).

## Web client (`game/web/`)

- No build step: Preact + htm as ES modules from `game/web/vendor/`.
- **`js/scene.js`** draws the world on a 2D canvas (ground blocks with the client's brush masks, objects with
  their z-order rules, characters as 12-layer paper dolls, effects from `magic.so`), handles the mouse and the
  client-side A* that mirrors the server's line-of-walk rules.
- **`js/hd2d.js`** optional WebGL post-process (depth of field, bloom, grading, vignette).
- **`js/ui.js`, `js/moderno.js`** the interface: the *Modern* HUD and windows; **`js/wnd.js`, `js/hud.js`** render
  the original client windows (`wnd01..08.xml`) for *Classic* mode and for windows not yet rebuilt.
- **`js/state.js`** one global state object `E` with a tiny subscribe/notify loop; **`js/network.js`** the socket.

## Data flow of a frame

1. The server ticks maps every 100 ms and broadcasts only what changed (`mueve`, `golpe`, `vida`, …).
2. The client interpolates movement along the received route (`avanzar`) and renders at the display rate.
3. The UI re-renders on `avisar()` (batched to one animation frame) and every 500 ms for timers.

## Graphics API (selection)

| Route | Returns |
|---|---|
| `/api/sprite/<id>/<action>.json/.png` | Sprite sheet and frame metadata for one action |
| `/api/objeto/<seq>.json/.png` | Map object (static or animated) |
| `/api/mapa/<id>/...` | Map description, ground blocks, radar image |
| `/api/icono/<n>.png`, `/api/icono_skill/<n>.png` | Item and skill icons |
| `/api/ui.json`, `/api/ui/icono/<n>/<state>.png` | Original window layouts and pieces |
