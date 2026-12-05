"""Checks without Orca: uv run python -B -m unittest discover -s tests (from tools/orca_box_sync)."""

import importlib.util
import json
import os
import shutil
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)  # tools/orca_box_sync
sys.path[:0] = [HERE, os.path.join(ROOT, 'src'), ROOT]

import fake_orca

fake_orca.install()

import build
from qidi_box_sync.actions import BaseUpload, CodeEditor, SlotSync
from qidi_box_sync.filament_base import FactorySelection, FilamentBase
from qidi_box_sync.fluidd import ANCHOR, FluiddFix, copy_cfg_text, script_line
from qidi_box_sync.matching import ProfileMatcher
from qidi_box_sync.notes import CODE_LINE_RE, escape, unescape, with_code, with_variant
from qidi_box_sync.orca_app import OrcaApp, Profile
from qidi_box_sync.paths import Paths
from qidi_box_sync.printer import FIRMWARE, PLUS5_MODEL, Printer, link_cfg_text
from qidi_box_sync.tab import TabState
from qidi_box_sync.windows import Window

PARENTS = os.path.join(HERE, 'data', 'orca_parents')  # Orca 2.5.2 system profiles the mirror profiles inherit
MIRROR = os.path.join(HERE, 'data', 'mirror')  # the author's filament profiles of Orca
# the list made by tools/filament_export/export.py (now in to_delete/) and on the printer 26–27.11.2026: the reference
PRINTER_BASE = os.path.join(HERE, 'data', 'filament-0.4.reference.json')
# box_registry.json of Orca at the same time: the records of our filaments from that list, by code
REGISTRY = os.path.join(HERE, 'data', 'box_registry.reference.json')


def load(path):
    with open(path, encoding='utf-8', newline='') as f:
        return f.read()


PARENT_INDEX = {}


def resolve(name, index=PARENT_INDEX):
    """Settings of an Orca system profile with its parents, from the files export.py keeps (orca_parents/)."""
    for vendor in ('Qidi', 'OrcaFilamentLibrary'):
        if vendor not in index:
            listing = json.loads(load(os.path.join(PARENTS, vendor + '.json')))
            index[vendor] = {x['name']: vendor + '/' + x['sub_path'] for x in listing['filament_list']}
        if name in index[vendor]:
            d = json.loads(load(os.path.join(PARENTS, index[vendor][name])))
            cfg = resolve(d['inherits']) if d.get('inherits') else {}
            cfg.update(d)
            return cfg
    raise LookupError(name)


def mirror_profiles():
    """Our user profiles from data/mirror with the settings of their parents: those of the list on the printer
    (the reference) and those without a code; profiles coded after it would change the reference."""
    on_printer = json.loads(load(PRINTER_BASE))
    out = []
    for f in sorted(os.listdir(MIRROR)):
        if f.endswith('.json'):
            d = json.loads(load(os.path.join(MIRROR, f)))
            cfg = resolve(d['inherits']) if d.get('inherits') else {}
            cfg.update(d)
            profile = Profile(fake_orca.FakePreset(d['name'], cfg, user=True))
            if profile.base in on_printer or not profile.code_lines:
                out.append(profile)
    for name in ('Generic PLA @Qidi Q2 0.4 nozzle', 'QIDI PLA Rapido @Qidi Q2 0.4 nozzle'):
        out.append(Profile(fake_orca.FakePreset(name, system=True)))
    return out


def user_profile(base, notes, ftype='PLA'):
    """A user profile of the Q2 with the vendor from the name, the code line in the notes and the type."""
    config = {
        'filament_notes': [notes],
        'filament_vendor': [base.split()[0]],
        'filament_type': [ftype],
        'nozzle_temperature_initial_layer': ['220'],
    }
    return Profile(fake_orca.FakePreset(base + ' @Qidi Q2 0.4 nozzle', config, user=True))


class NotesTest(unittest.TestCase):
    def test_code_line_round_trip(self):
        cases = [
            ('', 'QFD04'),
            ('note', 'QFD04'),
            ('a\nbox_code: QFD01\nb "q" \\x;y', 'QFD09'),
            ('a\nbox_code: QFD01\nb', None),
            ('box_code:', 'QFD05'),
        ]
        for text, code in cases:
            out = with_code(text, code)
            self.assertEqual(unescape(escape(out)), out)
            self.assertEqual(CODE_LINE_RE.findall(out), [code] if code else [])
        self.assertEqual(with_code('note\nsecond', 'QFD04'), 'box_code: QFD04\nnote\nsecond')
        self.assertEqual(with_code('a\nbox_code: QFD01\nb', 'QFD09'), 'a\nbox_code: QFD09\nb')

    def test_profile_reads_serialized_notes(self):
        p = Profile(fake_orca.FakePreset('X @Qidi Q2 0.4 nozzle', {'filament_notes': ['line; one\nbox_code: QFD07']}))
        self.assertEqual(p.notes, 'line; one\nbox_code: QFD07')
        self.assertEqual(p.code, 'QFD07')
        self.assertEqual(p.base, 'X')


class NameTest(unittest.TestCase):
    def test_name_problems(self):
        def profile(name, vendor):
            return Profile(fake_orca.FakePreset(name, {'filament_vendor': [vendor]}, user=True))

        self.assertIsNone(profile('PLASKO PLA Basic @Qidi Q2 0.4 nozzle', 'PLASKO').name_problem())
        self.assertIn('two words', profile('PLASKO @Qidi Q2 0.4 nozzle', 'PLASKO').name_problem())
        self.assertIn('empty', profile('PLASKO PLA Basic @Qidi Q2 0.4 nozzle', '').name_problem())
        self.assertIn('"Generic"', profile('PLASKO PLA Basic @Qidi Q2 0.4 nozzle', 'Generic').name_problem())

    def test_misnamed_profile_keeps_its_record(self):
        """A misnamed profile is left out of the build, but the record of its code stays on the printer."""
        with tempfile.TemporaryDirectory() as orca_data:
            shutil.copyfile(REGISTRY, os.path.join(orca_data, 'box_registry.json'))
            Paths.orca_data = orca_data
            printer_text = load(PRINTER_BASE)
            factory = json.loads(FilamentBase.factory_text())
            keys = {k for k in json.loads(printer_text) if k in factory}
            profiles = mirror_profiles()
            for p in profiles:
                if p.base == 'Elegoo PLA Matte':
                    p.preset.config['filament_vendor'] = ['Generic']
            built = FilamentBase.build(profiles, FilamentBase.factory_text(), FilamentBase.registry_text(), keys)
            self.assertEqual(built.text, printer_text)
            self.assertEqual([name for name, _why in built.invalid], ['Elegoo PLA Matte'])


