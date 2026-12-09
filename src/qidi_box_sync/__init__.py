"""QIDI Box Sync — an OrcaSlicer plugin for the QIDI Q2, Plus 5 and Max4 with the QIDI Box.

- After Orca's own filament sync it puts your filament profiles into the project by the code of each Box slot.
- It gives your filament profiles their Box codes ("box_code: <code>" in the filament notes).
- It builds the filament list of the printer screen and the Box (filament-0.4.json) from those profiles and uploads
  it through Moonraker, after showing the diff.
- On a button it installs the Fluidd patch: the Box card and the print window for Fluidd, metadata.py for Moonraker.
The plugin itself never controls the Box: no loading, unloading or RFID commands (the Box buttons are in the Fluidd
patch, in Fluidd).

The sources are modules of this package; build.py joins them into one plugin file for Orca (dist/). Name, version,
author and description are in pyproject.toml.
Window helper after fraqtl/orca-ams-custom-profiles (MIT, Copyright (c) 2026 fraqtl).
"""
