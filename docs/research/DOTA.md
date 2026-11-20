# DotA mode (逗塔) in the client data

[← Docs](../README.md) · [Systems](../SYSTEMS.md) · [Roadmap](../ROADMAP.md) · [Battlefields](BATTLEFIELDS.md)

A survey of everything the MAO client (7.7.8.4) ships for the DotA mode, made before implementing it. **Status:** implemented in `game/server/dota.py` and `game/web/js/dota.js` (see [SYSTEMS.md](../SYSTEMS.md)); every `(h)` value listed in section 8 is a `dota_*` rule editable from the CMS. Morale mode is implemented with `(h)` rules (`dota_moral_*`): the client ships only its name and the two messages 3383 / 3384.

Sources: `server/battlefield6.xml`, `setting/big5/hero.xml`, `setting/big5/dotamake.xml`, `setting/big5/npc.xml`, `setting/big5/item.xml`, `setting/shop.xml`, `setting/level.xml` (`英雄` column), `setting/system.xml`, `setting/eventdef.xml`, `server/main_maps.xml`, `setting/big5/wnd06.xml` / `wnd07.xml` (UI, via `ui_srv.json`), `script/battlefield.l`, `script/main.l`, `script/pvp.l`, `script/sys.l` (disassembled with `tools/lua51.py`), and `game/content/content.db` (`npcs`, `items`, `hechizos`, `botin`, `tiendas`, `mall`, `canjes`, `mapas`, `mapa_dim`, `mpc_objetos`, `spawns`, `puntos`, `rutas`, `guiones`, `eventos`, `textos`). English is from `textos` and `traducciones.json`.
Notation as in [BATTLEFIELDS.md](BATTLEFIELDS.md): `A<n>` action, `D<n>` dialogue node, TAG = mpc `f[4]>>8`, NPC entry = mpc `f[9]`. Hero attributes: AGI = `敏捷` (靈敏型), CON = `體質` (體質型), MND = `心靈` (心靈型). `(h)` = a rule the data does not give.

---

## 1. `server/battlefield6.xml`

`<戰場定義 戰場類型="逗塔">`; the file's `DEFINE` gives 紅白對抗 1, 武道會 2, 土撥喵 3, 城戰 4, 圍城 5, **逗塔 6** (map 154's `stage.xml` row has `指定管理器="6"`). One `<DOTA地圖 DOTA地圖ID="154" 報名地圖ID="64" 回傳TAG="2">` with two `<隊伍>`. The header comments say: towers are numbered 0–24, barracks 0–9, at most 10 creep rows and 10 reinforcement rows per team, path / count / interval / total / refill "上限255", `總產生波數 -1` = infinite, `每隻間隔時間 0` = the whole wave at once, a creep row stops when its barracks is gone (`若該兵營已不存在，則不會繼續出兵`), "編號一樣的話會後蓋前" (same id: the later row wins). The `ALIAS` block gives the English field names the server used: `dota_map`, `dota_mapid`, `dota_checkinmapid`, `return_tag`, `reborn_tag`, `base_info`, `barrack_info`, `unit_dataid`, `unit_borntag`, `army_starttime`, `army_interval`, `army_waveinterval`, `barrack_id`, `army_path`, `army_num`, `army_wavenum`, `support_info` (`cost`, `cost_kp`, `total`, `fill_interval`), `prize_info` (`prize_level`, `win_prize_exp/jobexp/itemproto/itemnum`, `lose_prize_*`).

### 1.1 Teams, bases, barracks

Team 1 is the **bottom-left** side, team 2 the **top-right** (map 154 is 516 × 410 cells). The same NPC ids are used by both teams: nothing in the NPC rows says which side a structure is on (all are `無陣營`), so the side must be set by the server when it spawns them.

| | team 1 | team 2 |
|---|---|---|
| rebirth `重生TAG` | **1** → (37,378) (42,375) (39,384) | **2** → **no TAG 2 on map 154** (see 2.2) |
| base `本陣資訊` | TAG 10 (79,349), NPC **2408** Buraku headquarters | TAG 9 (431,50), NPC 2408 |
| barracks 0 (mid) | TAG 6 (110,334), NPC **2409** Middle Road Barracks | TAG 3 (385,75), 2409 |
| barracks 1 (top) | TAG 7 (73,309), NPC **2410** Road barracks (上路) | TAG 4 (387,35), 2410 |
| barracks 2 (bottom) | TAG 8 (148,379), NPC **2411** Lower Road Barracks | TAG 5 (434,92), 2411 |
| creep paths (barracks 0/1/2) | 1 / 2 / 3 | 4 / 5 / 6 |

### 1.2 Towers (`塔資訊`, 25 per team)

NPCs: **2400** Frontline Arrow Tower, **2401** Defensive arrow tower, **2402** Powerful Arrow Tower, **2403** Restoration of Arrow Tower. (2404–2407 are the same four with other sprites, 43318/43319/43320/42474; **unused**.) The tower groups were read from the coordinates; the lanes of groups 12–17 and 18–24 are swapped between the teams, so team 1's bottom lane and team 2's top lane have 7 towers and the other two side lanes 6.

| no. | team 1 TAG (x,y) | team 2 TAG (x,y) | NPC | group |
|---|---|---|---|---|
| 0, 1, 3 | 11 (85,346), 14 (79,355), 13 (71,349) | 51 (427,54), 54 (432,46), 53 (438,50) | 2402 | around the base |
| 2 | 12 (44,380) | 52 (461,27) | 2403 | at the rebirth point ("fountain") |
| 4–7 | 15 (116,325), 16 (109,329), 17 (117,335), 18 (124,330) | 55 (372,80), 56 (377,75), 57 (386,80), 58 (381,85) | 2401 | around mid barracks |
| 8, 9 | 19 (175,283), 20 (183,288) | 59 (337,135), 60 (326,126) | 2401 | mid lane, inner |
| 10, 11 | 21 (202,248), 22 (212,255) | 61 (279,187), 62 (269,181) | 2400 | mid lane, front |
| 12–14 | 23 (68,304), 24 (79,304), 25 (74,315) | 63 (438,98), 64 (428,98), 65 (434,86) | 2401 | around the T1 top / T2 bottom barracks |
| 15 | 26 (84,211) | 66 (426,181) | 2401 | same lane, inner |
| 16, 17 | 27 (68,171), 28 (82,171) | 67 (436,221), 68 (423,221) | 2400 | same lane, front |
| 18–20 | 29 (155,383), 30 (154,374), 31 (141,379) | 69 (392,35), 70 (382,30), 71 (383,39) | 2401 | around the T1 bottom / T2 top barracks |
| 21, 22 | 32 (273,382), 33 (273,367) | 72 (237,23), 73 (237,35) | 2401 | same lane, inner |
| 23, 24 | 34 (393,371), 35 (393,380) | 74 (127,22), 75 (127,32) | 2400 | same lane, front |

### 1.3 Creep waves (`小兵資訊`)

Each team has **72 rows = 3 lanes × 12 tiers × 2 unit kinds**, identical in the three lanes (checked). Lane = barracks 0 / 1 / 2 with path 1 / 2 / 3 (team 1) or 4 / 5 / 6 (team 2). Every row has `每隻間隔時間 0` (the wave spawns at once). A wave is **4 melee + 1 ranged per lane**. Tier *k* starts at **90 + 350 (k−1) s**, sends **13 waves every 25 s** (the last at +300 s) and the next tier starts 50 s later; tier 12 (at 3940 s ≈ 65.7 min) has `總產生波數 -1` (infinite). Stats from `npc.xml`: all lane creeps have `陣營 無陣營`, `AI 9`, `主動 13`, `經驗價值 65`, drop **3260** ("DOTA minion universal": money 41 ± 19); `分組` 4 for team 1, 3 for team 2; melee range 3 / attack speed 90; ranged range 10 / attack speed 80 (projectile 500006 team 1, 50003 team 2). **Team 2's creeps have lower DEF than team 1's** (10–50 vs 34–100) with every other stat equal.

| tier | start (s) | waves × interval | team 1 melee ×4 (Rogue Guard) | team 1 ranged ×1 (Rogue Knife Thrower) | team 2 melee ×4 (Underground guard) | team 2 ranged ×1 (Underground Archer) | NPC lv | melee HP / ATK | ranged HP / ATK | DEF t1 / t2 | move |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 90 | 13 × 25 s | 2412 | 2424 | 2436 | 2448 | 5 | 325 / 125±10 | 270 / 135±10 | 34 / 10 | 85 |
| 2 | 440 | 13 × 25 s | 2413 | 2425 | 2437 | 2449 | 6 | 370 / 145±10 | 305 / 160±10 | 40 / 20 | 88 |
| 3 | 790 | 13 × 25 s | 2414 | 2426 | 2438 | 2450 | 7 | 415 / 165±10 | 340 / 185±10 | 46 / 20 | 91 |
| 4 | 1140 | 13 × 25 s | 2415 | 2427 | 2439 | 2451 | 8 | 460 / 185±30 | 375 / 210±30 | 52 / 20 | 94 |
| 5 | 1490 | 13 × 25 s | 2416 | 2428 | 2440 | 2452 | 9 | 505 / 205±30 | 410 / 235±30 | 58 / 30 | 97 |
| 6 | 1840 | 13 × 25 s | 2417 | 2429 | 2441 | 2453 | 10 | 550 / 225±30 | 445 / 260±30 | 64 / 30 | 100 |
| 7 | 2190 | 13 × 25 s | 2418 | 2430 | 2442 | 2454 | 11 | 595 / 245±50 | 480 / 285±50 | 70 / 30 | 103 |
| 8 | 2540 | 13 × 25 s | 2419 | 2431 | 2443 | 2455 | 12 | 640 / 265±50 | 515 / 310±50 | 76 / 40 | 106 |
| 9 | 2890 | 13 × 25 s | 2420 | 2432 | 2444 | 2456 | 13 | 685 / 285±50 | 550 / 335±50 | 82 / 40 | 109 |
| 10 | 3240 | 13 × 25 s | 2421 | 2433 | 2445 | 2457 | 14 | 730 / 305±70 | 585 / 360±70 | 88 / 40 | 112 |
| 11 | 3590 | 13 × 25 s | 2422 | 2434 | 2446 | 2458 | 15 | 775 / 325±70 | 620 / 385±70 | 94 / 50 | 115 |
| 12 | 3940 | ∞ × 25 s | 2423 | 2435 | 2447 | 2459 | 16 | 820 / 345±70 | 655 / 410±70 | 100 / 50 | 118 |

