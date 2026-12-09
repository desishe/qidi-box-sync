"""Where the plugin keeps its files."""

import json
import os


def read_text(path):
    """The file as is (newline='' keeps the line ends)."""
    with open(path, encoding='utf-8', newline='') as f:
        return f.read()


def write_text(path, text):
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text)


def read_json(path):
    return json.loads(read_text(path))


def find_orca_data(here):
    """The Orca data folder: the one holding orca_plugins/, however deep the plugin is in it — its own folder, a wheel
    Orca unpacked (<plugin>/__whl_extracted__/<package>/<package>/), a plugin of Orca Cloud (_subscribed/<user>/<id>/).
    Outside orca_plugins (the sources) — two folders up."""
    path = here
    while os.path.basename(path) != 'orca_plugins':
        parent = os.path.dirname(path)
        if parent == path:
            return os.path.dirname(os.path.dirname(here))
        path = parent
    return os.path.dirname(path)


class Paths:
    """The plugin folder (<Orca data folder>/orca_plugins/<folder>, or the package unpacked from the wheel) with data/
    inside, and the Orca data folder.

    In the sources the folder is the package; tests point the attributes elsewhere."""

    here = os.path.dirname(os.path.abspath(__file__))
    data = os.path.join(here, 'data')
    orca_data = find_orca_data(here)

    @classmethod
    def factory(cls):
        """Factory filament list of Q2 firmware 01.01.03.04, the base of ours; Plus 5 01.01.02.02 and Max4 01.01.07.02 have the same file."""
        return os.path.join(cls.data, 'filament-0.4.factory.json')

    @classmethod
    def registry(cls):
        """Every code ever given out, with its record; kept by Orca's data, codes are never reused (tags carry them)."""
        return os.path.join(cls.orca_data, 'box_registry.json')

    @classmethod
    def settings(cls):
        """The plugin's own choices (the factory filaments for the printer's list), next to the registry."""
        return os.path.join(cls.orca_data, 'qidi_box_sync.json')

    @classmethod
    def fluidd(cls):
        """Our Fluidd files, copied from fluidd/dist/ by install.py; not in the sources."""
        return os.path.join(cls.data, 'fluidd')

    @classmethod
    def moonraker(cls):
        """Our Moonraker metadata.py and the factory one (metadata.factory), copied by install.py; not in the
        sources."""
        return os.path.join(cls.data, 'moonraker')

    @classmethod
    def qidi_codes(cls):
        """QIDI code of the printer -> Orca system profile, made from Orca and the firmware of the same versions."""
        return read_json(os.path.join(cls.data, 'qidi_codes.json'))['codes']
