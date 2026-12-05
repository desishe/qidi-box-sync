"""The three things the plugin does. The tab, the Plugins dialog commands and the auto-run all call these."""

import collections
import difflib
import html
import json
import os
import re
import time

import orca

from .filament_base import RAPIDO, FactorySelection, FilamentBase, vendor_of
from .i18n import _
from .matching import ProfileMatcher, orca_material_type
from .notes import OUR_LETTER, base_name_of, escape, norm_colour, with_code, with_variant
from .orca_app import OrcaApp
from .paths import Paths, read_json
from .printer import FLUIDD_LINK, LINK, LINK_CFG, LINK_CFG_DIR, link_cfg_text
from .windows import Window, para, pre, warn

Result = collections.namedtuple('Result', 'text level')  # level: 'quiet' — show nothing, 'info', 'error'


class Progress:
    """What a long step is doing, for the tab while it waits; the tab sets show(), elsewhere nothing is shown."""

    show = staticmethod(lambda text: None)


class SlotSync:
    """Puts the profile matched by each slot's code into the project filament that came from that slot.

    Orca's sync gives each filament the colour and type of its slot and keeps no link to the slot: slot order when
    the project is empty, its own type + colour matching when a model is on the plate. The slot is found back by
    colour and type."""

    ignore_until = 0.0  # our own begin_update fires PresetSelected too — the auto-run must not react to it
    applied = 0

    @classmethod
    def run(cls, auto=False, use_slot_link=False, direct=False):
        """auto — right after Orca's sync: quiet unless the project looks like that sync's result."""
        cls.applied = 0
        quiet_or_error = 'quiet' if auto else 'error'
        bad = OrcaApp.unsupported_model()
        if bad:
            return Result(bad, quiet_or_error)
        printer = OrcaApp.printer()
        problem = printer.problem()
        if problem:
            return Result(problem, quiet_or_error)
        try:
            slots = printer.slots()
        except (OSError, ValueError, KeyError) as e:  # network, JSON, an answer without the Box objects
            return Result(_('Could not read the printer %s: %s') % (printer.ip, e), quiet_or_error)
        matcher = ProfileMatcher.for_printer()
        current = OrcaApp.project_filaments()
        colours = [norm_colour(c) for c in OrcaApp.project_values('filament_colour')]
        if direct:
            return cls.apply_box_profiles(slots, matcher, current, colours)
        project_types = [str(value).strip().strip('"').upper() for value in OrcaApp.project_values('filament_type')]
        types = [orca_material_type(material) for material in project_types]
        like = [
            [
                s
                for s in slots
                if s['present'] and c and ft and norm_colour(s['color']) == c and orca_material_type(s['type']) == ft
            ]
            for c, ft in zip(colours, types, strict=False)
        ]
        # Orca may keep project filaments that were not part of the sync.
        if auto and not any(like[:len(current)]):
            return Result(_('The project does not look like a filament sync result, left alone.'), 'quiet')

        if not auto and not any(like) and any(slot['present'] for slot in slots):
            return Result(cls.colour_sync_hint(), 'info')

        rows, plan, matched = [], [], []
        used = set()  # slots already given to a filament of the project
        for i, now in enumerate(current):
            found = [s for s in (like[i] if i < len(like) else []) if s['label'] not in used]
            materials = {(s['code'], s['type'], s['vendor'], s['name']) for s in found}
            if len(materials) > 1 or (use_slot_link and len(found) > 1):
                rows.append(cls.ambiguous_row(i + 1, now, found, matcher, use_slot_link))
                continue
            target = None
            if found:
                s = found[0]
                used.add(s['label'])
                target, how = matcher.find(s)
                # the list in the window: the profile of the project first, then the profile of the slot and its
                # variants; a variant already in the project (put there by hand) stays chosen
                related = cls.related_profiles(matcher, s, target)
                options = [now] + [n for n in related if n != now] if target else []
                pick = now if now in related else target
                rows.append(
                    (
                        '%d ← %s  %s' % (i + 1, s['label'], s['code']),
                        '#' + s['color'].lstrip('#')[:6],
                        '%s %s' % (s['vendor'], s['name']),
                        pick or now,
                        how,
                        target is None,  # no profile for the slot: red in the window
                        options,
                        now,
                        target,
                    )
                )
                if target:
                    matched.append((i + 1, pick, s))
                target = pick
            else:
                rows.append(
                    (
                        '%d' % (i + 1),
                        '',
                        '',
                        now,
                        _('slot not found'),
                        True,
                        [],
                        now,
                        '',
                    )
                )
            if target and target != now:
                plan.append((i + 1, target))
        if auto:
            if not plan:
                return Result(_('Nothing to change.'), 'quiet')
        else:
            plan = cls.review(rows, plan, current, colours)
            if isinstance(plan, Result):
                return plan

        if use_slot_link:
            picked = dict(plan)
            return cls.slot_link([(n, picked[n], slot) for n, _name, slot in matched if n in picked])
        return cls.apply_profiles(plan, auto)

    @classmethod
    def apply_box_profiles(cls, slots, matcher, current, colours):
        """Review each physical slot at its own position in the project."""
        slots_by_number = {4 * slot['box'] + slot['slot'] + 1: slot for slot in slots}
        row_count = max(len(current), max(slots_by_number, default=0))
        mixed = OrcaApp.project_values('filament_is_mixed')
        rows = []
        matched = {}
        different_colours = []
        for index in range(row_count):
            number = index + 1
            now = current[index] if index < len(current) else ''
            slot = slots_by_number.get(number)
            if slot is None:
                rows.append((str(number), '', '', now or '—', _('slot not found'), True, [], now, ''))
                continue
            label = '%d ← %s' % (number, slot['label'])
            if not slot['present']:
                reason = _('slot sensor unavailable') if slot['present'] is None else _('empty')
                rows.append((label, '', '', now or '—', reason, slot['present'] is None, [], now, ''))
                continue

            target, reason = matcher.find(slot, allow_generic=False)
            slot_colour = norm_colour(slot['color'])
            swatch = '#' + slot_colour if slot_colour else ''
            label += '  ' + slot['code']
            printer_material = '%s %s' % (slot['vendor'], slot['name'])
            if index >= len(current):
                reason = _('No material at this position in Orca')
            elif index < len(mixed) and str(mixed[index]).lower() in ('1', 'true'):
                reason = _('Mixed material in Orca')
            elif target:
                related = cls.related_profiles(matcher, slot, target)
                pick = now if now in related else target
                matched[number] = pick
                if index < len(colours) and slot_colour != colours[index]:
                    different_colours.append(str(number))
                rows.append((
                    label, swatch, printer_material, pick, reason, False,
                    list(dict.fromkeys([now, *related])), now, target,
                ))
                continue
            rows.append((label, swatch, printer_material, now or target or '—', reason, True, [], now, ''))

        notes = []
        if different_colours:
            notes.append(
                _('Orca does not let the plugin set project colours. Filaments with a different Box colour: %s.')
                % ', '.join(different_colours)
            )
        hint = _('Choose a profile for each filament: the one marked "now" leaves it as it is. Colours stay as they are.')
        picks = Window.plan(rows, ' '.join([hint, *notes]), project_colours=colours)
        if picks is None:
            return Result(_('Cancelled.'), 'quiet')

        plan = cls.picked_profiles(rows, current, picks)
        changed = dict(plan)
        unchanged = [
            _('Filament %d already uses %s.') % (n, name)
            for n, name in sorted(matched.items())
            if n not in changed and current[n - 1] == name
        ]
        result = cls.apply_profiles(plan, auto=False) if plan else Result(_('Nothing to change.'), 'info')
        report = [*unchanged, *notes]
        if plan or not report:
            report.insert(0, result.text)
        message = '\n'.join(report)
        return Result(message, result.level)

    @staticmethod
    def related_profiles(matcher, slot, target):
        if not target:
            return []
        return [target] + [
            p.name
            for p in matcher.profiles
            if p.is_variant and p.code == slot['code'] and p.base == base_name_of(target)
            and matcher.type_matches(p, slot)
        ]

    @staticmethod
    def colour_sync_hint():
        return _(
            'To copy Box colours, use Orca’s filament sync in Prepare. '
            'QIDI Box Sync then applies the matching profiles automatically.'
        )

    @classmethod
    def review(cls, rows, plan, current, colours):
        choices = any(len(r[6]) > 1 for r in rows)
        bad = any(r[5] for r in rows)
        if not plan and not bad and not choices:
            return Result(_('Nothing to change.'), 'info')
        note = (
            _('Choose a profile for each filament: the one marked "now" leaves it as it is. Colours stay as they are.')
            if choices
            else _('Nothing to change.')
        )
        if bad:
            note += ' ' + _('Rows in red require attention. See "Found by" before applying.')
        if any(row[4] == _('slot not found') for row in rows):
            note += ' ' + cls.colour_sync_hint()
        picks = Window.plan(rows, note, project_colours=colours)
        if picks is None or not choices:
            return Result(_('Cancelled.') if choices else _('Nothing to change.'), 'quiet')
        plan = cls.picked_profiles(rows, current, picks)
        if not plan:
            return Result(_('Nothing to change.'), 'info')
        return plan

    @staticmethod
    def picked_profiles(rows, current, picks):
        # the profiles chosen in the window, those that differ from the project
        plan = []
        for n, choice in sorted(picks.items()):
            if not 1 <= n <= len(current) or choice not in rows[n - 1][6] or choice == current[n - 1]:
                continue
            plan.append((n, choice))
        return plan

    @classmethod
    def apply_profiles(cls, plan, auto):
        report = []
        cls.ignore_until = time.time() + 5
        for number, name in plan:
            try:
                OrcaApp.set_filament(number, name)
                report.append(_('Filament %d: %s') % (number, name))
                cls.applied += 1
            except (RuntimeError, ValueError) as e:
                report.append(_('Filament %d: could not set %s (%s)') % (number, name, e))
        if cls.applied < len(plan):
            return Result('\n'.join(report), 'error')
        # after the auto-run the result is visible in the slots
        return Result('\n'.join(report), 'quiet' if auto else 'info')

    @staticmethod
    def ambiguous_row(number, now, slots, matcher, use_slot_link):
        labels = ', '.join(s['label'] for s in slots)
        candidates = []
        details = []
        for slot in slots:
            profile, reason = matcher.find(slot)
            details.append(
                '%s: %s %s (%s) — %s' % (slot['label'], slot['vendor'], slot['name'], slot['code'], profile or reason)
            )
            if profile and not use_slot_link:
                candidates.append(profile)
        reason = (
            _('Several slots share this colour and material family. Choose a profile manually or keep the current one.')
            if candidates else _('Several slots match. The plugin cannot select a profile automatically.')
        )
        return (
            f'{number} ← {labels}',
            '#' + norm_colour(slots[0]['color']),
            '\n'.join(details),
            now,
            reason,
            True,
            list(dict.fromkeys([now, *candidates])),
            now,
            '',
        )

    @staticmethod
    def slot_link(matched):
        """Stub for the hook from OrcaSlicer #16961 (not in Orca as of 2026-11-26), off by the use_slot_link setting.

        How it will work: instead of begin_update the plugin links each Box slot to a profile —
        orca.host.filament_sync.set_slot_link(ams_id, slot_id, preset_name, colour, match_type, match_colour).
        Orca's own sync button then sets the linked profile while the printer reports the same code (match_type)
        and colour (match_colour) for that slot; a new spool -> the link is ignored and normal matching runs.
        Remove with clear_slot_link(ams_id, slot_id), list with slot_links(). Names and arguments follow the
        proposal in the issue; check them against the merged API before turning it on."""
        api = getattr(getattr(orca.host, 'filament_sync', None), 'set_slot_link', None)
        if api is None:
            return Result(_('This Orca has no set_slot_link (OrcaSlicer #16961). Turn use_slot_link off.'), 'error')
        report = []
        for _number, name, s in matched:
            api(s['box'], s['slot'], name, s['color'], s['code'], s['color'])
            report.append(_('Slot %s linked to %s') % (s['label'], name))
        return Result('\n'.join(report), 'info')