### 1.4 Reinforcements (`援兵資訊`, ids 0–8 per team)

Same layout for both teams: 數量 **4** units per call, `每隻間隔時間 0`, **花費 money + 花費KP 10**, **總量 3** calls in stock, **補充間隔 40 s** to refill one. The comments name them 上路部隊 1–3 (ids 0–2, barracks 1), 中路部隊 1–3 (ids 3–5, barracks 0), 下路部隊 1–3 (ids 6–8, barracks 2).

| slot in lane | cost | team 1 NPC (path 2 / 1 / 3) | team 2 NPC (path 5 / 4 / 6) | stats (lv 20, `中立`, AI 9, EXP 65, no drop) |
|---|---|---|---|---|
| 1 (ids 0, 3, 6) | 350 | **2373** Rogue Heavy Trooper (43544) | **2369** Horde Shieldguard (43759) | HP 650, ATK 365 ± 15, DEF 60 / 70, move 105, range 2; passive 12862 "Heavy troops" (−45 % physical/magic damage), attack spell 12998 Fury Attack II |
| 2 (ids 1, 4, 7) | 300 | **2374** Thief Xiangwei (42450) | **2370** Tribal chief (43758) | HP 600, ATK 500 ± 15, DEF 10, move 120, range 4, crit 700; passive 12863 "Angel Guard", attack spell 2020 Swiftness X |
| 3 (ids 2, 5, 8) | 370 | **2372** Rogue Cavalry (42010) | **2368** Horde Assaulter (43736) | HP 700, ATK 600 ± 20, DEF 30, move 130, range 2, crit 200; passive 12861 "Cavalry", attack spell 12976 Moonthorn |

### 1.5 Rewards (`獎賞`)

The first row (`等級區間="0"`, commented 每天首場勝利獎賞 "first win of the day") gives **item 1007 Red Potion × 200** and no EXP. The others are keyed by the upper bound of the level band (`等級區間` 9 = levels 0–9, … 119); EXP and skill EXP are equal in every row.

| band ≤ | win EXP = skill EXP | win item | lose EXP = skill EXP | lose item |
|---|---|---|---|---|
| 9 | 10000 | 10452 × 1 | 3500 | 10453 × 3 |
| 19 | 7500 | × 1 | 2500 | × 3 |
| 29 | 8750 | × 1 | 3000 | × 3 |
| 39 | 12000 | × 1 | 4000 | × 3 |
| 49 | 16250 | × 1 | 5500 | × 3 |
| 59 | 22000 | × 2 | 7500 | × 4 |
| 69 | 27500 | × 2 | 9200 | × 4 |
| 79, 89 | 64000 | × 2 | 22000 | × 4 |
| 99, 109, 119 | 64000 | × 3 | 22000 | × 5 |

**10452 Medal Of Honor** (stackable, untradeable, sells for 10000) and **10453 Medal Of Honor Fragment** (sells for 500), both "Ourea Canyon: … Rewards for hard work in the Gorge of Uriah!". No exchange, recipe or NPC script uses them (the `word.xml` / `exchange.xml` rows numbered 10452/10453 are unrelated row ids). No reward for a draw, no reward above level 119.

### 1.6 Structures and their spells

| NPC | sprite | HP | ATK ± (direct) | DEF | atk spd / range | notes |
|---|---|---|---|---|---|---|
| 2408 Buraku headquarters (base) | 43337 | **6000** | — | 100 | — | no attack; passive 12882 |
| 2409 / 2410 / 2411 barracks | 43352 | 3500 | — | 100 | — | passive 12882 |
| 2400 Frontline Arrow Tower | 43338 | 1500 | 545 ± 45 (25) | 100 | 70 / 14 | `主動 14`; passive 12882 |
| 2401 Defensive arrow tower | 43339 | 1700 | 650 ± 50 (32) | 120 | 70 / 14 | passive 12882 |
| 2402 Powerful Arrow Tower | 43340 | 3500 | 1295 ± 95 (45) | 150 | 70 / 14 | passive 12880 |
| 2403 Restoration of Arrow Tower | 42474 | 3500 | 5000 ± 95 (10) | 200 | 70 / 14 | **`不扣血模式` (takes no damage)**, crit 350; passives 12881 + **12834** (every 1 s casts 12833 "Quick recovery": 7 % of max HP (`hp -7`, `最大值百分比`) and `mp 7` in range 20, not on NPCs/monsters) = the fountain |

All structures: level 5, `AI 9`, every immunity (`免疫…="是"`), `忽略等級影響`, EXP 65, drop **3261** ("DOTA arrow tower universal": money 320). Passives 12880/12881/12882 ("Murder Backpack-…"): `move_speed -1000` (cannot move), attack speed +50/+100/+20, `專剋 人型` +40/+40/+20, physical and magic damage −45 % (12881: 25 % evasion instead, and casts 14392 on attack). Projectile effect 50021.

### 1.7 Sprites

