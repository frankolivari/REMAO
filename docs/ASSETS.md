# Assets and the resource store

[← README](../README.md) · [Setup](SETUP.md) · [Architecture](ARCHITECTURE.md)

## Principle

REMAO ships **code and its own world**. Starfall Vale's art, music and sounds (`game/mundo/arte/`) were made for REMAO
by the tools in `tools/arte3d`, `tools/mundo` and `tools/sonido` and are part of the repository
([OWN_WORLD.md](OWN_WORLD.md)). Everything that comes from the original client — sprites, maps, music, sounds, data
tables, UI layouts — is IGG's property and is read from a copy of the client the player owns. To make the game
independent of that copy, the client is converted **once** into a local store, `resources/`, that is never
committed (see [`.gitignore`](../.gitignore)).

## Pipeline

```
MAO client (.pak archives, loose XML)
        │  tools/export_resources.py exportar           (once)
        ▼
resources/  ── index.sqlite + blobs/mao-NNN.bin          (content-addressed, ~3.9 GB)
        │  server/resources.py (Almacen.leer)           (at run time, read-only)
        ▼
server/assets.py  ── decodes .shp/.spr/.obd/.mpc/.wav/.ogg on demand
        │
        ▼
web_cache/  ── decoded PNG/JSON (sprites, map tiles, icons, UI pieces), rebuilt automatically
        │  game/server/main.py  /api/...
        ▼
browser (game/web)
```

## Store format

`resources/` is shared with the RE:Angels Online project (same reader, `server/resources.py`):

| File | Content |
|---|---|
| `index.sqlite` | `capas` (one layer per `.pak`, in client patch order), `entrada` (source, layer, path → sha256), `blob` (sha256 → segment, offset, size, method) |
| `blobs/mao-000.bin …` | Append-only segments of up to 512 MiB. Each blob is the file's raw deflate stream copied from the `.pak` (or stored as is). |
| `MANIFEST.json`, `manifest.tsv.gz` | Hashes and counts, written by `export_resources.py manifiesto` |

Every version of every file is kept (one layer per patch); readers overlay the layers in patch order, exactly
like the client overlays its `.pak` files. Identical contents are stored once.

## Adding newer client content

A newer client or patch is exported the same way: its `.pak` files become new layers on top of the existing
ones. Nothing already working is overwritten; the newest layer wins, as in the original client.

## What is never published

The client, `resources/`, `web_cache/`, `game/content/content.db`, `extracted/`, `corpus/`, decompiled Lua
(`extracted_luas/`) and player data. The repository's `.gitignore` covers all of them.
