# REMAO

**A faithful, modernised web recreation of Myth Angels Online** (*天使之戀2 Online* / Angels Love Online 2,
client 7.7.8.4), playable in the browser.

REMAO reverse-engineers the original client — its data tables, map files, sprite formats, Lua UI scripts and
network protocol — and rebuilds the game as a Python server plus a browser client. The goal is a copy that
behaves like the original wherever the original's data says how, and that is clearly better where it does not:
a modern interface, smooth rendering, sensible controls and tooling around it (website and CMS).

> **No IGG / MAO content is part of this repository.** Out of the box REMAO serves its own small world,
> **Starfall Vale**, whose maps, characters, monsters, items, quests, art, music and sounds were all made for REMAO
> (see [docs/OWN_WORLD.md](docs/OWN_WORLD.md)). The Myth Angels Online content is an optional local pack: its
> graphics, sounds and data are read from a copy of the original client that you own and never leave your machine
> (see [docs/ASSETS.md](docs/ASSETS.md)).

![Starfall Vale](docs/img/own_world_town.jpg)

---

## Quick start

```bash
# Python 3.10+ (no third-party packages needed for the game server)
./run_game.sh
```

Website at http://127.0.0.1:8095/, the game at `/play`, the CMS at `/cms`. With nothing else installed this runs
Starfall Vale.

### Optional: the Myth Angels Online pack

If you own the original client, REMAO can serve the original game instead:

```bash
# build the resource store from your client once (repeat until it prints LISTO / done; it resumes)
python3 tools/export_resources.py exportar --cliente-mao /path/to/MAO
./run_game.sh            # REMAO_MUNDO=auto picks the MAO pack when it is present
```

Full instructions, options and troubleshooting: **[docs/SETUP.md](docs/SETUP.md)**.

## What is in the game (with the Myth Angels Online pack)

- The whole world of the original: 393 maps with their objects, collisions, NPCs, monster generators, portals,
  map events and scripted dialogues; 152 instances (stages) with their own copies, timers, scores and rewards.
- All six starting classes and the advanced classes, every active skill (6,131 skill levels audited), passives,
  mysteries (secrets), SP lamps, BP, transformations, summons and the original skill effects (`magic.so`).
- Items, equipment, fashion, mounts and robots, enhancement (+N), gems, green attributes, sets, durability,
  decomposition and fusion, crafting, gathering, banking, trading, personal stalls.
- Pets (formations, evolution, fusion, rebirth, breeding), guilds, parties, friends, mail, marriage, achievements,
  the boss manual, star cores, the Cherubian Academy, the Angel Baby helper and the Item Mall.
- A modern interface (themes, movable HUD, auto-tracking to NPCs, world map, rebindable keys, HD-2D filter, a searchable
  Item Mall showing what every lucky bag contains) with the original windows still available as a *Classic* mode.
- A public [website](docs/WEBSITE.md) (news, rankings, game database, accounts) and a [CMS](docs/CMS.md) to edit every
  table and rule of the game, manage players and post news.

The detailed, system-by-system status lives in **[docs/SYSTEMS.md](docs/SYSTEMS.md)**.

## Documentation

| Document | What it covers |
|---|---|
| [docs/SETUP.md](docs/SETUP.md) | Installing, building the resource store, running, configuration, troubleshooting |
| [docs/OWN_WORLD.md](docs/OWN_WORLD.md) | Starfall Vale, REMAO's own world: content, how its art and sound are made, editing it |
| [docs/ASSETS.md](docs/ASSETS.md) | How the original client is converted once into `resources/` and why nothing of it is committed |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Server, web client, content database, rendering pipeline, network messages |
| [docs/GAMEPLAY.md](docs/GAMEPLAY.md) | Controls, keybinding presets, interface, GM / debug commands |
| [docs/SYSTEMS.md](docs/SYSTEMS.md) | Every game system: what is implemented, what comes from data, what is a hypothesis |
| [docs/CMS.md](docs/CMS.md) | The content management system: editing every aspect of the game |
| [docs/WEBSITE.md](docs/WEBSITE.md) | The public website: accounts, news, rankings, game database |
| [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) | Repository layout, conventions, tests, how to add a system |
| [docs/REVERSE_ENGINEERING.md](docs/REVERSE_ENGINEERING.md) | Client formats and protocol notes |
| [docs/ROADMAP.md](docs/ROADMAP.md) | What is being worked on and what is next |
| [docs/research/ALO2_SYSTEMS.md](docs/research/ALO2_SYSTEMS.md) | Research: the official Angels Love Online 2 systems, compared with REMAO |
| [docs/research/AL2_TW_CLIENT.md](docs/research/AL2_TW_CLIENT.md) | Research: the Taiwanese 8.1.2.1 client compared with MAO, and how to import its content |
| [CONTRIBUTING.md](CONTRIBUTING.md) | How to contribute |

## Project status

REMAO is playable end to end: create an account and a character, level up, run instances, trade, join a guild.
Where the original client does not contain a rule (combat formulas, server-side scripts that were never shipped),
REMAO uses an explicit, configurable hypothesis — marked `(h)` in the code and editable in the CMS — instead of
guessing silently. See [docs/SYSTEMS.md](docs/SYSTEMS.md#hypotheses).

## Legal

Myth Angels Online, Angels Online and all related names, graphics, sounds and data are property of their
respective owners (IGG and licensors). REMAO is a non-commercial preservation and research project. It ships no
original assets and requires a legally obtained copy of the original client to run.