Every sprite used by battlefield6 and by the merchants and neutral creeps exists in the client (`A.sprites()`): towers `shape/mon/m472–m474`, base `m491`, barracks `m486`, creeps `m014`/`m015` (team 1), `m023`/`m011` (team 2), reinforcements `m009`/`m010`/`m441` and `m024–m026`. Also all 48 hero sprites exist. Missing: **40041** (summons 2376–2379 Fire Trap I–IV of Sherry's skill 12249) and **43000** (2375 Hades Emperor Imp, 2366 Cross shooting III); both look like invisible helper units. `shape/dotapic/` holds the HUD pictures: `dota_coin`, `dota_exp`, `dota_expnum_0…9`, `dota_expnum_add`, `dota_self`, `partner_dead`, `partner_nohere`, `playerpoint`.

---

## 2. Maps

### 2.1 Stage rows

| map | name | file / radar | music | flags (`mapas.datos`) | map server |
|---|---|---|---|---|---|
| **154** | DOTA map | map154.mpc, smap/154 (`154.shp`, `154m.shp`) | b02.ogg | 516 × 410, **人數 20**, **不懲罰** (no death penalty), **不可標記** (no markers), **動態空間** (dynamic instance), **平行空間 100**, 分配類型 不限定, 顯示場景名稱, **指定管理器 6** | 4 (`main_maps.xml`: 44–65, 85–88, 90, 106, 141–152, 154, 170) |
| **64** | Battlefront Area (戰備前線) | map064.mpc | b11.ogg | 60 × 58, 副本選擇icon 1, 不懲罰 | 4 |

The return point is map 64 **TAG 2** = (24,43) (28,45) (33,43).

### 2.2 Map 154 TAGs

`puntos` has TAGs 1, 3–35, 51–75 and **102**; every TAG battlefield6 uses exists **except TAG 2** (team 2 rebirth). Three red marks with **TAG 102** at (468,20) (472,23) (464,17) sit at team 2's corner next to its merchants and its 2403 tower (TAG 52), the mirror of TAG 1's three blue marks: almost certainly the intended team 2 rebirth point (`(h)`: use TAG 102 when TAG 2 is missing). Marks are `TAG-藍` (blue, team 1 side) and `TAG-紅` (red, team 2 side). Marks 175,283 / 183,288 / 202,248 / 212,255 also carry a generator NPC (2386) in `f[11]` but have no event; ignore.

### 2.3 Creep paths (`rutas`, map 154)

| path | points | from → to | lane |
|---|---|---|---|
| 1 | 13 | (127,323) → (447,35) | team 1 mid, diagonal |
| 2 | 17 | (74,291) north along x≈80, then east along y≈25–35 → (435,47) | team 1 top |
| 3 | 10 | (165,378) east along y≈375, then north along x≈425 → (449,37) | team 1 bottom |
| 4 | 10 | (370,86) → (84,348) | team 2 mid |
| 5 | 16 | (358,31) west along the top, south along the left → (78,350) | team 2 top |
| 6 | 8 | (438,122) south along the right, west along the bottom → (83,351) | team 2 bottom |

Each path ends inside the enemy base, so creeps that survive walk to the 本陣.

### 2.4 What map 154 has besides battlefield6

- **Scripts**: `guiones` 154 has only D1–D7, each a single `A14 OPEN_SHOP`: D1 → shop **50**, D2 → **52**, D3 → **53**, D4 → **54**, D5 → **56**, D6 → **57**, D7 → **58**. `eventos` 154 is empty. No exits, no portals, no conditions: everything else (entry, teams, timers, victory) is server-side.
- **Merchants** (mpc NPCs, level 99, `不扣血模式`), one of each per base: 2396 Gem merchant (D1) (29,374) / (475,18); 2399 Equipment merchant (D2) (34,371) / (471,16); 2395 Synthetic Merchant (D5) (28,380) / (478,20); 2394 Magical Weapon Merchant (D6) (28,386) / (482,23); 2393 Sundry merchant (D7) (40,369) / (466,14). In the field: 2398 Supply merchant (D3) (268,288) and (232,147), 2397 Treasure Merchant (D4) (119,223) and (352,169). 2392 Antiquities dealer exists but is not placed.
- **Neutral creeps** (generators, respawn 80 s unless noted; all `怪物陣營`, levels 2–3 except 2380):

| NPC | at | count | HP | ATK ± | DEF | EXP | drop (money) |
|---|---|---|---|---|---|---|---|
| 2389 Vulture + 2388 Naughty monkey | (124,122), (238,338) | 2 + 1 | 400 / 450 | 145±5 / 270±25 (range 9) | 19 / 15 | 85 | 3262 (23 ± 2) |
| 2386 Tree Spirit | (295,317) | 1 | 1200 | 630±20 | 50 | 215 | 3265 (87 ± 3) |
| 2385 Thorn bird | (357,293) | 2 | 850 | 255±15 | 29 | 85 | 3264 (73 ± 2) |
| 2387 Stone man | (182,87) | 1 | 1200 | 630±20 | 50 | 215 | 3265 |
| 2382 Emerald Wolf + 2381 Wolf King | (128,183), (130,182) | 2 + 1 | 600 / 950 | 275±15 / 480±20 | 25 / 30 | 80 / 85 | 3263 (33 ± 2) / 3264 |
| 2391 Mountain wall viper + 2390 Mountain viper | (202,50), (204,48) | 2 + 1 | 600 / 950 | 275±15 / 480±20 | 25 / 30 | 80 / 85 | 3263 / 3264 |
| 2383 Wetland rot mushroom | (381,214) | 3 (respawn 70 s) | 400 | 170±20 | 10 | 65 | 3262 |
| **2380 Armored hero** (boss, lv 40) | (222,127) | 1 (respawn **1800 s**) | 13000 | 1800±40 (range 12) | 100 | **4340** | 3266 (110) |

2384 Plains lizard (lv 3, drop 3264) exists but is not placed. The `botin` names are "DOTA CP1…CP5 Universal" (3262–3266).

### 2.5 Map 64 and the DotA master

- Map 64 `guiones` **D5** (msg **40922** "I am a DOTA master.") → option 40923 "I want to participate in DOTA" → D1000035 **A115 OPEN_DOTALOBBY** (no parameters); option 40924 "Leave.". This is the **only `<動作 編號="115">` in any map's `guiones` or `eventos`**.
- **No NPC on map 64 (or anywhere) has entry 5**, and NPC **2371 "DOTA master"** (sprite 40001, lv 20, `中立`, no stats) is placed in **no** map (`mpc_objetos`, `spawns`). The lobby cannot be opened from the shipped data; REMAO must place 2371 on map 64 with entry 5 `(h)` (position too).
- The DotA FAQ messages **40931–40944** exist but **no script uses them**: 40931 "I would like to ask about the rules of DOTA." / 40932 / 40933 "About the operation?" / 40934 (WASD camera, space = back to hero, **G** = ping) / 40935 "What about hotkeys?" / 40936 (skills **F1–F4**, items **1–6**) / 40937 / 40938 (attributes, below) / 40939 "This is not the second branch, Only the second stream can conduct DOTA events." / 40940 / 40941 "I want to redeem the hero card." / 40942 (victory, 2 h draw) / 40943 / 40944 (cooldowns).

---

## 3. Heroes (`setting/big5/hero.xml`, loaded by `system.xml` `<英雄定義檔>`)

### 3.1 Fields

| field (alias) | values in the data |
|---|---|
| `編號` id | 5001–5048 (48 rows). **5001 "I'm not a hero yet"** (sprite 40002, `一般隱藏`, no skills, HP 99 MP 99 ATK 10, growth 1000/1000/1000) is the placeholder; **47 real heroes 5002–5048** |
| `順序` order, `頭像編號` icon | order = id − 5000; icon 100 (5001) or **102 for every hero** (no per-hero portrait) |
| `圖號1` pic / `圖號2` pic2 | sprite; pic2 never used |
| `類型` type | DEFINE 靈敏型 1 (AGI, 21 heroes), 體質型 2 (CON, 16), 心靈型 3 (MND, 10); `說明` repeats it ("Sensitive type", "Constitution Type", "Psychic Type") |
| `顯示方式` visible | DEFINE 顯示 0, 一般隱藏 1, 完全隱藏 2: all heroes 0 |
| `使用方式` use_type | DEFINE 試用免費 1 ("Try it for free!", window 65437), 需購買 2 ("Need to purchase before use", 3396): **all 試用免費** |
| `比例` zoom | sprite scale in ‰ (500–1200) |
| `投射特效` shoot_effect | projectile of ranged heroes |
| `平時/攻擊/陣亡音效` | M05501 / M05502 / M05503 for all |
| `技能1–8` | **only 技能1–4 used**, 5–8 are 0 |
| `HP`, `MP` | base HP 100–300; MP only on 5001 |
| `攻擊`, `攻擊變數`, `防禦`, `魔攻`, `魔防` | ATK 160–580, variance 30–150, DEF 10–40, MATK/MDEF 0 |
| `移動速度`, `攻擊速度`, `攻擊範圍` | move **85** for all; attack speed **40 AGI / 35 CON / 30 MND**; range 2 (melee), 12 or 14 (ranged) |
| `爆擊`, `閃躲` | 0 for all (the alias maps `critical` to `重擊機率`, which no row uses) |
| `敏捷`, `體質`, `心靈` | base attributes 12000–30000 (looks like ×1000 fixed point, `(h)`) |
| `提昇*` | per-level growth; only `提昇防禦` (10 for all) and `提昇敏捷/體質/心靈` (1000–3300) are non-zero |

Msg 40938 and strings 3426–3428: CON raises max HP and HP regen, AGI raises attack speed, MND raises max MP and MP regen, and the hero's own type attribute also raises its physical attack. No formula is given. The DotA shop items raise `敏捷`, `體質抵抗` and `心靈抵抗` (item.xml's CON / MND *resistance* fields), which in DotA evidently act as the hero's CON / MND.

### 3.2 Roster

