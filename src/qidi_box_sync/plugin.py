"""The plugin for Orca: thin capabilities that call the actions."""

import html
import json
import threading
import time

import orca

from .actions import BaseUpload, CodeEditor, Progress, Result, SlotSync
from .filament_base import FactorySelection
from .fluidd import FluiddFix
from .i18n import Lang, _
from .orca_app import OrcaApp
from .print_slots import PrintSlots
from .tab import TabState, tab_page


class Work:
    """One job at a time across the tab, the command and the auto-run.

    Orca calls the plugin on its UI thread (events, page messages) and on its Script worker (commands); preset
    changes and the plugin's windows must not run on the UI thread, so jobs from there go to a thread of their own."""

    running = False

    @classmethod
    def now(cls, job):
        """Runs the job on this (worker) thread. Result."""
        if cls.running:
            return Result(_('The plugin is busy, try again in a moment.'), 'error')
        cls.running = True
        try:
            return job()
        except Exception as e:  # noqa: BLE001 - the plugin boundary: the error goes to the user, not into Orca
            return Result(_('Error: %s') % e, 'error')
        finally:
            cls.running = False

    @classmethod
    def later(cls, job, done):
        """Runs the job on a thread of its own, then done(result) there. False when another job is running."""
        if cls.running:
            return False
        cls.running = True

        def run():
            try:
                result = job()
            except Exception as e:  # noqa: BLE001 - the plugin boundary: the error goes to the user, not into Orca
                result = Result(_('Error: %s') % e, 'error')
            finally:
                cls.running = False
            done(result)

        threading.Thread(target=run, daemon=True).start()
        return True


def no_settings_ui():
    """Show a message in place of Orca's default JSON editor."""
    Lang.remember()
    return (
        '<style>body { margin: 0; padding: 12px 14px; font: 13px/1.5 var(--orca-font, system-ui, sans-serif); '
        'color: var(--orca-fg, inherit); }</style><p>%s</p>'
        % html.escape(_('No settings here: all of it is on the Q2 QidiBox tab.'))
    )


class SyncBoxSlots(orca.script.ScriptPluginCapabilityBase):
    """Puts the profiles matched by code into the project: by itself right after Orca's filament sync, or from the
    Plugins dialog. The rest is on the Q2 QidiBox tab."""

    def get_name(self):
        # Orca keys the capability's stored settings by this name, so it does not follow the UI language.
        return 'Sync Box filaments'

    def get_default_config(self):
        # use_slot_link: stub for OrcaSlicer #16961, see SlotSync.slot_link; not shown in Plugins (no_settings_ui).
        return {'use_slot_link': False}

    def has_config_ui(self):
        return True

    def get_config_ui(self):
        return no_settings_ui()

    def _config(self):
        cfg = self.get_default_config()
        try:
            cfg.update(json.loads(self.get_config() or '{}'))
        except ValueError:
            pass
        return cfg

    def execute(self):
        result = Work.now(lambda: SlotSync.run(use_slot_link=self._config().get('use_slot_link')))
        OrcaApp.message(result.text, result.level)
        return orca.ExecutionResult.success(result.text)

    def on_lifecycle_event(self, event, ctx):
        # At the end of its filament sync Orca fires PresetSelected ("filament"), once the profiles and colours of all
        # slots are set (Orca 2.5.2, Plater.cpp:6475). It arrives on the UI thread. A manual pick in a slot fires it
        # only when the project has one filament; then the plan window shows only if the profile matched by code
        # differs from the one picked.
        Lang.remember()
        if event != orca.LifecycleEvent.PresetSelected or getattr(ctx, 'msg', '') != 'filament':
            return
        if time.time() < SlotSync.ignore_until:
            return
        # The sync puts every profile into the project, then selects that of filament 1 (Plater.cpp:6475). A pick in
        # the filament settings names the profile of the filament being edited (Plater.cpp:3954): for any filament
        # but the first it differs. A pick for filament 1 there still looks like a sync.
        names = OrcaApp.project_filaments()
        if not names or getattr(ctx, 'name', '') != names[0]:
            return
        use_link = self._config().get('use_slot_link')
        Work.later(lambda: SlotSync.run(auto=True, use_slot_link=use_link), lambda r: OrcaApp.message(r.text, r.level))


SlicingBase = getattr(getattr(orca, 'slicing', None), 'SlicingPipelineCapabilityBase', None)