class BaseUpload:
    """Builds the filament list from the profiles and uploads it to the printer, after showing the diff."""

    @classmethod
    def ready(cls):
        """(printer, the text of its list) when a change of the list can go ahead, else a Result why not."""
        bad = OrcaApp.unsupported_model()
        if bad:
            return Result(bad, 'error')
        printer = OrcaApp.printer()
        problem = printer.problem()
        if problem:
            return Result(problem, 'error')
        old_text = printer.read_base()
        if old_text is None:
            # after the setup the plugin stops: the tab shows the list on the printer, the person uploads then
            return cls.make_link(printer) or Result(_('Connected. Check the list and send it to the printer.'), 'info')
        bad = FilamentBase.looks_like_base(old_text)
        if bad:
            return Result(bad, 'error')
        return printer, old_text

    @classmethod
    def run(cls):
        ready = cls.ready()
        if isinstance(ready, Result):
            return ready
        printer, old_text = ready
        registry_text = FilamentBase.registry_text()
        assigned = printer.assigned()
        try:
            built = cls.build(old_text, registry_text, set(assigned))
        except ValueError as e:
            return Result(_('The list was not built: %s') % e, 'error')
        if built.text == old_text and built.registry_text == registry_text:
            return Result(_('The list on the printer is already like this.'), 'info')

        gone = set(FilamentBase.codes_leaving(old_text, built.text)) & set(assigned)
        if gone:  # the build keeps them; a last guard
            return Result(
                _(
                    'Slots on the printer are set to codes that leave the list: %s. The Box would fail on them. Not uploaded.'
                )
                % printer.describe_assigned(assigned, gone),
                'error',
            )
        gone = FilamentBase.codes_leaving(old_text, built.text)
        diff = '\n'.join(
            difflib.unified_diff(old_text.split('\n'), built.text.split('\n'), 'printer', 'new', n=1, lineterm='')
        )
        changes = cls.changes_html(old_text, built.text)
        body = changes
        body += ''.join(
            para(
                _('New code %s for %s: after the upload put "box_code: %s" into the profile notes and save it.')
                % (code, key, code)
            )
            for key, code in built.new_codes
        )
        body += warn(
            _(
                'The printer screen and the Box see the new list only after the printer reboots. '
                'A firmware update brings back the factory list.'
            )
        )
        details = (para(_('Codes leaving the list: %s.') % ', '.join(gone)) if gone else '') + pre(diff or '—')
        body += '<details><summary>%s</summary>%s</details>' % (
            html.escape(_('Details (the file difference)')),
            details,
        )
        title = _('Upload the filament list to the printer %s') % printer.ip
        if not Window.confirm(title, body, _('Upload'), height=cls.height(changes) + 25 * len(built.new_codes)):
            return Result(_('Cancelled.'), 'quiet')
        registry_out = built.registry_text if built.registry_text != registry_text else None
        return cls.write(printer, title, built.text, registry_out)

    @classmethod
    def restore_factory(cls):
        """Puts back the list of the firmware as QIDI made it. Not while a slot is set to one of your filaments: the
        Box would stop on its code."""
        ready = cls.ready()
        if isinstance(ready, Result):
            return ready
        printer, old_text = ready
        factory_text = FilamentBase.factory_text()
        factory = json.loads(factory_text)
        if old_text == factory_text:
            return Result(_('The printer already has the factory list.'), 'info')
        assigned = printer.assigned()
        yours = set(assigned) - {v['filament_id'] for v in factory.values()}
        if yours:
            return Result(
                _(
                    'Slots on the printer are set to your filaments: %s. The Box would stop on them. '
                    'First set those slots to factory filaments on the printer screen.'
                )
                % printer.describe_assigned(assigned, yours),
                'error',
            )
        title = _('Restore the factory filament list on the printer %s') % printer.ip
        body = para(
            _(
                'The printer gets the filament list of firmware %s as QIDI made it (%d filaments). Your filaments '
                'leave it; their codes stay taken in the registry, the profiles do not change.'
            )
            % (printer.expected_firmware, len(factory))
        )
        changes = cls.changes_html(old_text, factory_text)
        body += changes
        body += warn(_('The printer screen and the Box see the new list only after the printer reboots.'))
        if not Window.confirm(title, body, _('Restore'), height=cls.height(changes)):
            return Result(_('Cancelled.'), 'quiet')
        # the choice on the tab follows the printer: every factory filament ticked, yours left out
        own = list(json.loads(FilamentBase.registry_text()))
        return cls.write(printer, title, factory_text, after=lambda: FactorySelection.save(list(factory), own))

    @staticmethod
    def write(printer, title, text, registry_text=None, after=None):
        """Writes the list once the printer is idle, reads it back, then offers the reboot. Result."""
        why = printer.busy()
        if why:
            return Result(_('The printer is busy (%s). Try again when it is idle.') % why, 'error')
        if registry_text is not None:  # codes are reserved before they reach the printer
            FilamentBase.write_registry(registry_text)
        if not printer.write_base(text):
            return Result(_('The list read back from the printer differs from the one sent.'), 'error')
        if after:
            after()
        if not Window.confirm(
            title,
            para(_('The list is uploaded. The screen and the Box read it at start-up. Reboot the printer now?')),
            _('Reboot'),
            _('Later'),
            205,
        ):
            return Result(_('The list is uploaded, the printer was not rebooted.'), 'info')
        why = printer.busy()
        if why:
            return Result(
                _('The printer is busy (%s). Try again when it is idle.') % why
                + ' '
                + _('The list is uploaded, the printer was not rebooted.'),
                'error',
            )
        printer.reboot()
        return Result(_('The list is uploaded, the printer is rebooting.'), 'info')

    @staticmethod
    def make_link(printer, links=(LINK,)):
        """Connects the plugin to the printer (the links), after the window that explains it. None when done, else a Result."""
        why_needed = {
            LINK: _(
                'to the filament list: to upload your filaments to the printer; the print window of the Fluidd '
                'patch picks slots by this list too'
            ),
            FLUIDD_LINK: _('to Fluidd: to put in the Box card and the print window'),
        }
        body = (
            para(_('The plugin connects:'))
            + '<ul>%s</ul>' % ''.join('<li>%s</li>' % html.escape(why_needed[link]) for link in links)
            + para(_('This is done once and takes under a minute. The printer must not be printing.'))
            + warn(_('After a firmware update the plugin has to connect again — it will offer it.'))
            + '<details><summary>%s</summary><ol>%s</ol>%s</details>'
            % (
                html.escape(_('Details')),
                ''.join(
                    '<li>%s</li>' % html.escape(x)
                    for x in (
                        _('The plugin puts a small service file on the printer.'),
                        _('Klipper restarts.'),
                        _('The plugin connects and deletes the service file.'),
                        _('If Klipper does not start with the file, the plugin deletes it and restarts Klipper.'),
                    )
                ),
                pre('printer_data/config/%s/%s\n\n%s' % (LINK_CFG_DIR, LINK_CFG, link_cfg_text(links, printer.home))),
            )
        )
        # measured: 330 plus a line per item; the filament list item takes two
        if not Window.confirm(
            _('Connecting to the printer'), body, _('Connect'), height=330 + 22 * (len(links) + (LINK in links))
        ):
            return Result(_('Cancelled.'), 'quiet')
        Progress.show(_('Connecting to the printer: Klipper restarts, under a minute…'))
        why = printer.make_link(links)
        return Result(why, 'error') if why else None

    @staticmethod
    def factory_keys(factory, printer_text, loaded_codes):
        """Built-in records for the list: those chosen on the tab, QIDI PLA Rapido (the reset button of the printer
        screen sets it) and those set for any slot on the printer (the Box needs them)."""
        chosen = FactorySelection.keys(factory, printer_text)
        return {k for k, v in factory.items() if k in chosen or k == RAPIDO or v['filament_id'] in loaded_codes}

    @classmethod
    def build(cls, printer_text, registry_text, loaded_codes):
        """The list from Orca's profiles and the choice on the tab; whatever is loaded in a slot stays. Raises
        ValueError."""
        factory_text = FilamentBase.factory_text()
        keys = cls.factory_keys(json.loads(factory_text), printer_text, loaded_codes)
        return FilamentBase.build(
            OrcaApp.profiles(), factory_text, registry_text, keys, FactorySelection.skipped_own(), loaded_codes
        )

    @classmethod
    def overview(cls, printer, assigned):
        """What the tab shows about the printer's list: the built-in QIDI Box list by vendor with the choice, your
        filaments and what an upload would change. A dict for the page."""
        loaded_codes = set(assigned)
        factory = json.loads(FilamentBase.factory_text())
        try:
            printer_text = printer.read_base()
        except (OSError, KeyError) as e:
            return {'text': _('Could not read the printer %s: %s') % (printer.ip, e), 'level': 'error'}
        if printer_text is not None:
            bad = FilamentBase.looks_like_base(printer_text)
            if bad:
                return {'text': bad, 'level': 'error'}
        chosen = cls.factory_keys(factory, printer_text, loaded_codes)
        groups = {}
        for key, record in factory.items():
            if key == RAPIDO:
                why = _('always: the reset button on the printer screen sets it')
            elif record['filament_id'] in loaded_codes:
                why = _('set on the printer: %s') % ', '.join(assigned[record['filament_id']]['slots'])
            else:
                why = ''
            vendor = vendor_of(key)
            groups.setdefault(vendor, []).append(
                {'key': key, 'name': key[len(vendor) + 1 :], 'checked': key in chosen, 'why': why}
            )
        out = {'vendors': [{'vendor': v, 'items': items} for v, items in groups.items()]}
        # only a list the plugin sees and that is not the factory one can be restored
        out['can_restore'] = printer_text is not None and printer_text != FilamentBase.factory_text()
        try:
            built = cls.build(printer_text, FilamentBase.registry_text(), loaded_codes)
        except ValueError as e:
            out.update(text=_('The list was not built: %s') % e, level='error')
            return out
        in_list = json.loads(built.text)
        out['invalid'] = [{'name': name, 'why': why} for name, why in built.invalid]
        out['ours'] = [
            {
                'key': key,
                'vendor': vendor_of(key) if ' ' in key else '',  # the tab groups your filaments by vendor too
                'checked': key in in_list,
                'why': _('set on the printer: %s') % ', '.join(assigned[code]['slots']) if code in loaded_codes else '',
            }
            for key, code in built.own
        ]
        if printer_text is None:
            out.update(
                text=_('The list is not connected yet.'),
                needs_setup=True,
                level='warn',
            )
            return out
        parts = [
            template % cls.describe(keys, factory)
            for template, keys in zip(
                (_('add — %s'), _('remove — %s'), _('change — %s')),
                FilamentBase.changes(printer_text, built.text),
                strict=True,
            )
            if keys
        ]
        if parts:
            out.update(text=_('Upload to %s.') % '; '.join(parts), level='warn')
        else:
            out.update(text=_('Nothing to upload: the printer has exactly this list.'), level='ok')
        return out

    @staticmethod
    def height(changes):
        """Height of the upload and restore windows by their changes (changes_html), measured: 275, plus 33 a block
        (add, remove, change) and 23 a line in it (a vendor or your filaments); not above 640 — a longer list
        scrolls."""
        lines = changes.count('<summary>') + changes.count('<p>')
        return min(640, 275 + 33 * changes.count('class="change"') + 23 * lines)

    @staticmethod
    def changes_html(old_text, new_text):
        """What an upload changes, for a person: built-in filaments under their vendor (names folded), yours by
        name."""
        factory = json.loads(FilamentBase.factory_text())
        out = []
        for title, keys in zip(
            (_('Add:'), _('Remove:'), _('Change:')), FilamentBase.changes(old_text, new_text), strict=True
        ):
            if not keys:
                continue
            groups, own = {}, []
            for k in keys:
                if k in factory:
                    groups.setdefault(vendor_of(k), []).append(k[len(vendor_of(k)) + 1 :])
                else:
                    own.append(k)
            parts = ''.join(
                '<details><summary>%s (%d)</summary><p class="muted">%s</p></details>'
                % (html.escape(vendor), len(names), html.escape(', '.join(names)))
                for vendor, names in groups.items()
            )
            if own:
                parts += '<p>%s</p>' % html.escape(', '.join(own))
            out.append('<div class="change"><b>%s</b>%s</div>' % (html.escape(title), parts))
        return ''.join(out)

    @staticmethod
    def describe(keys, factory):
        """Records for a person: the built-in ones by vendor with their number, yours by name.

        "HATCHBOX (3), Overture (2), PLASKO PLA Basic"."""
        counts = {}
        for k in keys:
            if k in factory:
                counts[vendor_of(k)] = counts.get(vendor_of(k), 0) + 1
        return ', '.join(['%s (%d)' % vc for vc in counts.items()] + [k for k in keys if k not in factory])


