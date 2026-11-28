"""Which filament profile fits a Box slot."""

from .i18n import _
from .orca_app import OrcaApp
from .paths import Paths


class ProfileMatcher:
    """Finds the profile for a slot by the slot's filament code, among the profiles compatible with the printer.

    Order: 1) your profile with that box_code in its notes; 2) the Orca system profile for that QIDI code
    (data/qidi_codes.json), system profiles only — your profiles inherit the filament_id of their system parent,
    so they must not slip in here; 3) Generic <type>. More than one match on a step — the slot is left alone."""

    def __init__(self, profiles, qidi_codes):
        self.profiles = profiles
        self.system = [p for p in profiles if p.is_system]
        self.qidi_codes = qidi_codes

    @classmethod
    def for_printer(cls):
        return cls(OrcaApp.compatible_profiles(), Paths.qidi_codes())

    def find(self, slot):
        """(profile name, how it was found) or (None, why not)."""
        by_code = [p.name for p in self.profiles if p.code == slot['code']]
        if len(by_code) == 1:
            return by_code[0], _('by profile code (box_code in the notes)')
        if len(by_code) > 1:
            return None, _('ambiguous: %s') % ', '.join(by_code)
        entry = self.qidi_codes.get(slot['code'])
        if entry:
            found = [p.name for p in self.system if p.base == entry['profile']]
            if len(found) == 1:
                return found[0], _('by material code')
            if len(found) > 1:
                return None, _('ambiguous: %s') % ', '.join(found)
        found = [p.name for p in self.system if p.base == 'Generic ' + slot['type']]
        if len(found) == 1:
            return found[0], _('by material type')
        return None, _('no profile found')
