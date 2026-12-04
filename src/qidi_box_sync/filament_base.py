"""The filament list of the printer screen and the Box (filament-0.4.json).

It is built from the factory list of the firmware (the filaments chosen on the tab) and your filaments with their
vendors (profiles with box_code). The same rules as tools/filament_export/export.py (docs/filament_base/plan.md,
stage 1): our records copy Generic of the same type with our code, vendor and the upper nozzle temperature = first
layer + 10 °C; factory records stay as they are; the registry keeps every code ever given out."""

import json
import os

from .i18n import _
from .notes import CODE_RE, OUR_LETTER
from .paths import Paths, read_json, read_text, write_text

RAPIDO = 'QIDI PLA Rapido'  # the reset button on the printer screen sets it: always in the list


def vendor_of(key):
    """The printer screen splits a record name at the first space: the vendor, then the filament."""
    return key.split(' ')[0]


class FactorySelection:
    """What goes into the printer's list, chosen on the tab and kept next to the registry: the filaments of the
    built-in QIDI Box list (until chosen: those on the printer now) and your filaments left out (until chosen: none)."""

    @staticmethod
    def keys(factory, printer_text):
        """Chosen records; printer_text None — no list on the printer yet: all of them."""
        path = Paths.settings()
        keys = read_json(path).get('factory_filaments') if os.path.exists(path) else None
        if not isinstance(keys, list):
            keys = list(json.loads(printer_text)) if printer_text else list(factory)
        return {k for k in keys if k in factory}

    @staticmethod
    def skipped_own():
        """Your filaments left out of the printer's list; their codes stay taken in the registry."""
        path = Paths.settings()
        skipped = read_json(path).get('own_left_out') if os.path.exists(path) else None
        return set(skipped) if isinstance(skipped, list) else set()

    @staticmethod
    def save(keys, skipped_own):
        path = Paths.settings()
        settings = read_json(path) if os.path.exists(path) else {}
        settings.pop('factory_vendors', None)  # 0.8.0 kept whole vendors
        settings['factory_filaments'] = sorted(keys)
        settings['own_left_out'] = sorted(skipped_own)
        write_text(path, json.dumps(settings, ensure_ascii=False, indent=2) + '\n')


class BuiltBase:
    """Result of FilamentBase.build: the list, the registry and the profiles whose notes wait for their code."""

    def __init__(self, text, registry_text, new_codes, own, invalid):
        self.text = text
        self.registry_text = registry_text
        self.new_codes = new_codes  # [(profile, code)]
        self.own = own  # your records that have a profile: [(name, code)]
        self.invalid = invalid  # misnamed profiles left out until fixed: [(name, why)]


