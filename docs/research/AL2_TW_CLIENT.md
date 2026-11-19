[← Research](ALO2_SYSTEMS.md)

# The Taiwanese Angels Love Online 2 client (天使之戀2 TW 8.1.2.1) compared with MAO 7.7.8.4

In November 2026 the current Taiwanese client of 天使之戀2 Online (AL2 TW, UserJoy) was downloaded: the installer
`AL2-TW-Install_V23_8103` (version 8.1.0.3) and two patchers, `baoupdater8100` and `baoupdater8121`. This page covers
how it was unpacked without running any of its programs, how it compares with the MAO client REMAO is built on, and
how REMAO could add its new content as extra layers.

*Survey done 2026-11-19. Every number below was measured on the files. Nothing from the client is in the
repository: the content belongs to UserJoy/IGG and stays in folders next to the repo (see [Where things are](#where-things-are)).*

## Summary

- **Same engine, same formats.** The `.pak` archives, `.mpc` maps, `.spr`/`.shp` sprites, `.obd` definitions and
  the `setting/big5/*.xml` tables use the same formats as MAO. REMAO's own reader (`server/sources.py` +
  `server/assets.py`) opened the AL2 TW client unchanged once the pak list was extended (tests below).
- **MAO is AL2 TW up to update21, plus MAO's own update22.** `music`, `data1`, `update`, `update2`, `update19` and
  `update20` are byte-identical (same MD5). `update21` has the same 6,600 entries with the same CRCs (the AL2 file
  only has 6.3 MB more unreferenced bytes). `update22` differs: MAO ships its own version (English text, its own
  rates, 513 files AL2 doesn't have). AL2 TW then adds **update23, update24, UPDATE25 and UPDATE26** (March 2025 to
  November 2026).
- **New in AL2 TW compared with MAO:** 10,369 files, about 1 GB unpacked (9,133 sprites, 1,170 images, 41 `.mpc` map files, 7 music tracks),
  **37 maps** in `stage.xml` (31 have a map file, plus 5 maps MAO lists but never shipped), **225 monsters**,
  **279 quests** (three Lv 270+ story regions of 93 quests each), **3,315 items** (1,157 of them fashion), **1,938
  pet rows** (54 new pets, 51 base forms), **4,428 skills/effects** (`magic3.xml` is a new file with 3,673 rows),
  335 achievements, 121 costumes, 15 pet formations, 362 mall entries and a new **battle pass** system.
- **Text is Traditional Chinese** (UTF-8 XML). MAO translated the display text and kept the enum values (item
  categories, classes) in Chinese, so AL2 rows fit MAO's columns but need translation: about 600,000 CJK characters
  in the new rows. MAO and AL2 share about 149,000 text fields by id (Chinese in AL2, English in MAO), which can
  serve as a translation memory.
- **MAO changed the numbers.** On rows both clients have, MAO's update22 multiplies quest rewards (EXP ×10, gold
  ×15, skill EXP ×20) and dungeon rewards (×10) and rewrites 6,111 drop tables. AL2 TW has the official values.
  Imported AL2 rows need the same scaling if REMAO keeps MAO's rates.

## Where things are

All on the Mac, next to the repository (none of it is in git):

