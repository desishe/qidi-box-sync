"""Fluidd patch: our Box card and print window for Fluidd, and our metadata.py for Moonraker.

- Fluidd: the files of fluidd/dist/ in ~/fluidd/qidi_box_sync/ and one line in ~/fluidd/index.html. The
  Fluidd build itself is not changed. The plugin touches index.html only while the rest of it is the factory file of
  the firmware: the card relies on the insides of that very build.
- Moonraker: metadata.py (details and thumbnails of print files: the plate of a .gcode.3mf, the thumbnails of a .gcode)
  replaced whole. Moonraker refuses its own folder (reserved path), so the plugin puts the file into
  ~/printer_data/config/.qidi_box_sync/ and a temporary Klipper shell command copies it — only over the factory file
  or one of ours. The copy left there tells what Moonraker has; on removal the factory file goes back the same way."""

import difflib
import hashlib
import html
import os
import re
import urllib.error

from .actions import BaseUpload, Progress, Result
from .i18n import _
from .orca_app import OrcaApp
from .paths import Paths, read_text
from .printer import FIRMWARE, FLUIDD_LINK, LINK, STAGE, shell_cfg_text
from .windows import Window, para, pre, warn

FACTORY_INDEX_MD5 = '738195a52705546a6785ccf8de669a5d'  # ~/fluidd/index.html of Q2 01.01.03.04, Plus 5, Max4
FOLDER = 'qidi_box_sync'  # ~/fluidd/qidi_box_sync/: our files, named after the plugin
ANCHOR = 'src="./assets/index-nyEzQB9T.js"></script>\n'  # the line of the Fluidd build; ours goes right after it
# our line; ?v= (the first 8 characters of the MD5 of box.js) makes the browser fetch a new box.js: nginx serves it
# without Cache-Control
SCRIPT_RE = re.compile(r'^    <script defer src="\./qidi_box_sync/box\.js(?:\?v=[0-9a-f]+)?"></script>\n', re.MULTILINE)
INDEX = FLUIDD_LINK + '/index.html'
METADATA = 'metadata.py'
THUMBNAIL_MOVE = 'thumbnail_move.py'
THUMBNAIL_APPLIED = 'thumbnail_move.applied'
MOONRAKER_RESTART = 'moonraker.restart'
METADATA_DIR = 'moonraker/moonraker/components/file_manager'  # in the home folder
FACTORY_METADATA_MD5 = 'fea5d8481843b83a44d7d3a4d289052d'  # metadata.py of Q2 01.01.03.04 (.02), Plus 5, Max4
# in the head of every version of our metadata.py: the plugin replaces such a file as its own, an older one too
METADATA_MARK = 'by the QIDI Box Sync project'


def md5(text):
    return hashlib.md5(text.encode('utf-8')).hexdigest()


def script_line(box_js):
    """Our line in index.html for this box.js."""
    return '    <script defer src="./qidi_box_sync/box.js?v=%s"></script>\n' % md5(box_js)[:8]


def copy_cfg_text(source, home, thumbnail_action=None):
    """The temporary Klipper file that copies STAGE/source over Moonraker's metadata.py, only when that is the
    factory file or one of ours; it prints QIDI_BOX_SYNC_DONE or QIDI_BOX_SYNC_REFUSED."""
    stage = home + '/printer_data/config/' + STAGE
    thumbnail = ''
    if thumbnail_action:
        thumbnail = '&& python3 %s/%s %s file_manager.py ' % (stage, THUMBNAIL_MOVE, thumbnail_action)
        if thumbnail_action == 'install':
            thumbnail += '&& cp %s/%s %s/%s ' % (stage, THUMBNAIL_MOVE, stage, THUMBNAIL_APPLIED)
    command = (
        "sh -c \"cd %s && (grep -q '%s' metadata.py || echo '%s  metadata.py' | md5sum -c --status) "
        '%s&& cp %s/%s metadata.py && echo pending > %s/%s && echo QIDI_BOX_SYNC_DONE || echo QIDI_BOX_SYNC_REFUSED"'
        % (
            home + '/' + METADATA_DIR,
            METADATA_MARK,
            FACTORY_METADATA_MD5,
            thumbnail,
            stage,
            source,
            stage,
            MOONRAKER_RESTART,
        )
    )
    return shell_cfg_text('put %s into Moonraker as metadata.py' % source, [command], verbose=True)