if SlicingBase is not None:

    class ConfirmPrintSlots(orca.script.ScriptPluginCapabilityBase):
        def get_name(self):
            return 'Confirm QIDI Box print slots'

        def has_config_ui(self):
            return True

        def get_config_ui(self):
            return no_settings_ui()

        def execute(self):
            result = Work.now(lambda: Result(PrintSlots.confirm(), 'info'))
            OrcaApp.message(result.text, result.level)
            return orca.ExecutionResult.success(result.text)

        def on_lifecycle_event(self, event, ctx):
            project_changed = event in (
                orca.LifecycleEvent.NewProject,
                orca.LifecycleEvent.ProjectOpened,
                orca.LifecycleEvent.ProjectClosed,
            )
            printer_changed = event == orca.LifecycleEvent.PresetSelected and getattr(ctx, 'msg', '') == 'printer'
            if project_changed or printer_changed:
                PrintSlots.approval = None

    class PrintSlotPostProcessor(SlicingBase):
        def get_name(self):
            return PrintSlots.title

        def has_config_ui(self):
            return True

        def get_config_ui(self):
            return no_settings_ui()

        def execute(self, ctx):
            if ctx.step == orca.slicing.Step.psGCodePostProcess:
                PrintSlots.postprocess(ctx)
            return orca.ExecutionResult.success('')


PagesBase = getattr(getattr(orca, 'pages', None), 'PagesPluginCapabilityBase', None)


if PagesBase is not None:

    class BoxTab(PagesBase):
        """The QIDI Box tab. Page messages arrive on the UI thread; the work goes to a thread, the answer back by
        post_message (allowed from any thread)."""

        def get_name(self):
            # unique among plugins: Orca refuses a second Pages capability of the same name (QIDI Box Manager
            # has a tab 'QIDI Box')
            return 'Q2 QidiBox'

        def has_config_ui(self):
            return True

        def get_config_ui(self):
            return no_settings_ui()

        def get_ui(self):
            Lang.remember()
            return tab_page()

        def on_message(self, data):
            Lang.remember()
            data = data or {}
            cmd = data.get('cmd')
            jobs = {
                'refresh': lambda: None,
                'refresh_slots': lambda: None,
                'sync': lambda: SlotSync.run(),
                'codes': lambda: self._codes(data.get('codes')),
                'upload': BaseUpload.run,
                'restore': BaseUpload.restore_factory,
                'fluidd_install': FluiddFix.install,
                'fluidd_remove': FluiddFix.remove,
                'select': lambda: FactorySelection.save(data.get('keys') or [], data.get('skipped') or []),
            }
            if cmd not in jobs:
                return
            # a long step of the job (the printer setup) says on the tab what it is doing
            Progress.show = lambda text: self.post_message({'type': 'progress', 'text': text})
            if not Work.later(jobs[cmd], lambda result: self._done(result, cmd == 'refresh_slots')):
                self.post_message(
                    {
                        'type': 'notice',
                        'result': {'text': _('The plugin is busy, try again in a moment.'), 'level': 'error'},
                    }
                )

        def on_lifecycle_event(self, event, ctx):
            # A saved profile (a new one too) or another printer: show the tab anew. Orca has no event for a
            # deleted profile; the Refresh button is there for that. While a job runs, its end refreshes the tab.
            Lang.remember()
            saved = event == orca.LifecycleEvent.PresetSaved
            printer = event == orca.LifecycleEvent.PresetSelected and getattr(ctx, 'msg', '') == 'printer'
            if saved or printer:
                Work.later(lambda: None, self._done)

        @staticmethod
        def _codes(choices):
            editor = CodeEditor()
            return Result(editor.error, 'error') if editor.error else editor.write(choices)

        def _done(self, result, slots_only=False):
            try:
                state = TabState.collect(slots_only)
            except Exception as e:  # noqa: BLE001 - the plugin boundary: the error goes to the tab, not into Orca
                state = {'error': _('Error: %s') % e}
            state.setdefault('type', 'state')  # 'slots' — the slots alone (the slots Refresh)
            if result is not None and result.level != 'quiet':
                state['result'] = {'text': result.text, 'level': result.level}
            self.post_message(state)


@orca.plugin
class QidiBoxSync(orca.base):
    def register_capabilities(self):
        # A thread for the work and the network to the Q2 of Orca's printer settings: the whole address, one prompt at
        # load. Asked on a request instead, Orca denies the request and grants that one path only, a prompt for each.
        # Another printer chosen later is asked for on its requests until the next load.
        try:
            ip = '' if OrcaApp.unsupported_model() else OrcaApp.printer().ip
        except Exception:  # noqa: BLE001 - no presets to read at load: the prompts on the requests stay
            ip = ''
        orca.request_permissions(threading=True, network=['http://%s' % ip] if ip else [])
        orca.register_capability(SyncBoxSlots)
        if SlicingBase is not None:
            orca.register_capability(ConfirmPrintSlots)
            orca.register_capability(PrintSlotPostProcessor)
        if PagesBase is not None:
            orca.register_capability(BoxTab)
