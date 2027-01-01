# War of the Great Jewels

A sub-mod for [Realms in Exile](https://steamcommunity.com/sharedfiles/filedetails/?id=2291024373) (Crusader Kings III 1.19) set in Beleriand in the First Age.

- Steam Workshop: https://steamcommunity.com/sharedfiles/filedetails/?id=3834902904
- Requires: LotR: Realms in Exile. Load this mod after it.
- Optionnal: LotR: Realms in Exile - More Crafting Icons. Load this mode before it.

## Working on the mod

This repository is the mod folder itself: `descriptor.mod` sits at the top, next to `common/`, `events/`, `history/` and the rest.

Before you publish, run the script check. It needs only Python 3:

    python3 tools/check_script.py

It reports unbalanced braces, a value split from its key (`key = =`), and localization files the game would ignore. These are the mistakes that make the game skip script without telling you. The same check runs on every pull request.

For deeper checking (unknown keywords, wrong scopes), use [ck3-tiger](https://github.com/amtep/tiger) and read the game's `error.log` after loading.

## Conventions already in use here

- Files and identifiers carry a `bel…` prefix with a number; keep new work under a prefix of its own so it never collides.
- `@values` are per file: define each one in every file that uses it.
- A `$MACRO$` inside quotes is not filled in. Pass it bare, or go through a script value.
- Map textures (`*.tga`) are stored with Git LFS.
