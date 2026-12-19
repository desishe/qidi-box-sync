# Changelog

Versions: the plugin and Python use PEP 440 (`1.0.0b1`), git tags and releases — Semantic Versioning
(`v1.0.0-beta.1`); both name the same version.

## 1.0.9 — 2026-12-19

- Box slots: OrcaSlicer 2.5.4 can sync the external spool. The plugin matches its profile by code, even when
  a Box slot has the same type and colour in a full sync.
- You can choose any enabled profile compatible with your printer, even for a different material. The profile
  marked "in project" keeps your current choice. Empty Box slots are yellow and keep the profile Orca assigned.
- Fluidd patch on the Q2: renaming a `.gcode.3mf` file now keeps its thumbnail. Update the patch on the
  Q2 QidiBox tab to get the fix. The plugin restarts Moonraker once if its files change.

## 1.0.8 — 2026-12-09

- QIDI Max4 on firmware 01.01.07.02 (`Qidi X-Max 4` in Orca), not tested on a printer yet. Checked against the
  firmware package: its filament list, Fluidd and Moonraker's metadata.py are those of the Q2 01.01.03.04, its Box
  module that of the Plus 5 01.01.02.02.

## 1.0.7 — 2026-12-06

- QIDI Plus 5 on firmware 01.01.02.02 (from the work of pron82): the printer is known by its Orca profile
  (`Qidi X-Plus 5`), the firmware by its screen program; the links and the Fluidd patch work in its home folder
  `/home/qidi`. Its built-in filament list is the same as on the Q2 01.01.03.04.
- Box slots: up to four boxes, also not in a row (boxes 1 and 4).
- Box slots: "Refresh" next to "Put into the project" reads the slots alone, the other sections stay as they are.
- Fluidd patch: the print window finds the start filament in `BOX_PRINT_START` too (the start G-code of the Plus 5
  has no `PRINT_START`).

## 1.0.6 — 2026-12-05

- Variants: My profiles has a "Main" column. Profiles of one filament with one code are orange until the main one is
  marked; the others become its variants and move under it, their code "QFD03 — variant of U3PRINT ABS GeF". This
  replaces the "variant of" choice of 1.0.5. A filament left with variants only (its main profile deleted) is orange
  too, until one is marked main again.
- My profiles: "Not written yet: press Write codes" under the table while a choice differs from the profiles.
- My profiles: one code in profiles of different filaments is orange, with a hint to give one a new code.
- Box slots: a slot with one code in several profiles says what to do, with a link to the help; the hint to turn a
  profile on in Orca no longer shows for it.
- Prepare window: one "Profile" column with a list for each filament: the profile now in the project, the recommended
  one and its variants. The ticks are gone: the one marked "now" leaves a filament as it is. A variant already in the
  project stays, before the window put the main profile over it. "Found by" says "picked by hand" for another choice.
- Prepare window: a long reason wraps, the buttons are no longer cut off.
- The Prepare window no longer opens on a profile picked in the filament settings of any filament but the first.
- Profiles of the open project (Orca's copy "... nozzle(part.3mf)") are not counted: they made a slot ambiguous.
- Removing box_variant from the notes left an empty line.
- Help: the Prepare window and the variants with new screenshots.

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
