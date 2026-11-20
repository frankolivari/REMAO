# Battlefields in the client data: City war (BF4) and the Holy Battlefield (red / white)

[← Docs](../README.md) · [Systems](../SYSTEMS.md) · [Roadmap](../ROADMAP.md)

A survey of every script, map event, NPC, monster and string the client ships for the two scheduled battlefields, made before implementing them. The Holy Battlefield is implemented in `game/server/campo.py` and `game/server/rojoblanco.py`, the city war in `game/server/asedio.py`, and the soldiers that fight for a side in `game/server/bandos.py`. `(h)` in the code marks what this survey lists as missing from the data.

Sources: `game/content/content.db` (`guiones`, `eventos`, `spawns`, `mpc_objetos`, `puntos`, `npcs`, `hechizos`, `items`, `materiales`, `ordenes`, `canjes`, `textos`), client `setting/eventdef.xml`, `setting/big5/wnd01.xml`, `wnd06.xml`, `setting/msgdef.xml`, `setting/big5/monster.xml`, `script/battlefield.l` (Lua 5.1 bytecode, constants decoded), `server/battlefield6.xml`.
Notation: `A<n>` = action, `C<n>` = condition, `NOT` = `反向`. A trigger with `<旗標 一項成立算成立>` is an OR of its conditions; otherwise its conditions are ANDed. `D<n>` = dialogue node (`對話 編號`), `E<n>` = map event (`事件 編號`). NPC "entry" is the dialogue root (`spawns.datos.entrada` = mpc `f[9]`). Object TAG = mpc `f[4]>>8`, object event = mpc `f[6]` (marks/objects) or `f[19]` (generators). Generator NPC = `f[11]`, count = `f[15]`.
Comparators (ComboEqual): 0 =, 1 <, 2 >, 3 <=, 4 >=, 5 !=. GUILD_PERM ranks: 0 leader, 1 vice, 2 full member, 3 trainee (`script.py` evaluates C33 as `rank <= x`).

---

## 0. Decoded eventdef (everything relevant)

