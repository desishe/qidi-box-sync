# Changelog

Versions: the plugin and Python use PEP 440 (`1.0.0b1`), git tags and releases — Semantic Versioning
(`v1.0.0-beta.1`); both name the same version.

## 1.0.5 — 2026-12-04

- Variants: a second profile of a filament with settings of its own (a stronger fan for small parts) and the code of
  the main profile. In My profiles choose "variant of" the main profile for it: the notes get `box_variant: yes`.
  The printer list stays one record, Box slots get the main profile, the variant is picked in the project by hand.
  Before, two profiles with one code left the slot without a profile ("ambiguous").
- Permissions: the plugin asks Orca for the network to the printer of its settings at load, the whole address in one
  prompt. Asked on each request, Orca granted one path at a time, a prompt for each file and action, and the first try
  of each failed with "audit permission required".

## 1.0.4 — 2026-12-04

- Filament list: with Generic PLA ticked off on the tab and the list sent, the tab stopped with "The file behind
  .qidi_filaments is not a filament list: Generic PLA" and could not even restore the factory list. Any built-in
  filament may be left out now: the plugin only wants codes in every record and QIDI PLA Rapido, which it always
  keeps.

## 1.0.3 — 2026-12-04

- Help: the Vendor field of a filament profile is required, without it the filament does not go to the printer (the
  help only implied it).
- Help: a screenshot of the profile name and the Vendor field in Orca, under the naming rules.

## 1.0.2 — 2026-12-04

- The Russian translation is a text file next to the plugin (`locale/ru.json`): Orca Cloud's check could not read the
  compiled `.mo` of 1.0.1 and marked the plugin medium risk.

## 1.0.1 — 2026-12-04

The plugin is on Orca Cloud: subscribe to it in OrcaSlicer, File > Plugins (on Windows and Linux the menu ≡ next to
File), Browse plugins. Each GitHub release now goes to Orca Cloud by itself.

- The Russian translation comes as a file next to the plugin (`locale/`), not encoded inside its code.
- Install: Plugins is under the menu ≡ next to File on Windows and Linux, File > Plugins only on macOS (README and
  INSTALL.txt said File > Plugins everywhere).

## 1.0.0 — 2026-12-04

The first release, on GitHub Releases: the plugin as one file (`qidi_box_sync_any.whl`, installed from Orca itself on
Windows, macOS and Linux) and as a folder (`qidi_box_sync.zip`).

- Filament list: a profile with a temperature for each nozzle variant no longer stops the build ("could not convert
  string to float").
- Filament list: a renamed profile keeps its code, the printer gets the new name, as the help says.
- Filament list: when the codes do not add up, the reason names the profile and says what to do.
- macOS: the plugin waits until Orca closes its window before going on (Orca crashed when a profile was put into the
  Box).
- Fluidd patch: only box.js goes to the printer.
- The plugin finds the Orca data folder from a wheel and from Orca Cloud too.
- Docs: help by the tab sections, the Fluidd patch inside, Russian version, install on Windows, macOS and Linux.

## 1.0.0-beta.1 (1.0.0b1) — given out as a zip, no release

The first public beta. Before it the plugin was developed inside the author's QIDI Q2 project as 0.8.0.

- A zip to install by hand (`pack.py`): the folder for `orca_plugins/`, the license, `INSTALL.txt`.

- Tab **Q2 QidiBox**: Box slots, My profiles, Filament list on the printer, Fluidd patch, Help.
- Box slots: profiles matched by the profile code (`box_code` in the notes), the material code or the material type;
  put into the project after Orca's filament sync or by the button.
- My profiles: Box codes for your profiles, the name of a profile is checked ("Vendor Filament").
- Filament list on the printer: built from the built-in QIDI list (by vendor) and your filaments (by vendor), sent to
  the printer after a window with the changes; codes set for any slot always stay; the factory list can be restored.
- Fluidd patch: the Box card and the print window for Fluidd, metadata.py for Moonraker (put through a temporary
  Klipper shell command: Moonraker refuses its own folder); install and remove.
- Connecting to the printer once (links in the config folder, one Klipper restart).
- Only the QIDI Q2 on firmware 01.01.03.04; the printer features are off with the reason otherwise.
