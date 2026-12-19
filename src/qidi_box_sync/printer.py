"""The printer: Moonraker on port 7125."""

import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request

from .i18n import _

FIRMWARE = '01.01.03.04'  # the only Q2 firmware the plugin works with: its filament list is in data/
PLUS5_FIRMWARE = '01.01.02.02'  # the only Plus 5 firmware the plugin works with: its filament list is the same
MAX4_FIRMWARE = '01.01.07.02'  # the only Max4 firmware: its filament list and Fluidd are those of the Q2
Q2_MODEL = 'Qidi Q2'  # printer_model of the Orca printer profiles
PLUS5_MODEL = 'Qidi X-Plus 5'
MAX4_MODEL = 'Qidi X-Max 4'
# printer_model -> (the printer screen agent in Moonraker, the firmware, the home folder)
PRINTER_FIRMWARE = {
    Q2_MODEL: ('QD_Q2', FIRMWARE, '/home/mks'),
    PLUS5_MODEL: ('QD_PLUS5', PLUS5_FIRMWARE, '/home/qidi'),
    MAX4_MODEL: ('QD_MAX4', MAX4_FIRMWARE, '/home/qidi'),
}
LINK = '.qidi_filaments'  # ~/printer_data/config/.qidi_filaments -> ~/QIDI_Client/resource/filament_config
BASE_FILE = 'filament-0.4.json'  # the only file the screen and the Box read (the path is built into them)
FLUIDD_LINK = '.qidi_fluidd'  # ~/printer_data/config/.qidi_fluidd -> ~/fluidd, the web folder nginx serves
# Moonraker writes only inside its folders: a link from config/ opens the folder to it. Link -> (target, a file
# that is there when the link works). Its own folder Moonraker refuses even through a link (reserved path): files
# for it go through STAGE and a shell command.
LINKS = {
    LINK: ('QIDI_Client/resource/filament_config', BASE_FILE),
    FLUIDD_LINK: ('fluidd', 'index.html'),
}
STAGE = '.qidi_box_sync'  # ~/printer_data/config/.qidi_box_sync/: files the plugin hands over to shell commands
LINK_CFG_DIR, LINK_CFG = 'klipper-macros-qd', 'qidi_box_sync.cfg'  # printer.cfg includes klipper-macros-qd/*.cfg
MAX_BOXES = 4  # slots 0–15 are Box slots, 16 is the external spool


def shell_command(i):
    """Klipper shell command of the i-th command of the helper file."""
    return 'QIDI_BOX_SYNC_LINK' + ('_%d' % (i + 1) if i else '')


def shell_cfg_text(what, commands, verbose=False):
    """The temporary Klipper file with shell commands; what — what it is for, after "to"."""
    return (
        '# Written by the OrcaSlicer plugin QIDI Box Sync to %s; it deletes this file right after.\n' % what
        + ''.join(
            '[gcode_shell_command %s]\ncommand: %s\ntimeout: 5\nverbose: %s\n' % (shell_command(i), command, verbose)
            for i, command in enumerate(commands)
        )
    )


def link_cfg_text(links, home):
    """The temporary Klipper file that makes the links: one shell command each."""
    return shell_cfg_text(
        'make the %s link' % ', '.join(links),
        ['ln -sn %s/%s %s/printer_data/config/%s' % (home, LINKS[link][0], home, link) for link in links],
    )


