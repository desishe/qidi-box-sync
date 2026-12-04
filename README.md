English | [Русский](README.ru.md)

# QIDI Box Sync

An OrcaSlicer plugin for the QIDI Q2 with the QIDI Box. All of it is on the **Q2 QidiBox** tab of Orca.

- **Box slots** — after Orca's own filament sync it puts your filament profiles into the project, matched by the code
  of each slot.
- **My profiles** — gives your filament profiles their Box codes (`box_code: <code>` in the filament notes).
- **Filament list on the printer** — builds the list the printer screen and the Box know (the built-in QIDI list you
  choose plus your filaments) and sends it to the printer, after showing what changes.
- **Fluidd patch** — brings back to Fluidd the Box card and the slot choice at printing that QIDI removed in firmware
  01.01.03.04, and makes Moonraker give print files the right plate and thumbnails.

Nothing goes to the printer by itself: every change is shown in a window first.

**Works only with the QIDI Q2 on firmware 01.01.03.04 and OrcaSlicer 2.5.2 or newer.** The interface is in English and Russian.

> Your printer, your call: use the plugin at your own risk; the author takes no responsibility for damage caused by
> misuse. You have been warned.

## Install

The latest version, from [Releases](https://github.com/desishe/qidi-box-sync/releases/latest):

- [qidi_box_sync_any.whl](https://github.com/desishe/qidi-box-sync/releases/latest/download/qidi_box_sync_any.whl) —
  the plugin as one file, installs from Orca itself;
- [qidi_box_sync.zip](https://github.com/desishe/qidi-box-sync/releases/latest/download/qidi_box_sync.zip) — the same
  plugin as a folder, to put in by hand.

Put in only one of the two: Orca counts the folder and the .whl as two plugins.

**The .whl** — the same on Windows, macOS and Linux:

1. In OrcaSlicer open File > Plugins.
2. Open the arrow of "Install plugin", choose "Install local plugin" and pick the .whl file.
3. Orca asks for permissions: allow them. The tab **Q2 QidiBox** appears next to Prepare, Preview, Device.

A new version: install the new .whl the same way, it replaces the old one. Orca asks for the permissions again.

**The zip:**

1. In OrcaSlicer: Help > Show Configuration Folder. Unpack the folder `qidi_box_sync` into `orca_plugins` there
   (create `orca_plugins` if there is none): you get `orca_plugins/qidi_box_sync/qidi_box_sync.py`.
2. Restart OrcaSlicer, open File > Plugins and tick QIDI Box Sync.
3. Allow the permissions, as above.

A new version: unpack it over the old folder.

The configuration folder, if Orca is not at hand:

| System | Folder |
|---|---|
| Windows | `%APPDATA%\OrcaSlicer` |
| macOS | `~/Library/Application Support/OrcaSlicer` |
| Linux | `~/.config/OrcaSlicer` |
| Linux, Flatpak | `~/.var/app/com.orcaslicer.OrcaSlicer/config/OrcaSlicer` |

## Documentation

The same help as on the tab, by its sections:

- [Box slots](docs/box-slots.md)
- [My profiles](docs/my-profiles.md)
- [Filament list on the printer](docs/filament-list.md)
- [Fluidd patch](docs/fluidd-patch.md) and how it works inside: [Fluidd patch inside](docs/fluidd-patch-inside.md)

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
