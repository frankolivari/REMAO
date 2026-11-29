# Development

[← README](../README.md) · [Architecture](ARCHITECTURE.md) · [Contributing](../CONTRIBUTING.md)

## Repository layout

| Path | Content |
|---|---|
| `game/server/` | The game server: protocol, world, systems, content access |
| `game/web/` | The browser client (no build step) |
| `game/content/import_mao.py` | Builds `content.db` from the client XML tables |
| `game/content/import_al2tw.py` | Adds the AL2 TW layer to `content.db` (see below) |
| `game/tests/` | End-to-end tests (`prueba_*.py`) and audits (`auditar_*.py`) |
| `server/` | Asset decoders and the resource store reader shared with RE:AO |
| `tools/` | Client tooling: `export_resources.py`, pak extraction, Lua decompilation helpers, script viewer |
| `docs/` | This documentation |
| `export_ao/` | Export of the 152 instances as an editable package |

## Conventions

- **Code and comments are in Spanish** (the project's working language); player-facing text is in English; this
  documentation is in English.
- **Do not invent data.** Every value comes from the client (tables, scripts, decompiled UI) and the comment says
  where. When the client does not say, add a rule to `REGLAS` with an `(h)` comment instead of a magic number.
- **No client content in the repository.** Never commit anything under the paths ignored by `.gitignore`.

## Tests

Each system has an end-to-end test that starts its own server on a free port and plays through the feature over
the WebSocket protocol:

```bash
python3 game/tests/prueba_juego.py        # the core loop: login, walk, fight, portals, quests, classes
python3 game/tests/prueba_items.py        # item use
python3 game/tests/prueba_mall.py         # Item Mall
python3 game/tests/prueba_logros.py       # achievements
# … one prueba_*.py per system
```

Audits: `auditar_mapas.py` (map consistency), `auditar_efectos.py` / `auditar_habilidades.py` (every skill),
`recorrer_etapas.py` (clears every instance with a GM bot). Browser tests use Playwright (`prueba_mouse.py`,
`capturas.py`).

## The own world

Starfall Vale (`game/mundo`, `game/server/propio.py`) runs on the same engine as the MAO pack. Its data is written
in `game/mundo/datos/*.json` and loaded with the same import steps as MAO's tables, so every system reads it the same
way. See [OWN_WORLD.md](OWN_WORLD.md). When a system needs MAO-only files (the DotA battlefield, the client windows,
`magic.so`), it must degrade quietly in the own world: check `mao.MUNDO` or catch the missing file.

## Texts and translation

The client's English is a machine translation. REMAO never edits `content.db` for that: `game/server/traducciones.py`
puts a layer in front of every text the game shows.

1. Item and skill descriptions are unwrapped (the client breaks lines by hand at about 40 characters).
2. The glossary in `game/content/traducciones.json` (part of the local MAO pack: it rewrites IGG text, so it is not
   in the repository) fixes recurring wording everywhere ("physical strength" → HP,
   "esoteric grid" → Mystery slot, the many spellings of the Diamond, "props" → items…).
3. Per-text overrides by type and id: the curated ones in the same file (the beginner tutorial is rewritten there)
   and the CMS corrections (`cms.db`, table `traducciones`), which win.

Keys: texts name the original shortcuts (`Alt+B`, `(Insert)`); the client shows each player's own key from
Options → Controls instead (`teclas.js`, `conTeclas`). Write new texts the same way.

## The AL2 TW layer

The Taiwanese client of 天使之戀2 (AL2 TW 8.1.2.1, [survey](research/AL2_TW_CLIENT.md)) has content MAO never got:
31 maps (three Lv 270+ story regions, pet training grounds, event instances), 225 monsters, 3,389 items, 975 skills,
279 quests, 1,938 pet rows, 335 achievements, 121 costumes, 362 Item Mall entries. REMAO adds it as a separate layer,
**only where MAO has nothing** (an id MAO doesn't have), and MAO stays the base.

- **Assets** (`server/sources.py`): with the AL2 TW paks (`update22` … `UPDATE26`) in `../_AL2_TW_Client` next to the
  repository (or the folder in `REMAO_AL2TW`; `REMAO_AL2TW=0` turns it off), the 10,369 files MAO doesn't have are
  added to MAO's index (sprites, icons, maps, radars, music, brushes). The object definitions (`char*.obd`,
  `npc.obd`, `common.obd`, `mapobj.obd`, `robotride.obd`), the icon lists, the brush order and the mounts in
  `chardef.xml` are merged: MAO's file plus AL2's rows with new ids. Nothing MAO already shows changes. This layer
  uses its own cache folder (`web_cache/sources/mao/v1_al2tw`).
- **Content**: `python3 game/content/import_al2tw.py` (after `import_mao.py`) builds `corpus/content_al2tw.db` from
  the AL2 paks and adds the new rows to `content.db`, each one listed in the table `capas` so the layer can be turned
  off or removed (`--quitar`). `--solo-en` only reapplies the translation.
- **Translation**: the rows are Traditional Chinese. `game/content/al2tw_en.json` (local, not in the repository) holds the provisional English
  (names, descriptions, quest and dialogue text, made with MAO's English as translation memory); the import writes
  it into the rows and keeps the Chinese in `datos._zh`. GMs correct names from the CMS (*Translation*).
- **Numbers**: quest and stage rewards are multiplied like MAO's update22 did to its own rows (`FACTORES` in the
  import; AL2's official values stay in `datos._al2tw_oficial`).
- **On / off**: the rule `al2tw_activo` (CMS → Rules, off by default). Off, the layer's maps, quests,
  achievements, Item Mall entries, boss list entries and card / scroll / emote lists are hidden; items and monsters
  stay readable so nothing breaks for a character that already has something from it.

## Adding a system

1. Find the data: client tables (`content.db`), window layouts (`wnd*.xml`), the Lua that drives the window
   (`extracted_luas/`) and, when needed, the executable (see [REVERSE_ENGINEERING.md](REVERSE_ENGINEERING.md)).
2. Server module in `game/server/`, messages registered in `session.JUEGO`.
3. Window in `game/web/js/` (Modern and Classic).
4. A `prueba_<system>.py` test, and a line in [SYSTEMS.md](SYSTEMS.md).

## Performance

Measured in the cloud test machine (headless Chromium without a GPU, Python 3.13):

- **Server**: with 12 players standing on a monster map for 70 s, the server spends ~80 % of the time idle in
  `epoll`. The hot path was `Mapa.jugadores()`, called by every monster's aggro check on every tick and scanning all
  entities (5.6 % of the CPU, 18 M `isinstance` calls); it now returns a set kept up to date by `poner` / `quitar`.
- **Client**: JavaScript is under 1 % of a frame (`cuadro`, `pintar`, Preact). The rest is the browser rasterising the
  2D canvas, plus ~4 % uploading the frame to WebGL for the HD-2D filter. The canvas renders at 1x by default
  (*Options → HiDPI* for Retina), the glass blur is opt-in, and the HD-2D filter switches itself off when it costs more
  than 24 ms per frame.

To profile the server: `MAO_DEBUG=1 python3 tools/perfil_servidor.py 70` runs it under `cProfile` for 70 seconds and
prints the hottest functions; meanwhile `python3 tools/carga.py 8095 12 40` connects 12 test players for 40 seconds. To profile the client: Chrome's
Performance panel, or `Profiler.start` / `Profiler.stop` over the DevTools protocol from Playwright.
