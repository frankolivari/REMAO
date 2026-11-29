# REMAO's own world: Starfall Vale

[← README](../README.md) · [Setup](SETUP.md) · [Assets](ASSETS.md) · [Architecture](ARCHITECTURE.md)

REMAO runs without anything from the original game. Out of the box it serves **Starfall Vale**, a small world
written, drawn and composed for REMAO: every map, character, monster, item, quest, icon, effect, tune and sound
in it was made by code in this repository. The Myth Angels Online content is an optional, local pack that you
can add on your own machine (see [SETUP.md](SETUP.md#the-myth-angels-online-pack-optional)).

![Brightwater](img/own_world_town.jpg)

![Whisperwood](img/own_world_forest.jpg)

## Choosing the world

| `REMAO_MUNDO` | What is served |
|---|---|
| `auto` (default) | The Myth Angels Online pack when its client (or `resources/`) **and** `game/content/content.db` exist on this machine; otherwise Starfall Vale. |
| `propio` | Starfall Vale, always. |
| `mao` | The Myth Angels Online pack. |

The two worlds keep separate player data: Starfall Vale stores accounts and characters in `game/data_mundo/`
(override with `MAO_DATOS`).

## What is in it

- **Brightwater**, a frontier town around an old spring: Elder Maren, Captain Rook, Tilda's potion stall, Borin's
  forge, Sage Ilsa's skill books and Pip, who looks after every stray animal.
- **Whisperwood** (levels 1–8): Moss Slimes, Puffcaps, Thornlings, Bramble Boars, Glimmer Moths, Hollow Wolves and
  the Ancient Stump. Scout Lyra camps in a clearing in the middle.
- **Ember Steppe** (levels 7–13): Cinder Lizards, Dust Imps, Rock Crabs, Ember Hounds, Steppe Harpies and Magma Golems
  around the lava cracks. Foreman Doran's miners camp by the road.
- **Sunken Crypt** (levels 12–17): Bone Rats, Crypt Wisps, Grave Knights, Lantern Ghouls and, in the northern throne
  room, **The Hollow King**.
- **Six classes** (Warrior, Hunter, Mage, Priest, Spellsword, Fighter), each with three active skills (five levels
  each, the second and third learned from Sage Ilsa's books), two passives and its own armour set and weapons.
- **81 items**, **11 quests** with branching dialogues (the rewards of *Wolves at the Edge* and *The Golem's Heart*
  depend on your class), five NPC shops and a pet, the **Mosskit**, hatched from the egg Pip gives you.
- **25 achievements** (levels, story quests, hunting, rare drops, the pet...) with stat bonuses and titles, and
  **12 emotes** with their own little voices.

## How it is built

```
game/mundo/
  datos/*.json        the world, written by hand: classes, skills, items, monsters, NPCs and dialogues, quests,
                      maps (spawn zones, portals, points), the pet, achievements, the rules (start map, starting
                      kit, emote bar...)
  construir.py        turns datos/ into mundo.db (same tables as the MAO content database); the server runs it
                      by itself when mundo.db is missing or older than datos/
  esquema.sql         the tables
  arte/               the finished art and sound (committed): sprites, ground brushes, map objects, icons,
                      effects, cursors, damage digits, maps (ground, walkability, objects, minimap), music, sounds
game/server/propio.py the asset provider of the own world (same functions as the MAO one, standard library only)
tools/arte3d/         a small numpy 3D renderer (z-buffer of analytic ellipsoids, capsules and triangles, toon bands,
                      outlines) and the characters, poses, monsters, NPCs, icons and effects drawn with it
tools/mundo/          ground textures and transition masks, map objects, the four map layouts
tools/sonido/         the synthesiser for the music and the sound effects (Ogg Vorbis through ffmpeg)
```

The server only needs the Python standard library. The tools in `tools/arte3d`, `tools/mundo` and `tools/sonido`
need `numpy`, `Pillow`, `scipy` and `ffmpeg`, but only to *redraw* the art: the results are committed.

### Redrawing the art

```bash
python3 tools/arte3d/exportar_personajes.py   # paper-doll layers: bodies, hair, armour, boots, hats, weapons, shields
python3 tools/arte3d/monstruos.py             # monsters, the pet and the NPCs
python3 tools/mundo/pinceles.py               # ground textures and transition masks
python3 tools/mundo/objetos.py                # trees, rocks, houses, the fountain, the crypt...
python3 tools/mundo/mapas.py                  # the four maps (checks that NPCs, spawns and exits are reachable)
python3 tools/arte3d/iconos.py                # item and skill icons
python3 tools/arte3d/efectos.py               # spell effects, cursors, damage digits
python3 tools/arte3d/emotes.py                # emotes and the status marks over heads
python3 tools/arte3d/medallas.py              # achievement medals
python3 tools/sonido/sintetizar.py            # music and sounds
```

`tools/arte3d/vista_previa.py` stacks paper-doll layers the way the browser does (to check a set in every
direction and action) and `tools/mundo/vista_mapa.py` renders a whole map.

### The paper doll

Characters are layered like the original game: body, hair, armour, boots, hat, weapon and shield are separate
sprites drawn in an order that depends on the action and direction (`arte/chardef.xml`). Each layer is rendered in
the same 3D scene as the body, with the same pose and camera, and keeps only the pixels that are visible in front
of the body, so the layers stack cleanly in the browser. Hair is painted almost white and tinted by the server for
the colour the player chose; a hat swaps the hairstyle for a flattened variant (sprite + 100).

### Editing the world

Change the JSON files in `game/mundo/datos/` and restart the server: `mundo.db` is rebuilt automatically. Dialogue
nodes use a small vocabulary (`paso`, `hecha`, `curso`, `tiene`, `nivel`, `clase` conditions; `mision`, `premio`,
`dar`, `quitar`, `exp`, `oro`, `tienda`, `viajar`, `renacer`, `logro` actions) documented at the top of `npcs.json`.
Achievements (`logros.json`) are either measured by the server (level, kills, loot, items used, gold, skills
learned, sitting, other achievements) or granted by a dialogue with the `logro` action. If you move NPCs, spawn
zones or exits, run `python3 tools/mundo/mapas.py` again so the map keeps them clear.

### Tests

```bash
python3 game/tests/prueba_mundo_propio.py
```

Starts a server with `REMAO_MUNDO=propio` and plays through the first quests, a fight, the shops, a potion, a skill
book, the pet egg, the class-dependent reward, an exit portal, the crypt, achievements and emotes.

## Rules and hypotheses

Starfall Vale uses the same game engine as the MAO pack. Its numbers (`game/mundo/datos/mundo.json`, the `reglas`
block) override the engine defaults the same way `data/reglas.json` does, and everything is editable in the CMS.