| Folder | What |
|---|---|
| `REMAO/_AL2_TW_Client/` | the client as installed and patched (27 files, 5,875,342,965 bytes, version 8.1.2.1) |
| `REMAO/_AL2_TW_Client_replaced/<updater>/` | the files each patcher replaced (bao.dat, UPDATER.INI, the older UPDATE26.PAK) |
| `REMAO/_AL2_TW_Survey/al2tw/`, `mao/` | the effective `setting/`, `script/`, `mscript/` files of each client (last pak wins) |
| `REMAO/_AL2_TW_Survey/layers/<client>/<pak>/` | every pak's own copy of `setting/**` and `server/**` tables (for merging by id) |
| `REMAO/_AL2_TW_Survey/web_cache/` | the cache written by the REMAO reader test (never REMAO's own `web_cache/`) |
| `REMAO/_al2tw_tools/` | the scripts (Python standard library only) and their JSON results |

Scripts in `_al2tw_tools/` (each one is resumable and prints `DONE` when finished):

| Script | Does | Result |
|---|---|---|
| `nsis_extract.py [seconds]` | parses the installer header, extracts the 27 files from the `.nsisbin` | `nsis_progress.json` |
| `apply_updaters.py` | reads the two patchers as ZIP files and applies them in order | `updater_log.json` |
| `manifest.py` | size, mtime and MD5 of every client file | `client_manifest.json` |
| `pak_lib.py`, `inventory.py` | pak directory reader (the same format as `tools/extract_paks.py`); lists every pak of both clients | `inv_al2tw.json`, `inv_mao.json` |
| `compare.py` | per-pak and effective-view comparison | `diff_effective.json` |
| `extract_tables.py`, `extract_layers.py` | table files of both clients, effective and per layer | `_AL2_TW_Survey/` |
| `survey_tables.py`, `diff_origin.py` | merge each table by id across layers (like `tools/build_content.py`) and compare | `survey_tables.json`, `survey_new_ids.json`, `diff_origin.json` |
| `test_remao_readers.py`, `test_coverage.py` | REMAO's reader on the AL2 client, read-only (`python3 -I -B`, cache elsewhere, store off) | `test_remao_readers.json` |

## Format notes

### The installer (NSIS "big installer" with an external data file)

`AL2-TW-Install_V23_8103.exe` (67,093 B) is an NSIS 3 Unicode stub ("Nullsoft Install System v13-Sep-2020") built
with the large-file variant that keeps the data in a separate `AL2-TW-Install_V23_8103.nsisbin` (5,814,924,695 B).
What differs from stock NSIS:

- **First header** at 0xD200: flags `0xD0`, `0xDEADBEEF`, `NullsoftInst`, header length 42,848, then the length of
  the data in the `.exe` (13,333) and a **64-bit** length of the `.nsisbin` (5,814,924,695).
- **Every block starts with an 8-byte length**; bit 63 = compressed. Compression is raw deflate (zlib `wbits=-15`).
  The header block is at 0xD224 in the `.exe` (13,281 bytes compressed); file data blocks are in the `.nsisbin`, with
  offsets counted from its start.
- **Header**: 8 block pointers as usual (pages 6, sections 1, entries 507, strings at 0x5210, language table at
  0xA5D2). **Entries are 36 bytes** (opcode + 8 parameters), not 28. `EW_EXTRACTFILE` (opcode 20) is
  `(overwrite, name, offset_lo, offset_hi, filetime_lo, filetime_hi, allow_ignore, crc?)`: the data offset is 64-bit.
- **Strings** are UTF-16LE. The special codes are 1 = language string, 2 = shell folder, 3 = variable, 4 = skip,
  followed by one 16-bit value packed as `(lo & 0x7F) | ((hi & 0x7F) << 7)` (21 = `$INSTDIR`, 26 = `$PLUGINSDIR`,
  31 = `$_OUTDIR`).
- Entries 0–410 are UI and plugin code (InstallOptions.dll, System.dll to `$PLUGINSDIR`). The install section starts at
  entry 411 (`SetOutPath $INSTDIR`) and extracts 26 files to the game folder plus `SAVE/WEBDATA.DAT`. It also writes
  `reg.ini`'s `[PROFILE] Version = 8.1.0.3` and the `HKLM\Software\UJ\angellove2` keys. `music.pak` is stored
  (not compressed); everything else is deflated. All streams ended cleanly (the deflate end marker was seen for every
  file). The whole extraction took about 95 s.

### The patchers

`baoupdater8100.exe` and `baoupdater8121.exe` are self-extracting ZIPs (a normal ZIP from offset 35,257; Python's
`zipfile` reads them). Each has 7 files; the `.pak` inside is stored, the rest deflated.

| Patcher | Date in ZIP | Identical to what was there | Replaced | Version after |
|---|---|---|---|---|
| 8100 | 2026-06-22 | agreement.txt, ANGEL2.EXE, server.xml, update25.pak, save\webdata.dat | bao.dat (same size, other content), UPDATER.INI | 8.1.0.0 (older than the installer's 8.1.0.3) |
| 8121 | 2026-11-18 | agreement.txt, ANGEL2.EXE, server.xml, save\webdata.dat | bao.dat (5,167,616 → 5,168,128), **UPDATE26.PAK (58,174,362 → 88,624,754)**, UPDATER.INI | **8.1.2.1** |

The 8100 patcher is older than the installer and only moved two files back. 8121 brings the client to
`GameVer = 8.1.2.1` (`UPDATER.INI`). Patching in the other order would give the same result. Version files:
`UPDATER.INI` (GameVer/VersionFrom), `reg.ini` (`Version = 8.1.0.3`, written by the installer), `LOADER.INI` (loader
4.5, `Exec = angel2.exe`). For comparison, MAO's `reg.ini` says 7.7.8.4 and its `UPDATER.INI` 7.6.6.7.

### The game files

- **`.pak`**: the same format REMAO reads (`tools/extract_paks.py`): the end-of-central-directory record is XORed
  (key 0xB1, +3 per byte) with signature `OD\x05\x06`, the central directory is raw deflate, entries are
  `OD\x01\x02`, and offsets point straight at the data. All 12 AL2 paks parsed. File names in the packs are mixed case
  (`UPDATE25.PAK`, `BRUSH/BRUSH.B00`), as in MAO; REMAO already lowercases them.
- **XML tables** (`setting/big5/*.xml`, `setting/*.xml`): UTF-8, tags and attribute names in Traditional Chinese, as
  in MAO. One exception: `setting/big5/commonsetting.xml` (new) is **UTF-16LE with a BOM** while declaring UTF-8;
  a UTF-8 reader sees nothing in it.
- **`.obd`** (`setting/char*.obd`, `npc.obd`…): Big5 text (cp950), as REMAO already decodes them.
  `setting/char4.obd` is new; REMAO's `_OBD_SPR_ARCHIVOS` already lists it.
- **Scripts** `script/*.l` and `*.so`: compiled Lua 5.1 (`\x1bLuaQ`), as in MAO (REMAO has `tools/decompilar_luas.py`).
- **Map scripts** inside the `.mpc` (the embedded `<?xml … encoding="UTF-8"?>` blocks): UTF-8, as in MAO.
- **Big5 text files:** `agreement.txt`, `SAVE/WEBDATA.DAT` (tips). `server.xml` is UTF-8 with a BOM; its `ip`/`fip`
  fields are encoded, not plain addresses.
- **Radar paths:** `stage.xml` gives `雷達圖` with a leading backslash (`\smap\378`) in 114 rows, ids 281 and up, in
  **both** clients. `assets.info_mapa()` turns that into `shape//smap/378m.shp` and finds no radar. Stripping the
  slash fixes it (34 of the 37 new maps then have a radar). The same happens with MAO's own rows 281+.
- `bao.dat` is a Windows PE (`MZ`), presumably the anti-cheat module; it was not examined further and nothing was run.

## Client files compared

| File | AL2 TW 8.1.2.1 | MAO 7.7.8.4 |
|---|---|---|
| executable | `ANGEL2.EXE` 1,737,728 B | `AOMYTH-ANGELS2.EXE` 1,683,456 B |
| `bao.dat` | 5,168,128 B | 5,042,176 B (+ `bao.ini`) |
| loose XML in the folder | only `server.xml` | `server.xml`, `shop.xml`, `star_client.xml`, `wnddef.xml` (2024, read on top of the paks) |
| other | `agreement.txt`, `uninst.exe`, `reg.ini`, `SAVE/WEBDATA.DAT`, the same 5 DLLs | `cap/`, `save/`, `zdata/`, `error.log` |

### Paks

| Pak | AL2 TW entries | AL2 TW bytes | MAO entries | MAO bytes | Relation |
|---|---:|---:|---:|---:|---|
| music | 81 | 217,461,178 | 81 | 217,461,178 | identical (MD5) |
| data1 | 83,569 | 2,015,049,610 | 83,569 | 2,015,049,610 | identical (MD5) |
| update | 46,118 | 1,138,014,767 | 46,118 | 1,138,014,767 | identical (MD5) |
| update2 | 22,993 | 831,647,901 | 22,993 | 831,647,901 | identical (MD5) |
| update19 | 3,171 | 234,128,379 | 3,171 | 234,128,379 | identical (MD5) |
| update20 | 1,456 | 170,832,083 | 1,456 | 170,832,083 | identical (MD5) |
| update21 | 6,600 | 258,124,343 | 6,600 | 251,772,605 | same entries and CRCs; AL2 file has 6.3 MB of unreferenced bytes |
| update22 | 3,945 | 239,826,927 (2023-07-18) | 2,221 | 190,433,565 (2024-07-11) | **different**: 1,659 entries the same, 49 changed, 2,237 only in AL2, 513 only in MAO |
| update23 | 2,931 | 253,655,070 (2025-03-10) | — | — | AL2 only |
| update24 | 3,255 | 244,119,114 (2026-07-16) | — | — | AL2 only |
| UPDATE25 | 2,673 | 157,548,537 (2026-07-16) | — | — | AL2 only |
| UPDATE26 | 652 | 88,624,754 (2026-11-18) | — | — | AL2 only |

AL2 TW has no `update3`…`update18` either: like MAO, its 2019 repack merged them into `update`/`update2`.

**Effective view** (last pak wins, as the client mounts them): AL2 160,761 files, MAO 150,424. 150,188 are
identical, **10,369 are only in AL2**, 204 differ, 32 are only in MAO.

| New in AL2 (by folder) | Files | Unpacked |
|---|---:|---:|
| `shape/chr` (characters, costumes, mounts) | 8,693 | 508.9 MB |
| `shape/stage` (map objects) | 472 | 70.9 MB |
| `shape/mon` (monsters) | 395 | 107.3 MB |
| `shape/item` (icons) | 288 | 0.6 MB |
| `shape/picwords` (map title cards) | 127 | 7.1 MB |
| `shape/npc` | 110 | 10.3 MB |
| `shape/smap` (radars, world maps 20–23) | 106 | 124.6 MB |
| `shape/pet` (pet portraits) | 51 | 0.1 MB |
| `map/*.mpc` | 41 | 26.2 MB |
| `shape/battlepass` | 28 | 1.3 MB |
| `shape/shape_fral1` | 25 | 4.9 MB |
| `brush/brush.bd8`…`be0` (ground brushes) | 9 | 2.3 MB |
| `music/131…140.ogg` | 7 | 12.5 MB |
| `make/bao.mic`, `script/battlepass.l`, `setting/battlepass*.xml`, `setting/char4.obd`, `setting/big5/magic3.xml`, `commonsetting.xml`, … | 17 | 120 MB |

The 32 files only in MAO are MAO's own: `mscript/sp01…sp35.so`, `npcai.so`, `system.so`, `setting/big5/exchange.xml`
(30,859 rows; REMAO's `imp_canjes` reads `word.xml`, not this file), `setting/star_serv.xml` (read by `imp_estrellas`: an
AL2-based import would have no such file),
`setting/item.xml`, `setting/achievement.xml`, `setting/waterfull.xml`, `setting/big5/sp2023_09_04.xml`.

Of the 204 files that differ, checking against the shared base (data1…update21) shows who changed them:

| Folder | Changed by MAO only | Changed by AL2 only | Changed by both |
|---|---:|---:|---:|
| `setting/big5/*.xml` | 50 | 0 | 33 |
| `setting/*` (`.obd`, `chardef.xml`, UI layouts) | 8 | 0 | 18 |
| `map/*.mpc` | 35 | 8 | 26 (+7 new after the base in both) |
| `script/*.l` | 1 (`mall.l`) | 2 (`command.l`, `pvp.l`) | 3 (`main.l`, `rune.l`, `skills.l`) |
| `shape/` (logos, two icons) | 0 | 10 | 0 (+2 new in both) |

## Tables compared

Rows merged by id across the pak layers (a later pak replaces the same id), as `tools/build_content.py` does.
"New" = ids in AL2 TW that MAO doesn't have. For reference, the REMAO `content.db` column gives the row count
REMAO imports today.

| Table | AL2 TW ids | MAO ids | New in AL2 (id range) | REMAO content.db |
|---|---:|---:|---|---|
| `stage.xml` (maps) | 431 | 394 | **37** (378–411, 449–451) | `mapas` 393 |
| `map/*.mpc` files | 466 | 425 | 41 | `mapa_dim` 375 |
| `monster.xml` | 3,145 rows | 2,776 rows | **225** (7103–7327) | `monstruos` 2,560 |
| `npc.xml` | 3,850 rows | 3,706 rows | 0 (168 changed) | `npcs` 3,467 |
| `item.xml` + `item2.xml` | 35,813 rows | 32,167 rows | **3,315** (31243–35022, all in item2) | `items` 31,649 |
| `magic.xml` / `magic2.xml` / `magic3.xml` | 12,341 / 19,604 / 3,673 | 12,056 / 18,472 / — | 63 / 912 / **3,453** | `hechizos` 29,818 (magic + magic2) |
| `quest.xml` | 2,694 | 2,375 | **279** (2449–2727) | `quests` 2,317 |
| `pet.xml` | 9,250 | 7,256 | **1,938** (14232–16207; 54 pets, 51 base forms) | `mascotas` 7,173 |
| `petattrib.xml` | 5,709 | 5,709 | 0 | `mascota_attrib` 5,700 |
| `pet_array.xml` (formations) | 60 | 39 | 15 (31–45, 絕‧ series) | `formaciones` 30 |
| `achievement.xml` | 2,730 | 2,259 | 335 | `logros` 2,055 |
| `doll.xml` (costumes) | 4,850 | 4,665 | 121 | `doll` 4,569 |
| `itemset.xml` | 540 | 488 | 40 | `conjuntos` 470 |
| `mall.xml` | 1,870 | 1,715 | 362 (295 MAO ids not in AL2) | `mall` 1,584 |
| `drop.xml` | 8,048 | 7,075 | 997 | `botin` 7,067 |
| `make.xml` (recipes) | 741 | 725 | 6 | `recetas` 693 |
| `jeweleffect.xml` | 344 | 316 | 16 | `gemas_efecto` 298 |
| `adv.xml` (green stats) | 2,538 | 1,918 | 580 (1,736 rows rebalanced by AL2) | `verdes` 1,798 |
| `word.xml` (word-collect exchanges) | 36,741 | 25,127 | 11,602 | `canjes` 25,109 |
| `mapselect.xml` | 67 | 56 | 7 | `mapselect` 50 |
| `simpleai.xml` | 884 | 848 | 24 | `simpleai` 826 |
| `msg.xml` / `string.xml` / `spmsg.xml` | 28,359 / 3,399 / 7,884 | 27,349 / 3,280 / 7,645 | 1,006 / 115 / 227 | `textos` 30,617 |
| `class.xml` | 19 | 19 | 0 (no new class) | `clases` 19 |
| `setting/level.xml` | 305 | 305 | 0 (MAO changed 功勳 ×0.1) | `niveles` 301 |
| `setting/shop.xml` (NPC shops) | 170 | 162 | 6 | `tiendas` 155 |
| `setting/star_client.xml` | 581 | 599 | 0 (MAO changed 27) | `estrellas` 572 |
| `setting/battlepass*.xml` | 21 / 61 / 62 | — | new system | — |
| `setting/wnd07.xml`, `setting/big5/wnd07.xml` | 2,016 / 2,038 | — / 2,008 | new UI window set | — |

Row counts for `monster`, `npc` and `item` include rows without a numeric id (one set per pak layer), so the totals
differ by more than the new ids.

### What each AL2 patch added

| Pak | Main additions (ids new compared with MAO) |
|---|---|
| update22 (2023-07) | 3,148 character sprites; mall +79, achievements +6. Most of its table rows are already in MAO's own update22 |
| update23 (2025-03) | monsters +31 (7103–7133), items +426, pets +228 (first 傳說/史詩 pets: 神˙海拉 …), magic3 +396, magic2 +112, achievements +93, costumes +13, formations +15 |
| update24 (2026-07) | **maps 378–388 + 449–451** (沃爾松格, 迷霧大橋, 法夫納洞窟, 米梅森林 …, Norse / Nibelung region), quests +93 (Lv 270), monsters +68, items +1,112, pets +722, magic3 +1,254, **battle pass** |
| UPDATE25 (2026-07) | **maps 389–399** (古堡前院 … 決戰天臺, castle region), quests +93, monsters +63, items +1,126, pets +646, magic3 +925 |
| UPDATE26 (2026-11) | **maps 400–411** (奧林帕斯城塞(毀), 聖焰裂谷, 眠星花園 …), quests +93, monsters +63, items +651, pets +342, magic3 +878 |

The new maps: 378 沃爾松格, 379 迷霧大橋, 380 荒蕪之地, 381 法夫納洞窟, 382 米梅森林, 383 城堡廊道, 384 寂靜大廳,
385 沉睡之地, 386 高地秘徑, 387/388/398/399/409/410 寵物訓練區, 389 古堡前院, 390 腐敗沼澤, 391 終焉墓地,
392 淌血祭壇, 393 濃霧暗林, 394 血腥謁見廳, 395 古堡屋頂, 396 決戰天臺, 397 客房迴廊, 400 奧林帕斯城塞(毀),
401 聖焰裂谷, 402 眠星花園, 403 靈界殘廊, 404 灰燼平原, 405 霧牙裂壑, 406 碎城遺跡, 407 終結戰環, 408 血戰前線,
411 災厄祭壇, 449–451 活動特別副本 (easy / medium / hard). **405–408, 410 and 411 have no `.mpc` yet** (AL2 TW
announces them but hasn't shipped them), so 31 of the 37 are playable. AL2 also provides **map372–375 and map377**
(and radars 367–377), which MAO's `stage.xml` lists (Tomb of Shells, Sinking in the deep sea, …) but MAO never
shipped. New quests are in three blocks of 93 (regions 沃爾松格, 古堡前院, 奧林帕斯城塞(毀)), starting at Lv 270.
The new monsters are Lv 50–300 (most 264+).

### MAO's own changes to the numbers

On ids both clients have, comparing each with the shared base (data1…update21) shows whether MAO or AL2 changed a
numeric field:

| Table | Rows changed by MAO | Rows changed by AL2 | Both | Pattern |
|---|---:|---:|---:|---|
| `quest.xml` | 1,799 | 0 | 0 | MAO: **EXP ×10, gold ×15, skill EXP ×20** (1,953 / 1,945 / 1,939 rows exactly) |
| `stage.xml` | 150 | 0 | 0 | MAO: dungeon EXP, gold, EXP2 **×10**; extra `副本掉寶2` drop |
| `drop.xml` / `serv_drop.xml` | 6,111 / 2,504 | 109 | 127 | MAO rewrote the item lists and probabilities |
| `magic.xml` / `magic2.xml` | 1,326 / 443 | 784 / 247 | 60 / 36 | both sides rebalanced skills |
| `item.xml` | 614 | 49 | 107 | MAO changed prices, weights, level limits |
| `monster.xml` / `npc.xml` | 26 / 26 | 76 / 122 | 111 / 20 | AL2 rebalanced; MAO rounded fractional stats |
| `mall.xml` | 102 | 375 | 73 | different shop line-ups |
| `adv.xml` | 0 | 1,736 | 0 | AL2 rebalanced the green-stat ranges |
| `setting/level.xml` | 18 | 0 | 0 | MAO: 功勳 ×0.1 |
| `setting/star_client.xml` | 27 | 0 | 0 | MAO: some 主數值/副數值 ×5 or ×10 |
| `word.xml` | 503 | 9 | 19,416 | mostly translated descriptions |

So AL2 TW has the official numbers, and MAO's numbers are its own. AL2 rows imported into a MAO-rate world need the
same factors.

Some ids appear in MAO's own update22 and first appear in AL2 only in update23–26 (item.xml 1,922 ids, item2 1,574,
magic2 3,778, pet 950, monster 95, quest 186). In most of them the numbers match (item.xml: 13 differ), so MAO's
update22 already contained part of what AL2 published later. They count as "existing", not new.

### Text and translation

- AL2 TW: every display string is Traditional Chinese. MAO: the same files with the display text in English and
  the **enum values left in Chinese** (`物品類別="匕首"`, `職業限制="獵人"`, quest regions…), because the client and
  REMAO's importer branch on them. AL2 rows therefore drop straight into MAO's columns; only the display fields
  need translating.
- What is still untranslated in MAO: 9 of 30,324 item names, 1 map name. MAO's translation is complete.
- **Parallel text**: 148,686 fields share an id in both clients, Chinese in AL2 and English in MAO (item 45,268,
  magic2 27,014, msg 26,445, magic 19,592, quest 6,840, pet 6,659, achievement 4,397, npc 3,342, string 3,130,
  item2 2,804, monster 2,534, stage 661). That is a ready translation memory and glossary for the new rows.
- **Volume to translate** in the new rows: about 600,000 CJK characters (magic2 160k, item2 152k, magic3 90k,
  word 81k, msg 34k, quest 31k, achievement 16k, pet 9k, drop 8k, magic 6k, wnd07 4k, monster 4k), plus the
  dialogue in the 35 new stage `.mpc` files and the new `.l` UI scripts. Much of it repeats (skill tiers Ⅰ–Ⅹ, item
  prefixes, 1,157 fashion pieces): magic3 has 1,854 distinct names without the tier numerals, and item2 has
  3,229 distinct names.

## REMAO's reader on the AL2 TW client

`test_remao_readers.py` and `test_coverage.py` load REMAO's own `server/sources.py` (the `mao` source, unchanged)
on the Mac with `AO_CLIENTE_MAO=_AL2_TW_Client`, `AO_RECURSOS=0`, the cache in `_AL2_TW_Survey/web_cache` and
`FUENTES['mao']['paks']` extended in memory to the 12 AL2 paks. Bytecode was off; `git status` of the repo stayed
clean.

| Test | Result |
|---|---|
| index of all paks | 160,761 entries in 0.5 s |
| `info_mapa(378)` | OK: 沃爾松格, 320 × 240 tiles, music `113.ogg` |
| `objetos_mapa(378)` | OK: 1,185 objects |
| `fondo_mapa(378)` | fails: the leading-backslash radar path (above). With the slash stripped `shape/smap/378m.shp` decodes (1016 × 729) |
| `sprites()` | 15,952 sprite ids; the new monster 45524 has att/cast/dead/hurt/run/wait |
| `hoja_sprite()` | OK for a new monster (45524), a new pet (45588) and a new character piece (68009) |
| `imagen_shp()` | OK for a new item icon and the battle pass background (711 × 472) |
| `objetos_obd()` / `obd_sprites()` | 19,577 / 25,923 definitions (char4.obd included) |
| new monsters with a sprite | **224 / 225** |
| new pet base forms with a sprite | **51 / 51** |
| new item icons (60 sampled) | **59 / 60** (icon 11808 missing) |
| new maps with a radar | 34 / 37 (with the slash fix) |

`habilidades()`, `magia()` and `item_info()` read AO's `setting/eng/` tables and return defaults for MAO too, so
they say nothing about AL2.

## Plan: AL2 TW content as extra layers

The idea: keep MAO 7.7.8.4 as the base (English, MAO's rates, everything REMAO has built and measured) and add AL2 TW
**only where MAO has nothing**, in clearly marked layers that can be turned off.

**Status (2026-11-19):** steps 1–3 are done as described in [DEVELOPMENT.md](../DEVELOPMENT.md#the-al2-tw-layer):
the assets layer (`server/sources.py`, add-only plus the `.obd` / icon / brush / mount merges, the radar slash fix),
the content import (`game/content/import_al2tw.py`, table `capas`) and the provisional English. AL2's `update22` is
read too (2,009 of the new files are only in it). Measured after the import: 10,369 new paths, 15,945 sprite ids,
map 378 renders with its NPCs and radar. Step 4 is done for quests and stages (the factors below, kept in `datos._al2tw_oficial`); drops keep AL2's tables.
The way in is AL2's own: Undersea Mystery City (367) opens the world map 50 (372–375), and 375 leads to Volsung (378).

### 1. Assets: an `al2tw` source in the resource store

- Add a third source, e.g. `FUENTES['al2tw']` with the 12 paks
  (`music, data1, update, update2, update19 … update22, update23, update24, update25, update26`), and export it with
  `tools/export_resources.py exportar --fuente al2tw`. The store is content-addressed (sha256), so data1…update21
  cost nothing (100 % shared with `mao`). The new blobs come from AL2's update22–26: at most the 0.98 GB of those
  paks (blobs are kept deflated as in the pak; the 1,659 entries identical to MAO's update22 are shared), 2.2 GB
  unpacked.
- For the game, overlay on MAO's stack **only the paths MAO doesn't have** (the 10,369 files of
  `diff_effective.json:only_al2`, about 1 GB unpacked): new sprites, icons, radars, map objects, maps, music, brushes. This is an add-only
  layer: nothing MAO already shows changes.
- For files both have, keep MAO's, with three exceptions that need a **merge**, not a replacement, because new
  sprites and costumes depend on them:
  - `setting/char.obd`, `char3.obd`, `common.obd` (changed by both): merge `[OBJECT]` blocks by `Sequence`, taking
    AL2's only for sequences MAO lacks. Add `char4.obd` (new) as is.
  - `setting/chardef.xml` (AL2 36,338 rows, MAO 21,236): merge rows, MAO's first.
  - `setting/itemicon.xml`, `peticon.xml`, `skillicon.xml`, `othericon.xml`, `faceicon.xml`: add the 364 + 47 + 80
    + 5 + 1 new icon ids.
- Do not take AL2's versions of `map/*.mpc` that MAO has (61 changed by MAO or both: MAO's NPCs, portals and
  scripts match MAO's data), `script/*.l`, or any `setting/big5/*.xml` as a whole file (they would bring back
  Chinese text and AL2's numbers for everything).
- Small reader fixes this needs (REMAO code, not done here): strip a leading `\` or `/` from `雷達圖`/`地圖檔` paths
  (also fixes MAO stages 281+), and read `commonsetting.xml` as UTF-16 when it has a BOM.

### 2. Content: AL2 rows as a separate import step

- Build an AL2 corpus next to MAO's: run `tools/build_content.py` with `PAKS` extended to update23…UPDATE26 over
  an `extracted_al2tw/` tree (or point it at `_AL2_TW_Survey/layers/al2tw/`), producing e.g.
  `corpus/content_al2tw.db`.
- A new `game/content/import_al2tw.py`, run after `import_mao.py`, adds only **ids that are not in MAO** to the same
  `content.db` tables, reusing `import_mao.py`'s per-table functions (`imp_items`, `imp_monstruos`, `imp_mapas`,
  `imp_mundo` for the 35 new stage `.mpc` files, `imp_quests`, `imp_mascotas`, `imp_logros`, `imp_doll`, `imp_conjuntos`,
  `imp_formaciones`, `imp_botin`, `imp_recetas`, `imp_mall`), and records the origin (a `fuente`/`capa` key in each
  row's `datos`, or a side table `capas(tabla, id, fuente)`) so the layer can be filtered or removed.
- Tables that need new code: `magic3.xml` (3,673 rows: `imp_hechizos` reads only magic and magic2), the battle pass
  (`setting/battlepass.xml`, `battlepassprize.xml`, `battlepasstask.xml`, `script/battlepass.l`,
  `shape/battlepass/`), `commonsetting.xml`, and the new `wnd07` UI windows.
- Map ids: AL2's 372–375 and 377 fill gaps MAO already lists (MAO has the `stage.xml` rows, not the maps). They can
  go in as map files only, keeping MAO's English rows.
- Keep id ranges disjoint: MAO-only ids (item2 109, mall 295, drop 28 …) don't collide with AL2's new ids by
  construction, but a future MAO or AL2 patch could reuse one. The import should refuse an id that already exists
  with a different origin.

### 3. Translation

- Use the 148,686 aligned MAO/AL2 field pairs as a translation memory: exact matches (skill names with a new tier
  numeral, item prefixes 原型名稱, monster name parts, map names used in quest text) give consistent English for a
  large part of the new rows automatically.
- The rest (≈ 600k characters, most in skill and item descriptions) needs machine translation plus review. Store
  translations in their own table (`traducciones(tabla, id, campo, en, origen)`) instead of editing rows, so a re-import
  doesn't lose them; until a row is translated, show the Chinese, or hide that content from players.
- Never translate the enum columns (物品類別, 職業限制, 任務區域, 階段, 稀有度, 系別, 觸發方式, 對象…): MAO and REMAO
  match on the Chinese values.

### 4. Numbers

- Apply MAO's measured factors to imported AL2 rows so new content fits MAO's economy: quest `獎勵經驗` ×10,
  `獎勵金錢` ×15, `獎勵技能經驗` ×20; stage `副本經驗`/`副本金錢`/`副本經驗2` ×10. Put them in `REGLAS` (e.g.
  `al2_quest_exp_mult`) so they can be tuned.
- Drops: MAO rewrote 6,111 tables, so there is no single factor. Import AL2's drop tables only for new monsters
  (997 new drop ids), with `drop_mult` as the only adjustment.
- Optionally keep AL2's official values as a reference: they are the closest thing to the real server's numbers
  that REMAO can read, and `ALO2_SYSTEMS.md` compares REMAO with the official rules.

### 5. Order of work

1. Assets layer (add-only paths plus the `.obd`/`chardef`/icon merges) behind a setting, with the radar path fix.
2. The 31 new maps with their monsters and NPCs (`imp_mundo` over the new `.mpc`), unreachable from normal play until
   portals and quests are reviewed.
3. Monsters, items, pets, costumes, formations, achievements with translated names.
4. Quests of the three Lv 270 regions (needs the dialogue translated and REMAO's level cap: AL2's level table
   still ends at 300).
5. `magic3` skills and the battle pass, which are new systems with server rules the client doesn't contain.

### Risks

- **Ownership**: everything here is UserJoy/IGG content, like MAO's. Keep it out of the repository, the published
  site and any artifact, as with the existing resource store (`.gitignore`).
- **Mixed language** if a whole AL2 XML file ever wins the overlay instead of a row merge (the client and REMAO read
  whole files). The add-only path filter has to be enforced by the code, not by convention.
- **Inconsistent references**: new AL2 rows can point at ids MAO changed (drops, skills, items rebalanced on both
  sides). Check every reference of an imported row (drop → item, monster → skill, quest → item/monster/map) and
  report the ones that land on a MAO-changed row.
- **Server-side rules**: AL2 TW ships only the client. New systems (battle pass, magic3 passives, the new pet
  rarities 太古/史詩) need rules REMAO would design, as for the rest of MAO.
- **Moving target**: AL2 TW is still patched (8121 is from 2026-11-18). Keep the import repeatable from the patch
  files so a later UPDATE27 is one more layer.
- **Client/protocol**: `ANGEL2.EXE` differs from MAO's executable. REMAO doesn't use the original client, but any
  protocol notes from MAO's executable should not be assumed to hold for AL2's.

## Reproducing

On the Mac (each command until it prints `DONE`; the Downloads files are only read):

```
cd ~/mnt/REMAO/_al2tw_tools          # the Linux VM path of REMAO/_al2tw_tools
python3 -I nsis_extract.py 165       # installer -> _AL2_TW_Client/   (2 runs, ~95 s in all)
python3 -I apply_updaters.py         # 8100 then 8121, log in updater_log.json
python3 -I manifest.py
python3 -I inventory.py && python3 -I compare.py
python3 -I extract_tables.py && python3 -I extract_layers.py
python3 -I survey_tables.py && python3 -I diff_origin.py
python3 -I -B test_remao_readers.py && python3 -I -B test_coverage.py
```
