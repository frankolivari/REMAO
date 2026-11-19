# Development

[← README](../README.md) · [Architecture](ARCHITECTURE.md) · [Contributing](../CONTRIBUTING.md)

## Repository layout

| Path | Content |
|---|---|
| `game/server/` | The game server: protocol, world, systems, content access |
| `game/web/` | The browser client (no build step) |
| `game/content/import_mao.py` | Builds `content.db` from the client XML tables |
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

## Adding a system

1. Find the data: client tables (`content.db`), window layouts (`wnd*.xml`), the Lua that drives the window
   (`extracted_luas/`) and, when needed, the executable (see [REVERSE_ENGINEERING.md](REVERSE_ENGINEERING.md)).
2. Server module in `game/server/`, messages registered in `session.JUEGO`.
3. Window in `game/web/js/` (Modern and Classic).
4. A `prueba_<system>.py` test, and a line in [SYSTEMS.md](SYSTEMS.md).
