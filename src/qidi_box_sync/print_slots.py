"""Confirmed QIDI Box assignments for Orca's G-code post-processing step."""

import html
import os
import re
import tempfile
from pathlib import Path

import orca

from .i18n import _
from .orca_app import OrcaApp
from .printer import MAX_BOXES
from .windows import Window, para, pre


class PrintSlots:
    title = 'QIDI Box print slots'
    approval = None
    config_keys = (
        'printer_model',
        'printer_settings_id',
        'print_host',
        'filament_settings_id',
        'filament_colour',
        'filament_type',
    )
    max_slots = MAX_BOXES * 4

    @staticmethod
    def slot_identity(slot):
        return slot['code'], slot['type'], slot['color']

    @staticmethod
    def command(tool, slot):
        return f'SAVE_VARIABLE VARIABLE=value_t{tool} VALUE="\'slot{slot}\'"'

    @classmethod
    def confirm(cls):
        cls.approval = None
        problem = OrcaApp.unsupported_model()
        if problem:
            raise ValueError(problem)
        printer = OrcaApp.printer()
        if problem := printer.problem():
            raise ValueError(problem)
        names = OrcaApp.project_filaments()
        bundle = orca.host.preset_bundle()
        signature = tuple(bundle.full_config_value(key) for key in cls.config_keys)
        slots = {s['box'] * 4 + s['slot']: s for s in printer.slots() if s['present'] and s['code']}
        if not slots:
            raise ValueError(_('No occupied Box slots with filament codes.'))
        options = '<option value="">—</option>' + ''.join(
            '<option value="%d">%s</option>'
            % (number, html.escape(' · '.join((slot['label'], slot['code'], slot['name']))))
            for number, slot in slots.items()
        )
        rows = ''.join(
            '<tr><td>%d (T%d) — %s</td><td><select data-tool="%d">%s</select></td></tr>'
            % (tool + 1, tool, html.escape(name), tool, options)
            for tool, name in enumerate(names[: cls.max_slots])
        )
        title = _('QIDI Box print slots')
        body = para(_('Choose a Box slot for each filament used in the print.')) + '<table>%s</table>' % rows
        submit = (
            'var picks = {}; document.querySelectorAll("[data-tool]").forEach(function (s) {'
            ' if (s.value !== "") picks[s.dataset.tool] = Number(s.value); });'
            ' orca.submit({ok: true, picks: picks});'
        )
        choice = Window.show(Window.page(title, body, _('Apply'), ok_js=submit), 820, min(800, 200 + 44 * len(names)))
        if not choice or not choice.get('ok'):
            return _('Cancelled.')
        picks = {int(tool): slot for tool, slot in choice['picks'].items()}
        if not picks or any(
            not 0 <= tool < min(len(names), cls.max_slots) or slot not in slots for tool, slot in picks.items()
        ):
            raise ValueError(_('Choose at least one occupied Box slot.'))
        commands = '\n'.join(cls.command(tool, slot) for tool, slot in sorted(picks.items()))
        note = _('These assignments will be written into the G-code when this process uses QIDI Box print slots.')
        if not Window.confirm(title, para(note) + pre(commands), _('Apply'), height=330):
            return _('Cancelled.')
        cls.approval = printer, signature, picks, {slot: cls.slot_identity(slots[slot]) for slot in picks.values()}
        return _('Box print slots confirmed.')

    @classmethod
    def postprocess(cls, ctx):
        approval = cls.approval
        if approval is None:
            raise ValueError(_('Confirm QIDI Box print slots in Plugins before exporting this process.'))
        printer, signature, picks, expected = approval
        if tuple(ctx.config_value(key) for key in cls.config_keys) != signature:
            raise ValueError(_('The printer or project filaments changed. Confirm the Box print slots again.'))
        live = {s['box'] * 4 + s['slot']: cls.slot_identity(s) for s in printer.slots() if s['present']}
        if any(live.get(slot) != identity for slot, identity in expected.items()) or cls.approval is not approval:
            raise ValueError(_('The Box slots changed. Confirm the Box print slots again.'))
        path = Path(ctx.gcode_path)
        original = path.read_bytes()
        updated = cls.insert_assignments(original, picks)
        if updated is original:
            return
        # Write to the export directory first so an interrupted write leaves Orca's working copy intact.
        with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as temp:
            temporary = Path(temp.name)
            try:
                temp.write(updated)
                temp.close()
                os.replace(temporary, path)
            finally:
                temporary.unlink(missing_ok=True)

    @classmethod
    def insert_assignments(cls, gcode, picks):
        start = re.compile(rb'^[ \t]*(?:PRINT_START|BOX_PRINT_START)(?=[ \t;\r\n]|$)([^;\r\n]*)', re.MULTILINE)
        tool_change = re.compile(rb'^[ \t]*T([0-9]+)(?=[ \t;\r\n]|$)', re.MULTILINE)
        first_start = start.search(gcode)
        if first_start is None:
            raise ValueError(_('The G-code has no PRINT_START or BOX_PRINT_START.'))
        first_tool = tool_change.search(gcode)
        insert_at = min(first_start.start(), first_tool.start()) if first_tool else first_start.start()
        tools = {int(match[1]) for match in tool_change.finditer(gcode)}
        for match in start.finditer(gcode):
            extruder = re.search(rb'(?:^|[ \t])EXTRUDER=([^ \t]*)', match[1], re.IGNORECASE)
            if extruder and not extruder[1].isdigit():
                raise ValueError(_('The start G-code has an invalid EXTRUDER value.'))
            tools.add(int(extruder[1]) if extruder else 0)
        missing = tools - picks.keys()
        if missing:
            raise ValueError(_('Choose a Box slot for: %s.') % ', '.join(f'T{tool}' for tool in sorted(missing)))
        existing = re.finditer(
            rb'^[ \t]*SAVE_VARIABLE[ \t]+(?P<args>[^;\r\n]*)',
            gcode,
            re.MULTILINE | re.IGNORECASE,
        )
        assigned = set()
        for match in existing:
            args = match['args']
            variable = re.search(rb'(?:^|[ \t])VARIABLE=value_t([0-9]+)(?=[ \t]|$)', args, re.IGNORECASE)
            if not variable or (tool := int(variable[1])) not in tools:
                continue
            value = re.search(rb"""(?:^|[ \t])VALUE=(?:"'slot([0-9]+)'"|'"slot([0-9]+)"')(?=[ \t]|$)""", args)
            if value is None or int(value[1] or value[2]) != picks[tool]:
                raise ValueError(_('The G-code already assigns T%d to a different Box slot.') % tool)
            if match.start() < insert_at:
                assigned.add(tool)
        if tools == assigned:
            return gcode
        eol = b'\r\n' if b'\r\n' in gcode else b'\n'
        commands = eol.join(cls.command(tool, picks[tool]).encode('ascii') for tool in sorted(tools - assigned))
        return gcode[:insert_at] + commands + eol + gcode[insert_at:]
