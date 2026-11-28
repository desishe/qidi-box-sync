# Changelog

Versions: the plugin and Python use PEP 440 (`1.0.0b1`), git tags and releases — Semantic Versioning
(`v1.0.0-beta.1`); both name the same version.

## 1.0.0-beta.1 (1.0.0b1) — not released

The first public beta. Before it the plugin was developed inside the author's QIDI Q2 project as 0.8.0.

- A zip to install by hand (`pack.py`): the folder for `orca_plugins/`, the license, `INSTALL.txt`.

- Tab **Q2 QidiBox**: Box slots, My profiles, Filament list on the printer, Fluidd patch, How to use.
- Box slots: profiles matched by the profile code (`box_code` in the notes), the material code or the material type;
  put into the project after Orca's filament sync or by the button.
- My profiles: Box codes for your profiles, the name of a profile is checked ("Vendor Filament").
- Filament list on the printer: built from the built-in QIDI list (by vendor) and your filaments (by vendor), sent to
  the printer after a window with the changes; codes set for any slot always stay; the factory list can be restored.
- Fluidd patch: the Box card and the print window for Fluidd, metadata.py for Moonraker (put through a temporary
  Klipper shell command: Moonraker refuses its own folder); install and remove.
- Connecting to the printer once (links in the config folder, one Klipper restart).
- Only the QIDI Q2 on firmware 01.01.03.04; the printer features are off with the reason otherwise.