class FirmwareTest(unittest.TestCase):
    def test_firmware_from_the_screen_agent(self):
        answers = {
            '/server/extensions/list': {
                'result': {'agents': [{'name': 'OrcaSlicer', 'version': '1.0.0'}, {'name': 'QD_Q2', 'version': 'X'}]}
            },
            '/server/client/info': {'result': {'clients': [{'client_name': 'QD_Q2', 'client_version': 'Y'}]}},
        }

        class FakePrinter(Printer):
            def request(self, path, data=None, method=None, headers=None, timeout=10):
                if path not in answers:
                    raise OSError('no answer')
                return json.dumps(answers[path]).encode()

        printer = FakePrinter('1.2.3.4')
        answers['/server/extensions/list']['result']['agents'][1]['version'] = FIRMWARE
        self.assertIsNone(printer.unsupported())
        answers['/server/extensions/list']['result']['agents'][1]['version'] = '01.01.04.01'
        self.assertIn('01.01.04.01', printer.unsupported())
        del answers['/server/extensions/list']  # the spare source
        self.assertEqual(printer.firmware(), 'Y')
        answers.clear()  # the screen has not connected yet
        self.assertIsNone(printer.firmware())
        self.assertIsNotNone(printer.unsupported())

    def test_plus5_firmware_matches_only_the_selected_model(self):
        class FakePrinter(Printer):
            def request(self, path, *args, **kwargs):
                if path == '/printer/info':
                    return b'{"result":{"state":"ready"}}'
                return b'{"result":{"agents":[{"name":"QD_PLUS5","version":"01.01.02.02"}]}}'

        status = FakePrinter('1.2.3.4', PLUS5_MODEL).status()
        self.assertEqual(status['firmware'], {'version': '01.01.02.02', 'ok': True})
        self.assertIsNone(status['problem'])
        self.assertIsNotNone(FakePrinter('1.2.3.4').status()['problem'])


class AssignedTest(unittest.TestCase):
    def test_nonconsecutive_boxes_and_missing_sensors(self):
        box = {'box_count': 2, 'box0_is_online': 1, 'box3_is_online': 1}
        box['box3_filament_info_3_filament_id'] = 'QFA02'

        class FakePrinter(Printer):
            def request(self, path):
                assert path == '/printer/objects/list'
                return b'{"result":{"objects":["box_stepper slot0","box_stepper slot15"]}}'

            def query(self, objects):
                self.queried = objects
                return {
                    'multi_color_controller': {'box': box},
                    'box_stepper slot0': {'runout_button': 1},
                    'box_stepper slot15': {'runout_button': 0},
                }

        printer = FakePrinter('1.2.3.4', PLUS5_MODEL)
        slots = {s['label']: s for s in printer.slots()}
        self.assertIn('box_stepper%20slot15=runout_button', printer.queried)
        self.assertNotIn('box_stepper%20slot12=', printer.queried)
        self.assertEqual(list(slots), ['1A', '1B', '1C', '1D', '4A', '4B', '4C', '4D'])
        self.assertIs(slots['1A']['present'], False)
        self.assertIsNone(slots['4A']['present'])
        self.assertIs(slots['4D']['present'], True)
        self.assertEqual(printer.assigned()['QFA02']['slots'], ['4D'])

    def test_slots_and_external_spool(self):
        box = {'box_count': 1, 'box0_is_online': 1}
        for k, (code, name) in enumerate((('QFD02', 'PETG Basic'), ('QFD02', 'PETG Basic'), ('QFD01', ''), ('', ''))):
            box['box0_filament_info_%d_filament_id' % k] = code
            box['box0_filament_info_%d_vendor_str' % k] = 'PLASKO' if name else ''
            box['box0_filament_info_%d_filament_str' % k] = name
        extra = {'filament_info': {'filament_id': 'QFA00', 'vendor_str': 'QIDI', 'filament_str': 'PLA Basic'}}
        status = {'multi_color_controller': {'box': box, 'extra': extra}}

        class FakePrinter(Printer):
            def query(self, objects):
                return status

        printer = FakePrinter('1.2.3.4')
        assigned = printer.assigned()
        self.assertEqual(assigned['QFD02'], {'slots': ['1A', '1B'], 'name': 'PLASKO PETG Basic'})
        self.assertEqual(assigned['QFA00']['slots'], ['external spool'])
        self.assertEqual(printer.assigned_codes(), {'QFD01', 'QFD02', 'QFA00'})
        self.assertEqual(
            printer.describe_assigned(assigned, {'QFD02', 'QFA00'}),
            'external spool — QIDI PLA Basic (QFA00); 1A, 1B — PLASKO PETG Basic (QFD02)',
        )


