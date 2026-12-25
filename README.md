# Digseum - Archipelago world

An [Archipelago](https://archipelago.gg) multiworld implementation for **Digseum** (Steam, Windows): an apworld, and a mod that
connects the game to a multiworld. The mod changes the game in memory when it starts, so the game's own files are never
edited, and it can be turned off at any time.

**Version 1.1.0.** Please report any problems as issues.
Tested with Archipelago 0.6.8 and the Windows version of the game from Steam.

## What is randomized

Buying an upgrade sends a check instead of giving you the upgrade. The upgrades come from the item pool, and once you receive
one it is permanent, even through a prestige.

**Checks** (up to 252, or 226 with the default options)

- **Shop upgrades** (47): every level of the four shop upgrades.
- **Dream tree** (90): every level of every upgrade.
- **Relics** (51): the first time you find each one.
- **Funding dig sites** (12): paying a site's unlock cost.
- **Dig site levels**: one every 5 levels at each site, up to the number you choose.

**Items**

- **Shop and dream tree upgrades**, one item per level.
- **Progressive Dig Site** (12). Each one opens the next dig site in the usual order.
- **Where Am I?** opens the Brink of Reality, for the Nightmare goal.
- **Filler:** gold, Dream Fragments, and levels for the relics you own.

Every upgrade, with its costs and effect, is listed in [UPGRADES.md](UPGRADES.md).

**Goals:** dig up the Nightmare, finish an excavation at the Astral Plane, or complete the dream tree.

## Options

| Option | What it does | Default |
|---|---|---|
| `goal` | Nightmare, Astral Plane or Dream Tree | Nightmare |
| `gold_multiplier` | Multiplies gold income, 1 to 20 | 1 |
| `dream_fragment_multiplier` | Multiplies the value of Dream Fragments, 1 to 20 | 1 |
| `site_level_checks` | Level checks per dig site, 0 to 4 | 2 |

The YAML is in `examples/Digseum.yaml`, and a player guide is in `digseum/docs/`.

## Requirements

- Archipelago 0.6.4 or newer.
- Digseum from Steam, on Windows.

This project contains no game files.

## Install

Download both files from the [Releases page](https://github.com/SeraphinEveles/Digseum-Archipelago/releases), or build them
(see below).

1. Double-click `digseum.apworld`, or put it in the `custom_worlds` folder of your Archipelago install. Restart the Launcher.
2. Extract `Digseum-Archipelago-Mod.zip` into the Digseum folder, next to `Digseum.exe`. In Steam: right-click Digseum,
   Manage, Browse local files.
3. Run `Install Archipelago.bat`. Run it again if you ever move the game.
4. Copy `examples/Digseum.yaml` to your `Players` folder, edit it, and generate a game as usual.

Don't update the apworld in the middle of a multiworld. Finish it on the version it was generated with.

## Play

1. Start Digseum from Steam.
2. Enter the server address with its port, your slot name and any password, and press **Connect**.
3. Press **Play**. Each seed and slot has its own save, and your normal save is left alone.

Press **F1** for a text console with chat, `!hint` and your hints. If the connection drops, keep playing: checks are sent when
it comes back.

Dream tree tiles light up when one of their checks is hinted: purple for priority, blue for other hints, orange for items marked
to avoid. The border still shows whether you can buy the next level.

Steam achievements are off while the mod is on. To play the normal game, run `Uninstall Archipelago.bat`.

## Build

Run `python tools/build.py`. It writes `digseum.apworld` and `Digseum-Archipelago-Mod.zip` to `dist/`, and needs only Python.
`python tools/make_upgrade_list.py` writes `UPGRADES.md` again from the data in the apworld.

- `digseum/` is the apworld. `economy.py` estimates what a player can afford, which is what the logic is based on.
- `mod/src/` is the mod. `patcher.gd` lists every change made to the game's scripts.
- `mod/godot_ap_src/` is GodotAP, changed to run on the game's Godot version. See its
  [CHANGES.md](mod/godot_ap_src/CHANGES.md).

## Changelog

See the `changelog/` folder.

## AI disclosure

This project was made with the help of AI. The Claude AI assistant by Anthropic helped analyze the game and write the world,
the mod, the documentation and the changelogs. The work was directed, tested in the game and approved by the project owner. Not
every option has been tested on every setup, so please report problems as issues.

## Credits

- [GodotAP](https://github.com/EmilyV99/GodotAP) by EmilyV99, used under the MIT license, connects the mod to Archipelago.
- Its console uses Google's Noto fonts, under the SIL Open Font License.

## License

The code and documentation in this repository are released under the [MIT License](LICENSE), except GodotAP and its fonts, which
keep their own licenses in `mod/godot_ap_src/`. The license covers only the work in this repository. It does not cover the game
or anything from it, and no game files are included: Digseum belongs to Rat Monthly.

## Notes

This is a fan project. It is not made by, affiliated with or endorsed by Rat Monthly or the Archipelago project. Archipelago is
open source; see [archipelago.gg](https://archipelago.gg).
