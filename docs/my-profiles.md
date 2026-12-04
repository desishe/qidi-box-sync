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
parts, other speeds. On the printer it is the same filament: it gets no record and no code of its own.

1. Save a copy of the main profile in Orca under a new name: the same before " @", your own ending after it, for
   example "U3PRINT ABS GeF @Qidi Q2 0.4 nozzle small".
2. In "My profiles" choose "QFD03 — variant of U3PRINT ABS GeF" for the copy (the code of the main profile) and press
   "Write codes". The notes get two lines: `box_code: QFD03` and `box_variant: yes`.
3. Code, vendor, type and first layer temperature stay those of the main profile; anything else may differ.

- Box slots get the main profile; pick the variant for the project filament by hand.
- A filament may have any number of variants.
- While a variant has no main profile, the filament list is not sent to the printer: the tab says why.
