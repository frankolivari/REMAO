# Game systems

[← README](../README.md) · [Gameplay](GAMEPLAY.md) · [CMS](CMS.md) · [Roadmap](ROADMAP.md)

Status of every system. "Data" means the behaviour comes from the client's own tables or scripts; "(h)" marks a
rule the client does not contain, implemented as an explicit, configurable hypothesis (see [Hypotheses](#hypotheses)).
The detailed working notes (Spanish, with every client reference) are in [SISTEMAS.md](SISTEMAS.md).

## World

| System | Status | Notes |
|---|---|---|
| Maps | Done | 393 maps from the `.mpc` files: ground, objects, collisions, houses with interiors, radar images |
| NPCs and dialogues | Done | 3,467 NPCs; dialogue scripts with conditions and actions from `eventdef.xml` |
| Monster generators | Done | 38,035 spawns, respawn timers, event-controlled generators |
| Portals and world map | Done | 19,457 portal events, `mapselect.xml` world map, auto-tracking to NPCs across maps |
| Map events and secrets | Done | Step / touch / click / timer triggers; stepping marks cover 3×3 tiles (h) |
| Instances (stages) | Done | 152 stages with private copies, light-pillar gates, timers, score, rank, rewards, difficulty (h) |
| Day/night, weather | Partial | Map lighting objects only |

## Character

| System | Status | Notes |
|---|---|---|
| Creation | Done | 14-layer paper doll, 6 starting classes, `class.xml` descriptions |
| Classes and advanced classes | Done | Class change quests at level 80 (`SETJOB`) |
| Skills | Done | All 6,131 active skill levels audited; passives, mysteries, SP lamps, BP, summons, transformations, stances; absorb shields (*Light Shield*, *Fighter Will*) and mana shields (*Mana Shield*, spell shield potions) soak damage before HP, revive-on-death effects (*Consciousness*, *Unyielding*) and direct damage from buffs and passives; the Second Job Passives (16 per advanced class, learned from the books bosses drop, levelled with skill EXP) and every passive with a weapon requirement (*two-handed*, *dual wield*, *shield*…) only count with that weapon equipped. `(h)`: a mana shield costs 1 MP per point absorbed at parameter 10, revival happens 2 s after death; buff visuals as in the client (`status%03d` scripts of magic.so while the buff lasts, sprites over the head, tints and blinking), including the Lover Cushions (sit next to your partner) and the Halloween seat cushions; skills with formula 20 also give the caster their second buff (`(h)`, from the data: *Treatment*, *Heart to Heart*, the cushions) |
| Combat formulas | Done (h) | Damage, hit, critical, defence: hypotheses — the client does not contain them |
| Equipment | Done | Requirements, dual wield, fashion, mounts and robots |
| Enhancement, gems, green attributes, sets | Done | Client tables for success rates, stats and set bonuses |
| Durability and repair | Done | Wear rate (h) |
| Achievements and titles | Done | 2,055 achievements, rule-based and script-awarded, title bonuses |
| Star cores | Done | Divination, astrolabe, bingo, exchange |

## Items and economy

| System | Status | Notes |
|---|---|---|
| Backpack, PD fashion bags | Done | Expansion keys, weight limit (h), split stacks, throw away |
| Item use | Done | Boxes and capsules with their drop tables, potions, crystals with charges, scrolls, revive items, hair salon |
| Shops, selling | Done | `shop.xml` |
| Crafting and gathering | Done | Recipes, queue, chance; 3,230 resource nodes |
| Decomposition and fusion | Done | |
| Bank | Done | 150 slots, keys, silver |
| Trade and personal stalls | Done | |
| Enhancement inheritance | Done | Window 71830: letter, auxiliary, original (+3 or more) and target (item levels within 20); the letters' perfect chance and regression ranges from their descriptions, `(h)` for the letters without one; opened by the letter itself because this client never places the merchant NPC |
| Item Mall | Done | All 1,584 entries of `mall.xml` on their pages, plus the first-tier bag and bank expansions (`mall_extra`, which the original only gave through quests); box contents with odds, search, bonus points, gifts, favourites, fitting room, expiry, *Take all* |
| Gold exchange | Done | Silver ↔ Angel Gold between players |

## Social

| System | Status | Notes |
|---|---|---|
| Chat | Done | Tabs per channel (General, World, Team, Guild, Lover), whispers, filters, log tab, item links (Shift+click an item: the link shows its tooltip, and only items you own can be linked); broadcasters (World, Super Broadcasting banner, Love and Anonymous broadcasters) |
| Rename | Done | *Angel Name Change Book*: new name for the character (unique), guild roster updated |
| Party | Done | Loot modes, shared instances, recruit signs; sharing radius and bonuses (h) |
| Friends, blacklist, mail | Done | |
| Guilds | Done | Ranks, permissions, donations, levels; guild warehouse (from guild level 3, one member at a time, *Bank* / *Silver* rank permissions, history log, Bank Expansion I/II); passive guild skills: Experience Sharing, Guild Prestige, Skills and Experience, Weight Sharing, Group Insurance, Misc. Expenses Subsidy, Exclusive Benefits `(h)` ratios; a guild that holds a city in the city war gets the consul's daily salary (more for every defence), the king's cloak and accessories. The president uses the five president skills on every member on the same map: *Full Recovery* (healing over time), *Whole Life Blessing* (max HP), *Full Light Shield* (absorb shield), *Automatic Resurrection* (revive on death) and *All Assault* (attack and direct damage). `(h)`: the president's level must reach the skill's level, no MP cost, a skill can be used again when its effect ends; *Research And Development Orb* (+1 point, one every 2 guild levels), *Wash Some Crystals* (lower a skill, refund 1 point) and *Reset Crystal* (refund everything), president only `(h)`; guild Mysteries (8 slots opened with the *Guild secrets: Level N Slot* items and emptied with the *Remove Crystal*; the president fills them from the list a GM enables in the CMS rule `gremio_misterios`, empty by default because the original list came from the server; every member gets their passive effect `(h)`); a custom PNG logo (up to 64 × 64 pixels, 24 KB `(h)`) besides the 12 emblems, also shown next to the guild name over players' heads, on the target panel and in the website's guild ranking |
| Guild territories | Done (h) | The 160 stage maps with a capture minimum ([notes](re/notas_territorios.md)): guilds from level 5 earn territory points by clearing their stages (the stage score), a weekly settlement gives each map to the guild with the most points that reached *To Capture* (up to 3 per guild), the owner keeps it with *To Maintain*; the Territories tab of the guild window (owner, weekly top 3, our points, give up), the owner in the Instance window, "Entering X' territory", NPC shop discount in your own territory (×0.90 president, ×0.95 members, from the client). `(h)`: how points are earned, the Monday 00:00 settlement, +5 % EXP and drops per territory in your own territories, +100 guild reputation per territory per day |
| Marriage | Done | Love diary, wedding, lover channel; the *Oath Carving Knife* engraves up to 48 characters on a *Diamond*, and after the wedding each partner's ring shows the words the other one engraved; *Love Call* (2 MP and a *Diamond Fragment*) asks your spouse to teleport to you. `(h)`: the knife is used up, Love Call does not work from or into instanced maps and battlefields, and the call expires after 60 s |
| Guardian of the Green Vine Ruins | Done | Map 155 run from the client's `server/battlefield5.xml`: one copy of the map per guild, the Green Vine Elf to protect, 55 waves (10 bosses with their minion waves) walking the map's three roads, fall back to the last defeated boss when the elf dies, win / lose messages, no death penalty and automatic revival after 5 s; script hooks `EVENT_ACT_BF5_ACTION` 114 and `EVENT_COND_BF5_COND` 77. `(h)`: wave delays in seconds, progress kept until the server restarts. Not yet: the crossbows, mechas and cannons built with energy crystals |
| Holy Battlefield (red / white) | Done | Map 65 from its own scripts and events ([survey](research/BATTLEFIELDS.md)): schedule (Fri / Sun 20:00–21:00, sign-up 15 min before), Mark of Hope, automatic legions (`EVENT_ACT_GOTO_BATTLEFIELD_AUTO_TEAMID`), crystal theft and delivery to 20, the carrier state, gates with building materials and their guards, revive after 3 s, scoreboard and results, player-versus-player combat between the legions (basic attacks and attack skills, coloured names, points for each enemy defeated); conditions 50 / 52 / 53 / 55 / 57 / 58 / 59 / 61, actions 84 / 86 / 89 / 90 / 97. `(h)`: crystal returns when the carrier dies, one guard breaks a gate, personal points and rewards, the two Resource Managers' dialogues are swapped back. Not yet: the statues (no data) |
| City war | Done (h) | Maps 66 / 67 / 68 from their scripts ([survey](research/BATTLEFIELDS.md)): Wednesday and Saturday 20:00–22:00 with sign-up from 18:00, guilds sign up as attackers (or neutral in Moonlit Land) with Lady Justice, the city's owner guild defends, entry to each side's base, points per side from the soldiers, guards, golems and masters the scripts score (and the reinforcements they buy with them), the soldiers and towers fight for their side, PvP between sides, ownership and consecutive defences (the consuls' salary); conditions 63 / 64 / 65 / 66, actions 103 / 104. Defensive formation and city walls with the data's own NPCs (*Lv1 main camp* … *Lv10 headquarters* 2520–2529 and *Lv1–Lv10 city gate* 2500–2509, their HP per level) and window 46000 (*City battle*): the guild that breaks the formation becomes the defender, everyone else falls back to their base, the fortifications are restored and a 30-minute defence starts; the holder when time runs out (60 minutes if nobody breaks it) takes the city (40795 / 40796). The holder upgrades the formation and the walls (Lv1–10) and, during the battle, repairs them or rebuilds broken walls by handing in Soldier's Badges. `(h)`, all CMS rules: where the formation (TAG 20) and the walls (the map's gates, TAG 41 / 44 / 50) stand, the sprites (the data's are missing from the client), the badge costs, how much each standing wall protects the formation (20%), the points for breaking them; entry tags; revive at your base after 5 s; with the rule `as_formacion` off the side with more points wins. **Dark Palace** (map 69, rule `as_dark_palace`) `(h)`: MAO ships only its drawing (no script, events, generators or tags), but its walkable tiles are 98% those of the Battlefield of Moonlit Land, so it borrows map 68's generators, tags, routes, script and events (`parches.PRESTADOS`) with the exits leading to Dark Palace; Lady Justice in Dark Palace gets the city-war options of the Moonlit Land menu (40782 / 40801) for map 69 (`parches.INSCRIPCION`) |
| Pets | Done | Formations, evolution, fusion, rebirth, breeding, gems, soups; the *Fusion Of Secondary Pet Evolution Feed* lists the fused secondary pets and evolves the one you pick by one stage (same rarity). `(h)`: the menu the original server built is rebuilt from the client's strings, and the first same-rarity evolution is used |
| Angel Baby | Done | The original auto-play helper; back in town it walks to the NPCs it needs (found from each NPC's script: shops, repairers, storehouses), repairs, sells or stores the loot on its list, buys up to N of each ticked item and can go back to the marked spot with a *Mark Teleport Scroll* to keep hunting |
| Runestones | Done (h) | Window 62000 (*Runestone System*, `script/rune.l`) with the rules of the client's texts (msg 6181–6202, strings 3529–3633): sacrifice equipment +3 or more for a runestone of the item's level (rounded to 20) and type (by kind of equipment), quality by enhancement, the best of each level and type kept, the 25th unlocked by the other 24, rune energy from costumes (msg 6191) for more slots, equip / remove, the abilities of `runerule.xml` added to the character. `(h)`: success chances (white 10 %, blue 40 %, set items always, 20 % rare), which rare goes with which type, ability values (× level / 20 × 1 / 1.5 / 2), slots (5 + energy level, up to 20) and the energy per level |
| Cherubian Academy | Done | Quiz events |
| DotA | Done (h) | The client's `server/battlefield6.xml`, `hero.xml`, `dotamake.xml` and `level.xml` hero column ([survey](research/DOTA.md)): the DotA Master in the Battlefront Area (`(h)`: placed by REMAO, the data has its dialogue but no NPC) opens the lobby (A115): matches with name, password, minimum level, 5 vs 5 or solo practice, unique or repeatable heroes, quick join, switch team, host kick and hand-over; hero pick among the 47 heroes; one copy of map 154 per match with both teams' headquarters, 3 barracks and 25 towers, the fountain that heals, the 72 soldier rows per team walking the three lanes and stopping when their barracks falls, the jungle monsters; heroes with their sprite and scale, stats from their attributes and level (up to 20), 3 skills and an ultimate learned with skill points (Q W E R / F1–F4), DotA gold over time and from kills, 6 item slots (1–6) bought at the merchants, recipes (`dotamake`), selling at half price, reinforcements for gold and KP, kill feed, assists, respawn at the base; victory when the headquarters falls, draw after 2 hours, rewards by level band and the first win of the day, 1 h between matches (2 h after leaving). `(h)`, all CMS rules: how attributes turn into HP / MP / attack / attack speed, starting gold, bounties, KP, respawn time, team 2's spawn point, target priority. DotA tab in the Hall of Fame (wins, win rate, hero kills; rankings 39–41 of the client). Hero cards (使用公式 48) unlock a hero for good or for their days; every hero is free in the data, and the rule `dota_heroes_pagos` makes some require their card. Morale mode `(h)`: each team starts at 50 morale, kills and destroyed towers / barracks raise it (losses lower it) with the client's messages 3383 / 3384, and every point away from 50 changes the team's damage by 0.4 % (rules `dota_moral_*`) |
| AL2 TW layer | In progress | The Taiwanese client's content as a separate layer, only ids MAO lacks ([DEVELOPMENT.md](DEVELOPMENT.md#the-al2-tw-layer)): 31 new maps with their monsters, NPCs, scripts and radars, items, skills, quests, pets, achievements, costumes, sets, pet formations and Item Mall entries; provisional English; quest and stage rewards scaled like MAO's own (EXP ×10, silver ×15, skill EXP ×20; stages ×10); reached as in AL2 TW through Undersea Mystery City's world map (372–375, then Volsung); on / off with the rule `al2tw_activo`. AL2's `magic3.xml` effect skills; the **season pass** (`pase.py`, AL2's `battlepass*.xml`): the current season by date, 30 levels with free and premium rewards, daily and weekly tasks (4 fixed + 6 random a day, 3 + 5 a week, reset at 12:00 / Thursday 12:00) fed by kills by monster race, instances, bosses, enhancing, dismantling, runestones, star cores, crafting and PvP, the *Pass Upgrade Stone* from the Item Mall raises a level, the *Premium Pass* unlocks the premium track (`(h)`: sold for Angel Gold in the window when you don't have one; AL2's mall doesn't list it). Not yet: the event instances 449–451 (their entrance is in AL2's version of a MAO map), the quest-board and welfare-club pass tasks |

## Not yet implemented

Progress: [ROADMAP.md](ROADMAP.md).

## Hypotheses

The original server is not available, so some rules are not in any client file. REMAO never hides those: each is
an entry of `REGLAS` (in `game/server/content.py` and the system modules) with an `(h)` comment explaining what is
known and what is assumed, and every one of them can be changed from the [CMS](CMS.md). Examples: combat
formulas, party sharing radius, instance score, weight capacity, low-level quest threshold, stepping radius.