class FilamentBaseTest(unittest.TestCase):
    def test_same_as_on_the_printer(self):
        """Our profiles give byte for byte the list export.py made and the printer has (mirror qidi_client/)."""
        with tempfile.TemporaryDirectory() as orca_data:
            shutil.copyfile(REGISTRY, os.path.join(orca_data, 'box_registry.json'))
            Paths.orca_data = orca_data
            printer_text = load(PRINTER_BASE)
            factory = json.loads(FilamentBase.factory_text())
            registry_text = FilamentBase.registry_text()

            # nothing chosen yet: the built-in filaments on the printer
            on_printer = {k for k in json.loads(printer_text) if k in factory}
            self.assertEqual(FactorySelection.keys(factory, printer_text), on_printer)
            keys = BaseUpload.factory_keys(factory, printer_text, set())
            built = FilamentBase.build(mirror_profiles(), FilamentBase.factory_text(), registry_text, keys)
            self.assertEqual(built.text, printer_text)
            self.assertEqual(built.registry_text, registry_text)

            # chosen on the tab: one Bambu added, Rapido unticked; a loaded Polymaker spool keeps its record
            bambu = next(k for k in factory if k.startswith('Bambu '))
            polymaker = next(k for k in factory if k.startswith('Polymaker '))
            FactorySelection.save((on_printer - {'QIDI PLA Rapido'}) | {bambu}, [])
            keys = BaseUpload.factory_keys(factory, printer_text, {factory[polymaker]['filament_id']})
            built = FilamentBase.build(mirror_profiles(), FilamentBase.factory_text(), registry_text, keys)
            add, remove, change = FilamentBase.changes(printer_text, built.text)
            self.assertEqual(set(add), {bambu, polymaker})
            self.assertEqual((remove, change), ([], []))

            # your filaments: one left out goes, unless it is loaded; one without a profile goes, unless loaded
            FactorySelection.save(on_printer, [])
            keys = BaseUpload.factory_keys(factory, printer_text, set())
            no_elegoo = [p for p in mirror_profiles() if p.base != 'Elegoo PLA Matte']
            qfd02 = 'QFD02'
            for profiles, skipped, loaded, gone in (
                (mirror_profiles(), {'PLASKO PETG Basic'}, set(), ['PLASKO PETG Basic']),
                (mirror_profiles(), {'PLASKO PETG Basic'}, {qfd02}, []),
                (no_elegoo, set(), set(), ['Elegoo PLA Matte']),
                (no_elegoo, set(), {'QFD01'}, []),
            ):
                built = FilamentBase.build(profiles, FilamentBase.factory_text(), registry_text, keys, skipped, loaded)
                self.assertEqual(FilamentBase.changes(printer_text, built.text), ([], gone, []))
                self.assertEqual(built.registry_text, registry_text)

    def test_any_list_the_plugin_sends_is_read_back(self):
        """Built-in records ticked off on the tab, Generic PLA among them: the plugin still takes the list it sent
        (a tester on 01.01.03.04 lost the tab after that); a file that is not a list is still refused."""
        factory_text = FilamentBase.factory_text()
        built = FilamentBase.build(
            [user_profile('Elegoo PLA Silk', 'box_code:'), user_profile('Elegoo PETG Rapid', 'box_code:', 'PETG')],
            factory_text,
            '{\n}\n',
            BaseUpload.factory_keys(json.loads(factory_text), factory_text, set()) & {'QIDI PLA Basic'},
        )
        self.assertEqual(
            set(json.loads(built.text)), {'QIDI PLA Basic', 'QIDI PLA Rapido', 'Elegoo PLA Silk', 'Elegoo PETG Rapid'}
        )
        self.assertIsNone(FilamentBase.looks_like_base(built.text))
        for text in ('', '[]', '{"QIDI PLA Rapido": {}}', '{"QIDI PLA Basic": {"filament_id": "QFA00"}}'):
            self.assertIsNotNone(FilamentBase.looks_like_base(text), text)

    def test_profile_with_nozzle_variants(self):
        """A profile with a temperature for each nozzle variant ("230,230,..." from Orca) goes into the list by the
        first one."""
        config = {
            'filament_notes': ['box_code:'],
            'filament_vendor': ['Elegoo'],
            'filament_type': ['PLA'],
            'nozzle_temperature_initial_layer': ['230'] * 6,
        }
        profile = Profile(fake_orca.FakePreset('Elegoo PLA Matte @Qidi Q2 0.4 nozzle', config, user=True))
        self.assertEqual(profile.preset.config_value('nozzle_temperature_initial_layer'), '230,230,230,230,230,230')
        factory_text = FilamentBase.factory_text()
        built = FilamentBase.build([profile], factory_text, '{\n}\n', set(json.loads(factory_text)))
        self.assertEqual(json.loads(built.text)['Elegoo PLA Matte']['nozzle_temperature'][1], 240)

    def test_renamed_profile_keeps_its_code(self):
        """A renamed profile keeps its code: the record of the code takes the new name, the old one leaves."""
        factory_text = FilamentBase.factory_text()
        registry = load(REGISTRY)  # QFD01 Elegoo PLA Matte
        built = FilamentBase.build(
            [user_profile('Elegoo PLA Silk', 'box_code: QFD01')], factory_text, registry, set(json.loads(factory_text))
        )
        listed, kept = json.loads(built.text), json.loads(built.registry_text)
        self.assertEqual(
            (listed['Elegoo PLA Silk']['filament_id'], kept['Elegoo PLA Silk']['filament_id']), ('QFD01', 'QFD01')
        )
        self.assertNotIn('Elegoo PLA Matte', listed)
        self.assertNotIn('Elegoo PLA Matte', kept)
        self.assertEqual(built.new_codes, [])

    def test_broken_codes_stop_the_build(self):
        """Codes that do not add up stop the build with the reason and what to do, and nothing goes to the printer."""
        profile = user_profile
        factory_text = FilamentBase.factory_text()
        factory = json.loads(factory_text)
        registry = load(REGISTRY)  # QFD01 Elegoo PLA Matte, QFD02 PLASKO PETG Basic, QFD03 U3PRINT ABS GeF
        qidi = factory['QIDI PLA Basic']['filament_id']
        for profiles, registry_text, why in (
            ([profile('Elegoo PLA Matte', 'box_code: QFD01\nbox_code: QFD02')], registry, 'box_code lines. Leave one.'),
            ([profile('Elegoo PLA Matte', 'box_code: QFD1')], registry, '"QFD1" in the notes is not a Box code'),
            (
                [profile('Elegoo PLA Matte', 'box_code: QFD02')],
                registry,
                'the notes have the code QFD02, but this filament was given QFD01 before',
            ),
            (
                [profile('Elegoo PLA Silk', 'box_code: QFD01'), profile('Elegoo PLA Matte', 'box_code:')],
                registry,
                'Code QFD01 is in "Elegoo PLA Silk", but it was given to "Elegoo PLA Matte". Give "Elegoo PLA Silk" a new',
            ),
            (
                [
                    profile('Elegoo PLA Silk', 'box_code: QFD09'),
                    profile('Elegoo PETG Rapid', 'box_code: QFD09', 'PETG'),
                ],
                registry,
                'One code in several profiles: QFD09 — Elegoo PLA Silk, Elegoo PETG Rapid.',
            ),
            (
                [profile('Elegoo PLA Silk', 'box_code: QFD01'), profile('Elegoo PLA Glow', 'box_code: QFD01')],
                registry,
                'One code in several profiles: QFD01 — Elegoo PLA Silk, Elegoo PLA Glow.',
            ),
            ([], registry.replace('"QFD03"', '"%s"' % qidi), 'filament "U3PRINT ABS GeF" has %s' % qidi),
            (
                [profile('Elegoo PEEK HT', 'box_code:', 'PEEK')],
                registry,
                'the built-in QIDI list has no "Generic PEEK"',
            ),
        ):
            with self.assertRaises(ValueError, msg=why) as caught:
                FilamentBase.build(profiles, factory_text, registry_text, set(factory))
            self.assertIn(why, str(caught.exception))


