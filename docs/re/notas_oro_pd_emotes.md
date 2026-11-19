# MAO client: Gold Exchange, PD (fashion) bag, Emotes

Evidence: decomp.c addresses, Lua (mao_luas/txt), ui_v3.json, content.db strings. "(inf)" = inference.

## A. Gold coin exchange (window 59020, class CGoldExchanger @ client+0x26904)

**What it is.** A player market where sellers list **silver** and buyers pay **Angel Gold (AG, mall coins)**. Notes text 59031 confirms: Buy page = pay AG for silver; Sell page = list silver; Vault ("Safe") = where you collect bought silver, AG earned, and silver from listings you cancelled or that expired; listings last 24 h (maintenance does not extend them); **2 % storage fee on every withdrawal**; **a combined maximum of 10 entries across sales and vault**.

**Opening and tabs.** The button 59105 (shown only if `__GOLD_EXCHANGE`) calls `CreateGoldExchangeWnd` (mall.txt). It is a toggle: it destroys the window if open, otherwise creates it at (100,50) and opens on **page 3 = Notes**. Tab appdata: 59021 Buy=1→page 59026, 59022 Sell=2→59027, 59023 Notes=3→59028, 59024 Safe=4→59029. Window icon per page: 50156 / 50157 / 50158.
- `game.initgoldexchangepage(page)` → FUN_0051e740 runs three steps:
  1. vtbl+4 = FUN_00402000 resets all lists and state and sends **C→S 22 sub 0x15 a=0** (inf: a request to refresh the AG balance).
  2. FUN_00403750 sends the list request for that page.
  3. vtbl+8 = FUN_004021f0 re-renders.
- The bottom labels are 59061 = the player's silver (string at client+0x267d4) and 59063 = AG balance (client+0x27a98, set by **S→C 99** FUN_005d5490 = [u32 AG][u32 ?]).

**C→S 84 (0x54)** = [u8 sub][u32 a][u32 b][u32 c] (FUN_005c7790). The gold exchange uses **sub 0x4F**, a = action 1..12 (FUN_00403ed0 rejects anything outside 1..12):

| a | b, c | meaning |
|---|---|---|
| 1 | silver, AG | list a sale (FUN_00402390) |
| 2 | - | request my sales list (Sell page) |
| 3 | page | request the vault list (Safe page) |
| 4/5 | page | market sorted by silver, desc/asc |
| 6/7 | page | market sorted by AG, desc/asc |
| 8/9 | page | market sorted by ratio, desc/asc |
| 10 | orderId | buy |
| 11 | orderId | cancel my sale |
| 12 | entryId | withdraw a vault entry (no confirmation popup) |

**S→C 348** (FUN_005bcd50) = [u32 listType][u32 count][u32 total][count × 24-byte entry].
- Entry layout: +0 id, +4 silver, +8 AG, +0xc vault type, +0x10 owner or seller char id, +0x14 expiry (unix time).
- type 1 = market page: up to 20 entries; `total` drives the "%d/%d" page counter (pages = ceil(total/20), max 20 pages). If the requested sort or page returns count 0 it is ignored and the old page stays (FUN_004032c0/00403270).
- type 2 = vault (10 entries); type 3 = my sales (10 entries).

**S→C 30 "UpdateData2" type 87** (a,b) → FUN_004037e0:
- a=10, b=1 (buy OK): re-request the current market page.
- a=11, b=1: show 3126 "This item has been canceled successfully, please go to the vault to collect it."
- All other result texts (3074-3082, 3112/3113, 3116, 3121, 3124, 3125, 3078/3080 fees) are never referenced in the client, so they are server-sent strings.

