# CMS

[← README](../README.md) · [Systems](SYSTEMS.md) · [Website](WEBSITE.md) · [Architecture](ARCHITECTURE.md)

The content management system lives at **`/cms`** on the game server (for example `http://127.0.0.1:8095/cms`). It lets a
Game Master change every aspect of the game without touching code, and the game picks up each change immediately.

![The CMS overview](img/cms.png)

## Access

The CMS needs an account with Game Master rights. Create the account (in the game or on the website's *Account* page), then:

```bash
python3 game/server/cms.py gm <account>
```

In `--debug` mode every account is treated as a GM, which is convenient on a local machine and **must not be used on a
public server**. The CMS and the website share the same sign-in; the token is kept in the browser (`localStorage`).

## Sections

| Section | What you can do |
|---|---|
| **Overview** | Players online, accounts, characters, content edits, uptime |
| **Online & announce** | See who is playing and where; send a broadcast banner to everyone; disconnect a player |
| **Battlefields** | The Holy Battlefield and the three city wars: their schedule and current phase; open sign-up, start or end a battle by hand for the minutes you choose (then the schedule takes over again); set which guild holds each city |
| **Accounts & characters** | Search accounts and characters; add or remove Angel Gold and bonus points; grant or remove GM; edit a character's level, experience, silver, attribute points and position; give any item (searchable by name, with icons) |
| **Game content** | Browse, search, edit, create and delete rows in **every table** of the content database: items, monsters, NPCs, maps, quests, the Item Mall, NPC shops, drop tables, skills and spells, texts, pets, recipes, achievements… JSON columns get a formatted editor with validation |
| **Translation** | Every player-facing text (items, skills, dialogs and messages, system strings, window texts, map, quest, monster and NPC names): the client's original, what players see after REMAO's cleanup and glossary, and your own correction, which replaces it in game right away. Search by text or id, list only the corrected ones |
| **Rules** | Every value the server uses where the original client has no data (`(h)` hypotheses in the code: rates, prices, limits, the extra Item Mall entries, the broadcaster items…), with the note from the source and the default. `al2tw_activo` turns the AL2 TW content layer on or off ([DEVELOPMENT.md](DEVELOPMENT.md#the-al2-tw-layer)) |
| **News** | Write, preview (Markdown), publish or keep as draft the posts shown on the website |
| **Server log** | The last lines of the server log |
| **Audit trail** | Who changed what and when |

## Where changes are stored

| Change | Stored in | Notes |
|---|---|---|
| Content rows | `game/data/cms.db` (table `cambios`) **and** applied to `game/content/content.db` | Every edit is journaled. On start the server re-applies the journal, so edits survive re-importing the client data |
| Text corrections | `game/data/cms.db` (table `traducciones`) | On top of the curated layer in `game/content/traducciones.json` (part of the local MAO pack, not in the repository) |
| Rules | `game/data/reglas.json` | Only the rules you changed; the rest keep their defaults from `content.py` |
| News, audit | `game/data/cms.db` | |
| Accounts, characters, AG | `game/data/saves.db` | Online characters are edited live, offline ones in the database |

Nothing in `game/data/` is committed (see [ASSETS.md](ASSETS.md)).

## API

The CMS is a static page (`game/web/cms/`) over a JSON API served by `game/server/rutas_web.py` and implemented in
`game/server/cms.py`. Every `/api/cms/*` route needs `Authorization: Bearer <token>` from a GM account
(`POST /api/auth/entrar`). The full route list is at the top of `rutas_web.py`.