class FilamentBase:
    """Builds the printer's filament list in the text format of the factory file."""

    @staticmethod
    def blocks(text):
        """Records of a QIDI list as text: [(key, lines)]."""
        lines = text.split('\n')
        out = []
        i = 0
        while i < len(lines):
            line = lines[i]
            if line.startswith('  "') and line.endswith('{'):
                j = i
                while lines[j] not in ('  }', '  },'):
                    j += 1
                block = lines[i : j + 1]
                block[-1] = '  }'
                out.append((line[3 : line.index('":')], block))
                i = j + 1
            else:
                i += 1
        return out

    @staticmethod
    def join(blocks):
        return '{\n' + ',\n'.join('\n'.join(b) for _key, b in blocks) + '\n}\n'

    @staticmethod
    def factory_text():
        return read_text(Paths.factory())

    @staticmethod
    def registry_text():
        path = Paths.registry()
        return read_text(path) if os.path.exists(path) else '{\n}\n'

    @staticmethod
    def write_registry(text):
        write_text(Paths.registry(), text)

    @classmethod
    def build(cls, profiles, factory_text, registry_text, factory_keys, skipped_own=frozenset(), loaded=frozenset()):
        """BuiltBase from all filament profiles of Orca and the choice on the tab. Raises ValueError.

        factory_keys — the built-in records to keep; skipped_own — your records left out; loaded — codes in the slots
        now. A record of the registry whose profile was deleted leaves the list unless its code is loaded; the
        registry keeps every record: the code stays taken (spools and tags may carry it)."""
        factory = json.loads(factory_text)
        factory_blocks = cls.blocks(factory_text)
        factory_ids = {v['filament_id']: k for k, v in factory.items()}
        ref_fields = set(factory['Generic PLA'])
        registry = json.loads(registry_text)
        reg_blocks = dict(cls.blocks(registry_text))
        reg_code = {k: v['filament_id'] for k, v in registry.items()}

        # box_code in the notes: our code (QFD..) — our filament; a factory code — a variant of a factory filament,
        # no record of its own; empty — a new filament, gets a code; no line — not for the Box
        ours = {}
        invalid, held = [], set()  # misnamed profiles (name, why) and their codes: their records stay as they were
        variants = []  # (profile, its record): no record of their own, checked against the main profile
        for p in profiles:
            if not p.is_user:
                continue
            lines = p.code_lines
            if not lines:
                continue
            if len(lines) > 1:
                raise ValueError(_('%s: the notes of the profile have several box_code lines. Leave one.') % p.name)
            code = lines[0]
            if code and not CODE_RE.fullmatch(code):
                raise ValueError(
                    _(
                        '%s: "%s" in the notes is not a Box code (QFD01 and the like). Choose the code again in My profiles.'
                    )
                    % (p.name, code)
                )
            if code in factory_ids:
                continue
            problem = p.name_problem()
            if problem:
                invalid.append((p.base, problem))
                if code:
                    held.add(code)
                continue
            rec = {
                'code': code or None,
                'vendor': p.value('filament_vendor'),
                'type': p.value('filament_type'),
                # numbers Orca joins by ',': a profile with nozzle variants has one value for each
                'first': int(float(p.value('nozzle_temperature_initial_layer').split(',')[0])),
            }
            if p.is_variant:
                variants.append((p, rec))
                continue
            if p.base in ours and ours[p.base] != rec:
                raise ValueError(
                    _(
                        '%s: the profiles of this filament for different printers differ in the code, vendor, type or '
                        'first layer temperature. Make them the same: the printer list has one record for the filament. '
                        'A second profile with settings of its own (fan, speeds) is a variant: in My profiles choose '
                        'the main profile of %s, the others become its variants.'
                    )
                    % (p.base, p.base)
                )
            ours[p.base] = rec

        # our code: notes and registry agree; empty — the registry code (if the filament is there) or the next free QFD
        code_key = {c: k for k, c in reg_code.items()}
        used = set(reg_code.values()) | {r['code'] for r in ours.values() if r['code']}
        next_num = max([int(c[3:]) for c in used if c.startswith('QF' + OUR_LETTER)], default=0) + 1
        new_codes = []
        for key, r in ours.items():
            rc = reg_code.get(key)
            if r['code'] and rc and r['code'] != rc:
                raise ValueError(
                    _(
                        '%s: the notes have the code %s, but this filament was given %s before: the printer and the '
                        'spools know it by that code. Put %s back in My profiles.'
                    )
                    % (key, r['code'], rc, rc)
                )
            if r['code'] and not rc and r['code'] in code_key:
                old_key = code_key[r['code']]
                if old_key in ours:
                    raise ValueError(
                        _('Code %s is in "%s", but it was given to "%s". Give "%s" a new code in My profiles.')
                        % (r['code'], key, old_key, key)
                    )
                # renamed profile: the record follows the code; two profiles renamed from one meet the check below
                reg_blocks.pop(old_key, None)
            if not r['code']:
                if rc:
                    r['code'] = rc
                else:
                    r['code'] = 'QF%s%02d' % (OUR_LETTER, next_num)
                    next_num += 1
                new_codes.append((key, r['code']))
        # a variant: the name before " @", code, vendor, type and first layer temperature of its main profile
        for p, rec in variants:
            if p.base not in ours:
                raise ValueError(
                    _(
                        '%s: the notes say box_variant, but no main profile is named "%s" before " @". A variant keeps '
                        'the name of its main profile before " @" and gets its own ending after it. In My profiles '
                        'choose the main one.'
                    )
                    % (p.name, p.base)
                )
            if rec != ours[p.base]:
                raise ValueError(
                    _(
                        '%s: a variant must have the code, vendor, type and first layer temperature of its main '
                        'profile "%s". Choose the main profile of %s again in My profiles, or make the settings the '
                        'same.'
                    )
                    % (p.name, p.base, p.base)
                )
        codes = [r['code'] for r in ours.values()]
        if len(set(codes)) != len(codes):
            twice = sorted({c for c in codes if codes.count(c) > 1})
            raise ValueError(
                _('One code in several profiles: %s. Give each filament its own code in My profiles.')
                % '; '.join('%s — %s' % (c, ', '.join(k for k, r in ours.items() if r['code'] == c)) for c in twice)
            )
        for key, c in reg_code.items():
            # a record gone to a renamed profile is not left without one
            if key not in ours and key in reg_blocks and c in codes:
                raise ValueError(
                    _(
                        'Code %s was given to "%s", which has no profile now, and another profile has it. Give that '
                        'profile a new code in My profiles.'
                    )
                    % (c, key)
                )
            if c in factory_ids:
                raise ValueError(
                    _(
                        'Your filament "%s" has %s, a code of the built-in QIDI list. This is a plugin error: write to the author.'
                    )
                    % (key, c)
                )

        # records from the profiles after Generic of the same type
        new_reg = dict(reg_blocks)  # registry records without a profile stay: tags may carry their codes
        for key, r in ours.items():
            gen = 'Generic ' + r['type']
            if gen not in factory:
                raise ValueError(
                    _(
                        '%s: the built-in QIDI list has no "%s", and the record of your filament is made from it. '
                        'Set a type the list has in the profile: PLA, PETG, ABS and others.'
                    )
                    % (key, gen)
                )
            b = list(dict(factory_blocks)[gen])
            b[0] = '  "%s": {' % key
            b = [
                line.replace(
                    '"filament_id": "%s"' % factory[gen]['filament_id'], '"filament_id": "%s"' % r['code']
                ).replace('"filament_vendor": "Generic"', '"filament_vendor": "%s"' % r['vendor'])
                for line in b
            ]
            i = b.index('    "nozzle_temperature": [')
            b[i + 2] = '      %d' % (r['first'] + 10)
            rec = json.loads('{' + '\n'.join(b) + '}')[key]
            want = dict(
                factory[gen],
                filament_id=r['code'],
                filament_vendor=r['vendor'],
                nozzle_temperature=[factory[gen]['nozzle_temperature'][0], r['first'] + 10],
            )
            if rec != want:
                raise ValueError(
                    _('The record of "%s" came out wrong. This is a plugin error: write to the author.') % key
                )
            new_reg[key] = b
        reg_out = cls.join(
            sorted(new_reg.items(), key=lambda kb: json.loads('{' + '\n'.join(kb[1]) + '}')[kb[0]]['filament_id'])
        )
        registry_out = json.loads(reg_out)
        with_profile = {k for k, v in registry_out.items() if k in ours or v['filament_id'] in held}
        own_in_list = {
            k
            for k, v in registry_out.items()
            if v['filament_id'] in loaded or (k in with_profile and k not in skipped_own)
        }
        base_out = cls.join(
            [kb for kb in factory_blocks if kb[0] in factory_keys or kb[0] == RAPIDO]
            + [kb for kb in cls.blocks(reg_out) if kb[0] in own_in_list]
        )
        cls.check(base_out, ref_fields)
        own = [(k, v['filament_id']) for k, v in registry_out.items() if k in with_profile]
        return BuiltBase(base_out, reg_out, new_codes, own, invalid)

    @classmethod
    def check(cls, text, ref_fields):
        """Checks of a finished list. Raises ValueError."""
        base = json.loads(text)
        keys = [k for k, _b in cls.blocks(text)]
        ids = [v['filament_id'] for v in base.values()]
        if len(keys) != len(set(keys)) or len(ids) != len(set(ids)):
            raise ValueError(
                _('The list came out with a filament or a code twice. This is a plugin error: write to the author.')
            )
        for k, v in base.items():
            nt = v['nozzle_temperature']
            if (
                set(v) != ref_fields
                or v['filament_vendor'] != k.split(' ')[0]
                or len(nt) != 2
                or not all(isinstance(x, int) for x in nt)
            ):
                raise ValueError(
                    _('The record of "%s" came out wrong. This is a plugin error: write to the author.') % k
                )
        if 'QIDI PLA Rapido' not in base:
            raise ValueError(
                _(
                    'The list came out without QIDI PLA Rapido, which the reset button on the printer screen sets. '
                    'This is a plugin error: write to the author.'
                )
            )

    @staticmethod
    def changes(old_text, new_text):
        """(to add, to remove, to change): record names between two lists, in the order of the new and old lists."""
        old, new = json.loads(old_text), json.loads(new_text)
        return (
            [k for k in new if k not in old],
            [k for k in old if k not in new],
            [k for k in new if k in old and new[k] != old[k]],
        )

    @staticmethod
    def codes_leaving(old_text, new_text):
        old, new = json.loads(old_text), json.loads(new_text)
        return sorted({v['filament_id'] for v in old.values()} - {v['filament_id'] for v in new.values()})

    @staticmethod
    def looks_like_base(text):
        """A message when the file behind the link is not a filament list, else None. Any built-in record may be ticked
        off on the tab, so only what every list of the plugin has is required: codes and QIDI PLA Rapido."""
        try:
            data = json.loads(text)
        except ValueError as e:
            return _('The file behind .qidi_filaments is not a filament list: %s') % e
        if not isinstance(data, dict):
            return _('The file behind .qidi_filaments is not a filament list: %s') % _('no filament records')
        for key, record in data.items():
            if not isinstance(record, dict) or not isinstance(record.get('filament_id'), str):
                return _('The file behind .qidi_filaments is not a filament list: %s') % (
                    _('"%s" has no filament_id') % key
                )
        if RAPIDO not in data:
            return _('The file behind .qidi_filaments is not a filament list: %s') % (_('no %s') % RAPIDO)
        return None