def variant_of(main, ending, notes=None, **config):
    """A copy of a profile with its own ending after " @" and box_variant in the notes (or the notes given)."""
    cfg = dict(main.preset.config, **config)
    cfg['filament_notes'] = [notes if notes is not None else main.notes + '\nbox_variant: yes']
    return Profile(fake_orca.FakePreset(main.name + ' ' + ending, cfg, user=True))


class VariantTest(unittest.TestCase):
    """A second profile of a filament with the code of the main one (box_variant): one record, the main on the slot."""

    def setUp(self):
        self.orca_data = tempfile.TemporaryDirectory()
        self.addCleanup(self.orca_data.cleanup)
        shutil.copyfile(REGISTRY, os.path.join(self.orca_data.name, 'box_registry.json'))
        Paths.orca_data = self.orca_data.name
        self.profiles = mirror_profiles()
        self.abs = next(p for p in self.profiles if p.base == 'U3PRINT ABS GeF')

    def test_notes_line(self):
        notes = 'a\nbox_code: QFD03\nb'
        on = with_variant(notes, True)
        self.assertEqual(on, 'a\nbox_code: QFD03\nbox_variant: yes\nb')
        self.assertEqual(with_variant(on, True), on)
        self.assertEqual(with_variant(on, False), notes)
        self.assertTrue(variant_of(self.abs, 'small').is_variant)
        self.assertFalse(self.abs.is_variant)

    def test_same_list_as_without_it(self):
        """The list with the variant is byte for byte the list without it, the registry too."""
        printer_text = load(PRINTER_BASE)
        factory_text = FilamentBase.factory_text()
        keys = {k for k in json.loads(printer_text) if k in json.loads(factory_text)}
        registry = FilamentBase.registry_text()
        without = FilamentBase.build(self.profiles, factory_text, registry, keys)
        small = variant_of(self.abs, 'small', fan_min_speed=['50'], fan_max_speed=['80'])
        built = FilamentBase.build(self.profiles + [small], factory_text, registry, keys)
        self.assertEqual(built.text, without.text)
        self.assertEqual(built.text, printer_text)
        self.assertEqual(built.registry_text, without.registry_text)
        self.assertEqual(built.new_codes, [])

    def test_broken_variants_stop_the_build(self):
        factory_text = FilamentBase.factory_text()
        keys = set(json.loads(factory_text))
        registry = FilamentBase.registry_text()
        alone = variant_of(self.abs, 'small')
        alone.name = 'U3PRINT ABS Fine @Qidi Q2 0.4 nozzle small'  # the name before " @" is not the main's
        for variant, why in (
            (alone, 'no main profile is named "U3PRINT ABS Fine" before " @"'),
            (variant_of(self.abs, 'small', 'box_code: QFD04\nbox_variant: yes'), 'a variant must have the code'),
            (variant_of(self.abs, 'small', nozzle_temperature_initial_layer=['250']), 'first layer temperature'),
        ):
            with self.assertRaises(ValueError, msg=why) as caught:
                FilamentBase.build(self.profiles + [variant], factory_text, registry, keys)
            self.assertIn(why, str(caught.exception))
        # the same name before " @" without the mark: two main profiles that differ, the hint says choose the main
        unmarked = variant_of(self.abs, 'small', 'box_code: QFD03', nozzle_temperature_initial_layer=['250'])
        with self.assertRaises(ValueError) as caught:
            FilamentBase.build(self.profiles + [unmarked], factory_text, registry, keys)
        self.assertIn('choose the main profile of U3PRINT ABS GeF', str(caught.exception))

    def test_slot_gets_the_main_profile(self):
        small = variant_of(self.abs, 'small')
        slot = {'code': 'QFD03', 'type': 'ABS'}
        matcher = ProfileMatcher(self.profiles + [small], {})
        self.assertEqual(matcher.find(slot), (self.abs.name, 'by profile code (box_code in the notes)'))
        profile, why = ProfileMatcher([small], {}).find(slot)
        self.assertIsNone(profile)
        self.assertIn('only variants have this code', why)
        # a variant of a QIDI filament without a main profile of yours: the system profile of the code
        qidi = Profile(
            fake_orca.FakePreset('QIDI PLA Basic @Qidi Q2 0.4 nozzle', {'filament_type': ['PLA']}, system=True)
        )
        mine = user_profile('QIDI PLA Basic', 'box_code: QFA00\nbox_variant: yes')
        codes = {'QFA00': {'profile': 'QIDI PLA Basic'}}
        self.assertEqual(ProfileMatcher([qidi, mine], codes).find({'code': 'QFA00', 'type': 'PLA'})[0], qidi.name)

    def test_sync_offers_the_variants(self):
        """One list a filament: the profile of the project first, then the slot's profile and its variants; a variant
        put into the project by hand stays chosen, the choice in the window goes into the project."""
        small = variant_of(self.abs, 'small')
        slot = {
            'present': True,
            'code': 'QFD03',
            'type': 'ABS',
            'color': '#FF88FF',
            'label': '1D',
            'vendor': 'U3PRINT',
            'name': 'ABS GeF',
        }
        printer = type('FakePrinter', (), {'problem': lambda self: None, 'slots': lambda self: [slot]})()
        now, plans, picks, put = [], [], {}, []
        for owner, name, value in (
            (OrcaApp, 'unsupported_model', lambda: None),
            (OrcaApp, 'printer', lambda: printer),
            (OrcaApp, 'project_filaments', lambda: list(now)),
            (OrcaApp, 'project_values', lambda key: ['#FF88FF'] if key == 'filament_colour' else ['ABS']),
            (OrcaApp, 'set_filament', lambda number, name: put.append((number, name))),
            (ProfileMatcher, 'for_printer', lambda: ProfileMatcher(self.profiles + [small], {})),
            (Window, 'plan', lambda rows, note, **kwargs: plans.append(rows) or dict(picks)),
        ):
            self.addCleanup(setattr, owner, name, getattr(owner, name))
            setattr(owner, name, staticmethod(value))
        now[:] = [small.name]
        self.assertEqual(SlotSync.run(auto=True).text, 'Nothing to change.')  # the auto-run keeps it, no window
        self.assertEqual(plans, [])
        picks[1] = small.name
        self.assertEqual(SlotSync.run().text, 'Nothing to change.')
        row = plans[0][0]
        self.assertEqual((row[3], row[6], row[8]), (small.name, [small.name, self.abs.name], self.abs.name))
        picks[1] = self.abs.name
        SlotSync.run()
        self.assertEqual(put, [(1, self.abs.name)])
        now[:] = ['Generic ABS @Qidi Q2 0.4 nozzle']
        picks[1] = small.name
        SlotSync.run()
        row = plans[-1][0]
        self.assertEqual(row[3], self.abs.name)  # the recommended one chosen
        self.assertEqual(row[6], ['Generic ABS @Qidi Q2 0.4 nozzle', self.abs.name, small.name])
        self.assertEqual(put[-1], (1, small.name))

    def editor_with(self, profiles):
        """CodeEditor over these profiles; the notes it would write go to the returned dict."""
        written = {}
        for name, value in (
            ('profiles', lambda: profiles),
            ('compatible_profiles', lambda: profiles),
            ('unsupported_model', lambda: None),
            ('project_filaments', lambda: [self.abs.name]),
            ('select_filament', lambda n, name: None),
            ('write_notes', lambda n, name, serialized: written.update({name: unescape(serialized)})),
        ):
            self.addCleanup(setattr, OrcaApp, name, getattr(OrcaApp, name))
            setattr(OrcaApp, name, staticmethod(value))
        self.addCleanup(setattr, Window, 'confirm', Window.confirm)
        Window.confirm = staticmethod(lambda *a, **k: True)
        return written

    def test_my_profiles_choose_the_main(self):
        """My profiles: two profiles of one name and code are one group, orange until the main one is chosen; the
        others then write box_variant and follow the code of the main one."""
        small = variant_of(self.abs, 'small', self.abs.notes)  # a fresh copy: the main's code, no mark yet
        written = self.editor_with(self.profiles + [small])
        rows = {r['name']: r for r in CodeEditor().rows}
        self.assertEqual(rows[small.name]['group'], rows[self.abs.name]['group'])
        self.assertFalse(rows[small.name]['main'] or rows[self.abs.name]['main'])
        self.assertIn('choose the main one', rows[small.name]['pick'])
        self.assertNotIn('variant:QFD03', [o[0] for o in rows[small.name]['options']])
        # the page sends a variant as "variant:<its main profile>"
        choices = {n: r['chosen'] for n, r in rows.items()}
        choices[small.name] = 'variant:' + self.abs.name
        CodeEditor().write(choices)
        self.assertEqual(written, {small.name: with_variant(self.abs.notes, True)})

        small.preset.config['filament_notes'] = [with_variant(self.abs.notes, True)]
        editor = CodeEditor()
        rows = {r['name']: r for r in editor.rows}
        self.assertTrue(rows[self.abs.name]['main'])
        self.assertFalse(rows[small.name]['main'])
        self.assertEqual(rows[small.name]['pick'], '')
        self.assertNotIn(small.name, editor.in_use.values())  # the code stays the main's
        self.assertEqual(editor.write(choices).text, 'No codes changed.')
        # a new code for the main one: its variant follows
        written.clear()
        editor.write(dict(choices, **{self.abs.name: 'new'}))
        code = CODE_LINE_RE.search(written[self.abs.name]).group(1)
        self.assertEqual(written[small.name], with_variant(with_code(self.abs.notes, code), True))

    def test_variants_without_the_main(self):
        """The main profile deleted: the variant is orange with the hint and stays a variant until one is chosen."""
        small = variant_of(self.abs, 'small')
        profiles = [p for p in self.profiles if p is not self.abs] + [small]
        written = self.editor_with(profiles)
        editor = CodeEditor()
        row = next(r for r in editor.rows if r['name'] == small.name)
        self.assertTrue(row['group'])
        self.assertFalse(row['main'])
        self.assertIn('only variants', row['pick'])
        choices = {r['name']: r['chosen'] for r in editor.rows}
        choices[small.name] = 'variant:'  # left as it is on the page
        self.assertEqual(editor.write(choices).text, 'No codes changed.')
        choices[small.name] = row['chosen']  # chosen as the main one
        editor.write(choices)
        self.assertEqual(written, {small.name: self.abs.notes})


