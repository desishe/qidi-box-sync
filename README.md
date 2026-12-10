English | [Русский](README.ru.md)

# QIDI Box Sync

An OrcaSlicer plugin for QIDI printers with the QIDI Box. Open the **Q2 QidiBox** tab for Box controls.

| Printer     | Firmware    | Printer profile in Orca                           |
|-------------|-------------|---------------------------------------------------|
| QIDI Q2     | 01.01.03.04 | `Qidi Q2`                                         |
| QIDI Plus 5 | 01.01.02.02 | `Qidi X-Plus 5`                                   |
| QIDI Max4   | 01.01.07.02 | `Qidi X-Max 4` (not tested on a live printer yet) |

Other firmware versions are not supported: the plugin says so and does nothing on the printer. OrcaSlicer 2.5.2 or
newer.

- **Box slots** — after Orca's own filament sync it puts your filament profiles into the project, matched by the code
  of each slot.
- **My profiles** — gives your filament profiles their Box codes (`box_code: <code>` in the filament notes).
- **Filament list on the printer** — builds the list the printer screen and the Box know (the built-in QIDI list you
  choose plus your filaments) and sends it to the printer, after showing what changes.
- **Fluidd patch** — brings back the Box card and the slot choice at printing, and makes Moonraker give print files
  the right plate and thumbnails.

Nothing goes to the printer by itself: every change is shown in a window first.

The interface is in English and Russian.

Compatibility with the QIDI Plus 5 was contributed by [Alexander Pron (pron82)](https://github.com/pron82).

> Your printer, your call: use the plugin at your own risk; the author takes no responsibility for damage caused by
> misuse. You have been warned.

## Install

The same on Windows, macOS and Linux:

1. Download [qidi_box_sync_any.whl](https://github.com/desishe/qidi-box-sync/releases/latest/download/qidi_box_sync_any.whl),
   the latest version ([all releases](https://github.com/desishe/qidi-box-sync/releases)).
2. In OrcaSlicer open Plugins: the menu ≡ next to File (on macOS File > Plugins). There the arrow of "Install plugin"
   > "Install local plugin", then the button itself, pick the file.
3. Allow the permissions Orca asks for. The tab **Q2 QidiBox** appears next to Prepare, Preview, Device.

A newer .whl installs the same way and replaces the old one. To put the plugin in by hand there is
[qidi_box_sync.zip](https://github.com/desishe/qidi-box-sync/releases/latest/download/qidi_box_sync.zip) with
INSTALL.txt inside. Put in either the .whl or the zip, not both: Orca counts them as two plugins.

## Documentation

The same help as on the tab, by its sections:

- [Box slots](docs/box-slots.md)
- [My profiles](docs/my-profiles.md)
- [Filament list on the printer](docs/filament-list.md)
- [Fluidd patch](docs/fluidd-patch.md) and how it works inside: [Fluidd patch inside](docs/fluidd-patch-inside.md)

## Box slots for Upload and Print

In an advanced process preset, select **QIDI Box print slots** under **Slicing Pipeline Plugin**. In Orca's Plugins
dialog, run **Confirm QIDI Box print slots**, choose a loaded slot for each filament used on the plate and review the
commands. Export or use **Upload and Print** as usual. The assignments go into both plain G-code and the G-code
inside a .gcode.3mf. Check the slots before reusing an exported file after moving spools.
If the start G-code already assigns a different slot to the same tool, Orca stops the export and shows the conflict.

## Screenshots

Box slots: the plugin picks your profiles by the code of each slot and shows what changes; red rows have no profile.

![Box filaments → Prepare](src/qidi_box_sync/data/help_sync_plan.webp)

The Box card in Fluidd: filament and colour of a slot, slot buttons — load, unload, eject, re-read the tag.

![The Box card in Fluidd](src/qidi_box_sync/data/help_fluidd_card.webp)

Printing from Fluidd: which filament of the file comes from which slot; the slots are picked by themselves.

![Printing from Fluidd](src/qidi_box_sync/data/help_fluidd_print.webp)

## Layout

```
src/qidi_box_sync/   the plugin: modules, data/, locale/ (Russian translation, .po)
tests/               unittest without Orca (a fake orca module), tests/data/
fluidd/              the Fluidd card: Vue 2 + Vite project, dist/box.js goes to the printer
moonraker/           metadata.py for Moonraker: ours and the factory one
build.py             joins the modules into one plugin file for Orca (dist/), compiles the translation
install.py           runs the tests, builds and copies the plugin into Orca
```

## Development

Python through [uv](https://docs.astral.sh/uv/), style and lint — ruff:

```
uv sync
uv run ruff check . && uv run ruff format --check .
uv run python -B -m unittest discover -s tests -t tests
uv run python install.py      # into %APPDATA%\OrcaSlicer\orca_plugins\qidi_box_sync\
```

Then in Orca: Plugins → QIDI Box Sync → Reload (no restart needed).

The Fluidd card (needs Node.js only when you change it):

```
cd fluidd
npm install
npm run build                 # fluidd/dist/box.js, kept in the repository
```

Translations: English strings in the code, Russian in `src/qidi_box_sync/locale/ru/LC_MESSAGES/qidi_box_sync.po`;
the build fails when a string has no translation.

## License

GPL-3.0-or-later, see `LICENSE`. Parts of other projects and their licenses — `THIRD_PARTY_NOTICES.md`.
