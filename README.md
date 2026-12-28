<p align="center"><img src="recursos/icone.png" width="96" alt=""></p>

# NTZ Oracle

**Free companion for Path of Exile 2.** It tells you if an item is an upgrade, what it sells for and what to do at your level, and it writes a loot filter for *your* build.

[![Downloads](https://img.shields.io/github/downloads/sorianojoao/ntz-oracle/total.svg?style=for-the-badge&label=Downloads&color=d4a94e&cacheSeconds=3600)](https://github.com/sorianojoao/ntz-oracle/releases) [![Version](https://img.shields.io/github/v/release/sorianojoao/ntz-oracle?style=for-the-badge&label=Version&color=2b2622)](https://github.com/sorianojoao/ntz-oracle/releases/latest) ![Free](https://img.shields.io/badge/Free-PolyForm%20NC-2b2622?style=for-the-badge)

[Leia em português](README.pt-BR.md) · [**Download for Windows**](https://github.com/sorianojoao/ntz-oracle/releases/latest)

| Your build, step by step | Is this item better? | Pick a build in one click |
|---|---|---|
| ![Now](recursos/agora-en.png) | ![Item](recursos/item-en.png) | ![Builds](recursos/builds-en.png) |

## What it does

- **Knows your character without typing.** Name, level, act and passives come from the game log. Attributes, spirit and resistances are read from the character screen when you press **F8**.
- **Rates items with one key.** Hover an item, press **Ctrl+D**, and a window next to your inventory says swap, keep or can't equip yet, and why.
- **Shows prices.** Currency, runes, essences and uniques: average of poe.ninja and poe2scout. Rares and jewels: an instant estimate, worked out on your computer, with the range similar items are listed at and what drives the price.
- **Writes your loot filter.** Colour means value, purple means your build. Gear for other builds and cheap uniques stay hidden. You choose light, normal, strict, maps (Very Strict) or uber (Uber Strict).
- **Warns when a swap costs you resistance.** It shows from how much to how much, even if the rest of the item is better.
- **Searches similar items without leaving the game.** One click opens the official trade page in a window over the game, with the search already filled in. Oracle reads nothing from it.
- **Works out how a swap changes your damage and effective life**, using the Path of Building calculation engine.
- **Shows the tier of each modifier** and how many prefixes and suffixes still fit. For attack weapons, it compares damage per second.
- **Reminds you of the permanent campaign bonuses** in all six acts. Passive points are ticked from the game log; the others take one click.
- **Warns when an area does not fit your level** and when a waystone is dangerous for your level and resistances.
- **Looks up prices by name**, without having the item.
- **Helps you sell and search.** It copies a price for the note of unique items and a ready search for vendors or your stash. You do the listing.
- **Follows a build.** One click for PoE Vault guides, or export a `.build` file from any site: it is picked up from Downloads.
- **Level by level.** Next passive, gems you can use now, what to fix in your gear.

Reads items in 9 game languages. The window is in English and Portuguese.

## Shortcuts

They only work with the game in front, in the style of Exiled Exchange 2. If both are open, the one started first keeps the key.

| Key | What it does |
|---|---|
| Ctrl+D | Checks the item under your mouse. Hold Ctrl to keep the window open |
| Ctrl+Alt+D | Checks it and pins the window |
| Shift+Space | Opens and closes the panel |
| F5 | Goes to your hideout |
| F6 | Asks the game how many monsters are left in the map |
| F7 | Reloads the item filter |
| F8 | Reads your character, with the **C** screen open |

## Install

1. Download `NTZ-Oracle-…-instalador.exe` from the [latest release](https://github.com/sorianojoao/ntz-oracle/releases/latest).
2. Open it, accept the terms and finish. It does not ask for administrator rights and needs no Python. Prefer no installer? Get the `.zip`, extract it all and open **NTZ Oracle.exe**.
3. Set the game to **Windowed Fullscreen**.
4. It closes with the game. To have it ready every time, turn on **Start with Windows** in the installer or in the **More** tab: it stays hidden until the game opens.
5. In game, open the character screen (**C**) and press **F8**.
6. Pick your build in the panel. The small **NTZ** tab on the left edge of the game opens it.
7. In Options > Game > Item Filter, choose **NTZ Oracle**. When the filter changes, press **F7** in game.
8. Optional: click **Add my gear** and press Ctrl+D (or Ctrl+C) on each piece you wear, so it can compare.

Windows may show "Windows protected your PC", because the program has no paid signature. Check the file first (below), then *More info > Run anyway*.

**Check your download.** The installer is built by GitHub from this code, not by hand:

```
gh attestation verify NTZ-Oracle-v1.0.1-instalador.exe --repo sorianojoao/ntz-oracle
```

Or compare its SHA-256 with the one in the release notes.

## What it reads, and what it never does

| Reads | When |
|---|---|
| Character screen (one picture, deleted right after) | Each time you press F8 or the button |
| The item text you copied | Each Ctrl+D or Ctrl+C with the game in front |
| `Client.txt`, the log the game writes | While it is open |
| `*.build` files in Downloads | When a new one shows up |

- It only presses keys when **you** press a shortcut, one action per press: copy the item under your mouse or send one chat command. Nothing runs on its own, and it never clicks or plays for you.
- It never reads game memory and never changes game files.
- Your character data stays on your computer, in `%LOCALAPPDATA%\NTZ Oracle`.
- Internet is used for prices (poe.ninja, poe2scout, StashSage), the base filter (GitHub), the guide you click (PoE Vault) and to check for and download new versions (GitHub).
- The installed program updates itself: it downloads the official installer, checks its SHA-256 against the one GitHub reports and installs it only while the game is closed. Turn it off in the **More** tab. The zip only tells you there is a new version.

It was written to follow GGG's [third-party policy](https://www.pathofexile.com/developer/docs). GGG does not approve or endorse tools, so using any of them is your own choice.

## Good to know

- Damage comes from the [Path of Building (PoE2)](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2) engine and needs a build file and your passives marked. It assumes the gems of the build at the highest level you can use and adds them all up: use the percentage to compare, not as exact DPS. Without it you get the score, which is an **estimate**.
- To run from source with damage: `python ferramentas/pegar_motor.py` (needs git, about 40 MB).
- Prices are averages, not a promise.
- Reading the character screen was tested at 1080p. For 1440p and 4K it was checked with scaled images only. At 720p, resistances may need to be filled in by hand.
- To change the key, close the program and edit `"atalhos"`, for example `{"item": "Ctrl+E", "refugio": "F9"}` (names: `item`, `item_fixo`, `painel`, `refugio`, `restam`, `filtro`, `personagem`), in `%LOCALAPPDATA%\NTZ Oracle\personagem.json`.
- To uninstall, use Windows Settings > Apps. It asks if you also want to delete your character data. If you used the zip, delete the program folder and `%LOCALAPPDATA%\NTZ Oracle`.

Problem or idea? [Open an issue](https://github.com/sorianojoao/ntz-oracle/issues).

## Run from source

Python 3.11 on Windows, no packages needed: `python ntz_oracle.pyw`. Tests: `python -X utf8 testes/teste_oracle.py`. See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

Copyright © 2026 João Pedro de Carvalho Soriano. **Free, and selling it is forbidden.** Licensed under [PolyForm Noncommercial 1.0.0](LICENSE): you may use, study, change and share it for noncommercial purposes, keeping the [credit](NOTICE.md) and the license. Paid for it? Ask for your money back and [tell me](https://github.com/sorianojoao/ntz-oracle/issues).

Uses data from [NeverSink's filter](https://github.com/NeverSinkDev/NeverSink-Filter-for-PoE2), [Exiled Exchange 2](https://github.com/Kvan7/Exiled-Exchange-2) and [RePoE](https://github.com/repoe-fork/poe2) and calculates damage with [Path of Building (PoE2)](https://github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2), and estimates rare item prices with the models from [StashSage](https://github.com/rheinze08/StashSage), all MIT, see [licencas](licencas). The sample build follows the [guide by Lollash and GhazzyTV](https://www.poe-vault.com/poe2/witch/infernalist/minion-leveling-build). Game names and text belong to Grinding Gear Games.

This product isn't affiliated with or endorsed by Grinding Gear Games in any way.
