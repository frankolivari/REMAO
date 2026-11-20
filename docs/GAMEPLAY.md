# Gameplay, controls and interface

[← README](../README.md) · [Systems](SYSTEMS.md) · [Setup](SETUP.md)

## Mouse

| Action | Effect |
|---|---|
| Left click on the ground | Walk there (long routes are recomputed automatically if interrupted) |
| Hold left button | Keep walking towards the cursor; hold for 3 s to keep walking after releasing |
| Left click on a monster / NPC / resource | Attack / talk / gather |
| Right click on the ground | Stop |
| Right click on a bag item | Item menu: use, equip, split, store, sell, throw away |
| Drag an item onto the bin | Throw it away (asks for confirmation) |
| Click on the minimap or the world map | Walk there |
| Click a quest step | Auto-tracking: walk to that NPC, across maps if needed |

## Keyboard

The default preset uses single letters (the original used Alt+letter, which does not work on macOS).
Presets and full rebinding: **Options → Controls** (see [Keybindings](#keybindings)).

| Key | Action | Key | Action |
|---|---|---|---|
| `1`…`0`, `-`, `=` / `F1`…`F12` | Skill bar slots | `Tab` / `Space` | Target nearest monster / attack |
| `B` | Backpack | `C` / `E` | Character |
| `S` | Skills | `Q` | Angel Diary (quests) |
| `M` | World map | `G` | Team |
| `F` | Friends | `W` | Guild |
| `P` | Pets | `I` | Item Mall |
| `H` | Achievements | `O` | Crafting |
| `X` | Decomposition / fusion | `N` | Emotes (`Alt+1`…`Alt+0` use them) |
| `T` | Trade | `L` | Monster manual |
| `Y` | Star cores | `R` | Angel Baby |
| `U` | Gold exchange | `Z` / `Insert` | Sit |
| `K` | Hall of Fame (rankings) | `J` | Cherubian Academy |
| `Enter` | Chat | `Esc` | Close the top window / Options |
| `Alt+D` | Angel Baby: start / stop | `Alt+C` | Angel Baby: set the hunting center |

In a DotA match `Q` `W` `E` `R` (or `F1`…`F4`) cast the hero's skills and `1`…`6` use its items.
The in-game **Game Guide** (`?` button, or Options → Game Guide) lists the player's current keys.

## Keybindings

**Options → Controls** lists every action with its key.

- **Presets.** *Letters* (default): one key per window (`B`, `S`, `C`…), skill bar on `1`…`0`, `-`, `=`.
  *Original*: `Alt` + letter, as written in the original client's tooltips (`Achievements [Alt+H]`), skill bar on
  `F1`…`F12`.
- **Rebinding.** Click a key, then press the new one (`Alt` and `Shift` combinations are allowed). `Esc` cancels,
  `Backspace` leaves the action unbound.
- **Conflicts.** Actions that share a key are shown in red; only the first one in the list fires.
- **Always on.** `F1`…`F12` always use the skill bar, and `Alt` + `1`…`0` plays emotes, whatever the preset.
- **Reset to preset** discards custom keys. Bindings use physical key positions (`KeyboardEvent.code`), so they work
  the same on any keyboard layout and on macOS, where `Option` changes the typed character.

Bindings are saved per browser with the rest of the settings.

## Interface

- **Modern** (default): themed translucent panels in the RE:AO style, eight colour themes, every HUD panel movable
  (double-click its header to reset), quest tracker with auto-tracking, world map (`M`), chat with tabs that
  select the channel, a whisper box and per-tab filters. Shift+click an item in the backpack to link it in chat.
- Modern windows rebuilt in HTML: the Item Mall (searchable, box contents with odds), the Angel Diary (steps with *Go*,
  rewards, available quests by zone), Achievements (search, completion per category, medals, titles, toasts when one
  unlocks), the Character sheet (animated paper doll with equipment / fashion slots, grouped stats), NPC shops (search,
  buy / sell, *Max*), the Storehouse (private and guild warehouse, history, search), Social (friends, mail, love
  diary, blocked), the Guild (overview, ranks and permissions, members, donations, skills), Crafting (recipes by
  category with search, materials you have, queue), Trade (both offers side by side, the two steps *Confirm* →
  *Trade*, requests as a dialog), Pets (summoned and backpack pets, one-click summon, rename, behaviour, stats,
  skill switches, EXP gem; the formation grid with learned formations, square types, EXP mode and Auto Pet Breeding;
  portraits with a health ring under the character card), the Workshop (break down and fusion; a click in the
  backpack fills the next slot), the Gold Exchange (market sorted by rate, selling silver, Safe, how it works), the
  enhancement / gem / hammer dialogs (both items, the next +N, the chance as a bar, the cost), personal stalls (your
  own: click items to price them, sign, open / close; another player's: quantity steppers, total against your
  silver, *Compare*), the Boss Book (search, kills per difficulty, 9 / 99 / 999 medals, loot per difficulty), Star
  Cores (astrolabe ring, storage, upgrade; divination with the five numerals, results and bingo; exchange recipes),
  token exchanges (what each prize needs, quantity steppers, search), Repair (durability bars and costs), Angel Baby
  (switches and skill slots per profile, Start / Stop, log, the town supply run with its buy and loot lists), pet
  feeding and resurrection, the pet behaviour menu, potential soups, pet reincarnation, secrets and fantasy beast eggs, the
  Cherubian Academy (multiple choice with the 16-square roulette explained, item questions shown with their icons and
  names, helpers with their price, ranking; True or False with sign-up banner and results), Options with Controls,
  enhancement inheritance; a loot feed and a level-up banner. The other windows use the original layouts inside the
  modern frame.
- `Esc` closes the window on top (then the next one); with nothing open it opens Options.
- **Classic**: the original windows of the client (`wnd01..08.xml`) drawn as in the game.
- **Graphics**: HD-2D filter (depth of field, bloom, grading, vignette), HiDPI rendering, glass effect.

## Chat

Tabs pick the channel you talk in: **Normal** (the map), **World**, **Party**, **Guild** and **Lover** (when married).
Write a name in the *Whisper* box to whisper. Shortcuts: `/w name text`, `/t` party, `/g` guild.

- **World** (`/world text`) reaches every player online and uses one *Broadcasting* item from your bag.
- `/shout text` uses a *Super Broadcasting*: everyone sees your message as a banner at the top of the screen.
- `/love text` uses a *Love Broadcaster* (a pink banner); `/anon text` an *Anonymous Broadcaster* (World, without your name).

Which items count as each broadcaster is a rule editable in the [CMS](CMS.md) (`altavoces`).

## Guild territories

Guilds from level 5 earn territory points in the stage maps that have a capture minimum (the Instance window shows
it): each member who clears a stage adds their stage score. Every Monday at 00:00 the guild with the most points that
reached *To Capture* takes the map (three at most); the owner keeps it with *To Maintain* points. In your own
territories members get more EXP and drops, and NPC shops there are cheaper. See them in the Guild window →
*Territories*.

## Guild president skills

The president learns the *President* column with guild skill points and uses each skill from the Guild window
(*Use* in the modern interface, double-click in the classic one). Every guild member who is online, alive and on the
same map gets the effect. A skill can be used again once its effect ends; the button shows the time left.

## Love and marriage

- Right-click a player of the opposite sex and pick *Join love diary*; play together in a party to raise favour, then use
  the level item to grow the relationship. At *In love* the wedding NPC lets you propose.
- Before the wedding, use an *Oath Carving Knife* and click your *Diamond* to engrave a message (48 characters). After
  the wedding, your partner's ring shows it in its tooltip.
- *Love Call*: use it (2 MP and a *Diamond Fragment*) and your spouse is asked to teleport to you. It does not work in
  instanced maps or battlefields.

## Runestones

Open **Runestones** from the Equipment group of the menu dock. Sacrifice a piece of equipment enhanced to +3 or more
to craft a runestone. The equipment is destroyed even when crafting fails. The runestone's level is the item's level
rounded up to 20 (a level 30 sword gives a Lv40 runestone), and its quality comes from the enhancement: +3–5 Normal,
+6–8 Refined, +9–10 Perfect. The kind of equipment decides the type: swords, axes, hammers and spears give Strength,
staves and orbs Wisdom, bows Intuition, daggers and fist blades Disintegrate, armour pieces their own types (one for
Warriors and Hunters, another for Mages and Priests), cloaks Luck, accessories Birth, shields Suppression, mounts
Harvest. Blue items succeed more often than white ones; set items always succeed and may give a rare two-ability
runestone.

Each level is a page of 25 types. You keep the best runestone of each level and type, and the 25th (Fate) appears by
itself once you own the other 24 of that page. Click a runestone to equip it or take it off. How many you can equip
depends on your rune energy: sacrifice permanent costumes in **Increase rune power** (body 3, feet 1, weapon 7,
back 10, others 2 energy).

## Event instances (AL2 TW layer)

With the AL2 TW layer on, a floor pad in Dark Palace (east of the other world-map pads, around 216,122) opens the
**Event Special Instance** page: Easy (Lv 50, the New Year challenge with the Angel Teacher), Normal (Lv 150) and Hard
(Lv 200, the Celebration Cakes and their King). Each run is your own copy, like any other instance.

## Season pass (AL2 TW layer)

With the AL2 TW layer on, **Pass** appears in the System group of the menu dock during a season. Daily and weekly
tasks (defeat monsters of a race, clear instances, defeat bosses, enhance, dismantle, craft runestones…) give pass EXP.
Every pass level has a free reward, and with the Premium Pass a premium one; claim them in the Rewards tab. A Pass
Upgrade Stone from the Item Mall raises the pass one level.

## Item Mall

`I` opens the Mall. In the Modern interface it is searchable across every page, can be sorted by price or name, and
shows for each lucky bag or box exactly what it can contain and the chance of each item. Clothes can be tried on in
the fitting room. *Gift…* sends the purchase to another character's Mall Inventory. Purchases arrive in the Mall
Inventory at the bottom: double-click, drag to the backpack or *Take all*.

## GM and debug commands

Available to GM accounts, or to everyone when the server runs with `--debug`:

`/ir <map> [x y]`, `/nivel N`, `/item id [n]`, `/oro n`, `/ag n`, `/bonus n`, `/clase k`, `/hab spell`, `/sp n`,
`/bp n`, `/muerte monster n`, `/banco`, `/canje g`, `/receta id`, `/logro id`, `/grupo g`, `/etapa`, `/etapas`,
`/tienda id` (open an NPC shop), `/gnivel n [sp]` (guild level and skill points), `/accion code [args]` (run a script
action), `/evento id trigger` (run a map event), `/campo map inscripcion|combate|fin [minutes]` (force a battlefield
phase), `/matar_todo`, `/matar_elfo` (Guardian tests), `/ref slot n` (set the +N of a bag item), `/regla name value`
(change a rule until restart; `/regla al2tw_activo 1` shows the AL2 TW layer), `/dota tiempo N | oro N | exp N | tp id |
ir x y | fin [team] | moral team N` (inside a DotA match).

## DotA

Talk to the **DotA Master** in the Battlefront Area (reached from Lady Justice in any capital) to open the **DotA
Lobby**. Create a match (name, optional password, minimum level, 5 vs 5 or a solo practice match, whether teammates
may pick the same hero) or join one; the host starts it when both teams have players. Everyone then picks one of 47
heroes: your own level, skills and equipment don't count in DotA.

On the DotA map, destroy the enemy **headquarters** to win (after 2 hours it is a draw). Soldiers leave each barracks
every 25 seconds from the 1:30 mark and march down the three lanes; towers guard the lanes and the fountain at your
base heals you. Your hero earns **gold** every second and by defeating soldiers, jungle monsters, towers and heroes, and
**hero EXP** from kills nearby, up to level 20.

- **Q W E R** (or F1–F4) use the four skills; press **+** on a skill to spend a skill point (one per level). Basic
  skills have 4 levels, the ultimate 3 (from hero level 6).
- **1–6** use the items in your six slots. Buy them from the merchants at your base and in the field; right-click a
  slot to sell it back for half its price while a shop is open. **Combine** builds an item from the materials in
  your slots for just the recipe fee.
- **⚑** calls reinforcements from a barracks for gold and KP (3 per kind, one more every 40 seconds).
- When your hero falls it rises again at your base after a few seconds. **⎋** leaves the match (you lose your DotA
  gold and must wait 2 hours).
- **Morale mode** (chosen when creating the match): each team starts at 50 morale (⚑ next to the score). Defeating
  an enemy hero (+5), tower (+10) or barracks (+15) raises your team's morale and lowers theirs by the same amount;
  each point above 50 adds 0.4 % to your team's damage, each point below takes it away.

At the end every player gets EXP, skill EXP and Medals of Honor by level band (plus a reward for the first win of the
day), then returns to the Battlefront Area. You can play again one hour later. Practice matches give no rewards.

## City war

When a battlefield opens its sign-up or starts, a card appears at the top right with the time left and a **Go**
button that walks you to Lady Justice.

Wednesdays and Saturdays 20:00–22:00 in the Battlefields of Athens, Glory City, Moonlit Land and Dark Palace. From 18:00 a guild
officer signs the guild up as attacker with **Lady Justice** in the capital; the guild that owns the city defends. During
the war, members enter from Lady Justice and appear at their side's base. Killing the other side's soldiers, guards,
golems and training masters gives points to your side, and the Guardian / Watcher sell reinforcements for points and
Soldier's Badges. Soldiers and towers fight for their side and the two sides fight each other.

The city is won at its **defensive formation**, a crystal next to the defenders' base guarded by three city walls at the
gates. Each wall still standing takes 20% off the damage the formation receives, so break the walls first. The guild
that breaks the formation becomes the defender: everyone else falls back to their base, the formation and the walls
come back at full health and a 30-minute defence starts. Whoever holds the formation when the timer runs out (60
minutes if nobody breaks it) takes the city, and its consul pays a daily salary that grows with every successful
defence.

The bar under the score shows the formation's and the walls' health; click it (or use the guild window's
*Territories* tab) to open **City battle**. The guild that holds the city upgrades the formation and each wall up to
level 10 with Soldier's Badges (10 upgrade energy each; more HP per level). During the battle it can also repair them
(every 100 energy restores 25% HP) and rebuild a broken wall (150 energy). Upgrades stay for the next battle.

## Holy Battlefield

Fridays and Sundays 20:00–21:00 (sign-up from 19:45) with **Lady Justice** in the Battlefront Area (reached from
Lady Justice in any capital). Joining uses a *Mark of Hope*; the game puts you in the **Legion of Epimetheus** (west)
or the **Legion of Prometheus** (east), whichever has fewer players. Steal the enemy crystal and bring it to your own
general; the first legion to 20 (or the one with more when time runs out) wins. Carrying a crystal makes you weaker,
and the crystal goes back to its camp if you die or leave. Build your legion's six gates with *Building Materials* at
your Resource Manager: a standing gate has two guards and lets your legion (and spectators) through; killing a guard
breaks it. The two legions fight each other (names of the other legion show in red; click them to attack). Dying costs nothing: you revive at your base after three seconds. At the end everyone gets experience and
war credits (spent with Quartermaster Val) by personal points; a scoreboard at the top shows crystals, time and gates.