FACTORY_INDEX = os.path.join(HERE, 'data', 'fluidd', 'index.factory.html')  # ~/fluidd/index.html of 01.01.03.04


class MatcherTest(unittest.TestCase):
    def test_wrong_material_with_the_right_code_is_rejected(self):
        preset = user_profile('Brand PETG', 'box_code: QFD01', 'PETG')
        slot = {'label': '1A', 'code': 'QFD01', 'type': 'ABS'}
        self.assertEqual(
            ProfileMatcher([preset], {}).find(slot),
            (None, 'Profile %s uses PETG, but slot 1A reports ABS.' % preset.name),
        )

    def test_hidden_system_profile(self):
        """A system profile not turned on in Orca is never put into the project: the slot is left alone, with why."""

        def system(name, visible=True):
            return Profile(fake_orca.FakePreset(name, {'filament_type': ['PLA']}, system=True, visible=visible))

        codes = {'QFA00': {'profile': 'QIDI PLA Basic'}}
        slot = {'code': 'QFA00', 'type': 'PLA'}
        generic = system('Generic PLA @Qidi Q2 0.4 nozzle')
        matcher = ProfileMatcher([system('QIDI PLA Basic @Qidi Q2 0.4 nozzle', visible=False), generic], codes)
        profile, how = matcher.find(slot)
        self.assertIsNone(profile)  # no Generic instead of the turned off profile
        self.assertIn('QIDI PLA Basic is not turned on in Orca', how)
        matcher = ProfileMatcher([system('QIDI PLA Basic @Qidi Q2 0.4 nozzle'), generic], codes)
        self.assertEqual(matcher.find(slot), ('QIDI PLA Basic @Qidi Q2 0.4 nozzle', 'by material code'))


