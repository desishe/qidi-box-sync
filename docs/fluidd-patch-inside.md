English | [Русский](ru/fluidd-patch-inside.md)

# Fluidd patch inside

What the [Fluidd patch](fluidd-patch.md) changes on the printer and what it does in Fluidd. QIDI Q2 on firmware 01.01.03.04,
QIDI Plus 5 on 01.01.02.02, QIDI Max4 on 01.01.07.02: their Fluidd and metadata.py are the same.

## What changes on the printer

Moonraker writes only inside its own folders, so the plugin first opens the folders it needs with links from
`~/printer_data/config/` (the **Connect** button):

| Link                                | Points to                                       | For                    |
|-------------------------------------|-------------------------------------------------|------------------------|
| `printer_data/config/.qidi_fluidd`  | `~/fluidd`, the web folder nginx serves          | the Box card           |
| `printer_data/config/.qidi_filaments` | `~/QIDI_Client/resource/filament_config`      | the filament list      |

Moonraker makes no links, so the plugin puts a temporary Klipper file
`printer_data/config/klipper-macros-qd/qidi_box_sync.cfg` with shell commands (`ln -sn ...`), restarts Klipper and
deletes the file. If Klipper does not start with the file, the plugin deletes it and restarts Klipper.

**Install** then writes:

- **Fluidd** — the file `~/fluidd/qidi_box_sync/box.js` (built from `fluidd/`, Vue 2 + Vite) and one line in
  `~/fluidd/index.html`, right after the script of the Fluidd build:

  ```html
  <script defer src="./qidi_box_sync/box.js?v=<first 8 characters of the MD5 of box.js>"></script>
  ```

  `?v=` makes the browser fetch a new `box.js`: nginx serves it without Cache-Control. The Fluidd build itself is not
  changed. The plugin touches `index.html` only while the rest of it is the factory file of the firmware (checked by
  MD5): the card relies on the insides of that very build. The files go first, the line last, so the line never
  points to a missing file.
- **Moonraker** — `moonraker/components/file_manager/metadata.py` (details and thumbnails of print files) is replaced
  whole by [ours](../moonraker/metadata.py). Moonraker refuses its own folder even through a link, so the plugin puts
  the file into `printer_data/config/.qidi_box_sync/` and a temporary Klipper shell command copies it — only over the
  factory file (checked by MD5) or one of ours (marked in its head). Klipper restarts once. The copy left in
  `.qidi_box_sync/` tells what Moonraker has.

Our `metadata.py` differs from the factory one in two places:

- `.gcode.3mf`: the plate number comes from `Metadata/slice_info.config`; QIDI always took `plate_1`, so plates 2, 3
  and further got the details and thumbnail of plate 1;
- `.gcode`: thumbnails are on (`'thumbnails'` in `SUPPORTED_DATA`).

On the Q2, [the thumbnail patch](../moonraker/thumbnail_move.py) also updates `file_manager.py` so Moonraker saves
the new thumbnail path when a `.gcode.3mf` file is renamed. It checks the factory file before making the change.

**Remove** restores the Moonraker files, then removes the line from `index.html`, the Fluidd `qidi_box_sync` folder
and the staged files in `.qidi_box_sync/`. The plugin restarts Moonraker once after writing any Moonraker files.
Open Fluidd pages with this version of `box.js` reload when they detect a change to the Fluidd files. For a page
still running an earlier version, reload it once.

## What box.js does in Fluidd

`box.js` waits for Fluidd to start and works through Fluidd's own Vue instance, store and socket: Vue and the Fluidd
components are not in the build, they are taken from the page.

### The Box card

- The main page of this Fluidd still has an empty `<box-card>` tag: QIDI removed the card from the build but left it
  in the layout. The card is mounted only into such an empty tag; if QIDI brings its own card back, there is no tag to
  take.
- The card is built on Fluidd's own collapsable card and follows the Fluidd theme.
- The slots come from the Klipper objects of the Box (`box_extras`, `box_stepper slot<n>`, `multi_color_controller`).
  Fluidd merges partial updates of an object only on its first level and loses fields of `multi_color_controller`,
  so the card keeps its own full copy and merges the same notifications into it deeply; after a Klipper restart it
  reads the object again.
- The filament list comes from the same file the screen and the Box read:
  `printer_data/config/.qidi_filaments/filament-0.4.json`. The vendor is `filament_vendor` of a record, the filament
  is the rest of its key.
- Buttons send the same G-code commands as the printer screen, and they show in the Fluidd console:

  ```
  UPDATE_FILAMENT_INFORMATION SLOT=<n> COLOR='<RRGGBB>' VENDOR='<vendor>' FILAMENT='<filament>'
  LOAD_FILAMENT_CONTROL SLOT=<n>
  UNLOAD_FILAMENT_CONTROL SLOT=<n>
  EJECT_FILAMENT_CONTROL SLOT=<n>
  READ_RFID SLOT=<n>
  ```

  The filament of a slot is not changed while printing or while the Box is busy; on pause it can be, as at QIDI.

### The print window

Every print button of Fluidd sends `printer.print.start` through its socket, and "Upload and print" uploads with
`print=true`. `box.js` catches both and opens its window instead — only when the Box is on and online and the Fluidd
build has no print window of QIDI's own.

1. **The file's filaments.** From Moonraker's details (`used_extruders`); for a `.gcode` also from the file itself:
   the `; filament used [g]` line at its end, or `T<n>` commands in a small file. The filament of `PRINT_START
   EXTRUDER=<n>` is added: printing starts with it. Slots already set in the file (`SAVE_VARIABLE
   VARIABLE=value_t<n>`) are kept.
2. **The plate.** From the thumbnail path `plate_<n>.png` that our `metadata.py` gives; none — plate 1.
3. **The slots.** For each filament of the file in order, among the Box slots with a spool, each slot to one
   filament: by code (the profile name without `@...` → the record of the filament list → its code), else by type;
   among those, the nearest colour. A tie in colour is not picked: you choose.
4. **Print.** The window writes the chosen slots and starts the print with the plate — the same that QIDI's window and
   Orca send:

   ```
   SAVE_VARIABLE VARIABLE=value_t<n> VALUE="'slot<m>'"
   printer.print.start  filename, plateindex
   ```
