# Setup

[← README](../README.md) · [Assets](ASSETS.md) · [Architecture](ARCHITECTURE.md) · [Gameplay](GAMEPLAY.md)

## Requirements

| | |
|---|---|
| Python | 3.10 or newer. The server only uses the standard library. |
| Browser | A current Chrome, Edge, Firefox or Safari. WebGL is used for the optional HD-2D filter. |

That is all REMAO needs: `./run_game.sh` serves **Starfall Vale**, REMAO's own world ([OWN_WORLD.md](OWN_WORLD.md)).

On **Windows**, install Python from [python.org](https://www.python.org/downloads/) (tick *Add python.exe to PATH*)
and double-click `play_windows.bat`: it starts the server and opens http://127.0.0.1:8095/ in the browser. Keep its
window open while playing. To use the CMS, create an account in the game, double-click `make_gm_windows.bat`, type
the account name, sign in again and open http://127.0.0.1:8095/cms.

## The Myth Angels Online pack (optional)

To play the original game's content you need a Myth Angels Online (天使之戀2 Online 7.7.8.4) installation, about
4 GB of disk for the resource store and up to 1 GB of decoded caches.

If someone who has the client gives you a ready-made pack (`REMAO_MAO_pack.zip`: `resources/`, `content.db` and
the English layers, made with `zip -0` from their copy), you can skip steps 1 and 2: extract it into the REMAO folder
(on Windows, put it in Downloads and double-click `install_mao_pack.bat`). The pack is IGG data: share it privately,
never in the repository.

### 1. Build the resource store (once)

REMAO never reads the client while it runs. Instead, `tools/export_resources.py` copies everything it needs
from the client's `.pak` archives into `resources/`, a content-addressed store that lives next to the code and
is ignored by git. See [ASSETS.md](ASSETS.md) for the format.

```bash
python3 tools/export_resources.py exportar --cliente-mao /path/to/MAO
```

The command works in time slices (140 s by default) and is resumable: run it again until it prints `LISTO`.
On a laptop the whole client (≈4.8 GB of `.pak` files) takes two or three runs. Useful extras:

```bash
python3 tools/export_resources.py estado       # what is in the store
python3 tools/export_resources.py verificar    # compare the store against the .pak directories
```

If `--cliente-mao` is omitted the tool looks in `$MAO_CLIENTE`, `~/Downloads/MAO`, `../MAO` and
`../_MAO_Original_Client`.

### 2. The content database

`game/content/content.db` holds every data table of the client (items, monsters, NPCs, maps, quests, shops,
skills…) translated into columns the server uses. It is built from the client's XML by
`game/content/import_mao.py`; `run_game.sh` builds it automatically the first time it finds the client. Like the
store, it is derived from IGG data and is not committed.

The curated English layers for MAO's own texts (`game/content/traducciones.json`, and `game/content/al2tw_en.json`
for the AL2 TW import) are part of the local pack too: they rewrite IGG text, so they are not in the repository.
Put them in `game/content/` if you have them; without them the client's own English is shown.

## 3. Run

```bash
./run_game.sh                                  # website http://127.0.0.1:8095/ · game /play · CMS /cms
python3 game/server/main.py --puerto 9000      # another port
python3 game/server/main.py --debug            # enables GM / debug chat commands for every account
```

| Variable | Default | Meaning |
|---|---|---|
| `REMAO_MUNDO` | `auto` | `propio` (Starfall Vale), `mao` (the MAO pack) or `auto` (the MAO pack when it is installed) |
| `MAO_PUERTO` / `--puerto` | `8095` | HTTP + WebSocket port |
| `MAO_HOST` / `--host` | `127.0.0.1` | Interface to listen on. Keep it local unless you know what you are sharing. |
| `MAO_DEBUG` / `--debug` | off | GM commands for everyone (see [GAMEPLAY.md](GAMEPLAY.md#gm-and-debug-commands)) |
| `REMAO_RECURSOS` | `resources/` | Resource store location; `0` forces reading the client `.pak` files instead |
| `MAO_CLIENTE` | auto | Client folder, only used when there is no store |
| `AO_CACHE_FUENTES` | `web_cache/sources/` | Where decoded sprites, maps and icons are cached |

Player data (accounts, characters) lives in `game/data/saves.db` (MAO pack) or `game/data_mundo/saves.db`
(Starfall Vale); `MAO_DATOS` moves it.

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| Green or empty boxes instead of characters | The store or the client was not found. Check the server log line that says where assets come from. |
| Old graphics after an update | Hard-reload the page (Cmd/Ctrl + Shift + R). Asset URLs carry a version, caches are invalidated on purpose. |
| Low frame rate | Options → Graphics: turn off *HD-2D filter*, keep *HiDPI rendering* off. |
| `content.db` missing | Run `python3 game/content/import_mao.py` (needs the client or `extracted/` XML once). |

## Tests

See [DEVELOPMENT.md](DEVELOPMENT.md#tests).

## Game Master and CMS

Make an account a Game Master to use the [CMS](CMS.md) at `/cms`:

```bash
python3 game/server/cms.py gm <account>
```