class SyncRegressionTest(unittest.TestCase):
    def test_refresh_slots_reads_new_material_and_colour_without_loading_other_panels(self):
        asa = user_profile('QIDI ASA', 'box_code: QFB01', 'ASA')
        abs_rapido = user_profile('QIDI ABS Rapido', 'box_code: QFB54', 'ABS')
        printer = Mock(ip='printer.local')
        printer.status.return_value = {'online': True, 'firmware': {'ok': True}, 'problem': None}
        slot = dict(present=True, label='1B', code='QFB01', type='ASA', color='#FF362D', vendor='QIDI', name='ASA')
        printer.slots.side_effect = [
            [slot],
            [dict(slot, code='QFB54', type='ABS', color='#294FFF', name='ABS Rapido')],
        ]
        with (
            patch.object(OrcaApp, 'unsupported_model', return_value=None),
            patch.object(OrcaApp, 'printer', return_value=printer),
            patch.object(ProfileMatcher, 'for_printer', return_value=ProfileMatcher([asa, abs_rapido], {})),
        ):
            first = TabState.collect(slots_only=True)['slots'][0]
            second = TabState.collect(slots_only=True)['slots'][0]
        self.assertEqual((first['profile'], first['color']), (asa.name, '#FF362D'))
        self.assertEqual((second['profile'], second['color']), (abs_rapido.name, '#294FFF'))
        printer.assigned.assert_not_called()

    def test_filament_assignment_requires_orca_to_report_the_new_profile(self):
        filament = Mock()
        with (
            patch.object(sys.modules['orca'].host, 'preset', Mock(filament=filament), create=True),
            patch.object(OrcaApp, 'project_filaments', side_effect=[['Generic ABS'], ['QIDI ABS Rapido']]),
        ):
            with self.assertRaisesRegex(RuntimeError, 'Generic ABS'):
                OrcaApp.set_filament(1, 'QIDI ABS Rapido')
            OrcaApp.set_filament(1, 'QIDI ABS Rapido')
        self.assertEqual(filament.begin_update.return_value.commit.call_count, 2)

    def test_two_identical_spools_with_stale_project_colours(self):
        asa = user_profile('QIDI ASA', 'box_code: QFB01', 'ASA')
        current = ['Generic ABS', asa.name, asa.name, 'Generic ABS']
        colours = ['#000000', '#000000', '#00FF00', '#000000']
        types = ['ABS', 'ASA', 'ASA', 'ABS']
        slot = dict(present=True, label='1B', box=0, slot=1, code='QFB01', type='ASA',
                    color='#FF0000', vendor='QIDI', name='ASA')
        slots = [slot, dict(slot, label='1C', slot=2), dict(slot, label='1D', slot=3, present=None)]
        printer = type('FakePrinter', (), {'problem': lambda self: None, 'slots': lambda self: slots})()

        with (
            patch.object(OrcaApp, 'unsupported_model', return_value=None),
            patch.object(OrcaApp, 'printer', return_value=printer),
            patch.object(OrcaApp, 'project_filaments', return_value=current),
            patch.object(
                OrcaApp, 'project_values', side_effect=lambda key: colours if key == 'filament_colour' else types
            ),
            patch.object(OrcaApp, 'set_filament') as apply,
            patch.object(ProfileMatcher, 'for_printer', return_value=ProfileMatcher([asa], {})),
            patch.object(Window, 'plan') as dialog,
            patch.object(SlotSync, 'ignore_until', 0),
        ):
            SlotSync.run(auto=True)
            self.assertIn('copy Box colours', SlotSync.run().text)
            dialog.assert_not_called()
            apply.assert_not_called()

            current[1:3] = ['Generic ASA', 'Generic ASA']
            dialog.return_value = None
            self.assertEqual(SlotSync.run(direct=True).text, 'Cancelled.')
            apply.assert_not_called()
            rows, note = dialog.call_args.args
            self.assertEqual([row[0].split()[2] for row in rows[1:3]], ['1B', '1C'])
            self.assertEqual([row[1] for row in rows], ['', '#FF0000', '#FF0000', ''])
            self.assertEqual(dialog.call_args.kwargs['project_colours'], ['000000', '000000', '00FF00', '000000'])
            self.assertIn('Filaments with a different Box colour: 2, 3.', note)

            dialog.return_value = {2: asa.name, 3: 'Generic ASA'}
            SlotSync.run(direct=True)
            apply.assert_called_once_with(2, asa.name)
            apply.reset_mock()

            dialog.return_value = {2: asa.name, 3: asa.name}
            result = SlotSync.run(direct=True)
            self.assertIn('Filaments with a different Box colour: 2, 3.', result.text)
            self.assertEqual([entry.args for entry in apply.call_args_list], [(2, asa.name), (3, asa.name)])
            apply.reset_mock()
            dialog.reset_mock()

            # Orca's own sync populates the project colours before the plugin runs.
            colours[1:3] = ['#FF0000', '#FF0000']
            self.assertEqual(SlotSync.run(auto=True).level, 'quiet')
            self.assertEqual([entry.args for entry in apply.call_args_list], [(2, asa.name), (3, asa.name)])
            dialog.assert_not_called()

    def test_box_preview_preserves_slot_numbers_across_material_types_and_boxes(self):
        asa = user_profile('QIDI ASA', 'box_code: QFB01', 'ASA')
        abs_rapido = user_profile('QIDI ABS Rapido', 'box_code: QFB54', 'ABS')
        current = [abs_rapido.name, asa.name, asa.name, abs_rapido.name]
        colours = ['060606', 'FF6677', 'BD8330', '060606']
        slot_b = dict(present=True, label='1B', box=0, slot=1, code='QFB01',
                      type='ASA', color='#58F900', vendor='QIDI', name='ASA')
        slot_c = dict(slot_b, label='1C', slot=2, code='QFB54', type='ABS',
                      color='#99DDFF', name='ABS Rapido')
        slots = [
            dict(slot_b, label='2B', box=1),
            slot_c,
            dict(slot_b, label='1A', slot=0, present=False),
            slot_b,
            dict(slot_b, label='1D', slot=3, present=False),
        ]
        with (
            patch.object(OrcaApp, 'project_values', return_value=[]),
            patch.object(OrcaApp, 'set_filament') as apply,
            patch.object(Window, 'plan', return_value={2: asa.name, 3: abs_rapido.name, 6: asa.name}) as dialog,
            patch.object(SlotSync, 'ignore_until', 0),
            patch.object(SlotSync, 'applied', 0),
        ):
            matcher = ProfileMatcher([asa, abs_rapido], {})
            SlotSync.apply_box_profiles(slots, matcher, current, colours)
        rows, _ = dialog.call_args.args
        self.assertEqual(
            [row[0].split('  ')[0] for row in rows],
            ['1 ← 1A', '2 ← 1B', '3 ← 1C', '4 ← 1D', '5', '6 ← 2B'],
        )
        self.assertEqual([row[1] for row in rows], ['', '#58F900', '#99DDFF', '', '', '#58F900'])
        self.assertEqual(rows[0][3:5], (abs_rapido.name, 'empty'))
        self.assertEqual(rows[5][4], 'No material at this position in Orca')
        apply.assert_called_once_with(3, abs_rapido.name)

    def test_normalized_orca_type_and_ambiguous_slots(self):
        current = 'Generic PETG'
        cf = user_profile('Brand PETG-CF', 'box_code: QFD01', 'PETG-CF')
        plain = user_profile('Brand PETG', 'box_code: QFD02', 'PETG')
        slots = [dict(present=True, label='1A', code='QFD01', type='PETG-CF', color='#000000', vendor='Brand', name='CF')]
        printer = type('FakePrinter', (), {'problem': lambda self: None, 'slots': lambda self: slots})()

        with (
            patch.object(OrcaApp, 'unsupported_model', return_value=None),
            patch.object(OrcaApp, 'printer', return_value=printer),
            patch.object(OrcaApp, 'project_filaments', return_value=[current]),
            patch.object(
                OrcaApp, 'project_values', side_effect=lambda key: ['#000000' if key == 'filament_colour' else 'PETG']
            ),
            patch.object(OrcaApp, 'set_filament') as apply,
            patch.object(ProfileMatcher, 'for_printer', return_value=ProfileMatcher([cf, plain], {})),
            patch.object(Window, 'plan', side_effect=lambda rows, note, **kwargs: {1: rows[0][3]}) as dialog,
            patch.object(SlotSync, 'ignore_until', 0),
        ):
            SlotSync.run(auto=True)
            apply.assert_called_once_with(1, cf.name)
            apply.reset_mock()

            slots.append(dict(slots[0], label='4D', code='QFD02', type='PETG', name='Plain'))
            for _ in range(2):
                dialog.reset_mock()
                SlotSync.run(auto=True)
                dialog.assert_not_called()
                SlotSync.run()
                row = dialog.call_args.args[0][0]
                self.assertEqual(row[3], current)
                self.assertEqual(set(row[6]), {current, cf.name, plain.name})
                self.assertIn('1A', row[2])
                self.assertIn('4D', row[2])
                slots.reverse()
            apply.assert_not_called()
            dialog.side_effect = None
            dialog.return_value = {1: plain.name}
            SlotSync.run()
            apply.assert_called_once_with(1, plain.name)