**Buy page (59026).**
- Headers 59040 Silver / 59041 AG / 59042 Ratio sort the list on the server: clicking sets the key 1/2/3, flips the direction, resets to page 0 and re-requests.
- Default sort is ratio descending (sub 8). The arrow icon 3271 (desc) or 3272 (asc) sits on 59115..59117 over the active column only.
- 10 visible rows (59043-59052) out of the 20 received, scrolled with 59056.
- Each row: 59032 silver | 59033 AG | 59034 `"%0.2f:1"` = silver/AG (`----` if AG=0) | 59035 Buy button (appdata = order id).
- Your own listings are drawn in colour 30024, others in 30012.
- Clicking a row (Lua `OnClickGoldItem`) greys the row and shows its button.
- Buy → popup 59111 near the cursor, text 3184 "Are you sure you want to use %s Angel Gold Coin to purchase %s silver?". Yes (59113) sends sub 10.
- Paging: 59053 prev / 59054 next (0..19); 59055 = page label.
- 59128 "Reorganize" re-requests the current page.
- 59125 = 3123 "You can also buy %d pens" (inf: 10 − vault − sales).

**Sell page (59027).**
- Top: 7 rows (59068-74) of my listings (up to 10, scroll 59086). Each row shows silver | AG | ratio | Cancel (59039).
- The Silver/AG/Ratio headers here sort the 10 entries **locally**. Ratio key = round(silver/AG×100) (FUN_004034c0/00403550).
- Time-left text (FUN_00403820): 3127 "It will expire in about %d days…", 3128 (hours), 3129 (minutes).
- Cancel → popup 59121 "Are you sure you want to cancel?" → Yes (59123) sends sub 11.
- Edits 59078 (silver) and 59081 (AG): numeric, 9 characters. On every keystroke they are clamped to 0..100,000,000 and 0..10,000, and 59083 previews the ratio.
- Sure (59084):
  - Silver must be **100,000..100,000,000**, else 3110 "The amount of silver must be between %d and %d."
  - AG must be **50..10,000**, else 3111.
  - If valid: popup 59107 "Are you sure you want to sell?". Yes (59109) validates again, clears the edits and sends sub 1.
- Reset (59085) clears the edits.
- 59126 = 3122 "%d pens are also available for sale" with value = 10 − vaultCount − salesCount.

**Safe page (59029).**
- 10 rows (59089-98, scroll 59106). Each row: 59102 quantity | 59103 category | 59104 "Take out" → sub 12.
- Category text depends on the entry:
  - type 1: 3117 "Silver coins[removed]" with the silver amount.
  - type 2 where the owner id is mine: 3118 "Gold coins[sell]" with the AG amount.
  - type 2 otherwise: 3119 "Silver Coin[Buy]" with the silver amount.
- Headers 59087/59088 and arrows 59099/59100 have no handler (they do nothing).

**Notes page (59028)** is static text only. There is no history.

## B. Backpack tabs: Bag / PD / PD 2

- In window 50000 the three tabs only show and hide their panels (Lua `OnChangeItemPage`): 50001 → 50003 "Bag", 50002 → 50004 "Dress up", 50005 "PD 2" → 50006 "Dress up 2". Tab 50005 exists only with `__NEW_DOLLBAG_SLOT`.
- Each panel is bound with `game.inititemwnd(panel, 0/4/5)` (FUN_0060f100) and redrawn with `updateitemtabui(0/1/2)` (FUN_00611630).
- **Slot mapping** into the character's item array (char+0x250):

| Container | Slot windows | Global slots | Rule |
|---|---|---|---|
| Bag | 50101+ | 22.. | 5 columns, 9 rows visible. First 25 always open; each further group of 25 is unlocked per slot up to `count[g]` at char+0x5c54 (7 groups, 0..25). Locked slots get overlay 50070..50074. |
| PD (50004) | only 45 windows (50501..50545) | **303..452 (150 slots)** | Window is re-bound on scroll (scroll range 0..21). No lock overlay. |
| PD 2 (50006) | 71001..71100 | **523..622 (100 slots)** | Four groups of 25, each unlocked up to `count[g]` at char+0x5c84 (the "PD Expansion" keys). |

