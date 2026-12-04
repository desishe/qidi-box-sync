"""Which filament profile fits a Box slot."""

from .i18n import _
from .orca_app import OrcaApp
from .paths import Paths


class ProfileMatcher:
    """Finds the profile for a slot by the slot's filament code, among the profiles compatible with the printer.

    Order: 1) your profile with that box_code in its notes; 2) the Orca system profile for that QIDI code
    (data/qidi_codes.json), system profiles only — your profiles inherit the filament_id of their system parent,
    so they must not slip in here; 3) Generic <type>. More than one match on a step — the slot is left alone.
    Variants (box_variant in the notes) are never put on a slot: their main profile is, the variant is picked by hand.
    System profiles count only when they are turned on in Orca: Orca puts no hidden profile into the project. When the
    profile for the code is turned off, the slot is left alone with a hint to turn it on."""

    def __init__(self, profiles, qidi_codes):
        self.profiles = profiles
        self.hidden = [p for p in profiles if p.is_system and not p.is_visible]
        self.system = [p for p in profiles if p.is_system and p.is_visible]
        self.qidi_codes = qidi_codes

    @classmethod
    def for_printer(cls):
        return cls(OrcaApp.compatible_profiles(), Paths.qidi_codes())

    def find(self, slot):
        """(profile name, how it was found) or (None, why not)."""
        with_code = [p for p in self.profiles if p.code == slot['code']]
        mains = [p for p in with_code if not p.is_variant]
        by_code = [p.name for p in mains]
        if len(by_code) == 1:
            return by_code[0], _('by profile code (box_code in the notes)')
        if len({p.base for p in mains}) > 1:
            return None, _(
                'code %s is in profiles of different filaments: %s. Give one of them a new code in My profiles'
            ) % (slot['code'], ', '.join(by_code))
        if by_code:
            return None, _(
                'code %s is in several profiles: %s. Choose the main one in My profiles, the others become its variants'
            ) % (slot['code'], ', '.join(by_code))
        entry = self.qidi_codes.get(slot['code'])
        if with_code and not entry:
            # a variant of a QIDI filament falls back to the system profile below; ours has no other main
            return None, _('only variants have this code, no main profile: %s. Choose the main one in My profiles') % (
                ', '.join(p.name for p in with_code)
            )
        if entry:
            found = [p.name for p in self.system if p.base == entry['profile']]
            if len(found) == 1:
                return found[0], _('by material code')
            if len(found) > 1:
                return None, _('ambiguous: %s') % ', '.join(found)
            if any(p.base == entry['profile'] for p in self.hidden):
                # the right profile exists, only turned off: no Generic instead of it (decision of the author)
                return None, _('%s is not turned on in Orca') % entry['profile']
        found = [p.name for p in self.system if p.base == 'Generic ' + slot['type']]
        if len(found) == 1:
            return found[0], _('by material type')
        return None, _('no profile found')
