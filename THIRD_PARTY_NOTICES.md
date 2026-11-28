# Third-party notices

QIDI Box Sync is licensed under GPL-3.0-or-later (see `LICENSE`). It contains or ships the following parts of other
projects.

## Moonraker — `moonraker/metadata.py`, `moonraker/metadata.factory.py`

- Copyright (C) 2020 Eric Callahan <arksine.code@gmail.com>, GNU GPL v3 (https://github.com/Arksine/moonraker).
- `metadata.factory.py` is the file as QIDI ships it in the QIDI Q2 firmware 01.01.03.04
  (QIDI's Moonraker: https://github.com/QIDITECH/moonraker); the plugin puts it back on removal.
- `metadata.py` is that file modified by the QIDI Box Sync project (the changes and their dates are in its header):
  the plate number of a `.gcode.3mf` from `Metadata/slice_info.config`, thumbnails of a `.gcode`.
- Both stay under GPL-3.0-only, as Moonraker.

## Fluidd card — `fluidd/`

- Our own code (Vue 2 components built by Vite), runs inside Fluidd (GPL-3.0, https://github.com/fluidd-core/fluidd).
- `fluidd/dist/box.js` includes `normalizeComponent` from `@vitejs/plugin-vue2`:
  MIT License, Copyright (c) 2019-present, Yuxi (Evan) You and contributors.
- `fluidd/src/colors/orca.js`: colour names from OrcaSlicer 2.5.2 (`resources/web/dialog/ColorPickerDialog/palettes.js`
  and its Russian translation), AGPL-3.0 (https://github.com/OrcaSlicer/OrcaSlicer).
- Ideas (not code) from the GPL-3.0 patch by Jonathall for the QIDI Fluidd Box panel.

## Plugin — `src/qidi_box_sync/`

- The window helper of `windows.py` follows fraqtl/orca-ams-custom-profiles: MIT License, Copyright (c) 2026 fraqtl.

  > Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
  > documentation files (the "Software"), to deal in the Software without restriction, including without limitation
  > the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to
  > permit persons to whom the Software is furnished to do so, subject to the following conditions:
  >
  > The above copyright notice and this permission notice shall be included in all copies or substantial portions of
  > the Software.
  >
  > THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO
  > THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
  > AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT,
  > TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
  > SOFTWARE.

- `src/qidi_box_sync/data/filament-0.4.factory.json`: the filament list of the QIDI Q2 firmware 01.01.03.04, data of
  QIDI Tech. Not covered by this project's license.

## Tests — `tests/data/`

- `orca_parents/`: OrcaSlicer 2.5.2 system filament profiles, AGPL-3.0 (https://github.com/OrcaSlicer/OrcaSlicer).
- `fluidd/index.factory.html`: `index.html` of the Fluidd build in the QIDI Q2 firmware 01.01.03.04, GPL-3.0.
