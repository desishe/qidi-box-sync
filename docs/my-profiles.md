English | [Русский](ru/my-profiles.md)

# My profiles

A code links your profile to a spool in the Box. Name the profile "Vendor Filament": the first word is the vendor.
After changing codes, update the [filament list on the printer](filament-list.md).

The table lists your filament profiles for the selected printer: **Profile**, **Type** and **Code**. Choose the codes
and press **Write codes**.

## How to name a filament profile

| Vendor | Filament  | after " @" — not sent to the printer |
|--------|-----------|--------------------------------------|
| Elegoo | PLA Matte | @Qidi Q2 0.4 nozzle                  |

- The first word is the vendor: one word, exactly as in the Vendor field of the profile.
- The Vendor field of the profile must be filled in: without it the filament does not go to the printer.
- The printer screen splits the name at the first space: "Elegoo" is the vendor, "PLA Matte" is the filament.
- A profile can be renamed: its code stays, the printer gets the new name with the next upload.

![The name and the Vendor field of a filament profile](../src/qidi_box_sync/data/help_naming.webp)

## What to choose in "Code"

- "new own code" — a filament that is not in the printer's list.
- A code from the printer's list (QFA01 and so on) — your own profile for a filament that is already in that list:
  QIDI, Generic, Bambu and others.
- "— not for the Box" — the profile is not used with the Box.
- Do not change a code that is already in use: the printer knows the spool by it.

The code is written into the profile notes as a line `box_code: <code>`. Your own codes are `QFDnn`.

## Writing the codes

Orca will put each of the changed profiles into filament 1 of the project in turn and ask "Transfer or discard
changes" about the previous one: press **Save** every time. At the end filament 1 gets its profile back.

## How to add a new filament

1. Make the filament profile in Orca and save it.
2. In "My profiles" choose "new own code" for it and press "Write codes".
3. Orca asks about unsaved changes: press "Save".
4. In "Filament list on the printer" press "Upload to the printer" (the first time "Connect" comes first), then
   "Reboot": the printer screen and the Box see the new list only after a reboot. If you pressed "Later", reboot the
   printer yourself when it is idle.
5. On the printer screen pick this filament for the slot (with the Fluidd patch, in Fluidd too).
6. In Orca press the filament sync.

## Variants: a second profile of the same filament

A variant is one more profile of a filament you already have, with settings of its own: a stronger fan for small
parts, other speeds. For the printer it is the same filament: it gets no record and no code of its own.

1. Save a copy of the main profile in Orca under a new name: the same before " @", your own ending after it, for
   example "U3PRINT ABS GeF @Qidi Q2 0.4 nozzle small".
2. In "My profiles" both rows turn orange: two profiles have one code. Mark the main profile under "Main" and press
   "Write codes".
3. The copy moves under the main profile, indented, its "Code" is "QFD03 — variant of U3PRINT ABS GeF". The
   notes of the copy get two lines: `box_code: QFD03` and `box_variant: yes`.

   ![The main profile and a variant in My profiles](../src/qidi_box_sync/data/help_variants.webp)

- Code, vendor, type and first layer temperature of a variant are those of the main profile; anything else may differ.
- Box slots get the main profile; the window of the sync lists its variants too, and a variant already in the project
  stays.
- A filament may have any number of variants.
- Orange again — the main profile was deleted or a new copy came: mark the main one again. Until then the slot with
  this code gets no profile.
- To make a variant a filament of its own, choose "new own code" for it.
