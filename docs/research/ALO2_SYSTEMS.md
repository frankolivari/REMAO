# Angels Love Online 2 (天使之戀2) — official systems compared with REMAO

[← Docs](../README.md) · [Systems](../SYSTEMS.md) · [Roadmap](../ROADMAP.md)

Myth Angels Online is IGG's version of UserJoy's **天使之戀2 Online** (Angels Love Online 2). The Taiwanese
official site (al2.uj.com.tw) still hosts its game guide, which describes the systems as the live servers ran them.
It is the closest thing to a specification for the rules that the client does not contain (they lived on the
server). This page summarises each official system page, the concrete numbers it gives, and how REMAO compares.

*Research done November 2026. Numbers quoted are from the official pages; where a page gives none, it says so.*

## Sources

The system guide menu (`include/index_top.html`) links these pages under *系統說明*:
寵物系統, 公會系統, 裝備系統, 物品製作, 分解融合, 紅白系統, 城戰系統, 狩獵精靈, 成就系統, 結婚系統, 天使幣交易所, 神兵系統,
守護系統, Dota系統, 天空聖殿, 寵物陣型, 符石系統, 智天使學園, 百獸合體, 英靈神殿, 記憶神殿, 座騎分解合成, 諸神挑戰賽,
蠻荒訓練場, 寵物轉生, 烹飪系統, 星核系統, 二轉被動專屬技能系統.

