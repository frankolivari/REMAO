# Contributing

[← README](README.md) · [Development](docs/DEVELOPMENT.md)

Thanks for helping preserve Myth Angels Online.

1. **Never commit client content.** No sprites, maps, sounds, XML tables, decompiled scripts or databases built
   from them. `.gitignore` covers the usual paths; check `git status` before every commit.
2. **Ground every value in the client.** Cite the table, script or address you took it from in a comment. If the
   client has no answer, add an `(h)` rule to `REGLAS` rather than a hard-coded number.
3. **Code comments in Spanish, player-facing text in English**, documentation in English.
4. **Add or update the test** for the system you touch (`game/tests/prueba_<system>.py`) and run it before
   opening a pull request.
5. Keep pull requests focused: one system or one fix at a time, with a screenshot for UI changes.
