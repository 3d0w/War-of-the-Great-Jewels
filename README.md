# War of the Great Jewels

A sub-mod for [Realms in Exile](https://steamcommunity.com/sharedfiles/filedetails/?id=2291024373) (Crusader Kings III 1.19) set in Beleriand in the First Age.

- Steam Workshop: https://steamcommunity.com/sharedfiles/filedetails/?id=3834902904

## Load order

1. LotR: Realms in Exile (required)
2. War of the Great Jewels
3. LotR: Realms in Exile - More Crafting Icons (optional)

## Working on the mod

This repository is the mod folder itself: `descriptor.mod` sits at the top, next to `common/`, `events/`, `history/` and the rest.

### Run the checks before pushing

Run both commands from the repository root with Python 3. No packages are required.
On Windows, use PowerShell.

```powershell
py -3 -B tools/test_check_script.py -v
py -3 -B tools/check_script.py
```

On Linux or macOS, use the same commands as GitHub Actions.

```sh
python3 -B tools/test_check_script.py -v
python3 -B tools/check_script.py
```

The first command should end with `OK`. It tests the checker on temporary samples
and reads the nine body shape trait registrations from the mod. The second should
end with `0 problem(s)`. Both return a nonzero exit code on failure. Neither
command changes the mod.

The scan covers scripts in `common`, `events`, `history`, `gui`, `gfx/portraits`,
`map_data/geographical_regions` and translations in `localization`. It checks
brace order, stray apostrophes before keys, `key = =`, duplicate event IDs,
UTF-8 and localization headers, file names and language directories.
GitHub runs both commands on pull requests and pushes to `main`.

To check a single file, append its path to the second command. Duplicate event
checks only compare the selected files. Run the full scan before submitting a PR.

For deeper checking (unknown keywords, wrong scopes), use [ck3-tiger](https://github.com/amtep/tiger) and read the game's `error.log` after loading.

## Conventions already in use here

- Files and identifiers carry a `bel…` prefix with a number; keep new work under a prefix of its own so it never collides.
- `@values` are per file: define each one in every file that uses it.
- A `$MACRO$` inside quotes is not filled in. Pass it bare, or go through a script value.
- Map textures (`*.tga`) are stored with Git LFS.