| id | name | type | sprite | zoom | range | HP | ATK ± | DEF | atk spd | AGI / CON / MND | +per level | skills 1–3 (4 lv each) · ultimate (3 lv) |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 5002 | Zeus | MND | 42452 | 550 | 14 (proj 20542) | 100 | 170 ± 100 | 20 | 30 | 15000 / 20000 / 25000 | 1200 / 1800 / 2900, DEF +10 | 12046 Divine Thunder Judgment · 12050 Shackles of Divine Thunder · 12054 God's Protection · **U** 12058 Thunder Overload |
| 5003 | Poseidon | MND | 42451 | 700 | 14 (proj 50014) | 100 | 270 ± 100 | 30 | 30 | 14000 / 20000 / 26000 | 1400 / 1900 / 2700, DEF +10 | 12061 Water Balloon Blasting · 12065 Torrent barrier · 12069 Water surge · **U** 12073 Neptune Force Field |
| 5004 | Hades | CON | 42447 | 700 | 2 | 200 | 340 ± 100 | 20 | 35 | 20000 / 24000 / 16000 | 2100 / 2300 / 1700, DEF +10 | 12121 Soul Flame · 12125 Shadow Steps · 12129 The power of the netherworld · **U** 12133 Feast of the Hades Emperor |
| 5005 | Hera | AGI | 42455 | 800 | 2 | 150 | 320 ± 100 | 40 | 40 | 26000 / 17000 / 16000 | 2500 / 1900 / 1400, DEF +10 | 12346 Dagger Throwing · 12350 Translocation · 12354 The Majesty of the Queen · **U** 12358 Jab |
| 5006 | Athena | CON | 42442 | 800 | 2 | 150 | 290 ± 100 | 30 | 35 | 19000 / 26000 / 15000 | 1700 / 2500 / 1800, DEF +10 | 12031 Victory Impact · 12035 Holy Strike of Victory · 12039 Victory Recovery · **U** 12043 Aegis God Royal |
| 5007 | Ares | AGI | 42454 | 650 | 2 | 150 | 320 ± 100 | 30 | 40 | 25000 / 19000 / 14000 | 2400 / 1900 / 1500, DEF +10 | 12016 Spear thrust · 12020 Sweep an army · 12024 Rapid reflex · **U** 12028 War Incarnation |
| 5008 | Apollo | AGI | 42444 | 900 | 2 | 150 | 580 ± 100 | 30 | 40 | 23000 / 20000 / 18000 | 2300 / 2000 / 1700, DEF +10 | 12076 Treatment · 12080 Battle Poem · 12084 Sword of Truth · **U** 12088 Poem of Light |
| 5009 | Artemis | AGI | 42445 | 900 | 14 (proj 50073) | 100 | 290 ± 100 | 30 | 40 | 23000 / 17000 / 20000 | 2700 / 1700 / 1600, DEF +10 | 12091 Tsukiya · 12095 Moon seal technique · 12099 Moonthorn · **U** 12103 Moonlight Blessing |
| 5010 | Hephaestus | MND | 42453 | 600 | 14 (proj 50016) | 100 | 160 ± 100 | 20 | 30 | 16000 / 18000 / 26000 | 1700 / 1300 / 3000, DEF +10 | 12001 Flame Wave · 12005 Fire Rock Technique · 12009 Flame Strengthening · **U** 12013 Vulcan Fury |
| 5011 | Themis | CON | 42449 | 850 | 2 | 200 | 310 ± 100 | 10 | 35 | 15000 / 28000 / 18000 | 1700 / 3000 / 1500, DEF +10 | 12151 Fair Exchange · 12155 Fair Trial · 12159 Just Conviction · **U** 12163 Cross of Justice |
| 5012 | Demeter | CON | 42448 | 800 | 2 | 200 | 320 ± 100 | 10 | 35 | 18000 / 23000 / 19000 | 1900 / 2600 / 1500, DEF +10 | 12391 Vine Technique · 12395 Acanthosis · 12399 Leaf Dart Flurry · **U** 12403 Jitsujutsu |
| 5013 | Hermes | AGI | 42456 | 800 | 2 | 150 | 320 ± 100 | 20 | 40 | 23000 / 22000 / 14000 | 2600 / 1800 / 1500, DEF +10 | 12406 Plunder Rush · 12410 Dexterity Cloak · 12414 Leap Step · **U** 12418 Identify Weaknesses |
| 5014 | Seniya | CON | 42085 | 1200 | 2 | 200 | 340 ± 100 | 20 | 35 | 20000 / 26000 / 12000 | 2000 / 2900 / 1100, DEF +10 | 12226 Kill · 12230 Rage Charge · 12234 Bloodthirsty Rage · **U** 12238 Hell Sahua Slash |
| 5015 | Sai Yilian | CON | 42086 | 1200 | 2 | 200 | 300 ± 100 | 10 | 35 | 18000 / 24000 / 18000 | 1400 / 2500 / 2100, DEF +10 | 12211 Skybreak · 12215 War Cry · 12219 Power Formation · **U** 12223 Cross Shield Strike |
| 5016 | Sherry | AGI | 42088 | 1200 | 14 (proj 50003) | 100 | 340 ± 100 | 30 | 40 | 23000 / 17000 / 20000 | 2000 / 2000 / 2000, DEF +10 | 12241 Cyclone · 12245 Run · 12249 Fire Trap · **U** 12253 Rotary blade |
| 5017 | Almes | AGI | 42087 | 1200 | 2 | 150 | 300 ± 100 | 40 | 40 | 25000 / 19000 / 14000 | 2600 / 1700 / 1500, DEF +10 | 12286 Thunder Assassination · 12290 Infection and rupture · 12294 Two combos · **U** 12298 Potential Explosion |
| 5018 | Kate | MND | 42089 | 1200 | 14 (proj 50039) | 100 | 310 ± 100 | 10 | 30 | 19000 / 19000 / 24000 | 1900 / 1900 / 2200, DEF +10 | 12256 Fireball · 12260 Lightning Bolt · 12264 Frozen earth technique · **U** 12268 Purge |
| 5019 | Haward | AGI | 42090 | 1200 | 2 | 150 | 230 ± 100 | 30 | 40 | 23000 / 18000 / 20000 | 3000 / 1900 / 1600, DEF +10 | 12271 Trembling · 12275 Hellflame · 12279 Dark Violence · **U** 12283 Bloom-Destroy Spirits |
| 5020 | Ileka | MND | 42091 | 1200 | 14 (proj 50038) | 100 | 270 ± 100 | 20 | 30 | 15000 / 20000 / 26000 | 1400 / 2100 / 2800, DEF +10 | 12301 Arrow of Light · 12305 Light Arrow Seal · 12309 Light vector interference · **U** 12313 Komyo Renya |
| 5021 | Margaret | MND | 42092 | 1200 | 14 (proj 50034) | 100 | 240 ± 100 | 20 | 30 | 17000 / 19000 / 24000 | 1200 / 1900 / 2900, DEF +10 | 12324 Nimbus Strike · 12316 Holy Poem · 12320 Restoration · **U** 12328 Chain of Life |
| 5022 | Cerberus | CON | 42180 | 800 | 2 | 150 | 360 ± 100 | 10 | 35 | 16000 / 28000 / 16000 | 1700 / 2700 / 1600, DEF +10 | 12136 Beast Attack · 12140 Frantic · 12144 Guarding breath · **U** 12148 Hellraiser |
| 5023 | Argus | CON | 42103 | 500 | 2 | 200 | 320 ± 100 | 10 | 35 | 20000 / 24000 / 16000 | 2100 / 2700 / 1200, DEF +10 | 12106 Incandescent · 12110 Skull-breaking blow · 12114 Giant wrist · **U** 12118 Loyal Guard |
| 5024 | Minotaur | CON | 42105 | 750 | 2 | 100 | 320 ± 100 | 20 | 35 | 20000 / 23000 / 17000 | 1900 / 2600 / 1500, DEF +10 | 12181 Earthshattering Wave · 12185 Hammering · 12189 Wild Fighting Spirit · **U** 12193 Engraving hoof marks |
| 5025 | Medusa | AGI | 42425 | 700 | 2 | 150 | 280 ± 100 | 40 | 40 | 25000 / 17000 / 18000 | 2600 / 1700 / 1700, DEF +10 | 12196 Vicious Blow · 12200 Swallow · 12204 The Power of Medusa · **U** 12208 Petrification |
| 5026 | Thanatos, God of Death | AGI | 42406 | 800 | 2 | 150 | 270 ± 100 | 40 | 40 | 25000 / 17000 / 18000 | 2900 / 1600 / 1500, DEF +10 | 12166 Harvest · 12170 Whirling Scythe · 12174 Soul Absorption · **U** 12178 Death Night |
| 5027 | Pan | CON | 42066 | 750 | 14 (proj 50073) | 150 | 300 ± 100 | 30 | 35 | 20000 / 24000 / 15000 | 2000 / 2500 / 1500, DEF +10 | 12331 Shoot hard · 12335 Wild Instinct · 12339 Dirty Arrow · **U** 12343 Natural Durability |
| 5028 | Siren | AGI | 40147 | 900 | 14 (proj 50073) | 100 | 250 ± 100 | 40 | 40 | 25000 / 17000 / 18000 | 2900 / 1600 / 1500, DEF +10 | 12361 Poison Swamp · 12365 Poison gas shooting · 12369 Toxic secret medicine · **U** 12373 Toxic Impact |
| 5029 | Chimera | AGI | 42236 | 750 | 2 | 150 | 310 ± 100 | 30 | 40 | 24000 / 17000 / 19000 | 2400 / 1700 / 1900, DEF +10 | 12376 Dragon Breath · 12380 Goat Boxing · 12384 Lion Swift · **U** 12388 Synthetic Beast |
| 5030 | Fire Fist Baphomet | AGI | 42402 | 800 | 14 (proj 50013) | 100 | 270 ± 100 | 30 | 40 | 25000 / 18000 / 17000 | 3000 / 1700 / 1300, DEF +10 | 12421 Fire Fever · 12425 Fire Fist · 12429 Blazing Mastery · **U** 12433 Great Destruction Fireball |
| 5031 | Fire elemental king | CON | 42313 | 700 | 2 | 200 | 320 ± 100 | 20 | 35 | 19000 / 24000 / 17000 | 1800 / 2600 / 1500, DEF +10 | 12436 Fire Spirit Summoning · 12440 Fire Spirit Sacrifice · 12444 Blazing Swiftness · **U** 12448 Vulcan Tianwei |
| 5032 | Wind Elemental King | AGI | 42310 | 700 | 2 | 150 | 290 ± 30 | 30 | 40 | 23000 / 20000 / 17000 | 3000 / 2000 / 1500, DEF +10 | 12481 Step of the Wind · 12485 Wind Spirit Summon · 12489 Feng Ming · **U** 12493 Hurricane |
| 5033 | King of Earth Elements | CON | 42319 | 650 | 2 | 100 | 270 ± 100 | 10 | 35 | 15000 / 25000 / 18000 | 1700 / 2800 / 1500, DEF +10 | 12451 Earthquake Strike · 12455 The Wrath of the Earth Spirit · 12459 Endurance · **U** 12463 Earth Spirit Awakening |
| 5034 | Water Elemental King | MND | 42316 | 700 | 14 (proj 50014) | 100 | 200 ± 30 | 20 | 30 | 18000 / 18000 / 24000 | 1000 / 1800 / 3200, DEF +10 | 12466 Frozen Earth · 12470 Cold air perception · 12474 Ice crystal barrier · **U** 12478 Arctic Storm |
| 5035 | Volcker | AGI | 42080 | 950 | 12 (proj 20101) | 100 | 270 ± 100 | 20 | 40 | 23000 / 19000 / 18000 | 2500 / 1800 / 1700, DEF +10 | 12496 Destiny Impact · 12500 Divination of Destiny · 12504 Twisted Destiny · **U** 12508 Advance destiny |
| 5036 | Dionysius | CON | 43625 | 900 | 2 | 200 | 290 ± 100 | 20 | 35 | 18000 / 30000 / 12000 | 1500 / 3300 / 1200, DEF +10 | 12526 Spirits Sharing · 12530 Drunk instinct · 12534 Drunken Fog · **U** 12538 The Wrath of Dionysus |
| 5037 | Talos | CON | 43725 | 600 | 2 | 200 | 290 ± 100 | 20 | 35 | 17000 / 26000 / 17000 | 2100 / 2400 / 1500, DEF +10 | 12549 Energy Transfer · 12545 Mobility Enhancement · 12541 Automatic repair · **U** 12553 Vulcan Cannon |
| 5038 | Ragmon | AGI | 43627 | 800 | 2 | 100 | 310 ± 100 | 40 | 40 | 25000 / 19000 / 16000 | 2700 / 1900 / 1400, DEF +10 | 12556 Chain Sword · 12560 Dragon Armor · 12564 Slaughterer · **U** 12568 Tianxiang Dragon Flash |
| 5039 | Captain Hengxing | AGI | 43279 | 900 | 14 (proj 20221) | 100 | 220 ± 100 | 40 | 40 | 24000 / 16000 / 20000 | 2790 / 1580 / 1790, DEF +10 | 12571 Penetrating Shot · 12575 Explosive Gunpowder · 12579 Gunfire training · **U** 12583 Marked for Death |
| 5040 | Heimdall | AGI | 42652 | 650 | 2 | 300 | 220 ± 100 | 30 | 40 | 26000 / 20000 / 14000 | 2400 / 2200 / 1400, DEF +10 | 12586 Sword Light · 12590 Galar Horn · 12594 Light and heat sword · **U** 12598 Dawn |
| 5041 | Ingram | AGI | 43833 | 1200 | 2 | 280 | 290 ± 100 | 20 | 40 | 20000 / 18000 / 25000 | 2350 / 1750 / 1900, DEF +10 | 12601 Fantasy Sword · 12605 Swift Cut · 12609 Magic Release · **U** 12613 Magic Sword Art |
| 5042 | Odin | MND | 42460 | 600 | 14 (proj 50014) | 100 | 200 ± 30 | 20 | 30 | 18000 / 18000 / 24000 | 1000 / 1800 / 3200, DEF +10 | 12511 Black Crow Scavenging · 12515 Crow Claw Battle · 12519 Supreme Wisdom · **U** 12523 Kungunir |
| 5043 | Sol | CON | 40084 | 600 | 2 | 200 | 290 ± 100 | 20 | 35 | 18000 / 30000 / 12000 | 1500 / 3300 / 1200, DEF +10 | 12627 Infinitely powerful · 12631 Quake · 12635 Invincible · **U** 12639 Thor |
| 5044 | Freya | AGI | 43836 | 700 | 2 | 100 | 310 ± 100 | 40 | 40 | 25000 / 19000 / 16000 | 2700 / 1900 / 1400, DEF +10 | 12642 Whirling Blade · 12646 Speed Assassination · 12650 Heroic Spirit Sanction · **U** 12654 Ten Thousand Swords Align |
| 5045 | Loki | AGI | 40087 | 1000 | 2 | 100 | 310 ± 100 | 40 | 40 | 25000 / 19000 / 16000 | 2700 / 1900 / 1400, DEF +10 | 12657 Stealth · 12661 Chain Wall · 12665 Wrath of Hate · **U** 12669 Furious |
| 5046 | Remiel | CON | 42654 | 600 | 2 | 200 | 290 ± 100 | 20 | 35 | 18000 / 30000 / 12000 | 1500 / 3300 / 1200, DEF +10 | 12672 Ice Shock · 14110 Frost Thorn · 14114 Froststone Greataxe · **U** 14118 Absolute Zero |
| 5047 | Hella | MND | 42655 | 800 | 14 (proj 50014) | 100 | 200 ± 30 | 20 | 30 | 18000 / 18000 / 24000 | 1000 / 1800 / 3200, DEF +10 | 14121 Smoker Calls · 14125 Self-destruction ghost summons · 14129 Greedy Ghost Summons · **U** 14133 The Ghost King Arrives |
| 5048 | Tofu man | MND | 42099 | 1000 | 14 (proj 50014) | 100 | 200 ± 150 | 15 | 30 | 17000 / 19000 / 15000 | 1000 / 2000 / 3000, DEF +10 | 15517 Mapo tofu · 15521 Frozen tofu · 15525 Stinky Tofu · **U** 15529 Big Magic Panda Tofu |