- Unlock counts arrive in S→C 2 (FUN_00580440: bag at +0xcd0 ×7, bank at +0xcec ×5, PD2 at +0xd00 ×4) and are updated by **S→C 30 type 46** (bag) and **type 113** (PD2; FUN_0059f730: group 0..4, value 0..100).
- PD2 keys are items 21682/21726-21729, category 道具格鑰匙 with 動態資料1=2 and 動態資料2 = group 0..3 (texts "1 to 25", "26~50", "51 to 75", "76~100"). The initial number of open PD2 slots is whatever the server sends; the client has no default (inf: 0).
- **Moving items** works by drag and drop between slot windows of any panel (`dragcharitem`/`dropcharitem` → FUN_0050b9c0). To move between tabs you drop onto a slot of the other panel after switching tabs; there is no drop-on-tab handler. The move is sent as C→S FUN_005c9dc0(src, dst); a stack split is sent as C→S 47 sub 0xB.
- Client checks in FUN_0050b9c0:
  - Dropping into or out of slots 303..452 requires item category index **0x2E** (inf: 紙娃娃), else 2020 'You cannot put "%s" in the paper doll bag!'.
  - Slots 453..502 (card bag, 50 slots) need category 0x33 or 0x40, else 2021.
  - The client does **not** check PD2. The server enforces it with 1990 "Only cosmetic props can be accessed." (not referenced in the client).
- "PD 2" is **not** the Makeup/card bag. That bag is window 2270 opened by `OnOpenDollCardBagInterface` (`__CARD`), with its own pages. String 1987 "Paper doll warehouse" appears only in test.txt.

## C. Emotes (emotion.l, windows 3001 small / 3011 large)

- Lua constants: FREE_EMOT_NUM=12, MAX_EMOT_NUM=100.
- The large window (3011) list 3017 holds the 12 free emotes (index 0..11) plus each bought one: `getemotbuy(i)` (i=0..99) → appdata/emote index = 12+i.
- `getemotbuy` = FUN_00639490: membership in a std::set at client+0x2c4. That set is filled by **S→C 93** (FUN_005a8700: [u8 n][n × u8 i]), which then calls `CreateEmotionWndUpdate`.
- **Emote cards** (表情卡, 64 items, 53 distinct): 動態資料1 = i (0..52, so emote 12+i). Use one with right-click (usecharitem); the server answers with 920/921 and S→C 93.
  - 動態資料2 = overhead sprite id, 動態資料3 = icon id, 動態資料4 = name string id. Example "Wait For Me": 520 / 4020 / 1520.
- **Id formulas** (FUN_006bd550/5f0/690/730), with T = table @0x894660 = {0,1,2,3,4,5,6,7,11,12,20,22,8,9,10,13..19,21,23..33}:

| e | icon | overhead sprite | name string | sound |
|---|---|---|---|---|
| 0..11 (free) | 4012+T[e] | 512+T[e] | 1512+T[e] | sound T[e]+17 |
| 12..33 | same T formulas | same | same | same |
| ≥34 | from maps (= card data) | from maps | from maps | none |

  - Sound file: `g%03d.ogg` if gender byte 0, else `b%03d.ogg` (files sound/g017..g050, b017..b050). It plays only if the `EmotSound` option is on.
- **Default emotes:** Help, Thanks, Apologize, Call, Greetings, Goodbye, Promise, Reject, Treat, Magical light, Cry, Lol.
- **Use:**
  - Click → `game.netcommand(1, e)` → **C→S 22 sub 1 a=e**.
  - Quick slot k (0..9) → `quickemot(k)` sends the same if slot ≥ 0.
  - Hotkeys: keymap indices 13..22 (with a modifier) fire quick slots 0..9 (FUN at decomp ~176195; the physical keys are not resolved).
  - The client has **no cooldown**.
- **Broadcast:** **S→C 26** FUN_0058d3e0 = [u32 charId][u8 e]. It attaches an overhead sprite object to the character (FUN_0043be40), replacing any previous one, lasting 360 ticks (0x168) with fade parameters 0x20/8/300.
  - Shapes are probably shape/emot/emNNN_1/_2.shp (inf: NNN = T+1).
- **Quick bar:** 10 slots 57101..57110 stored at client+0x1930c (-1 = empty).
  - Dropping from list 3017 or from another slot sends **C→S 22 sub 6 a=(slot<<16)|e**. Moving from another slot also clears the source with (slot<<16)|0xFFFF.
  - Dropping outside the bar (`dropxquickemot`) clears the slot.
  - The server restores slots with **S→C 30 type 6** (slot, e) (FUN_0059b070).
