English | [Русский](ru/box-slots.md)

# Box slots

What is loaded and which of your profiles fits each spool. Orca's filament sync puts these profiles into the project
by itself; the **Put into the project** button does the same right now.

Spools in the Box are handled on the printer screen or in the Fluidd panel that the [Fluidd patch](fluidd-patch.md)
installs.

## The table

| Column         | What it shows                                                  |
|----------------|----------------------------------------------------------------|
| Slot           | 1A, 1B, 1C, 1D of the Box                                      |
| On the printer | the filament set for the slot on the printer, with its colour  |
| Code           | the filament code of the slot (QFA01, QFD02 and so on)         |
| Profile        | your Orca profile for this spool                               |
| Found by       | how the profile was found, or in red why there is none         |

The profile for a slot is looked for among the profiles of the selected printer, in this order:

1. **by profile code** — your profile with `box_code: <code>` in its notes (see [My profiles](my-profiles.md));
2. **by material code** — the Orca system profile for a QIDI code;
3. **by material type** — `Generic <type>`.

More than one profile on a step — the slot is left alone (**ambiguous**). System profiles count only when they are
turned on in Orca: Orca puts no hidden profile into the project. A profile not turned on in Orca: turn it on with
"Add/Remove filament" in the filament list.

## How to bring the Box slots into the project

1. Your printer is added and connected in Orca, its profile is chosen on Prepare.
2. On Prepare, in the Filament block, press the filament sync button.

   ![The filament sync button](../src/qidi_box_sync/data/help_sync_button.webp)

3. With no model on the plate Orca at once puts a filament for each Box slot into the project, 1A, 1B, 1C, 1D in
   order, with their colours. With a model the window "Synchronize AMS Filament Information" opens. There Orca
   matches slots by type and colour, so identical slots (same type and colour) come into the project as one
   filament. Open "Advanced settings", tick "Add unused AMS filaments to filaments list." and press "Synchronize now".

   ![Synchronize AMS Filament Information](../src/qidi_box_sync/data/help_sync_dialog.webp)

4. The plugin picks your profiles by the code of each slot and shows a window with a profile for each filament: the
   recommended one is chosen, the one marked "now" leaves the filament as it is. Press "Apply". Red rows have no
   profile, the reason is under "Found by". The plugin does not set colours: Orca's sync does.

   ![Box filaments → Prepare](../src/qidi_box_sync/data/help_sync_plan.webp)

5. If the window did not show, press "Put into the project" in "Box slots".