All 47 sprites exist. 30 heroes are melee (range 2), 16 ranged at 14 and Volcker at 12.

### 3.3 Skills

- Each hero has **3 basic skills × 4 levels** (consecutive `hechizos` ids, `技能等限` **1 / 3 / 5 / 7**, i.e. max skill level = (hero level + 1) / 2) and **1 ultimate × 3 levels** (`技能等限` **6 / 11 / 15**). The pattern holds for all 47 heroes. Each higher level has `升級覆蓋` = the previous id (it replaces it).
- All **705** skill rows (12001–15531) exist in `hechizos`; the **217** spells they chain to (`轉嫁法術`, `觸發法術`) exist too. Damaging hero skills carry `專剋系別 創造物, 專剋數值 -9527` (probably: no effect on structures `(h)`) and often `不能對NPC施放`.
- Summons (`召喚型`, NPC in `動態參數1`, seconds in `動態參數2`): 12133–12135 Hades → NPC 2375 × 10 (30 s); 12249–12252 Sherry Fire Trap → 2376–2379 (50 s); 12436–12439 Fire elemental king → 2367 Fire Element (40 s, count 1–4); 14121–14135 Hella → monsters 970–984 (smokers, suicide ghosts, gluttons, Ghost King). The NPCs exist; 2375–2379 have no sprite (see 1.7).
- **Hero level**: `setting/level.xml` column `英雄` (exp11) has exactly **20 levels**: 0, 200, 500, 900, 1400, 2000, 2700, 3500, 4400, 5400, 6500, 7700, 9000, 10400, 11900, 13500, 15200, 17000, 18900, **20900** (steps grow by 100, so these read as cumulative totals). Lane creeps and structures give EXP 65; the boss 4340.
- Skill points: the HUD shows "Remaining skill points" (32720) and 3415 "Unused skill points: %d"; 3336 / 3337 / 3338 / 3341 / 3408 / 3409 are the learn errors. How many points per level is not in the data `(h)`; 1 per level gives 20 points for 15 skill levels.

### 3.4 Hero cards

Items **10490–10530** "Hero card: <hero>" (`一般`, sells for 1, `原型介面` 28838, **`使用公式` 48**, `動態資料1` = hero id, `動態資料2` = duration in seconds, 0 = permanent): one per hero 5002–5041, plus **10523** "7-day hero card" for 5039 (`動態資料2` 604800, untradeable). **10531–10589** are "Reserved". **Heroes 5042–5048 have no card.** Messages: 3449 "You can now use hero %s permanently.", 3450 "…to %s/%s/%s %s:%s", 3451 "…there is no need to use it again." Sources: the mall (`紅利商品`, 2000 bonus points: 10490, 10491, 10498, 10501, 10502, 10503, 10508, 10511, 10514, 10516, 10522, 10524) and `canjes` group 87 (10503 and 10522 for 5 of 8445–8449 Emerald Wolf King Shinbone / White Deer Antlers / Orangutan King Fur / Lion Mane / Golden Dragon Skull). Since every hero is `試用免費`, a card changes nothing unless some heroes are made `需購買` `(h)`.

---

## 4. Items and combining

### 4.1 The DotA shops

All `DOTA道具` items are level 1, `不可交易`, `不可存倉庫`, `不打折扣`, and sell back for **50 %** (`收購價格`). Overview rule 7 (window 65231): only DotA items can be used in DotA and they cannot be used outside. `使用公式 2` = passive regen (`動態資料1` HP/s, `動態資料2` MP/s); `使用公式 1` + `可使用` + `使用不扣` = an active spell book (the spell is cast, the item is kept).

**Shop 50**: NPC 2396 Gem merchant (D1)

| id | name | price / sell | effect | dotamake |
|---|---|---|---|---|
| 10025 | Physique Gloves | 160 / 80 | CON +3 |  |
| 10029 | Agility Leather Boots | 150 / 75 | AGI +3 |  |
| 10033 | Psychic Astrology Robe | 140 / 70 | MND +3 |  |
| 10037 | Used Necklace | 50 / 25 | AGI +1, CON +1, MND +1 |  |
| 10050 | Stamina Necklace | 1600 / 800 | max HP +350 |  |
| 10026 | Helmet Of Constitutional Strength | 480 / 240 | CON +6 |  |
| 10030 | Round Hat Of Agility | 450 / 225 | AGI +6 |  |
| 10034 | Psychic Pointed Hat | 405 / 203 | MND +6 |  |
| 10038 | Glowing Ring | 170 / 85 | AGI +2, CON +2, MND +2, spell 12773 "Spell offset increased by 5%" (while equipped) |  |
| 10051 | Magic Necklace | 1000 / 500 | max MP +300 |  |
| 10027 | Warrior Hand Ax | 1100 / 550 | CON +10 |  |
| 10031 | Hunter Spear | 1000 / 500 | AGI +10 |  |
| 10035 | Wizard's Staff | 1050 / 525 | MND +10 |  |
| 10061 | Blessed Amulet | 485 / 243 | AGI +3, CON +3, MND +6, spell 12775 "Spell offset increased by 15%" (while equipped) | recipe 3 |
| 10052 | Vitality Necklace | 900 / 450 | max HP +150, max MP +100 |  |

**Shop 52**: NPC 2399 Equipment merchant (D2)

| id | name | price / sell | effect | dotamake |
|---|---|---|---|---|
| 10040 | Dagger | 450 / 225 | ATK +80 |  |
| 10041 | Rapier | 1000 / 500 | ATK +150 |  |
| 10042 | Two Handed Sword | 1300 / 650 | ATK +200, DEF +5 |  |
| 10043 | Iron Ax | 1500 / 750 | ATK +100, atk spd +15 |  |
| 10044 | Halberd | 1850 / 925 | ATK +300 |  |
| 10045 | Round-handled Ax | 1100 / 550 | ATK +100, DEF +20 |  |
| 10046 | Dragon Soul Ax | 1200 / 600 | ATK +240 |  |
| 10047 | Bloodthirsty Ax | 1400 / 700 | ATK +120, spell 12883 "Heal yourself with 2% of attack power" (on hit) |  |
| 10053 | Defensive Gloves | 180 / 90 | DEF +8 |  |
| 10054 | Durable Helmet | 950 / 475 | DEF +20, HP regen +2/s |  |
| 10055 | Chain Of Resolute | 1550 / 775 | DEF +40 |  |

**Shop 53**: NPC 2398 Supply merchant (D3)

| id | name | price / sell | effect | dotamake |
|---|---|---|---|---|
| 10039 | Supreme Ring | 2050 / 1025 | AGI +10, CON +10, MND +10, spell 12775 "Spell offset increased by 15%" (while equipped) |  |
| 10386 | Spell Book: Quick Walk | 2200 / 1100 | MND +6, spell 12871 "Spell Book: Quick Walk" (on use) | recipe 21 |
| 10387 | Spell Book: Quick Walk | 3200 / 1600 | MND +9, spell 12872 "Spell Book: Quick Walk" (on use) | recipe 22 |
| 10389 | Spellbook: Healing | 2600 / 1300 | AGI +6, MND +6, spell 12865 "Spellbook: Healing" (on use) | recipe 23 |
| 10391 | Spellbook: Fortitude | 2200 / 1100 | MND +12, spell 12867 "Spellbook: Fortitude" (on use) | recipe 24 |
| 10393 | Spell Book: Barrier Spell | 2200 / 1100 | MND +10, spell 12869 "Spell Book: Barrier Spell" (on use) | recipe 25 |
| 10446 | Healing Potion | 85 / 42 | spell 12850 "Healing potion" (on use), stackable |  |
| 10447 | Therapeutic Ointment | 65 / 32 | spell 12849 "Therapeutic ointment" (on use), stackable |  |
| 10456 | Magic Potion | 50 / 25 | spell 12860 "Magic potion" (on use), stackable |  |