class Printer:
    """One QIDI Q2, Plus 5 or Max4 reached through Moonraker. Writes only on the plugin's explicit steps; never controls the
    Box."""

    rebooted_at = 0.0  # when the plugin last rebooted a printer: meanwhile the tab says so instead of errors

    def __init__(self, ip, model=Q2_MODEL):
        self.ip = ip
        self.agent, self.expected_firmware, self.home = PRINTER_FIRMWARE[model]

    @classmethod
    def from_host(cls, host, model=Q2_MODEL):
        """From Orca's print_host ("http://192.168.1.50:7125/..."): the address only."""
        host = str(host or '').strip().strip('"')
        return cls(re.sub(r'^\w+://', '', host).split('/')[0].split(':')[0], model)

    def request(self, path, data=None, method=None, headers=None, timeout=10):
        req = urllib.request.Request(
            'http://%s:7125%s' % (self.ip, path), data=data, method=method, headers=headers or {}
        )
        return urllib.request.urlopen(req, timeout=timeout).read()

    def query(self, objects):
        return json.loads(self.request('/printer/objects/query?' + objects))['result']['status']

    # --- reading ---------------------------------------------------------------------------------

    def status(self):
        """Whether the plugin can work with the printer: {'online', 'firmware': {'version', 'ok'} or None, 'problem':
        a message why the printer features are off, or None}."""
        out = {'online': False, 'firmware': None, 'problem': None}
        if not self.ip:
            out['problem'] = _('the printer in Orca has no network address: set it in the printer connection settings')
            return out
        klipper = self.klipper_state()
        if klipper is None:
            out['problem'] = _('The printer %s does not answer: check that it is on and in the network.') % self.ip
            return out
        if klipper != 'ready':
            out['problem'] = _('Klipper on the printer is not ready (%s). Try again when the printer is up.') % klipper
            return out
        version = self.firmware()
        out.update(
            online=True,
            firmware={'version': version or '', 'ok': version == self.expected_firmware},
            problem=self.unsupported(version),
        )
        return out

    def problem(self):
        """A message why the printer features are off (no address, no answer, Klipper, firmware), or None."""
        return self.status()['problem']

    def klipper_state(self):
        """'ready', 'startup', 'error', 'shutdown' — or None when Moonraker does not answer."""
        try:
            return json.loads(self.request('/printer/info', timeout=5))['result']['state']
        except (OSError, ValueError, KeyError):
            return None

    def firmware(self):
        """Firmware version as the printer screen program (agent QD_Q2, QD_PLUS5, QD_MAX4) reports it to Moonraker, or None while
        it is not connected (right after power-on). /server/client/info is QIDI's own addition, the spare source."""
        sources = (
            ('/server/extensions/list', 'agents', 'name', 'version'),
            ('/server/client/info', 'clients', 'client_name', 'client_version'),
        )
        for path, items, name, version in sources:
            try:
                for item in json.loads(self.request(path))['result'][items]:
                    if item.get(name) == self.agent:
                        return str(item.get(version, ''))
            except (OSError, ValueError, KeyError):
                continue
        return None

    def unsupported(self, version=''):
        """A message when the printer firmware is not the one the plugin was made for, else None.

        version — already read by the caller; '' — read it here."""
        if version == '':
            version = self.firmware()
        if version is None:
            return _(
                'Could not read the printer firmware version: the printer screen has not connected yet. '
                'Try again in a minute.'
            )
        if version != self.expected_firmware:
            return (
                _('The plugin works only with printer firmware %s, the printer has %s.')
                % (self.expected_firmware, version)
                + ' '
                + _(
                    'The built-in QIDI Box filament list in the plugin and what it reads from the Box come from that '
                    'firmware. With another one an upload could wipe filaments QIDI added, and the Box could stop on '
                    'a code it does not know. The printer features stay off until the plugin is updated for your '
                    'firmware.'
                )
            )
        return None

    def slots(self):
        """Online Box slots, then the external spool if the printer identifies its filament."""
        objects = set(json.loads(self.request('/printer/objects/list'))['result']['objects'])
        status = self.query(
            'multi_color_controller'
            + ''.join(
                '&box_stepper%%20slot%d=runout_button' % n
                for n in range(MAX_BOXES * 4)
                if 'box_stepper slot%d' % n in objects
            )
        )
        controller = status['multi_color_controller']
        box = controller.get('box', {})
        slots = []
        for b in range(MAX_BOXES):
            if not box.get('box%d_is_online' % b):
                continue
            for k in range(4):
                p = 'box%d_filament_info_%d_' % (b, k)
                stepper = status.get('box_stepper slot%d' % (b * 4 + k), {})
                color = box.get(p + 'color_rgb_str') or ['']
                slots.append(
                    {
                        'label': '%d%s' % (b + 1, 'ABCD'[k]),
                        'box': b,
                        'slot': k,
                        'code': box.get(p + 'filament_id', ''),
                        'vendor': box.get(p + 'vendor_str', ''),
                        'name': box.get(p + 'filament_str', ''),
                        'type': box.get(p + 'filament_type', ''),
                        'color': color if isinstance(color, str) else color[0],
                        'present': stepper.get('runout_button', 0) == 0,
                    }
                )
        info = (controller.get('extra') or {}).get('filament_info') or {}
        colors = info.get('color_rgb_str') or []
        color = colors if isinstance(colors, str) else next((c for c in colors if c), '')
        if info.get('filament_id') and info.get('filament_type') and color:
            slots.append(
                {
                    'label': _('external spool'),
                    'external': True,
                    'code': info['filament_id'],
                    'vendor': info.get('vendor_str', ''),
                    'name': info.get('filament_str', ''),
                    'type': info['filament_type'],
                    'color': color,
                    'present': True,
                }
            )
        return slots

    def assigned(self):
        """Codes set for any slot on the printer: every Box slot, with a spool or not, and the external spool
        (multi_color_controller.extra). A code missing from the list makes Klipper fail when that slot loads.

        {code: {'slots': ['1A', '1B'], 'name': 'PLASKO PETG Basic'}}"""
        status = self.query('multi_color_controller')['multi_color_controller']
        box = status.get('box', {})
        found = []
        for b in range(MAX_BOXES):
            if box.get('box%d_is_online' % b):
                for k in range(4):
                    p = 'box%d_filament_info_%d_' % (b, k)
                    found.append(('%d%s' % (b + 1, 'ABCD'[k]), box.get(p + 'filament_id', ''), box, p))
        found.append(
            (
                _('external spool'),
                status.get('extra', {}).get('filament_info', {}).get('filament_id', ''),
                status.get('extra', {}).get('filament_info', {}),
                '',
            )
        )
        out = {}
        for label, code, info, p in found:
            if code:
                entry = out.setdefault(code, {'slots': [], 'name': ''})
                entry['slots'].append(label)
                entry['name'] = ('%s %s' % (info.get(p + 'vendor_str', ''), info.get(p + 'filament_str', ''))).strip()
        return out

    def assigned_codes(self):
        return set(self.assigned())

    @staticmethod
    def describe_assigned(assigned, codes):
        """ "1A, 1B — PLASKO PETG Basic (QFD02); 1C — Elegoo PLA Matte (QFD01)" for the codes given."""
        return '; '.join(
            '%s — %s (%s)' % (', '.join(assigned[c]['slots']), assigned[c]['name'] or c, c)
            for c in sorted(codes)
            if c in assigned
        )

    def busy(self):
        """Why the printer must not be touched now, or None. Raises ValueError on unsaved SAVE_CONFIG changes."""
        status = self.query('print_stats=state&idle_timeout=state&configfile=save_config_pending')
        if status['print_stats']['state'] in ('printing', 'paused'):
            return status['print_stats']['state']
        if status['idle_timeout']['state'] == 'Printing':  # commands running, e.g. a Box load from the screen
            return 'idle_timeout: Printing'
        if status['configfile'].get('save_config_pending'):
            raise ValueError(
                _(
                    'The printer has unsaved SAVE_CONFIG changes: a Klipper restart would drop them. '
                    'Save or discard them first.'
                )
            )
        return None

    def read_config(self, path):
        """Text of a file in the config folder (through a link too), or None when there is no such file."""
        try:
            return self.request('/server/files/config/' + urllib.parse.quote(path)).decode('utf-8')
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            raise

    def read_base(self):
        """Text of the filament list through the link, or None when the link is missing."""
        return self.read_config('%s/%s' % (LINK, BASE_FILE))

    # --- writing -----------------------------------------------------------------------------------

    def upload(self, folder, name, data):
        """Moonraker upload into the config root: folder inside it, file name, bytes."""
        b = 'qidi-box-sync-boundary'
        body = (
            (
                '--%s\r\nContent-Disposition: form-data; name="root"\r\n\r\nconfig\r\n'
                '--%s\r\nContent-Disposition: form-data; name="path"\r\n\r\n%s\r\n'
                '--%s\r\nContent-Disposition: form-data; name="file"; filename="%s"\r\n'
                'Content-Type: application/octet-stream\r\n\r\n' % (b, b, folder, b, name)
            ).encode()
            + data
            + ('\r\n--%s--\r\n' % b).encode()
        )
        self.request('/server/files/upload', body, 'POST', {'Content-Type': 'multipart/form-data; boundary=' + b}, 30)

    def write_base(self, text):
        """Uploads the filament list and reads it back; True when the printer has exactly this text."""
        self.upload(LINK, BASE_FILE, text.encode('utf-8'))
        return self.read_base() == text

    def restart_klipper(self):
        """FIRMWARE_RESTART and wait for Klipper; returns (state, message)."""
        self.request('/printer/firmware_restart', b'', 'POST')
        time.sleep(3)
        state, message = 'startup', ''
        for _try in range(60):
            try:
                info = json.loads(self.request('/printer/info'))['result']
                state, message = info['state'], info.get('state_message', '')
            except (OSError, ValueError, KeyError):
                pass  # Klipper is restarting: the API answers errors until it is up
            if state in ('ready', 'error', 'shutdown'):
                break
            time.sleep(1)
        return state, message

    def restart_moonraker(self):
        """Request a Moonraker restart and wait until its file manager and Klipper connection are ready."""
        try:
            why = self.busy()
            if why:
                return _('The printer is busy (%s). Try again when it is idle.') % why
            response = json.loads(self.request('/server/restart', b'', 'POST', timeout=5))
            if response.get('result') != 'ok':
                return _('Moonraker did not accept the restart request.')
        except (OSError, ValueError, KeyError) as e:
            return _('Could not restart Moonraker: %s') % e
        # The endpoint acknowledges before the server closes its connections.
        time.sleep(2)
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            try:
                info = json.loads(self.request('/server/info', timeout=3))['result']
                if 'file_manager' in info['components'] and info['klippy_state'] == 'ready':
                    return None
            except (OSError, ValueError, KeyError):
                pass
            time.sleep(1)
        return _('Moonraker did not become ready after restarting.')

    def reboot(self):
        Printer.rebooted_at = time.time()
        self.request('/machine/reboot', b'', 'POST')

    @staticmethod
    def rebooting():
        """True for 3 minutes after the plugin rebooted a printer, until the printer works again."""
        return time.time() - Printer.rebooted_at < 180

    def delete_config(self, path, folder=False):
        """Deletes a file, or a folder with what is in it, in the config folder (through a link too)."""
        if folder:
            self.request(
                '/server/files/directory?force=true&path=' + urllib.parse.quote('config/' + path), method='DELETE'
            )
        else:
            self.request('/server/files/config/' + urllib.parse.quote(path), method='DELETE')

    def has_link(self, link):
        return self.read_config('%s/%s' % (link, LINKS[link][1])) is not None

    def run_shell(self, text):
        """Runs the shell commands of a helper file (shell_cfg_text) on the printer: Moonraker runs no commands.

        The helper file goes into klipper-macros-qd/, which the factory printer.cfg includes; it is deleted
        whatever happens. One restart of Klipper: its commands stay in the running Klipper until the next restart,
        harmless (they only redo what is already done). Returns (None or a message why not, the last lines of the
        Klipper console — what verbose commands printed)."""
        why = self.busy()
        if why:
            return _('The printer is busy (%s). Try again when it is idle.') % why, []
        if '[include %s/*.cfg]' % LINK_CFG_DIR not in self.request('/server/files/config/printer.cfg').decode('utf-8'):
            return _('printer.cfg has no [include klipper-macros-qd/*.cfg]: this firmware is not supported.'), []
        self.upload(LINK_CFG_DIR, LINK_CFG, text.encode('utf-8'))
        state = None
        try:
            state, message = self.restart_klipper()
            if state != 'ready':
                why = _('Klipper did not start with the helper file (%s). The file was deleted, Klipper restarted.')
                return why % (message or state).strip(), []
            for i in range(text.count('[gcode_shell_command ')):
                self.request(
                    '/printer/gcode/script?script=' + urllib.parse.quote('RUN_SHELL_COMMAND CMD=' + shell_command(i)),
                    b'',
                    'POST',
                )
            store = json.loads(self.request('/server/gcode_store?count=100'))['result']['gcode_store']
        finally:
            self.request('/server/files/config/%s/%s' % (LINK_CFG_DIR, LINK_CFG), method='DELETE')
            if state != 'ready':
                self.restart_klipper()  # Klipper did not start with the file: back without it
        return None, [line['message'] for line in store]

    def make_link(self, links=(LINK,)):
        """Makes links of LINKS through temporary Klipper shell commands (Moonraker makes no links). Returns None, or a
        message why a link was not made."""
        why, _lines = self.run_shell(link_cfg_text(links, self.home))
        if why:
            return why
        missing = [link for link in links if not self.has_link(link)]
        return _('The link %s did not appear. The helper file was deleted.') % ', '.join(missing) if missing else None
