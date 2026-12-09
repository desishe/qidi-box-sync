English | [Русский](ru/filament-list.md)

# Filament list on the printer

Built from the QIDI Box list built into the printer and your filaments with their vendors. The printer screen and the
Box know only filaments from this list.

## What goes into the list

- **Built-in QIDI Box list** — by vendor, tick the filaments you want. QIDI PLA Rapido is always there: the reset
  button on the printer screen sets it. A filament set for a slot on the printer stays too: the Box needs it.
- **User presets** — your filaments with a code (see [My profiles](my-profiles.md)), by vendor; those without one
  under "No vendor".
- Profiles with a wrong name are listed under **Not sent to the printer until fixed**.

Under the lists the tab says what an upload would change, or that the printer has exactly this list.

## Upload to the printer

1. The first time press **Connect**: the plugin needs access to folders on the printer. It is done once, takes under a
   minute, Klipper restarts once; the printer must not be printing. After a firmware update connect again.
2. Press **Upload to the printer**. The window shows what is added, removed and changed; the file difference is under
   "Details".
3. After the upload the plugin offers **Reboot**: the screen and the Box read the list at start-up. If you pressed
   "Later", reboot the printer yourself when it is idle.

A firmware update brings back the factory list.

## Restore the factory list

**Restore the factory list** puts back the list QIDI made. Your filaments leave it; their codes stay taken, the
profiles do not change. It refuses while a slot is set to one of your filaments: set it to a factory filament on the
printer screen first.

## Good to know

- The plugin works only with the QIDI Q2 on firmware 01.01.03.04, the QIDI Plus 5 on firmware 01.01.02.02, the
  QIDI Max4 on firmware 01.01.07.02 and OrcaSlicer 2.5.2 or newer.
- Nothing goes to the printer by itself: the plugin first shows in a window what changes.
- Spools are loaded and unloaded on the printer screen or in Fluidd with the Fluidd patch; the plugin itself does not
  do it.
- While the printer reboots the tab waits and updates by itself.