**Shop 54**: NPC 2397 Treasure Merchant (D4)

| id | name | price / sell | effect | dotamake |
|---|---|---|---|---|
| 10056 | Black Iron Heavy Sword | 2600 / 1300 | ATK +360 |  |
| 10057 | Wing Blade | 2700 / 1350 | ATK +400, atk spd +15 |  |
| 10058 | Cross Greatsword | 3000 / 1500 | ATK +350, AGI +5, CON +5, MND +5, spell 12775 "Spell offset increased by 15%" (while equipped) |  |
| 10028 | Giant Two-handed Sword | 3100 / 1550 | CON +24 |  |
| 10032 | Serpentine Longbow | 3000 / 1500 | AGI +24 |  |
| 10036 | Elf Staff | 2400 / 1200 | MND +24 |  |
| 10385 | Spell Book: Fast Walk | 1200 / 600 | MND +3, spell 12870 "Spell Book: Fast Walk" (on use) |  |
| 10388 | Spellbook: Healing | 1600 / 800 | AGI +3, MND +3, spell 12864 "Spellbook: Healing" (on use) |  |
| 10390 | Spellbook: Fortitude | 1200 / 600 | MND +6, spell 12866 "Spellbook: Fortitude" (on use) |  |
| 10392 | Spellbook: Shield Wall | 1200 / 600 | MND +5, spell 12868 "Spellbook: Shield Wall" (on use) |  |

**Shop 56**: NPC 2395 Synthetic Merchant (D5)

| id | name | price / sell | effect | dotamake |
|---|---|---|---|---|
| 10059 | Iron Giant Gloves | 500 / 300 | DEF +20, CON +5 | recipe 1 |
| 10060 | Marksman's Wrist Armor | 500 / 250 | AGI +6, max HP +75, HP regen +3/s | recipe 2 |
| 10454 | Agility Gloves | 600 / 300 | AGI +5, atk spd +30 | recipe 26 |
| 10376 | Philosopher's Stone | 2600 / 1300 | max HP +400, max MP +400 | recipe 12 |
| 10369 | Berserker's Bracers | 2100 / 1050 | CON +10, spell 12879 "Berserker" (on use) | recipe 5 |
| 10374 | Displacement Cloak | 2600 / 1300 | atk spd +30, spell 12848 "Swiftness" (on use) | recipe 10 |
| 10379 | Earth Armor | 3900 / 1950 | DEF +40, HP regen +4/s, spell 12852 "Heals 60HP" (when hit 60%) | recipe 15 |

**Shop 57**: NPC 2394 Magical Weapon Merchant (D6)

| id | name | price / sell | effect | dotamake |
|---|---|---|---|---|
| 10370 | Mithril Heavy Sword | 4200 / 2100 | ATK +320, DEF +60 | recipe 6 |
| 10371 | Thief's Lightblade | 3400 / 1700 | ATK +150, AGI +10, atk spd +30, usable | recipe 7 |
| 10372 | Cruel Blade | 3100 / 1550 | ATK +280, spell 12963 "2.0x damage" (on hit 13%) | recipe 8 |
| 10373 | Hammer Of Coma | 4300 / 2150 | ATK +400, CON +5, spell 4586 "Stun 1sec" (on hit 15%) | recipe 9 |
| 10375 | Sweep The Halberd | 3200 / 1600 | ATK +150, CON +10, atk spd +15, spell 12877 "35% area damage" (on hit) | recipe 11 |
| 10377 | King's Sword | 6700 / 3350 | ATK +600, AGI +10, CON +10, MND +10, spell 12778 "Spell offset increased by 30%" (while equipped) | recipe 13 |
| 10380 | Bloody Dance Axe | 4900 / 2450 | ATK +350, atk spd +15, spell 12876 "Heal yourself with 6% attack power" (on hit) | recipe 16 |
| 10381 | Hammer Of Life | 6400 / 3200 | CON +30, max HP +350, HP regen +10/s | recipe 17 |
| 10382 | Killing The Reverse Blade | 5050 / 2700 | ATK +750, atk spd +30, spell 12874 "150 damage" (on hit 15%) | recipe 18 |
| 10383 | Broken Steel Excalibur | 7000 / 3500 | ATK +550, spell 12962 "2.5 times damage" (on hit 10%) | recipe 19 |
| 10378 | Sealing Staff | 4000 / 2000 | MND +35, spell 12875 "Sealing technique" (on use) | recipe 14 |
| 10384 | Book Of Forbidden Curses | 4400 / 2200 | ATK +150, MND +35, spell 12873 "Book of Forbidden Curses" (on use) | recipe 20 |

**Shop 58**: NPC 2393 Sundry merchant (D7)

| id | name | price / sell | effect | dotamake |
|---|---|---|---|---|
| 10448 | Rune Of Force Of Nature | 800 / 400 | HP regen +4/s |  |
| 10449 | Rune Of Magic Fountain | 900 / 450 | MP regen +3/s |  |
| 10450 | Rune Of Regeneration | 200 / 100 | HP regen +2/s |  |
| 10451 | Guidance Rune | 200 / 100 | MP regen +1/s |  |
| 10048 | Talisman Of Swift Step | 500 / 250 | move +35 |  |
| 10049 | Lightness Charm | 250 / 125 | atk spd +15 |  |
| 10368 | Amulet Of Speed | 1250 / 625 | atk spd +30, move +35 | recipe 4 |
| 10590 | Wind Spirit Ring | 4250 / 2125 | ATK +200, AGI +12, atk spd +30, move +35 | recipe 28 |
| 10591 | Water Spirit Ring | 4250 / 2125 | ATK +200, MND +12, atk spd +30, move +35 | recipe 29 |
| 10592 | Earth Spirit Ring | 4250 / 2125 | ATK +200, CON +12, atk spd +30, move +35 | recipe 30 |
| 10593 | Fire Spirit Ring | 4250 / 2125 | ATK +300, atk spd +40, move +35 | recipe 31,32 |
| 10455 | Rune Orb | 1900 / 950 | AGI +3, CON +3, MND +3, max HP +75, HP regen +5/s, MP regen +3/s, spell 12774 "Spell offset increased by 10%" (while equipped) | recipe 27 |
| 10456 | Magic Potion | 50 / 25 | spell 12860 "Magic potion" (on use), stackable |  |

Not in any shop: **7984 / 7985 "DotA Tools 1 / 2"** (test items, "the system will unconditionally force it to be recycled") and **10594–10599 "Dota Reserved"** (copies of 10450, 10451, 10454, 10455 and two stackable sell-for-10000 tokens).

### 4.2 `dotamake.xml` (loaded as `<dota合成定義檔>`)

Fields `編號`, `合成物品` (result), `合成費用` (fee), `合成材料1–6` (aliases material1–6; the alias for 4 is misspelled `aterial4`). **In 24 of 32 recipes price(result) = fee + Σ price(materials)**, so buying a combined item from shops 56/57/58 is buying its recipe.

| # | result | fee | materials | price check |
|---|---|---|---|---|
| 1 | 10059 Iron Giant Gloves | 160 | 10025 + 10053 | = 500 |
| 2 | 10060 Marksman's Wrist Armor | 150 | 10029 + 10450 | = 500 |
| 3 | 10061 Blessed Amulet | 175 | 10033 + 10038 | = 485 |
| 4 | 10368 Amulet Of Speed | 500 | 10048 + 10049 | = 1250 |
| 5 | 10369 Berserker's Bracers | 1000 | 10027 | = 2100 |
| 6 | 10370 Mithril Heavy Sword | 450 | 10041 + 10045 + 10055 | 4100 ≠ 4200 |
| 7 | 10371 Thief's Lightblade | 1400 | 10041 + 10031 | = 3400 |
| 8 | 10372 Cruel Blade | 1650 | 10040 + 10041 | = 3100 |
| 9 | 10373 Hammer Of Coma | 1240 | 10025 + 10042 + 10046 | 3900 ≠ 4300 |
| 10 | 10374 Displacement Cloak | 2100 | 10048 | = 2600 |
| 11 | 10375 Sweep The Halberd | 1000 | 10027 + 10043 | 3600 ≠ 3200 |
| 12 | 10376 Philosopher's Stone | 0 | 10050 + 10051 | = 2600 |
| 13 | 10377 King's Sword | 1650 | 10039 + 10056 | 6300 ≠ 6700 |
| 14 | 10378 Sealing Staff | 2000 | 10035 + 10051 | 4050 ≠ 4000 |
| 15 | 10379 Earth Armor | 1450 | 10448 + 10055 | 3800 ≠ 3900 |
| 16 | 10380 Bloody Dance Axe | 900 | 10047 + 10056 | = 4900 |
| 17 | 10381 Hammer Of Life | 1700 | 10028 + 10050 | = 6400 |
| 18 | 10382 Killing The Reverse Blade | 850 | 10043 + 10057 | = 5050 |
| 19 | 10383 Broken Steel Excalibur | 900 | **10372** + 10058 | = 7000 |
| 20 | 10384 Book Of Forbidden Curses | 1000 | 10036 + 10041 | = 4400 |
| 21, 22 | 10386, 10387 Spell Book: Quick Walk II, III | 1000 each | 10385 → 10386 → 10387 | = 2200, 3200 |
| 23 | 10389 Spellbook: Healing II | 1000 | 10388 | = 2600 |
| 24 | 10391 Spellbook: Fortitude II | 1000 | 10390 | = 2200 |
| 25 | 10393 Spell Book: Barrier Spell | 1000 | 10392 | = 2200 |
| 26 | 10454 Agility Gloves | 200 | 10029 + 10049 | = 600 |
| 27 | 10455 Rune Orb | 200 | 10448 + 10449 | = 1900 |
| 28–30 | 10590 Wind / 10591 Water / 10592 Earth Spirit Ring | 1550 / 1595 / 1520 | 10368 + 10041 + 10030 / 10034 / 10026 | = 4250 |
| 31 | 10593 Fire Spirit Ring | 500 | 10368 + 10043 + 10043 | 4750 ≠ 4250 |
| 32 | 10593 Fire Spirit Ring | 500 | 10368 + 10043 | 3250 ≠ 4250 |

