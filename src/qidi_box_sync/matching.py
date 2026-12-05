"""Which filament profile fits a Box slot."""

from .i18n import _
from .orca_app import OrcaApp
from .paths import Paths


def orca_material_type(material):
    """Match the QidiPrinterAgent's tray type. Keep raw material types for preset validation."""
    material = material.strip().upper()
    for family in ('PLA', 'ABS', 'PETG', 'TPU', 'ASA', 'PA', 'NYLON', 'PC', 'PVA'):
        if family in material:
            return 'PA' if family == 'NYLON' else family
    return material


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

    @staticmethod
    def type_matches(profile, slot):
        return bool(slot['type']) and profile.value('filament_type').upper() == slot['type'].strip().upper()

    @classmethod
    def checked_profile(cls, profile, slot, reason):
        if cls.type_matches(profile, slot):
            return profile.name, reason
        return None, _('Profile %s uses %s, but slot %s reports %s.') % (
            profile.name, profile.value('filament_type') or '?', slot.get('label', slot['code']), slot['type'] or '?'
        )

    def find(self, slot, *, allow_generic=True):
        """(profile name, how it was found) or (None, why not)."""
        with_code = [p for p in self.profiles if slot['code'] and p.code == slot['code']]
        mains = [p for p in with_code if not p.is_variant]
        by_code = [p.name for p in mains]
        if len(by_code) == 1:
            return self.checked_profile(mains[0], slot, _('by profile code (box_code in the notes)'))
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
            found = [p for p in self.system if p.base == entry['profile']]
            if len(found) == 1:
                return self.checked_profile(found[0], slot, _('by material code'))
            if len(found) > 1:
                return None, _('ambiguous: %s') % ', '.join(p.name for p in found)
            if any(p.base == entry['profile'] for p in self.hidden):
                # the right profile exists, only turned off: no Generic instead of it (decision of the author)
                return None, _('%s is not turned on in Orca') % entry['profile']
        if allow_generic:
            found = [p for p in self.system if p.base == 'Generic ' + slot['type']]
            if len(found) == 1:
                return self.checked_profile(found[0], slot, _('by material type'))
        return None, _('no profile found')
