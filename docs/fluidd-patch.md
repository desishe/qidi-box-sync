English | [Русский](ru/fluidd-patch.md)

# Fluidd patch

Brings back to Fluidd the Box controls QIDI removed in firmware 01.01.03.04. How it works inside —
[Fluidd patch inside](fluidd-patch-inside.md).

## What appears in Fluidd

- On the main page, a Box card: what is in each slot, which slot is in the head, humidity and temperature in the Box.
- The filament and colour of a slot can be changed right there, as on the printer screen.
- Slot buttons: load, unload, eject, re-read the tag.

  ![The Box card in Fluidd](../src/qidi_box_sync/data/help_fluidd_card.webp)

- Printing from Fluidd opens a window that shows which filament of the file comes from which slot. The slots are
  picked by themselves, you can change them.

  ![Printing from Fluidd](../src/qidi_box_sync/data/help_fluidd_print.webp)

- Plates 2, 3 and further print right, files get their pictures.

## The Box card

- The card is on the main page of Fluidd. It folds and moves like the other cards.
- On the left is the external spool, on the right the four slots of the Box. Above the slots — humidity and
  temperature in the Box. With two Boxes, each has its own tab.
- Click a slot: under it you see what is in the slot and whether its filament is in the head.

### How to change the filament of a slot

Needed when a spool has no tag or the tag was read wrong.

1. Click the slot.
2. Choose "Vendor" and "Filament". Your filaments are there once the list is uploaded in
   [Filament list on the printer](filament-list.md).
3. Choose the colour: one of the circles under it, or click the colour for more.
4. Press "Apply". Until then nothing goes to the printer; "Cancel" puts it back as it was.

While printing the filament of a slot cannot be changed; on pause it can.

### Slot buttons

- "Load" — the filament of the slot goes into the head. If the head has another filament, that one goes back into the
  Box first.
- "Unload" — the filament goes from the head back into the Box.
- "Eject" — the filament comes out of the slot.
- "Re-read" — the Box reads the spool tag again.

"Load", "Unload" and "Eject" heat the nozzle, so they ask first: press "Yes". A grey button cannot be pressed now:
hold the mouse over it to see why. The external spool has no buttons: it is handled on the printer screen.

## Printing from Fluidd

1. Start the print in Fluidd as usual, also when uploading a file to print. With the Box on, a print window opens.
2. In the window: the picture of the model, time, filament, plate and a row for each filament of the file.
3. Each filament already has a slot; under the row it says why this one. If two slots fit equally, choose yourself.
4. For another slot, choose it in the list. If that slot was given to another filament, they swap.
5. Press "Print".

- "Print" is off while a filament has no slot: its row is outlined.
- If the slot has another type than the filament of the file, the window asks again: press "Print anyway" or choose
  another slot.
- If the window says the file sets its slots itself, they cannot be changed here.
- If the window could not tell the filaments of the file, choose the slot yourself.
- "Cancel" closes the window, nothing is printed.

## How to install

1. The first time press "Connect": this is done once, takes under a minute, the printer must not be printing. Then
   press "Install".
2. See in the window what changes and press "Install".

Files uploaded before get the right plate and pictures once they are uploaded again.

## How to remove

Press "Remove": Fluidd is as it came from the factory again.

## Good to know

- The plugin installs nothing by itself, only with the button.
- If Fluidd is already open, reload the page to see the change now.
- If someone has already changed Fluidd on the printer, the plugin does not touch it and says why.
- A firmware update removes the patch. Install it again when the plugin supports the new firmware.
- The print window picks slots by the filaments of the list on the printer. To have your filaments there too, upload
  the list in [Filament list on the printer](filament-list.md).