- [al2.uj.com.tw](https://al2.uj.com.tw/) — official site; pages `04gameinfo_N.htm`
- [Angels Online on Wikipedia](https://en.wikipedia.org/wiki/Angels_Online) — background on the series

## Systems

Legend: ✅ in REMAO · 🟡 partly · ⏳ not yet · 🔎 the official page gives no rules (only story)

### Pets (寵物系統) ✅

- Pet window: portrait, quality (一般 / 稀有 / 精英 / 英雄), potential stars, LV / EXP / HP / MP; a free formation;
  an **auto-feed slot** (food used when satiety reaches 0); up to **6 pets** out (寵物統馭); an AI setting for all;
  **EXP mode**: split evenly or all to the active pet.
- Eggs from starter quests (風 / 火 / 水 / 土元素蛋) grow into different forms.
- **EXP gems** stored on a pet: 羽鶴經驗水滴 +100 % up to 50,000; 羽鶴經驗結晶 +100 % up to 100,000; 雲雀經驗水滴
  +150 % up to 75,000; 雲雀經驗結晶 +150 % up to 150,000. Withdraw for the pet or the owner.
- **Tier books** every 10 levels: 初階一段 (Lv 10), 初階二段 (20), 中階一段 (30), 中階二段 (40), 中階三段 (50), 高階一段 (60).
- Support items: red / blue pet potions; **寵物護身符** (consumed on death: revives the pet with full HP, no penalty);
  **寵物護身捲軸** (no death penalty for a while); **寵物經驗加倍卡** (double pet EXP for a while).
- **Satiety**: drops while out; at **0 the pet gains no EXP and intimacy starts to fall**; above thresholds the stats
  improve. Food: 甜甜圈 +5, 營養大骨 +200 (bonus above 75), 香香烤肉串 +400 (bonus above 201).
- **Intimacy**: below **40**, reviving a pet may make it run away. 寵物愛的搖籃曲 +100 (usable on a dead pet).
- **Potential**: 寵物活力濃湯 +10 (failure −5), 寵物金色蔬菜濃湯 +10 (never fails), from Otus (奧圖斯) in Athens at Lv 18+.
  **Elite** at 中階一段 with potential ≥ 40; **Hero** at 中階二段 with potential ≥ 120 (both on the next level-up).
- **Fusion** (Alt+X): main pet inherits EXP, potential and basic abilities of the sub pet; limits **3 / 6 / 10** fusions
  for normal / elite / hero; sub pet Lv ≥ 20 to pass EXP; 濃縮果汁 catalyst; 解離奶油 removes one fused ability.

**REMAO**: all of the above exist (`mascotas.py`, `mascotas_avanzado.py`). This research added: the **2x Pet EXP
card** and the mall pet potions as owner-wide buffs, the **Pet Protection Scroll**, the **Pet Amulet** auto-revive,
and **intimacy loss while starving** (rule `mascota_ini_hambre`, amount unknown → `(h)`). The 30 % run-away chance
below 40 intimacy was already there (`(h)` for the chance).

### Pet reincarnation (寵物轉生) ✅

- Up to **10** reincarnations. Required level **150** for the first, **+10** each (250 for the tenth); grade 頂階五段;
  rarity: 一般寵 菁英, 次幻獸 傳說, 幻獸 史詩.
- 轉生果凍 turns the pet into a 轉生蛋; **energy +1 per hour**, 100 to reincarnate; boosting with 轉生能量藥劑:
  ≤100 → 100 %, 101–120 → 80 %, 121–140 → 60 %, 141–160 → 40 %, 161–180 → 20 %, 181–190 → 10 %, 191–200 → 5 %
  (能量調和溶劑 raises the chance).
- Kept after reincarnation (green / potential): 100 → 5 % / 25 %; 101–120 → 10 / 30; 121–140 → 15 / 35;
  141–160 → 20 / 40; 161–180 → 30 / 50; 181–190 → 40 / 60; 191–200 → 50 / 70; **+5 % green per reincarnation**.
- Starting level after reincarnation n: 1, 10, 20 … 100. **奧義** (mysteries): 10 slots, one per reincarnation.

**REMAO**: implemented in `mascotas_avanzado.py`. The potion success table was already the client's and matches.
After this research the reincarnation itself follows the guide: the pet restarts at **level 10 × reincarnations**
and keeps the potential and green percentages of the table (+5 % green per previous reincarnation). Still `(h)`: it
keeps its current form instead of returning to the original one. Fusion limits (3 / 6 / 10) come from the client's
own table and match.

### Hundred Beasts (百獸合體 — phantom beast eggs) ✅

Put any pet into a **幻獸之卵**; conversion takes **120 minutes online**; the pet is lost; surplus energy raises the
chance of a rarer beast. Speed-ups: 天使的眼淚 −10 min, 大天使的眼淚 −30 min, 權天使的眼淚 −60 min. Beasts hatch at
Lv 1 with potential 70 as 傳說 and can grow to 史詩 and 太古. **REMAO**: `mascotas_avanzado.vista_crianza`.

### Guilds (公會系統) 🟡

Creation: **Lv 20**, **50,000** coins, **1 公會魔晶石**, at the 公會管理人員 in 雅典聖域 / 光明城邦 / 月影林地 / 幽暗冥府;
name up to 6 characters (Chinese), emblem chosen or uploaded; a guild channel. **REMAO**: guilds, ranks, skills and
donations exist; the guild bank and territories (city war) are not done.

### Angel coin exchange (天使幣交易所) ✅

Sell silver for gold or buy silver with gold; everything goes through a **vault** (金庫) with a **2 %** withdrawal fee;
listings last **24 h**; buy orders + listings + vault entries **≤ 10**. **REMAO**: `oro.py` matches all of it.

### Star core (星核系統) ✅

Divination tiers I–V cost **100,000–500,000** silver; gold divination has better Perfect odds; 20 星核碎片 = 1 完美星核;
15 normal cards × 3 grades and 12 主神星核; a 3×3 **bingo**; the star chart has **8 slots** (one at start, then Lv 30,
50, …), one core per type, cores up to **Lv 10** with 星力. **REMAO**: `estrellas.py`.

### Hunting spirit (狩獵精靈 — the Angel Baby helper) 🟡

Auto-combat with **3 profiles**; Alt+R window, Alt+D toggle, Alt+C reset the centre; attack range **1–60** saved per
map; up to 2 attack skills + 1 SP skill + 1 AoE skill (with a minimum number of enemies); reserve MP %; keep distance;
weapon spirits; revive settings; leave when a field boss attacks; auto-buffs on self / party / pets; follow and revive
party members; pet recall; return to town on supplies / broken gear / weight, repair, marker-scroll back, restock,
sell or bank listed items; a history log. Hunting maps hide **shadow clones of field bosses**. Suggested Lv 40 setups
per class are listed on the page. **REMAO**: the Angel Baby window exists (`robot.js`); auto-hunting itself is partial.

### Second-job exclusive passives (二轉被動專屬技能) ⏳

16 passives per second-job class, learned with 被動技能之書 (dungeon boss drops), active only with the class weapon,
equipped in slots unlocked at **Lv 100, 112, 124, 136, 148, 160, 172, 184** (max 8); swapping needs a 卸除寶鑽 (mall);
levelled with skill EXP.

### Runes (符石系統) ⏳

Runes are **crafted from equipment** (not time-limited, level ≥ the item's); they give nothing until equipped; same
type at different levels stacks; **5 slots** at first, more with 符能等級, raised by feeding fashion items.

### Cooking (烹飪系統) 🟡

Recipes from 特級廚師亞基司 (premium 美味料理 ones from the mall); **100 % success**; ingredients from monsters, gathered
herbs, 火苗 (NPC), 神聖火苗 (mall) and the rare timed 美味菁華; **one cooking buff at a time**; 一般料理 expire, 美味料理
do not; overeating causes bloating (腸胃散 / 止痛藥 / 止瀉藥). **REMAO**: recipes and dishes exist through crafting;
the "one cooking buff" rule and overeating are to check.

### City war (城戰系統) ⏳ · Red/white war (紅白系統) ⏳

City war: **Wednesday and Saturday 20:00–22:00**, maps 雅典娜, 光明城邦, 月影林地, on the server's first channel only
("戰火分流"); teleport items and markers forbidden; rewards only for those on the map at the end. Red/white war: two
days a week, one hour (**Friday 20:00–21:00** listed), carry 災厄精華 back to your side on 克瑞爾斯戰場; flying away
drops what you carry. Neither page gives scoring or rewards. **REMAO**: the battlefield maps exist (64–71); the
scheduled events are not implemented.

### DOTA (Dota系統) ⏳

DOTA大師 in 戰備前線 opens a lobby (create, join, quick join, two teams); pick **one hero** at the team shop; hero stats
**+20 %** of your own percentage stats; 4 basic skills (4 levels, max (level+1)/2) + 1 ultimate at Lv 6 / 11 / 16; hero
level cap **20**; creeps march after **2 minutes**; **2 gold per second**; 6 item slots; lose when the 本陣 falls, draw
after **2 hours**; **1 hour** cooldown (+1 if you quit); everyone gets EXP and 兌換用徽章. **REMAO**: the hero cards
and the DOTA map (154) exist in the data; the mode is not implemented.

### Dungeons with special rules

| System | Rules from the official page | REMAO |
|---|---|---|
| **Guardian** (守護, 綠蔓遺跡, map 155) | Guild instance; reset at weekly maintenance after a full clear; no markers; **no durability loss on death**; joining a new guild before the reset locks you out | ✅ waves from `server/battlefield5.xml`, one copy per guild, no durability loss, revival after 5 s (`guardian.py`) |
| **Hall of Valor** (英靈神殿, map 188) | Solo, unlimited entries; **dying elsewhere can send you there**; no markers; no durability loss and no EXP there | ✅ dying now has a chance (`estatua_valor_pct`, `(h)`) to give the *Statue Of Susheng Goddess* (msg 31964), which teleports there |
| **Temple of Memory** (記憶神殿, maps 151 / 174) | Gate needs a **記憶之鑰** dropped by bosses of 8 maps; outer ring of 12 stages (I–XII) with crystals, inner ring of 8 portals | 🟡 maps and scripts exist |
| **Gods Challenge** (諸神挑戰賽, maps 206–210) | One **entry ticket per day** (24 h) from the administrator at 戰備前線; modes: kill N, **survive 3 minutes**, kill a boss; 神之晶 for crafting scrolls | 🟡 maps exist |
| **Wilderness Training** (蠻荒訓練場) | At 馴龍谷: maze (hard mode bonus), secret passage, herd baby dragons with a whip; three certificates → buffs, boxes, 蠻荒勇者徽記, 蠻荒之翼徽章, 蠻荒堅石套裝 | 🟡 maps exist (213, 220…) |
| **Sky Temple** (天空聖殿, map 107), **Divine weapons** (神兵) | Story only (six 神聖徽印; 蓋亞 / 塔耳塔洛斯 / 俄克阿諾斯 / 烏拉諾斯 weapons) | 🔎 |

### Mount synthesis (座騎分解合成) ⏳

Mount tiers **60 / 90 / 120 / 150** (level requirement = item level), all blue; 一般合成 → yellow, 進階合成 → special
yellow. The rule pages are separate and were not reachable.

## What this changed in REMAO

- Implemented from this research: pet EXP card and pet potions, Pet Protection Scroll, Pet Amulet, starving intimacy
  loss, the Hall of Valor statue on death.
- Bug found while reading the data with these pages: the **experience / drop multipliers** (`經驗加倍`, `技能經驗加倍`,
  `掉寶加倍`) are **percent bonuses** (100 = "2x", 200 = "tripled", 400 = "5 times", 3 = Leadership Style +3 %), not
  factors. REMAO used them as factors (a "3x card" gave 200x); fixed in `habilidades._mods_de`.
- Next candidates (see [ROADMAP.md](../ROADMAP.md)): scheduled city war and red/white war on the battlefield maps,
  the Gods Challenge daily ticket, second-job exclusive passives, runes, the DOTA mode.