Rows 31 and 32 have the same result (the comment says the later row wins); 4250 would fit 10368 + 10043 + 10041 (Rapier), probably the intended recipe. All item spells (32) exist in `hechizos`.

---

## 5. Client UI (`wnd06.xml` / `wnd07.xml`, `script/battlefield.l`, `script/main.l`)

Lua state (battlefield.l): `WND_DOTALOBBY`, `WND_MINIDOTALOBBY`, `WND_CREATEDOTA`, `WND_SELECTHERO`, `WND_DOTASCOREBOARD`, `WND_DOTATEAM`, `WND_DOTASUPPORT`, `WND_DOTALEAVE_CONFIRM`, `CREATEDOTA_TYPE 0`, `CREATEDOTA_MAP 0`, `CREATEDOTA_LEVEL 1`, `CREATEDOTA_PEOPLE 5`, `CREATEDOTA_MODE 0`, `CREATEDOTA_REPEAT 1`; main.l: `WND_DOTA_BOARD_UI`, `WND_DOTA_SHOP_UI`. Every `Create…`/`Destroy…` function below is called by the client engine (on a server message), never from Lua, except `CreateDotACreateWnd` (lobby button).

| window | opened by | layout and controls |
|---|---|---|
| **65250 DotA lobby** (780 × 458, centred) | `CreateDotALobby()` → `game.handledotabutton2(wnd, 65250, 0, 0)`; `CloseDotALobby()` | 65251 "Reorganize" (refresh), 65253 "Join quickly" → `OnClickDotALobbyButton`; 65252 "Start a new game" → `OnDotALobbyCreateNew` → `CreateDotACreateWnd()`; scrollbar 65254 (range 0–100); room list slots **65270–65276** (appdata 0–6, 7 per page), each built from the row template 65261 room name / 65264 icon / 65265 "Slots:" + 65262 / 65266 "Time:" + 65263 / 65267 "5vs5" / 65268 "Morale mode" (all `OnClickDotALobbyButton`); 65255 "1/20". Left pane: 65230 / **65231 "Dota Overview"** rules text when no room is selected, or **65280** room detail: Team 1 / Team 2 (65281/65282), columns Player name / Level / Class, **5 rows per team** (65289–65298); Name / Game type / Select map / Level restrictions / Party Size / Progress mode (65299–65304, values 65305–65310), 65314; password edit 65313 (max 8) and 65311 "Join this game" |
| **65201 Start a new game** (create room) | `CreateDotACreateWnd()` → `InitCreateDotAWnd` (resets globals, clears edits) → `UpdateCreateDotAWnd()` → `game.updatecreatedotawnd()` | rows Game type / Select map / Level restrictions / Party Size / Progress mode / Hero selection / Password (edit 65215, max 8) / Room name (edit 65216, max 16), each with ◀ ▶ buttons: `OnDotAChangeType` (always 0), `OnDotAChangeMap` (always 0), `OnDotAChangeLevel` (1, 5, 10 … 120, wraps), `OnDotAChangePeople` (**1 or 5**; Hong Kong build 1/3/5, Japan build 1/2/5), `OnDotAChangeMode` (0 Normal 3331 / 1 Morale 3332), `OnDotAChangeHeroRepeat` (1 or 5; 3504–3507). 65227 "Confirm" → `OnDotAAnnounce` → **`game.sendcreatedota()`**; 65228 "Cancel" / close → `OnDotACloseWnd` |
| **65350 mini lobby** (left edge, while waiting) | `CreateMiniDotALobby()` / `DestroyMiniLobby()` | name slots 65351–65355 (team 1), 65356–65360 (team 2); 65361 "Team 1" / 65362 "Team 2" (change side), 65364 "Quit", 65363 "x" (kick, row button) → `OnClickMiniLobbyButton`; 65365 "Information" (no handler) |
| **65400 Choose a hero** (600 × 370) | `CreateSelectHeroUI()` → `handledotabutton2(wnd, 65400, 0, 0)` / `DestroySelectHeroUI()` | hero names 65404–65413 (10 per page), 65402 / 65403 previous / next page; sprite view 65401 in frame 65438; name 65435; 65437 "Try it for free!" and 65439 "Maturity" (use type / card expiry); 4 skill icons 65414–65417; description 65418; stats Attack / Defense / Attack speed / Critical / Dodge / Agility / Stamina / Soul (65419–65426, values 65427–65434); 65436 "Sure" → `OnClickSelectHeroButton` |
| **32500 DotA HUD** (bottom of the screen) | `CreateDotaBoardWnd()` → `game.openmap(2, wnd)` (minimap mode 2 into 32506, 196 × 153) / `DestroyDotaBoardWnd()`; `sys.l` re-anchors it on resize when `__BATTLEFIELD_DOTA` | 32609 hero picture, 32600 name, 32520 / 32521 HP / MP bars, 32611 "Lv. 1", 32612 EXP number + 32613 bar, 8 stat values 32601–32608, **6 item slots 32510–32515** (`OnDotaButtonCommandEx`, `OnDotaCommandDrag`, `OnDotaCommandDrop`), 3 "Switch" toggles 32502 / 32504 / 32505, **32508 "Call for reinforcements"**, **32509 "Quit"** (→ `OnDotaButtonCommand`); skill row 32503: learn buttons **32711–32714**, 32720 "Remaining skill points", **skill shortcuts 32700–32703** (`OnUseQuickKey`, F1–F4); chat 32541 / 32543; buffs 32800 (20 icons, `OnUpdateCharMagicState`). 32710 is a stand-alone copy of the learn row |
| **34100 Shop** (412 × 286) | `CreateDotaShopWnd()` → `game.handledotauiinit(wnd, 34100)` / `DestroyDotaShopWnd()` | 15 goods 34101–34115 (3 × 5; shop 50 has exactly 15), 8 slots 34130–34137, 34150 "Buy", 34151 "Sell", recipe panel 34153 (result) + **6 material slots 34154–34159**, 34170 "Synthesis", 34171 money ("9999"); all buttons `OnDotaButtonCommand`. 34160–34165 are six loose buttons outside the tree |
| **65490 Reinforcements** (162 × 245) | `CreateDotASupportWnd()` → `handledotabutton2(wnd, 65490, 0, 0)` | "Top lane" 65491–65493, "Mid lane" 65494–65496, "Bottom lane" 65497–65499 (icons 50063 / 50064 / 50065) = `援兵` ids 0–8. The layout binds no handler; `OnClickDotASupportButton` (calls `handledotabutton2`, then closes) exists in Lua |
| **65480 team frames** | `CreateDotATeamWnd()` / `DestroyDotATeamWnd()` | 4 teammate frames 65482–65485 (appdata 0–3): button 65481, picture 65486, HP / MP bars, name ("Prairie dog test"), level, 20 buff icons (party-frame ids 35301–35520) |
| **65450 Settlement** (results, 560 × 350) | `CreateDotAScoreboard()` → `handledotabutton2(wnd, 65450, 0, 0)` / `DestroyDotAScoreboard()` | Team 1 / Team 2 (65457 / 65458), 6 rows each (65459–65464, 65465–65470), row template **Character name / KP value / Amount of money / Kills / Deaths / Assists** (65451–65455, 65471); side panels 65456 / 65472 |
| **65510 leave confirm** | `CreateDotALeaveConfirmWnd()` / `DestroyDotALeaveConfirm()` | 65511 "Are you sure you want to exit? (Money will return to 0)", 65512 OK → `OnDotaButtonCommand`, 65513 cancel → `OnDotaCancelLeave` |

`game.*` calls that the client makes (each implies a client → server message; the packet layouts live in the executable, which is not in the data): `handledotabutton2(wnd, ctrl, a2, a3)` (every lobby / mini-lobby / hero / shop / HUD / reinforcement / scoreboard button and the window inits), `handledotabutton2Ex` (item slot clicks), `handledotaDrag` / `handledotaDrop` (moving items between slots), `handledotauiinit(wnd, 34100)`, `sendcreatedota()`, `updatecreatedotawnd()`, `openmap(2, wnd)`. Unused Lua handlers: `OnDotALobbyScroll`, `OnDotAEditPwd`, `OnDotAEditName`. Rankings (`pvp.l`, only with `__BATTLEFIELD_DOTA`): `HITPARADE_DATA_TYPE_DOTA 3`, types **39 DOTA_WINTIME** ("Number of wins" 3400), **40 DOTA_WPCT** ("Winning rate" 3401), **41 DOTA_KILL** ("Total Kills" 3402), columns 3499 "Victory", 3500 "Total games", tab 3329 "DotA"; map 64 E2 (bulletin board) is `A59 HITPARADE`. Whether `__BATTLEFIELD_DOTA` is defined is decided by the executable. Window 69003 "Hero" is a world-map tab, unrelated.

---

## 6. Strings and messages

