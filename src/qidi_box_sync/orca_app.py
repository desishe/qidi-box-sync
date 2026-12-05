"""Orca: the selected printer, the project and the filament profiles."""

import orca

from .i18n import _
from .notes import CODE_LINE_RE, CODE_RE, VARIANT_LINE_RE, base_name_of, first_value, unescape
from .printer import PRINTER_FIRMWARE, Printer


class Profile:
    """A filament profile of Orca (orca.host.Preset) with what the plugin reads from it.

    Wrap presets right before use: Orca may reallocate them when a profile is saved."""

    def __init__(self, preset):
        self.preset = preset
        self.name = preset.name

    @property
    def base(self):
        return base_name_of(self.name)

    @property
    def is_user(self):
        return self.preset.is_user()

    @property
    def is_system(self):
        return self.preset.is_system

    @property
    def is_visible(self):
        return self.preset.is_visible

    @property
    def is_compatible(self):
        return getattr(self.preset, 'is_compatible', False)

    @property
    def is_dirty(self):
        return self.preset.is_dirty

    def value(self, key):
        """First value of a per-filament setting as plain text."""
        return first_value(self.preset.config_value(key))

    @property
    def notes(self):
        """The filament notes as plain text (config_value gives them serialized)."""
        return unescape(self.preset.config_value('filament_notes'))

    @property
    def code_lines(self):
        """Values of the box_code lines ('' — an empty line: the filament waits for a code)."""
        return CODE_LINE_RE.findall(self.notes)

    @property
    def is_variant(self):
        """box_variant: yes in the notes: a second profile of the filament with the code of its main profile."""
        return bool(VARIANT_LINE_RE.search(self.notes))

    def name_problem(self):
        """Why the profile cannot go to the printer's list as it is named, or None.

        The printer screen splits the name at the first space into the vendor and the filament, so the name needs two
        words and its first word must be the Vendor field of the profile."""
        words = self.base.split()
        vendor = self.value('filament_vendor')
        if len(words) < 2:
            return _('The name must be "Vendor Filament", at least two words, for example "Elegoo PLA Matte".')
        if not vendor:
            return _('The Vendor field of the profile is empty.')
        if vendor != words[0]:
            return _(
                'The first word of the name ("%s") differs from the Vendor field of the profile ("%s"): '
                'make them the same.'
            ) % (words[0], vendor)
        return None

    @property
    def code(self):
        """The box_code of the profile, or None."""
        codes = {c for c in self.code_lines if CODE_RE.fullmatch(c)}
        return codes.pop() if len(codes) == 1 else None


class OrcaApp:
    """What the plugin reads from and does in Orca."""

    @staticmethod
    def profiles():
        """Filament profiles of Orca, without those of the open project: a 3MF with changed filament settings brings
        a copy of the profile ("... nozzle(part.3mf)") with its notes and code, it lives while the project is open."""
        coll = orca.host.preset_bundle().filaments
        presets = [coll.preset(i) for i in range(coll.size())]
        return [Profile(p) for p in presets if not getattr(p, 'is_project_embedded', False)]

    @classmethod
    def compatible_profiles(cls):
        return [p for p in cls.profiles() if p.is_compatible]

    @staticmethod
    def project_filaments():
        """Profile names of the project filaments, filament 1 first."""
        return list(orca.host.preset_bundle().current_filament_preset_names())

    @staticmethod
    def project_values(key):
        """A per-filament project setting (filament_colour, filament_type) as a list."""
        value = orca.host.preset_bundle().full_config_value(key)
        if isinstance(value, str):
            value = value.split(';')
        return list(value or [])

    @staticmethod
    def printer():
        """The printer of the connection selected in Orca (print_host)."""
        preset = orca.host.preset_bundle().current_printer_preset()
        return Printer.from_host(preset.config_value('print_host'), first_value(preset.config_value('printer_model')))

    @staticmethod
    def unsupported_model():
        preset = orca.host.preset_bundle().current_printer_preset()
        model = first_value(preset.config_value('printer_model'))
        if model in PRINTER_FIRMWARE:
            return None
        return _('Choose a QIDI Q2 or QIDI Plus 5 profile in Orca. Selected printer: %s.') % (model or preset.name)

    @staticmethod
    def set_filament(number, name):
        """Puts a profile into project filament number (from 1), as a pick in the sidebar does."""
        orca.host.preset.filament.begin_update(number, preset_name=name).commit()
        active = OrcaApp.project_filaments()
        actual = active[number - 1] if 1 <= number <= len(active) else _('profile missing')
        if actual != name:
            raise RuntimeError(_('Orca reports the active profile as %s') % actual)

    @staticmethod
    def write_notes(number, name, serialized):
        """Puts the profile into filament number and sets its notes; the profile stays unsaved (dirty)."""
        tx = orca.host.preset.filament.begin_update(number, preset_name=name)
        tx.set('filament_notes', serialized)
        tx.commit()

    @staticmethod
    def select_filament(number, name):
        """Selects a profile for filament number; Orca asks about the unsaved changes of the previous one."""
        orca.host.preset.filament.begin_update(number, preset_name=name)

    @staticmethod
    def message(text, level='info'):
        """Orca's message box; level 'quiet' shows nothing."""
        if level != 'quiet':
            orca.host.ui.message(text, title='QIDI Box Sync', buttons='ok', icon=level)