class FluiddFix:
    """Puts the Fluidd patch on the printer, updates and removes it."""

    @staticmethod
    def files():
        """{name: text} of the Fluidd files the plugin carries: data/fluidd/box.js, copied from fluidd/dist/ by
        install.py. Only it: a stray file in the folder (one left by an older version) must not go to the printer."""
        path = os.path.join(Paths.fluidd(), 'box.js')
        return {'box.js': read_text(path)} if os.path.exists(path) else {}

    @staticmethod
    def moonraker():
        """(our metadata.py, the factory one) the plugin carries: data/moonraker/, copied by install.py; None when
        missing."""
        out = []
        for name in ('metadata.py', 'metadata.factory'):
            path = os.path.join(Paths.moonraker(), name)
            out.append(read_text(path) if os.path.exists(path) else None)
        return tuple(out)

    @staticmethod
    def thumbnail_patch(printer):
        if printer.expected_firmware == FIRMWARE:
            path = os.path.join(Paths.moonraker(), THUMBNAIL_MOVE)
            return read_text(path) if os.path.exists(path) else None
        return None

    @staticmethod
    def factory_part(index):
        """index.html without our line, or None when the rest is not the factory file of the firmware."""
        rest = SCRIPT_RE.sub('', index, count=1)
        return rest if md5(rest) == FACTORY_INDEX_MD5 else None

    @staticmethod
    def path(name):
        """Path of our Fluidd file in the config folder, through the link."""
        return '%s/%s/%s' % (FLUIDD_LINK, FOLDER, name)

    @classmethod
    def changed(cls, printer, files):
        """Names of our Fluidd files the printer does not have as in the plugin."""
        return [name for name, text in files.items() if printer.read_config(cls.path(name)) != text]

    @staticmethod
    def not_factory(printer):
        return (
            _(
                'Fluidd on the printer is not the one of firmware %s: it was updated or changed by someone else. '
                'The plugin does not touch it.'
            )
            % printer.expected_firmware
        )

    @staticmethod
    def metadata_not_ours(printer):
        return (
            _(
                'metadata.py of Moonraker on the printer is neither the factory one of firmware %s nor the '
                "plugin's: it was changed by someone else. The plugin does not touch it."
            )
            % printer.expected_firmware
        )

    @classmethod
    def differs(cls, printer, index, staged, files, ours):
        """What on the printer is not as in the plugin: names of files. staged — our metadata.py last put into
        Moonraker, or None."""
        out = cls.changed(printer, files)
        found = SCRIPT_RE.search(index)
        if not found or found.group(0) != script_line(files['box.js']):
            out.append('index.html')
        if staged != ours:
            out.append(METADATA)
        thumbnail = cls.thumbnail_patch(printer)
        if thumbnail is not None and printer.read_config(STAGE + '/' + THUMBNAIL_APPLIED) != thumbnail:
            out.append('file_manager.py')
        return out

    @staticmethod
    def restart_pending(printer):
        return printer.read_config(STAGE + '/' + MOONRAKER_RESTART) == 'pending\n'

    @classmethod
    def overview(cls, printer):
        """What the tab shows: {'text', 'level', 'can_install', 'can_remove'}."""
        files = cls.files()
        ours, factory = cls.moonraker()
        if 'box.js' not in files or ours is None or factory is None:
            return {
                'text': _('The plugin has no Fluidd patch files.'),
                'level': 'error',
                'can_install': False,
                'can_remove': False,
            }
        index = printer.read_config(INDEX)
        if index is None:
            return {
                'text': _('Not installed: connect the plugin to the printer first.'),
                'needs_setup': True,
                'level': 'warn',
                'can_install': True,
                'can_remove': False,
            }
        if cls.factory_part(index) is None:
            return {'text': cls.not_factory(printer), 'level': 'error', 'can_install': False, 'can_remove': False}
        staged = printer.read_config(STAGE + '/' + METADATA)
        if (
            not SCRIPT_RE.search(index)
            and staged is None
            and printer.read_config(STAGE + '/' + THUMBNAIL_APPLIED) is None
        ):
            return {'text': _('Not installed.'), 'level': 'warn', 'can_install': True, 'can_remove': False}
        differ = cls.differs(printer, index, staged, files, ours)
        restart_pending = cls.restart_pending(printer)
        if differ:
            text, level = _('Installed, but these differ from the plugin: %s.') % ', '.join(differ), 'warn'
        else:
            text, level = _('Installed.'), 'ok'
        if restart_pending:
            text += ' ' + _('Moonraker still needs to restart to apply the files already written.')
            level = 'warn'
        return {'text': text, 'level': level, 'can_install': bool(differ) or restart_pending, 'can_remove': True}

    @classmethod
    def ready(cls):
        """(printer, index.html, our metadata.py last put into Moonraker or None, Fluidd files, our metadata.py, the
        factory one) when the patch can be changed, else a Result why not."""
        files = cls.files()
        ours, factory = cls.moonraker()
        if 'box.js' not in files or ours is None or factory is None:
            return Result(_('The plugin has no Fluidd patch files.'), 'error')
        bad = OrcaApp.unsupported_model()
        if bad:
            return Result(bad, 'error')
        printer = OrcaApp.printer()
        problem = printer.problem()
        if problem:
            return Result(problem, 'error')
        # the filament list too: the print window of the patch matches slots by it
        missing = [link for link in (FLUIDD_LINK, LINK) if not printer.has_link(link)]
        if missing:
            # after the setup the plugin stops: the tab shows the state of the printer, the person installs then
            return BaseUpload.make_link(printer, missing) or Result(
                _('Connected. Now the Fluidd patch can be installed.'), 'info'
            )
        index = printer.read_config(INDEX)
        if index is None or cls.factory_part(index) is None:
            return Result(cls.not_factory(printer), 'error')
        return printer, index, printer.read_config(STAGE + '/' + METADATA), files, ours, factory

    @staticmethod
    def put(printer, folder, name, text):
        """Uploads a file and reads it back; None, or a Result when the printer has something else."""
        printer.upload(folder, name, text.encode('utf-8'))
        if printer.read_config(folder + '/' + name) != text:
            return Result(_('%s read back from the printer differs from the one sent.') % name, 'error')
        return None

    @classmethod
    def to_moonraker(cls, printer, name, text, thumbnail_action=None):
        """Puts text into STAGE/name and has it copied over Moonraker's metadata.py. None, or a Result why not."""
        Progress.show(_('Putting metadata.py into Moonraker: Klipper restarts, under a minute…'))
        if thumbnail_action:
            thumbnail = (
                printer.read_config(STAGE + '/' + THUMBNAIL_APPLIED)
                if thumbnail_action == 'remove'
                else cls.thumbnail_patch(printer)
            )
            if thumbnail is None:
                return Result(_('The plugin has no Fluidd patch files.'), 'error')
            failed = cls.put(printer, STAGE, THUMBNAIL_MOVE, thumbnail)
            if failed:
                return failed
        previous = printer.read_config(STAGE + '/' + name)
        failed = cls.put(printer, STAGE, name, text)
        if failed:
            return failed
        why, lines = printer.run_shell(copy_cfg_text(name, printer.home, thumbnail_action))
        answers = [line for line in lines if 'QIDI_BOX_SYNC_DONE' in line or 'QIDI_BOX_SYNC_REFUSED' in line]
        if why or not answers or 'QIDI_BOX_SYNC_DONE' not in answers[-1]:
            if previous is None:
                printer.delete_config(STAGE + '/' + name)
            elif previous != text:
                failed = cls.put(printer, STAGE, name, previous)
                if failed:
                    return failed
            if why:
                return Result(why, 'error')
            if thumbnail_action:
                return Result(
                    _('Moonraker refused the patch. Check metadata.py and file_manager.py on the printer.'), 'error'
                )
            return Result(cls.metadata_not_ours(printer), 'error')
        return None

    @staticmethod
    def moonraker_details(printer, source, thumbnail_action=None):
        return '<details><summary>%s</summary>%s</details>' % (
            html.escape(_('Details (the command for Moonraker)')),
            pre(
                'printer_data/config/klipper-macros-qd/qidi_box_sync.cfg\n\n'
                + copy_cfg_text(source, printer.home, thumbnail_action)
            ),
        )

    @classmethod
    def activate_moonraker(cls, printer):
        Progress.show(_('Restarting Moonraker…'))
        why = printer.restart_moonraker()
        if why:
            return Result(why, 'error')
        return cls.put(printer, STAGE, MOONRAKER_RESTART, 'done\n')

    @classmethod
    def install(cls):
        ready = cls.ready()
        if isinstance(ready, Result):
            return ready
        printer, index, staged, files, ours, _factory = ready
        new_index = cls.factory_part(index).replace(ANCHOR, ANCHOR + script_line(files['box.js']), 1)
        differ = cls.differs(printer, index, staged, files, ours)
        thumbnail_action = 'install' if 'file_manager.py' in differ else None
        moonraker = METADATA in differ or thumbnail_action is not None
        restart_moonraker = moonraker or cls.restart_pending(printer)
        fluidd = 'box.js' in differ or 'index.html' in differ
        if not differ and not restart_moonraker:
            return Result(_('The Fluidd patch on the printer is already like this.'), 'info')

        diff = '\n'.join(
            difflib.unified_diff(index.split('\n'), new_index.split('\n'), 'printer', 'new', n=1, lineterm='')
        )
        body = para(
            _(
                'Fluidd gets back the Box card and the slot choice at printing, and print files get the right plate '
                'and pictures. In Fluidd the plugin adds its own file and one line to index.html, the rest of '
                'Fluidd stays as it is.'
            )
        )
        if differ:
            body += para(_('Will be written: %s.') % ', '.join(differ))
        if moonraker:
            body += warn(
                _('To put metadata.py into Moonraker, Klipper restarts once. The printer must not be printing.')
            )
            body += warn(_('Moonraker will restart after its files are updated.'))
        elif restart_moonraker:
            body += warn(_('Moonraker will restart to apply the files already written.'))
        if fluidd:
            body += para(_('Open Fluidd pages refresh after the update if they support automatic refresh.'))
        if diff:
            body += '<details><summary>%s</summary>%s</details>' % (
                html.escape(_('Details (the index.html difference)')),
                pre(diff),
            )
        if moonraker:
            body += cls.moonraker_details(printer, METADATA, thumbnail_action)
        title = _('Fluidd patch on the printer %s') % printer.ip
        if not Window.confirm(title, body, _('Install'), height=445 if moonraker else 340):
            return Result(_('Cancelled.'), 'quiet')
        # Moonraker first: when its file turns out not ours, nothing is installed
        if moonraker:
            failed = cls.to_moonraker(printer, METADATA, ours, thumbnail_action)
            if failed:
                return failed
        # the files before the line: the line in index.html never points to a missing file
        steps = [(FLUIDD_LINK + '/' + FOLDER, name, text) for name, text in files.items() if name in differ]
        if 'index.html' in differ:
            steps.append((FLUIDD_LINK, 'index.html', new_index))
        for folder, name, text in steps:
            failed = cls.put(printer, folder, name, text)
            if failed:
                return failed
        if restart_moonraker:
            failed = cls.activate_moonraker(printer)
            if failed:
                return failed
        message = _('The Fluidd patch is installed.')
        if fluidd:
            message += ' ' + _('If an open Fluidd page did not refresh, reload it once.')
        return Result(message, 'info')

    @classmethod
    def remove(cls):
        ready = cls.ready()
        if isinstance(ready, Result):
            return ready
        printer, index, staged, _files, _ours, factory = ready
        thumbnail_action = 'remove' if printer.read_config(STAGE + '/' + THUMBNAIL_APPLIED) is not None else None
        moonraker = staged is not None or thumbnail_action is not None
        rest = cls.factory_part(index)
        fluidd = rest != index or printer.read_config(cls.path('box.js')) is not None
        body = para(
            _(
                'Fluidd and Moonraker will be as they came from the factory: the Box card and the slot choice at '
                'printing leave Fluidd.'
            )
        )
        if moonraker and fluidd:
            body += para(
                _(
                    'Will be removed: the line in index.html and the qidi_box_sync folder with box.js; metadata.py of '
                    'Moonraker becomes the factory one.'
                )
            )
        elif fluidd:
            body += para(_('Will be removed: the line in index.html and the qidi_box_sync folder with box.js.'))
        elif moonraker:
            body += para(_('The factory Moonraker files will be restored.'))
        if moonraker:
            body += warn(
                _('To put metadata.py into Moonraker, Klipper restarts once. The printer must not be printing.')
            )
            body += warn(_('Moonraker will restart after its factory files are restored.'))
        if moonraker:
            body += cls.moonraker_details(printer, 'metadata.factory', thumbnail_action)
        title = _('Remove the Fluidd patch on the printer %s') % printer.ip
        if not Window.confirm(title, body, _('Remove'), height=395 if moonraker else 285):
            return Result(_('Cancelled.'), 'quiet')
        if moonraker:
            failed = cls.to_moonraker(printer, 'metadata.factory', factory, thumbnail_action)
            if failed:
                return failed
        # the line first: it never points to a missing file
        if rest != index:
            failed = cls.put(printer, FLUIDD_LINK, 'index.html', rest)
            if failed:
                return failed
        if fluidd:
            try:
                printer.delete_config(FLUIDD_LINK + '/' + FOLDER, folder=True)
            except urllib.error.HTTPError as e:
                if e.code != 404:  # no folder: nothing to delete
                    raise
        if moonraker:
            failed = cls.activate_moonraker(printer)
            if failed:
                return failed
            printer.delete_config(STAGE, folder=True)  # Moonraker has the factory file: nothing of ours is left
        message = _('The Fluidd patch was removed.')
        if fluidd:
            message += ' ' + _('If an open Fluidd page did not refresh, reload it once.')
        return Result(message, 'info')