class CodeEditor:
    """Box codes of the user profiles: the table and writing the chosen codes.

    Orca cannot save a profile from a plugin, so each changed profile is put into filament 1 of the project, its
    notes are edited, and Orca's own "Transfer or discard changes" dialog saves it when the next one is put in;
    filament 1 gets its profile back at the end."""

    def __init__(self):
        self.error = OrcaApp.unsupported_model()  # the codes live in Orca's profiles: no printer needed
        self.users = sorted((p for p in OrcaApp.compatible_profiles() if p.is_user), key=lambda p: p.name)
        factory = read_json(Paths.factory())
        registry_path = Paths.registry()
        self.registry = read_json(registry_path) if os.path.exists(registry_path) else {}
        names = {v['filament_id']: k for k, v in factory.items()}
        names.update({v['filament_id']: k for k, v in self.registry.items()})
        # codes of the main user profiles, of any printer: a code in use is not offered again. A variant (box_variant)
        # takes the code of a main profile of the same name before " @" and holds none of its own.
        self.in_use = {}
        bases = {}  # code -> names before " @" of the main profiles with it
        for p in OrcaApp.profiles():
            if p.is_user and not p.is_variant:
                for c in p.code_lines:
                    if c:
                        self.in_use.setdefault(c, p.name)
                        bases.setdefault(c, set()).add(p.base)
        self.now = {p.name: (p.code_lines or [None])[0] for p in self.users}
        self.variant_now = {p.name: p.is_variant for p in self.users}
        self.texts = {p.name: p.notes for p in self.users}
        # profiles of the table with one name before " @" and one code: one main profile (the radio), the rest variants
        groups = {}
        for p in self.users:
            if self.now[p.name]:
                groups.setdefault((p.base, self.now[p.name]), []).append(p)
        self.rows = []
        for p in self.users:
            cur, ftype = self.now[p.name], p.value('filament_type')
            options = [('-', _('— not for the Box'))]
            if cur:
                # a new code is not in the registry until the upload: then the name of the profile itself
                options.append((cur, '%s %s' % (cur, names.get(cur) or p.base)))
            options.append(('new', _('new own code')))
            options += [
                (c, _('%s — registry, %s') % (c, k))
                for k, c in sorted((k, v['filament_id']) for k, v in self.registry.items())
                if c not in self.in_use
            ]
            options += [
                (v['filament_id'], _('%s — variant of %s') % (v['filament_id'], k))
                for k, v in factory.items()
                if v['type'] == ftype and v['filament_id'] != cur
            ]
            group = groups.get((p.base, cur), [])
            mains = [x for x in group if not x.is_variant]
            grouped = len(group) > 1 or p.is_variant and bool(cur)
            if not grouped or len(mains) == 1:
                pick = ''
            elif mains:
                pick = _('Code %s is in several profiles of %s: choose the main one, the others become its variants.')
            else:
                pick = _('%s has only variants with code %s: choose the main one.')
            # the same code in main profiles of other filaments: the slot cannot tell them apart
            others = sorted(bases.get(cur, set()) - {p.base}) if cur else []
            self.rows.append(
                {
                    'name': p.name,
                    'type': ftype,
                    'options': options,
                    'chosen': '-' if cur is None else 'new' if cur == '' else cur,
                    'problem': p.name_problem(),
                    'group': '%s @%s' % (cur, p.base) if grouped else '',
                    'main': grouped and len(mains) == 1 and not p.is_variant,
                    'variant': p.is_variant,
                    'pick': pick % ((cur, p.base) if mains else (p.base, cur)) if pick else '',
                    'clash': _('Code %s is also in %s: give one of the filaments a new code.')
                    % (cur, ', '.join(others))
                    if others
                    else '',
                }
            )

    def write(self, choices):
        """Writes {profile name: chosen value} into the notes. Result.

        A value is a code, 'new', '-' or 'variant:<main profile>': the code chosen for that main profile; 'variant:'
        alone keeps a variant without a main profile as it is."""
        choices = choices or {}
        used = set(self.in_use) | {v['filament_id'] for v in self.registry.values()}
        next_num = max([int(c[3:]) for c in used if re.fullmatch(r'QF%s\d\d' % OUR_LETTER, c)], default=0) + 1
        want, codes = {}, {}
        # main profiles first: their variants take the code chosen for them
        for p in sorted(self.users, key=lambda p: choices.get(p.name, '-').startswith('variant:')):
            if p.name_problem():
                continue  # a misnamed profile keeps its code until the name is fixed
            v = choices.get(p.name, '-')
            if v.startswith('variant:'):
                main = v[len('variant:') :]
                code = codes.get(main, self.now.get(main)) if main else self.now[p.name]
                variant = code is not None
            else:
                code, variant = None if v == '-' else v, False
                if code == 'new':
                    code = 'QF%s%02d' % (OUR_LETTER, next_num)
                    next_num += 1
            codes[p.name] = code
            if (code, variant) != (self.now[p.name], self.variant_now[p.name]):
                want[p.name] = (code, variant)
        if not want:
            return Result(_('No codes changed.'), 'info')
        final = {c: n for c, n in self.in_use.items() if n not in want}
        for name, (code, variant) in want.items():
            if variant:
                continue  # the code of its main profile
            if code in final:
                return Result(
                    _('Code %s is chosen for %s and for %s.') % (code, final[code], name),
                    'error',
                )
            if code:
                final[code] = name

        plan = ', '.join(
            '%s → %s' % (n, _('%s, variant') % c if variant else c or '—') for n, (c, variant) in want.items()
        )
        if not Window.confirm(
            _('My profiles'),
            para(
                _(
                    'Codes to write: %s. Orca will put each of these profiles into filament 1 of the project in turn and '
                    'ask "Transfer or discard changes" about the previous one: press Save every time. At the end '
                    'filament 1 gets its profile back.'
                )
                % plan
            ),
            _('Write codes'),
            height=250,
        ):
            return Result(_('Cancelled.'), 'quiet')
        original = OrcaApp.project_filaments()[0]
        order = sorted(want, key=lambda n: n != original)  # the profile of filament 1 first: the next switch saves it
        SlotSync.ignore_until = time.time() + 600  # every switch fires PresetSelected: no auto-run meanwhile
        stopped = None
        try:
            for name in order:
                code, variant = want[name]
                OrcaApp.write_notes(1, name, escape(with_variant(with_code(self.texts[name], code), variant)))
            if order[-1] != original:
                OrcaApp.select_filament(1, original)
        except (RuntimeError, ValueError) as e:
            stopped = _('Stopped: %s') % e
        finally:
            SlotSync.ignore_until = time.time() + 5

        # read the profiles back: saved and with the wanted code (Transfer, Discard or a closed dialog lose it)
        fresh = {p.name: p for p in OrcaApp.profiles() if p.is_user}
        report, ok = [stopped] if stopped else [], not stopped
        for name in order:
            p = fresh.get(name)
            got = ((p.code_lines or [None])[0], p.is_variant) if p else (None, False)
            if p is not None and got == want[name] and not p.is_dirty:
                report.append(_('%s: %s saved') % (name, got[0] or '—'))
            elif p is not None and got == want[name] and name == original:
                report.append(
                    _('%s is filament 1 of the project: save it yourself with the save button on its tab.') % name
                )
            else:
                report.append(_('%s: NOT saved, the profile has %s') % (name, got[0] or '—'))
                ok = False
        return Result('\n'.join(report), 'info' if ok else 'error')
