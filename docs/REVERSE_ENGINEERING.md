# Reverse engineering notes

[← README](../README.md) · [Assets](ASSETS.md) · [Architecture](ARCHITECTURE.md)

The game executable is `bao.dat` (the `.exe` is only the launcher). It shares its engine with Angels Online, so
the decoders and much of the knowledge of the RE:Angels Online project apply directly.

| Topic | Where |
|---|---|
| Client, protocol, login, opcodes (Spanish) | [01_CLIENTE_Y_PROTOCOLO.md](01_CLIENTE_Y_PROTOCOLO.md), `opcodes_s2c.tsv`, `opcodes_c2s.tsv` |
| `.pak` archives | `tools/extract_paks.py`, `server/resources.py` |
| Sprites `.spr`/`.shp`/`.obd` | `server/assets.py` |
| Maps `.mpc` (objects, events, generators, scripts) | `server/assets.py`, `game/content/import_mao.py`, `tools/guion.py` |
| UI windows `wnd*.xml` + Lua | `tools/wnd_dump.py`, `tools/wnd_render.py`, `tools/decompilar_luas.py` |
| Skill effects `magic.so` / `effect.so` | `server/fx.py`, `game/web/js/script_fx.js` |
| The game binary (`bao.dat`): loader, tick rate, movement units, ranges, hit results, server message table, and what it says about REMAO's `(h)` rules | [re/MAO_CLIENT_BINARY.md](re/MAO_CLIENT_BINARY.md) |
| The Taiwanese 8.1.2.1 client: installer format, new content, import plan | [research/AL2_TW_CLIENT.md](research/AL2_TW_CLIENT.md) |

Highlights:

- **Login 0x0002** sends the password Blowfish-encrypted with a fixed key (`tools/login_0002.py`).
- **Character creation 0x0003** carries the class at offset 8; the creation screen accepts classes 1, 2, 3, 4, 13
  and 16.
- 196 server messages in the `CStageProc` table and 118 client messages are catalogued; matching them one by one
  with Angels Online is pending, and is required for the original client to connect to REMAO.