class FluiddTest(unittest.TestCase):
    @unittest.skipUnless(os.path.exists(FACTORY_INDEX), 'no unpacked firmware 01.01.03.04 here')
    def test_factory_part(self):
        """Our line is recognised and taken out; any other change of index.html means "not the factory Fluidd"."""
        index = load(FACTORY_INDEX)
        self.assertEqual(FluiddFix.factory_part(index), index)
        ours = index.replace(ANCHOR, ANCHOR + script_line('box'), 1)
        self.assertIn('box.js?v=34be958a"', ours)  # MD5 of "box"
        self.assertEqual(FluiddFix.factory_part(ours), index)
        no_version = ANCHOR + '    <script defer src="./qidi_box_sync/box.js"></script>\n'
        self.assertEqual(FluiddFix.factory_part(index.replace(ANCHOR, no_version, 1)), index)
        self.assertIsNone(FluiddFix.factory_part(ours.replace('</body>', '<script></script></body>')))

    @unittest.skipUnless(os.path.exists(FACTORY_INDEX), 'no unpacked firmware 01.01.03.04 here')
    def test_overview(self):
        """What the tab says for each state of the printer's Fluidd and Moonraker."""
        index = load(FACTORY_INDEX)
        with tempfile.TemporaryDirectory() as data:
            for folder, name, text in (
                ('fluidd', 'box.js', 'box'),
                ('moonraker', 'metadata.py', 'ours, by the QIDI Box Sync project'),
                ('moonraker', 'metadata.factory', 'factory'),
            ):
                os.makedirs(os.path.join(data, folder), exist_ok=True)
                with open(os.path.join(data, folder, name), 'w', encoding='utf-8', newline='') as f:
                    f.write(text)
            self.addCleanup(setattr, Paths, 'data', Paths.data)  # the other tests read the plugin's data
            Paths.data = data
            ours_index = index.replace(ANCHOR, ANCHOR + script_line('box'), 1)
            old_index = index.replace(ANCHOR, ANCHOR + script_line('old box'), 1)
            box = '.qidi_fluidd/qidi_box_sync/box.js'
            ours = 'ours, by the QIDI Box Sync project'
            # meta: our metadata.py last put into Moonraker (in .qidi_box_sync/); none — Moonraker has its own
            for files, text, can_install, can_remove in (
                ({}, 'connect the plugin to the printer first', True, False),
                ({'index': index}, 'Not installed.', True, False),
                ({'index': ours_index, 'meta': ours, box: 'box'}, 'Installed.', False, True),
                ({'index': old_index, 'meta': ours, box: 'old box'}, 'box.js, index.html.', True, True),
                ({'index': index, 'meta': ours}, 'box.js, index.html.', True, True),
                ({'index': ours_index, box: 'box'}, ': metadata.py.', True, True),
                ({'index': ours_index, 'meta': 'older', box: 'box'}, ': metadata.py.', True, True),
                ({'index': index + '<!-- -->'}, 'Fluidd on the printer', False, False),
            ):
                paths = {
                    '.qidi_fluidd/index.html': files.get('index'),
                    '.qidi_box_sync/metadata.py': files.get('meta'),
                }
                paths[box] = files.get(box)

                class FakePrinter(Printer):
                    def read_config(self, path, paths=paths):
                        return paths.get(path)

                out = FluiddFix.overview(FakePrinter('1.2.3.4'))
                self.assertIn(text, out['text'], files)
                self.assertEqual((out['can_install'], out['can_remove']), (can_install, can_remove), files)

    def test_link_file(self):
        """The helper file for the filament list link stays as shown to the author; more links, more commands."""
        self.assertEqual(
            link_cfg_text(['.qidi_filaments'], '/home/mks'),
            '# Written by the OrcaSlicer plugin QIDI Box Sync to make the .qidi_filaments link; it deletes this file '
            'right after.\n[gcode_shell_command QIDI_BOX_SYNC_LINK]\ncommand: ln -sn '
            '/home/mks/QIDI_Client/resource/filament_config /home/mks/printer_data/config/.qidi_filaments\n'
            'timeout: 5\nverbose: False\n',
        )
        two = link_cfg_text(['.qidi_fluidd', '.qidi_filaments'], '/home/mks')
        self.assertIn('[gcode_shell_command QIDI_BOX_SYNC_LINK]\ncommand: ln -sn /home/mks/fluidd ', two)
        self.assertIn('[gcode_shell_command QIDI_BOX_SYNC_LINK_2]\ncommand: ln -sn /home/mks/QIDI_Client/', two)

    def test_copy_file(self):
        """Moonraker's metadata.py is replaced by a shell command, only over the factory file or one of ours."""
        text = copy_cfg_text('metadata.py', '/home/mks')
        self.assertIn('cp /home/mks/printer_data/config/.qidi_box_sync/metadata.py metadata.py', text)
        self.assertIn("grep -q 'by the QIDI Box Sync project' metadata.py", text)
        self.assertIn('fea5d8481843b83a44d7d3a4d289052d  metadata.py', text)
        self.assertIn('verbose: True', text)
        self.assertNotIn(';', text.split('command: ')[1])  # Klipper's config takes " ;" for a comment

    def test_plus5_helper_paths(self):
        printer = Printer('1.2.3.4', PLUS5_MODEL)
        links = link_cfg_text(['.qidi_fluidd', '.qidi_filaments'], printer.home)
        self.assertIn('ln -sn /home/qidi/fluidd /home/qidi/printer_data/config/.qidi_fluidd', links)
        self.assertIn('/home/qidi/QIDI_Client/resource/filament_config', links)
        copy = copy_cfg_text('metadata.factory', printer.home)
        self.assertIn('cd /home/qidi/moonraker/moonraker/components/file_manager', copy)
        self.assertIn('cp /home/qidi/printer_data/config/.qidi_box_sync/metadata.factory metadata.py', copy)


class BuildTest(unittest.TestCase):
    def test_built_plugin_loads(self):
        """The built file loads, and speaks Russian from locale/ru.json next to it, as in the plugin folder."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, '_built_plugin.py')
            with open(path, 'w', encoding='utf-8') as f:
                f.write(build.build())
            os.makedirs(os.path.join(tmp, 'locale'))
            with open(os.path.join(tmp, 'locale', 'ru.json'), 'w', encoding='utf-8') as f:
                json.dump(build.compiled_ru()[0], f, ensure_ascii=False)
            spec = importlib.util.spec_from_file_location('_built_plugin', path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            self.assertTrue(hasattr(module, 'QidiBoxSync'))
            self.assertTrue(hasattr(module, 'BoxTab'))
            module.Lang.code = 'ru'
            self.assertEqual(module._('User presets:'), 'Пользовательские:')


if __name__ == '__main__':
    unittest.main()