| id | name (eventdef) | params |
|---|---|---|
| C26 MAP_OWN_ALIGNMENT, C27 MAP_OWN_GUILD, C28 HAVE_GUILD_REGION | | none. **No script uses C26/C27/C28 or A50 GOTO_GUILD_REGION.** |
| C48 BATTLE_TEAM_LV_DIFF | 戰場:團隊等級總和與其他團隊的差異 | map, team (ComboBattleTeam), cmp, level-sum diff. **Unused.** |
| C49 ATTEND_BATTLEFIELD | 戰場:參加戰場比賽資格 | map. **Unused.** |
| C50 BATTLEFIELD_STATE | 戰場:判斷戰場狀況 | map, state (ComboBattleState: **0 = registration open (是否開始報名), 1 = battle running (是否開始競賽)**) |
| C52 TEAMID | 戰場:判斷角色TeamID | cmp, TeamID |
| C53 BATTLE_CHECK_CRYSTAL | 紅白:身上是否有攜帶水晶狀態 | yes/no |
| C54 BATTLE_IDOL_FULL | 紅白:雕像是否都在 | yes/no. **Unused.** |
| C55 BATTLE_WALL_ALIVE | 紅白:門是否在 | gate team, gate no., yes/no |
| C56 BATTLE_CHECK_IDOL_MATERIAL | 紅白:雕像還差多少建材 | cmp, n. **Unused.** |
| C57 BATTLE_CHECK_WALL_MATERIAL | 紅白:門還差多少建材 | gate no., cmp, n (player's own team implied) |
| C58 BATTLE_TEAMID_MAP_OUTSIDE | 戰場:TeamID_戰場外使用 | map, cmp, TeamID (registration lookup from outside the map) |
| C59 BATTLE_WALL_ALIVE_SELF | 紅白:門是否在(自動判別身分) | gate no., yes/no (own team) |
| C60 IS_LIVE, C61 MAP_PLAYER_NUM_FULL [map] | | |
| C63 BF4_SCORE | 判斷積分數量 | side (ComboBF4Team), cmp, score |
| C64 GUILDWINNUM | 判斷城戰衛冕次數 | map, cmp, count (consecutive defences / times held) |
| C65 BF4_GULDSIGN | 判斷城戰公會報名陣營 | map, side |
| C66 BF4_ISMAPOWNER | 判斷城戰地圖是否是公會領地 | map |
| A84 GOTO_BATTLEFIELD | 戰場:將玩家加入戰場 | map, TAG, team (ComboBattleTeam 0 spectator, 1..8) |
| A86 BATTLE_GIVE_CRYSTAL | 紅白:交付玩家身上的水晶狀態 | — |
| A87 BATTLE_ADD_SCORE | 戰場:增加個人積分 | n. **Unused.** |
| A88 BATTLE_INFUSION_MAT_IDOL | 紅白:對雕像灌入建材(自動減去身上的建材) | — **Unused.** |
| A89 BATTLE_INFUSION_MAT_WALL | 紅白:對門灌入建材(自動減去身上的建材) | gate no. |
| A90 BATTLE_GOT_CRYSTAL | 紅白:紀錄玩家取得水晶 | — |
| A97 GOTO_BATTLEFIELD_AUTO_TEAMID | 戰場:加入戰場(自動分配隊伍) | map, team-1 entry TAG, team-2 entry TAG |
| A103 BATTLEFIELD4_SIGN_GUILD | 城戰公會報名 | map, side |
| A104 BATTLEFIELD4_ADD_SCORE | 城戰增加積分 | side, score (can be negative) |
| A115 OPEN_DOTALOBBY | 開啟DotA大廳 | — |
| A106 CAST_TO_SAMEALIGN, A31 GENERATE [TAG, pos], A55 CHAT [channel, msg×5], A91 NPC_CHAT, A85 CHANGE_EVENT, A52 CHANGE_STATICOBJ [TAG, obj], A59 HITPARADE, A7 ADD_PROPERTY | used alongside | |

ComboBF4Team (選擇城戰報名陣營): **-1 own side, 4 attacker (進攻方), 3 defender (防守方), 43 attacker-or-defender, 999 neutral (中立方), -2 not signed up**.
ComboAddProperty/CondProperty: **49 = 功勳 (merit/"credits")**, **51 = 軍階 (military rank, 15 ranks, item 6898)**. Note: `script.py` comments call 49 "exp de angel"; eventdef says merit.
NPC factions (`monster.xml`/`sheet1.xml` DEFINE): 城戰防守方 = 101, 城戰進攻方 = 102, 城戰中立方 = 102 (sic).
`msgdef.xml`: msg ids 40001–50000 are the "戰場相關" (battlefield) message file.

---

## A. City war (城戰, BATTLEFIELD4)

### A.1 Maps
| map | name | file | music | flags (`mapas.datos`) |
|---|---|---|---|---|
| 66 | Battlefield of Athens | map066 | music/27.ogg | 人數 1000, 副本入口 1, 所屬主城 1, 不懲罰 (no death penalty), 不可標記 (no markers) |
| 67 | Battlefield of Glory City | map067 | 27.ogg | same, city 6 |
| 68 | Battlefield of Moonlit Land | map068 | 27.ogg | same, city 17 |
| 69 | Battlefield of Dark Palace | map069 | 27.ogg | same, city 44. **No guion, no events, no spawns (33 mpc objects only): not playable from data.** No sign-up NPC on map 44. REMAO `(h)`: its walkable tiles match map 68's at 98%, so it borrows 68's data (`parches.PRESTADOS`) and Lady Justice on 44 gets the city-war menu (`parches.INSCRIPCION`). |
| 70–77 | Battlefield reserved map | map066 | 27.ogg | city 1. **guion/eventos byte-identical to 66** (exit to map 1, C65/C66 refer to 66/67). |

`server/main_maps.xml`: 66 and 67 are on map server 1 (with 1, 6). Map 67 scripts = map 66 with map ids swapped (exit to map 6, C65 on 67). Map 68 is a different, older/prototype layout (TeamID checks instead of sign-up checks, a debug option, costs 350).

### A.2 Sign-up and entry NPCs (in the cities)
All on NPC **2024 Lady Justice (Themis)**. Same structure on maps 1 (D27, at 89,88 → war map 66), 6 (D33, 81,75 → 67), 17 (D32, 172,119 → 68).

Map 1, D27 (map 6 identical with 67, and 66↔67 swapped):
- D27 msg 40056. Opts: 40778 "go to Battlefront Area" → D1000121 (40779 confirm) → A3 CHANGE_MAP(64, TAG 2). If `C50(66,0) OR C50(66,1)` → D1000182 (war menu).
- D1000182 (40056): opts 40782 "I want to sign up for siege warfare." → D1000185; 40801 "The city war has begun. Please send me to the siege war map." → D1000327; 40778.
- D1000185 msg **40797** "Registering as a siege party will give you the right to capture the city, are you sure?"
  - `NOT C50(66, 0)` → D1000347 msg **40063** (not registration time).
  - `C66(66) OR NOT C65(66, -2)` (owner, or already signed) → D1000333 msg **40803** (already signed).
  - Accept → D1000310 msg **40785** ("registration completed, come back after the war begins"):
    - `NOT C33(2)` (rank worse than full member) → D1000313 msg **40800** "Only members of the guild cadre level or above can sign up".
    - `NOT C65(66, -2)` → D1000330 msg 40803.
    - else **A103 BATTLEFIELD4_SIGN_GUILD(66, side 4 = attacker)**.
- D1000327 (enter):
  - `NOT C50(66, 1)` → D1000328 msg **40802** "It's not siege time yet".
  - `C38 HAVE_MAGIC_STATE(6177)` ("New to the guild", 86400 s, 高權位 456) → D1000527 msg **40777** (new recruits barred).
  - `C65(66, -2)` (guild not signed) → D1000528 msg **40790**.
  - `C66(67) AND NOT C50(67, 1)` (guild owns the other city and that war is not running) → D1000534 msg **80707** ("your guild already occupied a city…").
  - else **A3 CHANGE_MAP(66, TAG 2)**. Note: **map 66 has no TAG 2** in `puntos`/mpc (TAGs present: 20–29, 42–52, 70–75, 101–104, 131, 132). Placement on entry must come from the server (by side).
- Map 6 (D33…D1000696) identical: sign-up A103(67, 4) with `NOT C33(2)`; enter checks `C66(66) AND NOT C50(66,1)` → 80707.
- Map 17 (D32): options sign-up/enter/battlefront directly; D1000444 msg **40788** "Which side do you want to fight for?": 40789 "Siege party." → D1000445 (40797; `NOT C50(68,0)` → 40781; `NOT C33(0)` (leader only) → 40800) → D1000448 **A103(68, 4)**; 40791 "Neutral party." → D1000447 (40799) → D1000450 **A103(68, 999)**. If already signed (`NOT C65(68,-2)`) the menu jumps straight to D1000453 **CHANGE_MAP(68, TAG 2)** (map 68 also has no TAG 2). Enter (D1000434): blocked (40802) if `C50(68,0) OR NOT C50(68,1)`.
- Maps 108, 141, 161, 175, 196, 233, 259, 270, 281, 292, 323, 334, 345, 356, 367: copy-pasted Lady Justice menus (attacker 4 / neutral 999, leader-only `NOT C33(0)`), all sign up for **map 67** while their gate conditions test C50 on the city's own id (e.g. C50(108,…)) — never true; effectively dead.
- **Defender side (3) is never signed up by any script**: defenders = the owner guild (C66). Text 40798 "Register as a city defender to become a city ally…" exists but no option uses it.

### A.3 Consul NPCs (ownership rewards) — C64 GUILDWINNUM, C66
- Map 1 NPC **2027 Consul Weston** (85,80) D31 msg 40863; map 6 NPC **2031 Consul Wright** (69,67) D40 msg 40912 (same logic with map 67).
- D31 opts: 40826 "This city is already ours!" → D1000390; 40881 "redeem for Angel Glory" → A80 OPEN_WORD(36).
- D1000390: `C50(66,1) OR NOT C71 SUBSET(1)` (war running or not channel 1) → D1000401 msg **40853**; `NOT C66(66)` → D1000391 msg 40834 + CHANGE_MAP(1, TAG 2) (kicked); `C33(0)` (leader) → D1000394 (40827 "Yes, Your Majesty"); `C33(1)` (vice) → D1000392.
- "Ask for payment" D1000393: buff 6177 → 40864; full bag → 5031; daily marker item 6908 already present → 40882; else by **C64(66)**: wins ≥5 and <9 → item **5072 ×2**; wins ≥9 → **5072 ×3**; (wins <0 → 5075, unreachable); default → **5072 ×1**; each also A51 CREATE_ITEM_DAY(6908) (once per day).
- Leader: "Bring me my cloak" → remove 6906 ×10, give 6904 (day item), once. Leader/vice: "accessories" → remove 6907 ×10, give 6905. Open shop 34.
- Text 40917: salaries paid Wednesday 0:00, treasury refilled Sunday.

### A.4 War map 66 (= 67, 70–77): events (`eventos`)
| ev | trigger | conds → actions | attached to |
|---|---|---|---|
| E1 | 3 touch | CHANGE_MAP(1, TAG 2) (67: map 6) | floor points (215,226),(380,101),(538,306),(33,21) |
| E2 | 3 | id0: `NOT C50(67,1) AND C66(67)` → CHANGE_MAP(1,2), STOP; id1: GOTO_TAG 103 | floor (482,204) — attacker base gate |
| E3 | 3 | GOTO_TAG 101 | floor (83,108) — defender side gate |
| E4 | 10 created → A38 SET_LIFE 1200 s; 11 personal death → **A7 merit(49) +15, item 6902 ×15, A104(43, +15)** | gens 33–36, 116–130 |
| E5 | 11 | id1: `C2 QUEST_STEP(42,0) AND C6 6921 <20` → give 6921; id0: **merit +1, 6902 ×1, A104(43, +1)** | gens 201 (City guard), 202 (Siege soldiers) |
| E6 | 3 | GOTO_TAG 132 | floor (167,244) |
| E7 | 11 → **merit +40, 6902 ×20, A104(43, +40)**; 10 → A44 SET_TARGET_LIFE 180 s | gens 111–113 (2584), Siege Training Master 2572; also on NPC 2585 (mpc ev 7) |
| E8 | 3 | GOTO_TAG 131 | floor (409,86) |
| E9 | 11 | **merit +40, 6902 ×20, A104(43, +40)** | City Defense Training Master 2573 |
| E10 | 14 enter map | A78 SET_MAP_PARMANENT_BUFF 14968 (spell 14968 not in `hechizos`) | not attached to any object |
| E11 | 3 and 1 | `NOT C50(67,1) AND C66(67)` → CHANGE_MAP(1,2), A25 BEGIN_MESSAGE(D71 = msg **80707**), STOP | **920** TAG-黃2 marks over (27,9)–(456,269) |

Side 43 in A104 = "attacker or defender": credit the killer's own side. **Caution:** `portales` already contains 1841 rows for E11/E2 on 66 (and 2207 on 67) with `condicion` `[[50,[67,1],true],[66,[67],false]]`; they must only fire when C50/C66 are really true (today unknown conds evaluate false, so they are inert).

### A.5 War map 66 NPC dialogues (`guiones` 66)
| entry | NPC (pos) | content |
|---|---|---|
| D1 | 2554 Siege blacksmith (520,250) — attacker | `NOT C65(66,4)` → D2 msg **40029** "You are not on our side."; opts bank (A22), shop 33, "make building materials" (A65 CHECK_ORDER kind 6) |
| D3 | 2553 City defense craftsman (39,59) — defender | `NOT C65(66,3)` → D2; same options |
| D4 | 2547 Battle Medical Station (63,112) | 40808/40807 → GOTO_TAG **102** (defender base) |
| D5 | 2546 Yinghun First Aid Station (482,190) | → GOTO_TAG **104** (attacker base) |
| D7 | 2544 Guardian (445,289) — attacker | requires C65(66,4). Opts (each: fail if `C63(4) < 100 OR item 6902 < 30` → D1000021 msg **40787**; fail if generator already alive (`C14 GENERATOR_ALIVE(tag) != 0`) → msg **40786**): 40805 → gen **34** Sentinel Guard (attack); 40806 → gen **36** Sentinel Guard (defence); 40783 → gens **126–130** (NE golems); 40784 → gens **121–125** (SW golems). Actions: **A104(4, −100)**, A31 GENERATE, A106 CAST_TO_SAMEALIGN 4138 (full heal), A55 CHAT ch 11/0 msgs 40814–40816, remove 6902 ×30, merit +30 |
| D8 | 2545 Watcher (118,26) — defender | requires C65(66,3). 40805 → gen **33** Watchtower Guard; 40806 → gen **35**; 40845 → gens **116–120** (defender golems). Cost **A104(3, −100)** + 6902 ×30; same messages |
| D9 | 2574 Businessman (272,141) | quests 44–46 report hand-in, free sample items 6909/6910 |
| D10 | 2573 City Defense Training Master (111,35) | 40846 → D1000017 (msg 40848 "…will consume 69 points"): Justice Gate → gen **112**, Wisdom Gate → gen **113**, "fighting for the gate" → gen **111**; check `C63(side 0!) < 69` → 40787; alive → 40786; actions **A104(3, −69)**, GENERATE, merit +10, cast 4138. (Side 0 is not in ComboBF4Team: probable data bug; treat as defender 3 or own side.) |
| D11 | 2585 Intelligence corps (33,28), 2586 Attack Scout (487,282) | rules texts 40795, 40796, 40794, 40856–40859, 40861, 40862 |
| D12 | 2587 Skyler (287,163) | quest 42 (kill trained soldiers, 20× item 6921) |
| D13 | 2531 Dr. Riley ×3 | quest 43: 20 mithril ore 7422 → reward, merit +8 |
| D14/15/16 | 2532 Front (78,93), 2534 Dickens (475,224), 2533 Roger (341,160) | quests 44/45/46 (fetch report from the Businessman) |
| D50 | name signs (entry 50, empty dialogue) | 2576 Wisdom Gate (117,105), 2577 Battle gate (106,47), 2575 Gate of justice (235,66), 2578 Defend and deny land (451,258), 2579 Defensive sentinel (168,60), 2580 Defender's forward sentry point (151,126), 2581 Attacker's forward sentry point (395,171), 2582 Attacker's defensive sentinel (393,249), 2583 Defender's own team (57,25) |
| D71 | (BEGIN_MESSAGE from E11) | msg 80707 |
| D1000014 | unreachable | `C63(3) < 500` → gens 111–115, A104(3, −500), cast 5891 "Morale" (gens 114/115 do not exist on 66) |

Map 68 (prototype) equivalents use `C52 TEAMID != 4/3` instead of C65, cost **350** points and no badges, and D6 **2548 Porter** (324,174) teleports to TAG 72 / 74 / 73 / 75 ("defense tower on the defensive side", "frontline outpost guarding the city", "siege team's rear defense post", "siege forward outpost") or, via 5003 "Enter the copy level", runs **A104(3, +1000) and A104(4, +1000)** (debug). This confirms **player TeamID 3 = defender, 4 = attacker** on BF4 maps.

### A.6 War map 66 monsters/NPCs (spawns), with score value
Defender = faction 城戰防守方 (101); attacker = 城戰進攻方 (102).
| NPC | name | side | lv / HP | gen TAG | count | respawn | event (score to killer's side) |
|---|---|---|---|---|---|---|---|
| 2556 | City guard | def | 60 / 34 000 | 201 | 62 | 30 s | E5: +1 |
| 2555 | Siege soldiers | att | 60 / 34 000 | 202 | 48 | 30 s | E5: +1 |
| 2540 | Watchtower Guard | def | 60 / 5.9 M | 33 (151,128), 35 (168,62) | 1 each, spawned at start (respawn 999999) | — | E4: +15 |
| 2543 | Sentinel Guard | att | 60 / 5.9 M | 34 (397,173), 36 (393,251) | 1 each, by event (D7) | — | E4: +15 |
| 2542 / 2550 / 2552 | City Defender Special Warrior Golem / Special city guard golem | def | 35–40 / 4–5.9 M | 116 / 117 / 118–120 (~63,34) | qty field 5, by event (D8) | — | E4: +15 |
| 2541 / 2549 / 2551 | Siege Assault Lord / Lieutenant / Soldier Golem | att | 35–40 / 4–7.1 M | 121–125 (~384,268) SW, 126–130 (~460,220) NE | qty 5, by event (D7) | — | E4: +15 |
| 2584 | City Defense Training Master | def | 35 / 7 M | 111 (69,42), 112 (75,42), 113 (72,42) | qty 5, by event (D10) | — | E7: +40, lives 180 s |
| 2572 | Siege Training Master | att | 35 / 300 000 | – (512,272) | 1 | 120 s | E7: +40 |
| 2573 | City Defense Training Master | def | 35 / 300 000 | – (111,35) | 1 | 120 s | E9: +40 |
| 2567 / 2566 | Lv1 mortar tower | def / att | 60 / 2.7 M | – | 22 / 15 | 900 s | none |
| 2569 / 2571 | Trained city guards / Scarecrow (training yard 125–136,17–31) | def / att | | – | 15 / 15 | 120 / 5 s | none |
| 2568 / 2570 | Trained siege soldiers / Scarecrow (yard 496–514,259–269) | att / def | | – | 10 / 10 | 120 / 5 s | none |
| 2950 | Fixed Mecha (mountable 機甲物件) | def | 30 | – | 16 | 900 s | none (msg 40836/40838) |
| 2951 | Movable Mecha | neutral | 30 | – | 6 | 1000 s | none (40835/40837) |
| 2946–2951 | mecha display pens (491–509,289–295) | | | gen groups 201/202 by event | 2 each | | none |
Resources: material **95** "Mithril Ore" ×21 (150 s) and **96** "Fertile mithril mines" ×8 (150 s): drop 7422 / 7423 / 4992.
mpc gates: 城戰大門開-鏡 TAG **41** (117,110) Wisdom, **44** (235,71) Justice, **50** (107,52) Battle gate, **47** (452,264) Defend-and-deny-land (attacker side); point pairs either side: 42/43, 45/46, 51/52, 48/49. Light-pillar gates 光柱閘門-紅 TAG 30 ×22; camp gates 營寨大門 TAG 32.
Other TAGs: 101 (92,97) / 103 (474,209) just outside defender / attacker base exits; **102 (53–74,36–48) defender base, 104 (479–513,280–299) attacker base**; 131 (336–356,122–131), 132 (202–221,187–194); 70 (65–79,117–124) and 71 (484–498,193–201) near the two medical stations; 72–75 sentry points (see the Porter on 68); 20 (36–45,25–30) near "Defender's own team"; 22/23 (477–488,277–282) near the Attack Scout; 26–29 at the four sentry points.

### A.7 Flow implied by the data
1. **Schedule** (msg 40794): twice a week, up to 2 h: **Wed 20:00–22:00, Sat 20:00–22:00**; "the president must sign up … within two hours before the war starts" (state 0 window = 18:00–20:00 per text); "once registered, the president and members cannot change their camp". Announcements: string 2669 "The city battle in %s is now open for registration!!", 2781 "Registration for %s has ended! … battle preparation", 2673/2674/2675 countdown and start, 2765 "…hurry to the Diversion 1 battlefield", 2782 "After %s, the defending team will win.", 2715 "The city battle ends and the attacker will leave the map in %s seconds.", 2676 "%s's siege battle is over! Occupy the city by %s for the %dth time.", 2764 "…No one is occupying this city…". Consul payouts only on channel 1 (C71 SUBSET 1) and outside war time.
2. **Sign-up**: guild-level (A103 keyed by guild + map), during C50 state 0, by a member with rank ≤2 (maps 1/6) or the leader (17 and the copies). Sides: 4 attacker (maps 1/6), 4 or 999 neutral (17). The owner guild can't sign (C66 → 40803). No cost in data.
3. **Entry**: during state 1, member of a signed guild (or the owner), without the 24 h "New to the guild" state 6177, not owner of the other city (66↔67) → CHANGE_MAP(warmap, TAG 2). Owners of the other city already inside get kicked by E11 (msg 80707) and at E2.
4. **Score ("points", C63/A104)**: per side; text 40862 "Points are calculated independently for each guild … every time you kill an enemy member, fortification, sentry point, etc., everyone can get points". Kills from data: soldiers +1, guards/golems/sentinels +15, training masters +40; each kill also gives the killer merit (prop 49) and Soldier's Badge 6902 (1/15/20). Player kills: no script (server-side, value unknown).
5. **Spending points**: summons at Guardian (attacker, D7) / Watcher (defender, D8): 100 points + 30 badges, one at a time per generator; Training Master emergency defenders: 69 points. Summoned NPCs live 1200 s (E4 SET_LIFE) / 180 s (E7).
6. **Win** (40795/40796): attackers win by breaking through **gates, sentry points and the defensive formation (防守主陣)**; defenders win by holding **60 minutes**. When the defensive formation falls, the guild that broke it **becomes the defender**, everyone else is sent back to the siege base, all fortifications/watchtowers are restored, and a **30-minute** defence timer starts; the guild holding at the end owns the city. No script checks a score threshold for victory: **C63 is only used as a "can afford" check**.
7. **Ownership**: per city map (C66 BF4_ISMAPOWNER, guild-level) plus consecutive-hold count (C64 GUILDWINNUM; string 2676 "%dth time"). Effects in data: consul salary (5072 ×1/2/3 by count <5 / 5–8 / ≥9, daily), leader cloak 6904 and vice accessory 6905, shop 34; owner of one city can't enter the other war (80707, 40945 "People who own a city cannot interfere in other city battles"). Territory strings that may apply: 2766 "Entering %s' territory.", 2767, 2780 "Non-territorial members cannot enter the city." (no script uses them).
8. **Client UI** (from `wnd06.xml` + `battlefield.l`): window **46000** "City battle" (WND_BATTLE_CASTAL_MAIN, two pages: 46080 "City wall details", 46081 "Guard"), 10 wall rows 46050–46059 (derive 46001: name, Lv, progress bars, buttons), formation block 46100–46107 ("<map> Defense Formation", HP "2110500/2110500", level), score window **46150** (46151 "Number of times the defensive formation was defeated" x:y, 46152 "Accumulated points Defense VS Offense"), quick button **48022** in WND_CHAR_INFO. Client → server `game.netcommand2`: **68** (toggle the window: 1 open / 0 close), **70** base (formation) level up, **71** wall level up [wall index 0–9], **72** base repair, **73** wall repair [idx], **74** wall build [idx]. Related strings: 2768–2779 (wall/HQ info, "Upgrade city walls", "Repair the city wall", "Build city wall", "Masu class headquarters", "Restoration headquarters"), 2741–2756 (gate/array upgrade/repair results), 2804–2859 (wall names per map: Wisdom Gate, Gate of justice, Battle gate, wall 4 / Refusal to land, walls 2–4), 2860–2863 defence formation names (Athens, Glory City, Moonlit Land, Dark Palace), 2868–2871 attack formation names, 2763 "%s sentry point has been breached by %s!", 2716 "This formation has been defeated!! Return to the entry point in %s seconds.", 2718 "%s city wall was broken by %s!", 2720–2722 Attacker/Defender/Neutral party, 2906–2908 defender/offensive/neutral chat channels, 2883–2900 "under attack" alerts, 2723–2740/2757–2762 NPC shouts.

---

## B. Red/White (紅白) — Holy Battlefield (map 65, copies 447/448)

### B.1 Maps
- **64 Battlefront Area** (music b11.ogg, no death penalty): lobby. Reached from Lady Justice in cities (40778 → CHANGE_MAP(64, 2)).
- **65 Holy Battlefield** (music 20.ogg, 人數 1000, 不懲罰, 不可標記). **447, 448**: same mpc, guion and eventos byte-identical to 65 (their checks still name map 65); nothing sends players to them (A84/A97 only target 65). Probably per-channel/bracket copies (40781 "this diversion battlefield…", 40930 Krels brackets lv 20–45 / 46–65 / 66–80).

### B.2 Map 64 NPCs (`guiones` 64)
| entry | NPC (pos) | content |
|---|---|---|
| D1 | **2024 Lady Justice** (49,23) | 40057 "Holy Battlefield." → D1000001 (40058): 40033 sign up to fight → D1000002; 40034 watch → D1000044 msg **80869** "Viewing is currently closed!"; 40035 re-enter → D1000004; 40040 info → D1000010 (40041–40044 lore, 40050, **40051**, **40052**, **40062**) |
| D2 | 2026 Quartermaster Val (10,26) | A12 shows 6898 (rank manual); credits exchange OPEN_WORD 18 (medals), 25 (supplies; refused 40780 if `C3 PROPERTY(51 rank) < 4`), 17/22/23/24 (PVP / Lv40/60/80 equipment); 40072/40073 explain merit and rank |
| D3/D4 | 1694 Bank (5,30), 1672 Healer | bank / shop 30 / pet revive |
| D5 | (no NPC placed on 64 with entry 5) | DOTA master: **A115 OPEN_DOTALOBBY** (→ `server/battlefield6.xml`, DotA map 154, sign-up map 64, return TAG 2) |
| D6/D7 | 8022 Gods Challenge Administrator, 8041 God Crystal Collector | Gods Challenge (unrelated) |
Events 64: E1 (touch) A39 TO_REBORN_POINT; E2 (press, cursor 12, bulletin board 公佈欄) **A59 HITPARADE** (ranking).

Sign-up D1000002 msg 40036 "Are you sure you want to join the war?":
- `C58(65, =, 1) OR C58(65, =, 2)` [OR] → D1000021 msg **40039** (already registered → use re-enter).
- `NOT C50(65, 0)` → D1000038 msg **40781**; `C61 MAP_PLAYER_NUM_FULL(65)` → D1000038.
- "Sure" → D1000005 (40059): `NOT C50(65,0)` → 40063; carries none of **2428 / 7417 / 19454** (Mark of Hope) → D1000022 msg **40064**; else D1000006:
  - 2428 > 0 → D1000042: remove 2428 ×1 + **A97(65, team-1 TAG 51, team-2 TAG 1)**;
  - 19454 > 0 → D1000060: remove 19454 ×1 + A97;
  - else remove 7417 ×1 + A97.
  (A97 is executed during registration: players wait inside map 65.)
Re-enter D1000004: `NOT C50(65,0) AND NOT C50(65,1)` → 40063; `C58(65,=,1)` → D1000009 **A84(65, TAG 51, team 1)**; `C58(65,=,0)` → D1000020 **A84(65, TAG 100, team 0)** spectator; `C58 != 0,1,2` → D1000025 msg **40065**; else **A84(65, TAG 1, team 2)**.
Old spectator path (D1000003/7/8/24, unreachable): A84(65, TAG 1 or 51 by 50 %, team 0).
Tickets: 2428 "Mark Of Hope" (not tradeable; canjes group 19), 7417 (mall items 41/42: 1 for 100, 12 for 1000, "特殊傳送"), 19454 (1-day). Msgs 40925–40929 describe a weekly free Mark (≥ lv 20, Sundays) but no script gives it.

### B.3 Teams, sides, positions (map 65)
| | Team 1 | Team 2 |
|---|---|---|
| Legion (strings 2601/2602, UI) | **Epimetheus** (west) | **Prometheus** (east) |
| General NPC (crystal delivery) | **2011 Epimetheus** (91,35), mpc event **54** | **2017 Prometheus** (367,200), mpc event **4** |
| Entry TAG (A97/A84) | **51** (26–41, 91–98) | **1** (433–445, 142–147) |
| Own crystal (60117 祕海水晶1) | TAG **52** (100,47), event **52** (grabbed by team 2) | TAG **2** (362,186), event **2** (grabbed by team 1) |
| Gate guards (A89/C55 gate team) | gens **91–96** "Abby army gate guard" 2012–2015 | gens **41–46** "Prussian army gate guard" 2018–2021 |
| Gate static objects 戰場大門開(-鏡) | TAG 61–66 | TAG 11–16 |
| Gate crossing events / TAGs | E71–76 ↔ E81–86 (TAGs 71–76 ↔ 81–86) | E21–26 ↔ E31–36 (TAGs 21–26 ↔ 31–36) |
| Rebirth-area guard zone | E53 marks (22–34, 63–72): team 2 → TAG 54 + note **40038**; crystal carrier → TAG 54 + **40037** | E3 marks (422–433, 166–173): team 1 → TAG 4 + 40038; carrier → TAG 4 + 40037 |
| Floor points | E8 (17,70): team 2 → TAG 54 (40038), carrier → 54 (40037), team 1 → TAG 51; E9 (19,78): team 1 → TAG 98 | E7 (437,176): mirror (team 2 → TAG 1); E6 (443,166): team 2 → TAG 48 |
| Into the field (fireplace 蓋屋-壁爐02), only `C50(65,1)` | E97 at (45,80) next to "External channel" 2535 → TAG **97** (225,35) | E47 at (416,146) next to "Emergency exit" 2536 → TAG **47** (176,181) |
| Exit to 64 (TAG 2) | E51 floor (12,103) | E1 floor (448,139) |
| Resource Manager (gates + building materials) | 2016 (36,46) entry **D3**: `C52 = 1` → "You are not on our side." | 2022 (432,189) entry **D2**: `C52 = 2` → "not on our side" |
Spectator TAG **100** (228,115). Unused red TAGs: **130** (×5 west: 38–151, 12–49) and **131** (×5 east: 313–413, 176–227) — candidates for statue/rebirth points.
**Data inconsistency:** each Resource Manager rejects the team whose base it stands in (D2 east rejects team 2, D3 west rejects team 1). Either the `entrada` values of 2016/2022 are swapped or the check is meant the other way; decide by config.

### B.4 Crystals (水晶 = "essence of calamity")
- Grab (E2 / E52, trigger 3 touch or 2 press, cursor 13): conditions **alive (C60), enemy team (E2: team 1; E52: team 2), none of states 1611–1620 (Hunter Stealth I–X)** → A85 CHANGE_EVENT 0 (crystal no longer usable), **A52 CHANGE_STATICOBJ(TAG 2 / 52 → object 60118)**, **A90 BATTLE_GOT_CRYSTAL**, A54 CAST **5727** (E2) / **5792** (E52).
  - 5727 "Calamity descends": 300 s, agility −1000, phys/mag damage taken −75 (i.e. +75 %), evasion −25, block −25, all resists −50, 死亡不消失 (survives death), 高權位 372, 魔法狀態 31.
  - 5792: same name/icon, 300 s, damage −50, cd 30 s, same 高權位 372 / 魔法狀態 31.
- Deliver (E4 on Prometheus / E54 on Epimetheus, trigger 3): `C52 = own team AND C38 HAVE_MAGIC_STATE(5727) AND C53 crystal = yes` → **A86 BATTLE_GIVE_CRYSTAL** + A91 NPC_CHAT **40030** "Well done! I see hope in you!".
  **Mismatch:** team 2 carriers get 5792 but E4 checks 5727; with the current C38 implementation (`hz == a[0] or clave == a[0]`) team 2 could never deliver. Treat 5727/5792 as the same carrier state (match 高權位 372 / 魔法狀態 31) or check only C53.
- Carriers are refused in the rebirth areas (E3/E53/E7/E8, note 40037; string 2630).
- Not in data (server): restoring the crystal object (CHANGE_EVENT back to 2/52, static object back to 60117) after delivery, dropping on death/leaving (strings **2615** "%s crystal drops from "%s,%s".", **2611** "…recaptured %s's crystal!", **2614** "%s crystal is relocated to %s camp.", **2612** "I captured %s's crystal!"; ALO2 guide: flying away drops it).
- Win (msg **40051**): **first team to 20 crystals, or the most when time runs out**; draw possible (string 2607). Personal points also accumulate (no script adds them: A87 unused).

### B.5 Gates (門) and building materials (建材)
- Building Materials **7416**: CHECK_ORDER kind 6 (`ordenes` 1–22, success msg 0, fail D4 msg **40016**, D5 msg **40015**): Copper 1041 ×200, Tin 1043 ×100, Iron 1045 ×50, Obsidian 1047 ×20, other ores/roots ×20…, **7422 Mithril Ore ×10 → 1, 7423 Mithril Ore ×1 → 1** (texts 40004/40007/40008). Map 65 mines: material 91 ×4, 92 ×2, 93 ×6 (180 s), 94 "Impure mithril ore" ×10 (360 s, 40 uses, 5 s).
- Build (Resource Manager D1 → 40014 → D1000004 msg 40017; needs 7416 ≥1 else **40028**): gate 1 **20**, 2 **20**, 3 **15**, 4 **15**, 5 **30**, 6 **40** materials (40018–40023). Per gate n: `C59(n, yes)` (own gate exists) → **40027**; `C57(n) < 5` → **40025**; `5 ≤ C57(n) ≤ 10` → **40026**; else **40024**; "Proceed" → **A89 BATTLE_INFUSION_MAT_WALL(n)** (takes the player's 7416, own team). (Gate 4 has an empty trigger where the `< 5` check should be.)
- Guards (40010/40011): two guards per gate, one on each side (gens 40+n / 90+n, `por_evento`, qty 2, no respawn); "as long as non-friendly soldiers defeat the guards on one side, the city gate will open"; guards do not regenerate; a gate can be rebuilt when killed. Guard NPCs: gates 1–2 → 2018/2012 (lv 40, 5.8 M HP), 3–4 → 2019/2013 (lv 40, 5.6 M), 5 → 2020/2014 (lv 45, 5.4 M), 6 → 2021/2015 (lv 50, 5.2 M); all 創造物, neutral faction, 常駐 4462–4465 + 12881 (move −1000).
- Passing (E21–26/31–36 and E71–76/81–86, trigger 3): when `C55(gate team, n, alive)` and the player's team is the gate's team or 0 (spectator) → GOTO_TAG to the other side. Enemies are not teleported (blocked by the closed gate).
- Strings: 2619 "…destroyed city gate #%s%s!", 2620 "…provides %s building materials to repair %s' %s gate!", 2621 "…rebuilt %s' city gate #%s!". UI 45311 shows "Current number of city gates" / "Maximum number of city gates".

### B.6 Statues / idols (雕像) — defined, not wired
A88, C54, C56 exist but **no script, object or NPC uses them**. Client evidence only: UI 45319–45324 "Statue: current / maximum", strings **2595** "There are %s rebirth statues left for %s, so the rebirth area moves back!", **2616** "…provides %s building materials for %s's statues!", **2617** "…rebuilt %s's statues!", **2618** "…rebuilt %s's reborn statues! Rebirth area moves up!". Implies: each team has rebirth statues; losing them moves the respawn area back; materials rebuild them. Positions/NPC ids/costs unknown (TAG 130/131 are the only unused per-side point sets).

### B.7 Schedule, messages, UI, rewards
- **Fri 20:00–21:00 and Sun 20:00–21:00** (40062); sign up "within 15 minutes before the war starts" (40050) → state 0 = 19:45–20:00, state 1 = 20:00–21:00.
- Auto team balancing "to make the strength of both sides equal" (40052); C48 (team level-sum difference) is the natural hint (unused). Team can't change after sign-up; leaving and re-entering is allowed.
- Strings 2603 registration begins, 2623/2622/2624 3 min / 1 min / <1 min left, 2604 registration closed, 2610 "The battle begins in %s seconds!", 2605 battle begins, 2625 "The battle will end in %s minutes!", 2606 "…is over, %s wins!", 2607 draw, 2608 "%s wins and I get %s experience point reward!", 2609 "%s did not win, I gained %s experience points.", 2627 "…teleported away in %s seconds.", 2626 "…returning to the respawn point and resurrecting after three seconds.", 2628/2629 "transports you to the magic circle in the southeast/northwest!", 2631/2632 "not a member of the Epimetheus/Prometheus Legion…", 2596 "%s joins %s!", 2597 "%s left the battlefield…", 2598/2599 team chat channels, 2600 "Switched to [BATTLEFIELD] chat.", 2590/2593 spectator restrictions, 2701 "The points I gained in the battlefield ranked %d!", 2700 "Holy Battlefield", 2633 "Highest Points".
- UI: **45301** WND_CRYSTAL_SCORE_BOARD (45303 "Grab the number of crystals", **45305** Epimetheus count, **45307** Prometheus count); **45311** WND_RESOURCE_SCORE_BOARD (gates 45313–45318, statues 45319–45324, personal points 45325–45330); **45400** WND_RVSW_ORDER "Holy Battlefield - Leading Ranking Settlement" (HITPARADE list 45401, columns rank / name / level / rank title / class / points, "This session", pages "1/5"; filled by `game.showbattlervsworderdata`).
- Rewards: experience (2608/2609), personal-point ranking, **merit (功勳, prop 49)** spent at Quartermaster Val (canjes groups 18, 22–25, cost type 0, mode 4); military rank (prop 51) gates purchases. Amounts are not in data.

---

## C. What the data does NOT say (make these configurable)
**Both**
- Exact registration-window start/end (BF4 text: "within two hours before"; R/W: "15 minutes before"), the state machine timing, and which channel(s) run them (consul/C71 says channel 1 for BF4; ALO2 guide: channel 1 only).
- What C58/C52 return for players never registered (assume −1, so `!= 0,1,2` is true).
- Placement on entry when a script sends to a missing TAG (66/68 TAG 2).
- Player-kill points/merit, death/respawn rules inside (maps say no death penalty; 2626 says auto-revive at the respawn point after 3 s for R/W).
- Reward amounts (experience, merit, items) and end-of-battle kick delay (%s seconds).
**City war**
- Defensive/attack formation entity (HQ): npc.xml does have the fortifications: 2520–2529 *Lv1 main camp* … *Lv10 headquarters* (594 000 → 1 080 000 HP, sprite 42502) and 2500–2509 *Lv1–Lv10 city gate* (453 600 → 696 600, sprite 60127); neither sprite is in the 7.7.8.4 client. REMAO uses them per level with `(h)` positions and costs (asedio.py). Still unknown: no NPC with the UI placeholder HP (2 110 500); its position (TAG 20 / 22–23 are candidates), HP, level/repair costs (netcommand2 70/72) and wall levels/build/repair (71/73/74, 10 wall slots) — the client UI exists, the server data does not.
- What counts as "breaking" a gate (the 4 mpc gates have no HP NPC) and sentry points (the guards at gens 33–36 are the only objects there).
- Defender side composition (owner guild only, or allies via side 3 — never used); neutral (999) behaviour vs both sides; whether points are per guild (40862) or per side (A104 side codes).
- C63 side 0 (map 66 D1000017) and the score for side 43 when the killer is neutral.
- Score ceiling/threshold for victory: none in data (C63 only gates spending).
- GUILDWINNUM semantics on loss (reset to 0?) and when it increments (every successful hold, string 2676 "%dth time").
- Spell 14968 (map-wide buff on 66, E10) is missing from `hechizos` and E10 is attached to nothing.
**Red/White**
- Crystal drop on death/disconnect/teleport, auto-return timer, re-grab by own team (2611), relocation (2614).
- Exact rule for team balancing; team-size caps (C61 "map full" capacity: map 人數 1000).
- Gate destruction rule (one guard dead vs both), rebuild cooldown, whether materials accumulate across partial infusions (C57 implies a running remainder per gate).
- Statue system entirely (positions, NPC, HP, material cost, respawn-area steps).
- Which of the two Resource Managers serves which team (inverted data).
- Personal score sources (A87 unused).

## D. Suggested minimal server design
1. **`campo.py` (shared battlefield state)**, `REGLAS` with `(h)` hypotheses as `guardian.py` does:
   - `ESTADO[mapa] = {'fase': 'cerrado'|'inscripcion'|'combate', 'desde', 'hasta'}` driven by a weekly schedule table: `{65: [(5, '19:45', '20:00', '21:00'), (0, …)], 66: [(3, '18:00', '20:00', '22:00'), (6, …)], 67: same, 68: same}` (weekday, sign-up start, battle start, end). Broadcast the strings listed above on transitions.
   - Conditions: C50 → fase (0 inscripcion, 1 combate); C61 → player count ≥ cap; C58/C52 → `equipo[mapa][pj]` (−1 if none).
   - Actions: A84 (teleport + set team), A97 (assign team 1/2 by smallest level sum, then by count; remember the team for re-entry; store on the character for C58).
2. **Red/White (`rojoblanco.py`)**, per map 65 instance:
   - `cristales = {1: 0, 2: 0}`, `portador = {pj: team_of_crystal}`. A90: register carrier, update UI 45301. A86: +1 to the deliverer's team, clear carrier, restore the crystal object (CHANGE_EVENT back to 2/52 + CHANGE_STATICOBJ → 60117), broadcast 2612/2614; at 20 → end with winner (2606). On carrier death/leave: drop at position (2615) or return the crystal (h), remove state 5727/5792. C53 → `pj in portador`. Accept 5792 as 5727 for C38 here.
   - Gates: `puerta[(team, n)] = {'falta': COSTE[n], 'viva': False}` with `COSTE = {1:20, 2:20, 3:15, 4:15, 5:30, 6:40}`. A89: take all (or up to `falta`) 7416 from the player, decrement, broadcast 2620; on 0 → `viva = True`, spawn generator `40+n` (team 2) / `90+n` (team 1), swap the static object (TAG 10+n / 60+n) to closed, broadcast 2621. Guard death (one side, h) → `viva = False`, `falta = COSTE[n]`, open object, 2619. C55/C59/C57 read this table.
   - End: experience to each side (2608/2609), HITPARADE ranking (45400) from personal points (h: crystal delivered = N, kill = M), teleport all to 64 TAG 2 after X s (2627).
3. **City war (`asedio.py`)**, per war map 66/67(/68):
   - Persistent (DB): `dueno[mapa] = gid`, `defensas[mapa] = n` (C64), `inscritos[mapa] = {gid: 4|999}` (C65; owner = 3; −2 otherwise). A103 writes `inscritos`. C66 → `dueno[mapa] == gid of player`.
   - Per battle: `puntos[(mapa, side or gid)]` (C63/A104; side −1/43 → player's own side), player side = 3 if guild is owner, else `inscritos[gid]`. Entry placement: defender → TAG 102, attacker → TAG 104, neutral → TAG 101/103 (h).
   - Win: a "defensive formation" NPC (configurable npc id/TAG/HP; h) whose death by guild G → G becomes owner/defender, others to TAG 104, regenerate defences (re-run generators 33/35, mpc gates), start 30 min timer; else at the end (60 min / 2 h window) the current defender wins; increment `defensas` (reset when ownership changes, h); broadcast 2676/2764; kick attackers after X s (2715).
   - Implement the generator-based summons as the scripts already do (A31 GENERATE, C14 GENERATOR_ALIVE, A38/A44 lifetimes) — they work once A104/C63/C65 exist.
   - Optional UI: netcommand2 68 → send window 46000/46150 data; 70–74 can be refused until wall/HQ data is defined.
4. Keep the existing conditional `portales` rows on 66/67 (E2/E11) gated by C50/C66 — they become live as soon as these conditions are implemented.