| ids (`string`) | English (shortened) |
|---|---|
| 3329, 3330, 3476 | "DotA", "%d versus %d", "%d versus %d (Practice mode)" |
| 3331, 3332, 3504–3507 | "Normal mode", "Morale mode"; "Repeatable" / "Not repeatable" / "(Heroes can be repeated)" / "(Heroes cannot be repeated)" |
| 3333, 3334, 3357, 3372, 3377 | create errors: enter a name; starting data incorrect; no such map; "House name:"; room name rules |
| 3340, 3342, 3343, 3347, 3348, 3349, 3355, 3356, 3358, 3420 | join: match cancelled; already in another match; game limit reached; wrong password; full; joined; no suitable match (quick join); new game created; not accepting players; level requirement not met |
| 3350–3353, 3364–3371 | leave / sides / host: left; "%s is leaving" / "%s joins"; team full; switched sides; already on that team; only the host can kick; "%s becomes the new starter" (host); player does not exist; "%s has been kicked"; 3371 "click Exit to leave the game" |
| 3359, 3360, 3363 | "This game is being prepared and will start in %s seconds."; back to waiting; room tooltip (Name / Map / Type / Mode / Level limit / %dvs%d / current players / waiting time) |
| 3394, 3419 | "It has not been more than 1 hour since the last game…"; "Next time you can play DotA" |
| 3361, 3362, 3339, 3395, 3396, 3503 | cannot transform into other heroes; transformed into another hero; back to a normal player; cannot use this hero; must purchase before use; hero already chosen by a teammate |
| 3324, 3335, 3415, 3336–3338, 3341, 3408, 3409 | "The hero level has been increased to %s."; "It will automatically resurrect at the starting point after %s seconds."; unused skill points; learn errors |
| 3426–3428, 3468–3470 | attribute tooltips; "Sensitive" / "Physique" / "Mind" |
| 3380, 3381 | "There are still %d seconds until the first wave of soldiers is dispatched."; "The first wave of soldiers is dispatched!" |
| 3383, 3384 | "Our morale is increased to %d" / "dropped to %d" (Morale mode) |
| 3385–3391, 3423, 3425, 3467 | kill feed "[Team 1]%s>%s" / "[Team 2]…"; "The enemy general %s…"; "I defeated %s!"; "Our %s was defeated by %s."; "%s was knocked down by %s."; "Accumulated %d"; "Victory belongs to us!!!"; "%s blood volume is less than %s%%!!" (structure alert); "Consecutive kills" |
| 3404–3407, 3424, 3466 | "Call [%s] from [%s] (%d) (cost: money %d, KP%d)"; cannot call now; not enough money; "%s called reinforcements [%s] from [%s]"; max calls reached, wait %s s; not enough KP |
| 3410–3412, 3414 | "KP value", "Hero kill", "Deaths", "Number of assists" |
| 3443, 3444, 3865, 3429, 3445, 3446 | no parties on DotA maps; "%s is on the DotA map and cannot be teamed up"; no invitations; dead players cannot exit; "Lost / Get %s money" |
| 3416–3418 | "Create character DotA profile", "Set the current DotA data of the character", "Your information does not exist for this game" (GM / profile) |
| 3449–3451 | hero card messages (3.4) |

Messages (`msg`, the battlefield file 40001–50000): 40922–40924 (DotA master, used), 40931–40944 (FAQ, unused, see 2.5), **40946** "Reinforcements have already been dispatched!" (next to the DotA block; 40815 is the city war one).

---

## 7. The official rules against the data

| rule ([ALO2_SYSTEMS.md](ALO2_SYSTEMS.md) ### DOTA, overview 65231, msgs) | in the data |
|---|---|
| DOTA大師 at 戰備前線 opens a lobby: create, join, quick join, two teams | ✅ map 64 D5 → A115; windows 65250 / 65201 / 65350. ❌ no NPC placed |
| pick one hero | ✅ 65400, hero.xml (47); 3503 when a teammate has it (no-repeat rooms) |
| hero stats +20 % of your own percentage stats | ❌ not in the data |
| 4 basic skills (4 levels, max (level+1)/2) + ultimate at 6 / 11 / 16 | ⚠️ data: **3** basic × 4 levels (`技能等限` 1/3/5/7 = (level+1)/2 ✅) + ultimate × 3 at **6 / 11 / 15**; 4 skill buttons (F1–F4) |
| hero level cap 20 | ✅ `level.xml` `英雄` has 20 levels |
| creeps march after 2 minutes | ⚠️ first tier at **90 s** (3380 counts down); 120 s if the 3359 preparation is 30 s `(h)` |
| 2 gold per second | ❌ only "currency will be automatically obtained from the system" (65231) |
| 6 item slots | ✅ 32510–32515, keys 1–6 (40936) |
| lose when the 本陣 falls | ✅ `本陣資訊` "決定勝負的npc物件", NPC 2408 HP 6000 |
| draw after 2 hours, everyone moved off the map | ✅ text only (65231, 40942) |
| 1 h cooldown, +1 h if you quit; cancelled if you rejoin the same game | ✅ text only (3394, 40944, 65231) |
| everyone gets EXP and badges | ✅ `獎賞` by level band, 10452 / 10453, first win of the day 1007 × 200 |
| 5 vs 5 | ✅ 5 slots per team in every window; party size 1 or 5; map `人數 20` |
| others | only server line 2 (40939); room host can kick; kill / barracks / tower notices and a super broadcast on hero kills; no parties, no invites, no trade with the enemy team; DotA money resets to 0 on leaving (65511); items sell at a discount (50 %) |

---

## 8. Suggested implementation

**Server modules** (same pattern as `guardian.py`, which already reads `battlefield5.xml`, and `campo.py` / `rojoblanco.py` / `bandos.py`):

1. `dota.py`: load battlefield6 (teams, towers, barracks, creep rows, reinforcements, rewards), hero.xml, dotamake.xml and `level.xml` `英雄`; a `REGLAS` dict for every `(h)` value. Rooms: name, password, level limit, size 1 / 5, mode, hero repeat, host; list, quick join, join, leave, change side, kick, host hand-over, start countdown; per-character cooldown (1 h, 2 h after quitting, cleared on rejoining the same room).
2. Match instance: one copy of map 154 per room (`動態空間`, `平行空間 100`). Spawn base, 25 towers and 3 barracks per team at their TAGs with the team as side; the jungle generators as normal spawns. A scheduler for the 72 creep rows per team (start, waves, 25 s, stop when the barracks dies); creeps walk paths 1–6 like `bandos.py` soldiers and attack the nearest enemy. The 2403 fountain aura (12834 → 12833) and its invulnerability.
3. Heroes: on selection, transform the player (sprite, `比例`, base stats + attributes × level), hero EXP and level up to 20, skill points and learning (`技能等限`, `升級覆蓋`), the hero's own 6-slot item bag and DotA money (separate from the character's silver and bag), KP, kills / deaths / assists, respawn at the team's rebirth TAG after a timer.
4. Shops 50–58 with DotA money, 50 % sell-back, `dotamake` synthesis (shops 56–58 = buy by recipe), reinforcements (stock 3, +1 every 40 s, money + 10 KP, 4 units from the lane's barracks).
5. End: base destroyed → win / lose, 2 h → draw; rewards by band and the daily first win; profile stats for rankings 39–41; return everyone to map 64 TAG 2.
6. Hero cards (`使用公式` 48): unlock `動態資料1` for `動態資料2` seconds (0 = permanent).

**Messages** (REMAO JSON, names only as a proposal): c2s `dota_salas`, `dota_crear` {nombre, clave, nivel, gente, modo, repetir}, `dota_unirse` {sala, clave}, `dota_rapido`, `dota_lado`, `dota_echar`, `dota_salir`, `dota_heroe`, `dota_aprender`, `dota_comprar`, `dota_vender`, `dota_sintetizar`, `dota_mover` (slot drag / drop), `dota_usar` (slot 1–6), `dota_refuerzo` {id}; s2c `dota_lobby`, `dota_sala`, `dota_elegir`, `dota_estado` (money, KP, hero level / EXP / points, slots, skills), `dota_equipo` (4 teammates), `dota_marcador` (timer, structures), `dota_aviso` (string id + args, for 3380–3391, 3404–3407, 3423, 3425), `dota_fin` (settlement rows + rewards). The client side is new windows modelled on 65250, 65201, 65350, 65400, 32500, 34100, 65490, 65480, 65450 and 65510.

**Needs `(h)` rules**: the DotA master's NPC and position on map 64 (2371, entry 5); team 2's rebirth TAG (use 102); starting money and income per second (2/s per the official page); who gets the money of `botin` 3260–3266 (killer, last hit or team) and whether heroes drop money; hero kill / assist rewards; KP gains; hero base HP / MP / ATK from attributes (and the +20 %), the attribute scale (÷1000?); respawn time; skill points per level; creep / tower target priority; tower damage to heroes vs creeps; morale mode; what `CREATEDOTA_REPEAT` 1 vs 5 means; the preparation countdown; the level-limit meaning; room timeout ("Time:"); party size 1 (practice?); draw and quit rewards; how 10452 / 10453 are spent.

---

## 9. Not in the data

- Any NPC placement for **2371 DOTA master** (and no NPC with entry 5 on map 64); the FAQ dialogue 40931–40944 is unused.
- **TAG 2 on map 154** (team 2 rebirth); only TAG 102 is there.
- Gold income, starting gold, kill / assist bounties, KP sources, and how drop money is shared.
- Hero formulas: attribute → HP / MP / regen / attack speed / ATK, the "+20 % of your stats", the scale of `敏捷 / 體質 / 心靈`, respawn time, skill points per level, a 4th basic skill, the ultimate at 16 (data says 15).
- The lobby protocol (the `game.handledotabutton2` / `sendcreatedota` packets are in the executable, not shipped), the room states and timers, quick-join matching, the 1 h / 2 h cooldown values as numbers (text only), the 2 h limit (text only), "Morale mode" rules, "Practice mode", hero-repeat semantics.
- Which side owns a tower, barracks or creep (all NPCs are `無陣營`; the side comes from the server), and creep / tower AI targeting.
- Any use of reward medals **10452 / 10453** (no exchange, no recipe), any reward for a draw, levels above 119.
- Anything tied to `__BATTLEFIELD_DOTA` / `__HONGKONG` / `__JAPAN` (build defines, not in the data).
- Shop 54 vs 53 roles and the purpose of shop window slots 34130–34137 and 34160–34165; the "Switch" toggles 32502 / 32504 / 32505.
- Hero cards for 5042–5048, and any hero marked `需購買` (so cards gate nothing).
- Sprites 40041 and 43000 (summons 2375–2379, 2366).
