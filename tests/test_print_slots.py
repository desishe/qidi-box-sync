"""Offline checks for the G-code sent with confirmed Box assignments."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import fake_orca

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
if 'orca' not in sys.modules:
    fake_orca.install()

from qidi_box_sync.plugin import PrintSlotPostProcessor
from qidi_box_sync.print_slots import PrintSlots


class PrintSlotsTest(unittest.TestCase):
    def test_assigns_initial_and_changed_tools_before_first_use(self):
        source = b'; header\r\nT1\r\nBOX_PRINT_START EXTRUDER=1 ; hotend\r\nT3 ; change\r\n'
        self.assertEqual(
            PrintSlots.insert_assignments(source, {0: 0, 1: 3, 3: 12}),
            b'; header\r\nSAVE_VARIABLE VARIABLE=value_t1 VALUE="\'slot3\'"\r\n'
            b'SAVE_VARIABLE VARIABLE=value_t3 VALUE="\'slot12\'"\r\n' + source[len(b'; header\r\n') :],
        )

    def test_unassigned_tools_and_existing_assignments_prevent_export(self):
        with self.assertRaisesRegex(ValueError, 'T0'):
            PrintSlots.insert_assignments(b'PRINT_START\nT1\n', {1: 2})
        with self.assertRaisesRegex(ValueError, 'different Box slot'):
            PrintSlots.insert_assignments(b'PRINT_START\nSAVE_VARIABLE VARIABLE=value_t0 VALUE="\'slot1\'"\n', {0: 2})

    def test_keeps_a_matching_assignment_already_before_the_start(self):
        source = b'SAVE_VARIABLE VARIABLE=value_t0 VALUE=\'"slot3"\'\nPRINT_START\nT0\n'
        self.assertIs(PrintSlots.insert_assignments(source, {0: 3}), source)

    def test_postprocess_validates_slots_and_preserves_working_file_on_error(self):
        slot = {'box': 0, 'slot': 3, 'code': 'QFA01', 'type': 'PLA', 'color': '#FF0000', 'present': True}
        printer = SimpleNamespace(slots=lambda: [slot])
        config = dict.fromkeys(PrintSlots.config_keys, 'preset')
        approval = printer, tuple(config.values()), {0: 3}, {3: PrintSlots.slot_identity(slot)}
        with tempfile.TemporaryDirectory() as tmp, patch.object(PrintSlots, 'approval', approval):
            path = Path(tmp) / 'print.gcode'
            original = b'; header\nPRINT_START BED=55\nT0\n'
            path.write_bytes(original)
            ctx = SimpleNamespace(config_value=config.get, gcode_path=path)
            config['print_host'] = 'another printer'
            with self.assertRaisesRegex(ValueError, 'printer or project'):
                PrintSlots.postprocess(ctx)
            config['print_host'] = 'preset'
            slot['present'] = False
            with self.assertRaisesRegex(ValueError, 'slots changed'):
                PrintSlots.postprocess(ctx)
            self.assertEqual(path.read_bytes(), original)
            slot['present'] = True
            ctx.step = 'psGCodePostProcess'
            PrintSlotPostProcessor().execute(ctx)
            self.assertEqual(
                path.read_bytes(),
                b'; header\nSAVE_VARIABLE VARIABLE=value_t0 VALUE="\'slot3\'"\nPRINT_START BED=55\nT0\n',
            )
