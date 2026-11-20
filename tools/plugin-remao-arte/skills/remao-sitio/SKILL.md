---
name: remao-sitio
description: Works on the REMAO website (game/web/site in the REMAO repo, the Myth Angels Online web remake) - its rules, files, art pipeline, verification and how to commit on the user's Mac. Use when editing the REMAO website, its art, its pages (home, news, rankings, database, account) or its CMS look.
---

# The REMAO website

## Rules

- Original art only. Game assets from the client are not published on the website unless the user says otherwise;
  in-game sprites or icons may only be shown when served live by the game server from the local client (never
  committed), and only if the user approved it.
- Code and comments in Spanish; player-facing text and docs in English.
- Servers bind to 127.0.0.1. Do not run externally downloaded code.
- Commit locally on the Mac only, never push. Author `-c user.name=REMAO -c user.email=remao@localhost`, and end the
  message with the session's Co-Authored-By and Claude-Session lines.

## Files

- `game/web/site/*.html`, `site.css`, `site.js` (header, footer, theme, parallax, session, Markdown), `portada.js` (home).
- `game/web/site/arte/` - drawing sources (`pintura.js` helper, `personajes.js`, scenes); `game/web/site/img/` - the
  rendered WebP files the pages use.
- Data APIs: `/api/site/estado`, `/api/site/eventos`, `/api/site/ranking?tipo=`, `/api/site/noticias`, `/api/cuenta`.
- The CMS (`game/web/cms`) reuses `site.css` tokens: keep the alias tokens it needs (`--acento`, `--sol-texto`).

## Verify

- Dev server: `MAO_CLIENTE=... python3 game/server/main.py --debug` (port 8095), or a static `python3 -m http.server`
  on `game/web` for art-only work.
- Google Fonts do not load in the sandbox: inject the fonts from `@fontsource` npm packages as data URLs when taking
  screenshots, or the review is done with fallback fonts.
- Screenshot desktop and phone, light and dark; check horizontal overflow; run `game/tests/prueba_extras.py`.
- Update `docs/WEBSITE.md` (and its screenshot `docs/img/website.png`) when the site changes.

## Sync to the Mac

Tar the changed files into `/mnt/user-data/outputs`, copy with `device_commit_files` to the repo root on the Mac, extract
with `device_bash`, `git add` only the intended paths, commit with the rules above.
