"""Windows of the plugin and their common look."""

import base64
import contextlib
import html
import json
import os
import threading
import time

import orca

from .i18n import Lang, _
from .paths import Paths
from .printer import FIRMWARE, MAX4_FIRMWARE, PLUS5_FIRMWARE

# Orca 2.5.2 gives plugin pages six --orca-* colours, element defaults (every button green, 13px, body margin 0) and
# the theme in <html data-orca-theme="light|dark">. Its borders and muted text are barely visible, so the plugin
# keeps its own colours after Orca's own web pages (resources/web/include/global.css) for both themes.
COMMON_CSS = """
  :root { --qb-border: #DBDBDB; --qb-line: #E8E8E8; --qb-muted: #6B6B6B; --qb-card: #F7F7F7; --qb-btn: #DFDFDF;
          --qb-btn-hover: #D4D4D4; --qb-btn-fg: #262E30; --qb-accent-hover: #26A69A; --qb-ok: #009688;
          --qb-warn: #F07E4A; --qb-alert: #E14747; }
  html[data-orca-theme="dark"] { --qb-border: #4A4A51; --qb-line: #3A3A40; --qb-muted: #B2B3B5; --qb-card: #323236;
          --qb-btn: #3E3E45; --qb-btn-hover: #4D4D54; --qb-btn-fg: #EFEFF0; --qb-accent-hover: #008172;
          --qb-ok: #26A69A; }
  body { line-height: 1.5; }
  h2, h3 { margin: 0; } h2 { font-size: 18px; } h3 { font-size: 15px; }
  p { margin: 0 0 10px; }
  ol, ul { margin: 4px 0 12px; padding-left: 22px; } li { margin: 3px 0; }
  .muted { color: var(--qb-muted); }
  button { cursor: pointer; padding: 6px 16px; white-space: nowrap; }
  button:hover:not(:disabled) { filter: none; background: var(--qb-accent-hover); border-color: var(--qb-accent-hover); }
  button.secondary { background: var(--qb-btn); border-color: var(--qb-btn); color: var(--qb-btn-fg); }
  button.secondary:hover:not(:disabled) { background: var(--qb-btn-hover); border-color: var(--qb-btn-hover); }
  table { border-collapse: collapse; }
  th, td { text-align: left; vertical-align: middle; white-space: nowrap; padding: 7px 14px 7px 0;
           border-bottom: 1px solid var(--qb-line); }
  th { font-size: 12px; font-weight: 600; color: var(--qb-muted); border-bottom-color: var(--qb-border); }
  select { width: 100%; min-width: 260px; border-color: var(--qb-border); }
  .swatch { display: inline-block; width: 14px; height: 14px; border: 1px solid var(--qb-border); border-radius: 3px;
            vertical-align: middle; }
  .warn { border-left: 3px solid var(--qb-warn); padding: 6px 12px; margin: 14px 0; }
  pre { max-height: 260px; overflow: auto; padding: 8px 10px; font-size: 12px; line-height: 1.4;
        border: 1px solid var(--qb-border); border-radius: 4px; }
  details summary { cursor: pointer; color: var(--qb-muted); }
  .problem { color: var(--qb-alert); font-size: 12px; white-space: normal; max-width: 420px; margin-top: 2px; }
  .hs { margin: 0 0 22px; padding: 0 0 18px; border-bottom: 1px solid var(--qb-line); max-width: 720px; }
  .hs:last-child { border-bottom: 0; padding-bottom: 0; }
  .hs h4 { font-size: 15px; font-weight: 600; margin: 0 0 10px; }
  .hs ul, .hs ol { margin: 0; padding-left: 24px; }
  .hs li { margin: 0 0 8px; font-size: 14px; line-height: 1.6; }
  /* a picture may be wider than the text, up to the width of the card */
  .hs img.shot { display: block; max-width: min(940px, calc(100vw - 330px)); margin: 8px 0 4px; border: 1px solid var(--qb-border);
                 border-radius: 6px; }
  .naming h4 { font-size: 17px; }
  .scheme { display: flex; flex-wrap: wrap; align-items: flex-end; gap: 8px; margin: 4px 0 16px; }
  .scheme .part { display: flex; flex-direction: column; gap: 4px; }
  .scheme .label { font-size: 12px; color: var(--qb-muted); }
  .scheme .value { font-size: 22px; font-weight: 600; padding: 6px 14px; border-radius: 6px;
                   border: 1px solid var(--qb-border); background: var(--qb-card); }
  .scheme .vendor .value { border-color: var(--qb-ok); color: var(--qb-ok); }
  .scheme .printer .value { font-weight: 400; color: var(--qb-muted); }
"""
WINDOW_CSS = (
    """<style>%s
  .wrap { font-size: 14px; padding: 20px 28px 24px; }
  .wrap h3 { font-size: 16px; margin: 0 0 14px; }
  .wrap p, .wrap ol, .wrap ul, .warn { max-width: 720px; }
  .wrap table { margin: 0 0 14px; min-width: 60%%; }
  details { margin: 14px 0; } .help { margin-top: 22px; }
  .change { margin: 0 0 12px; }
  .change details { margin: 2px 0 2px 16px; } .change summary { color: var(--orca-fg); }
  .change details p, .change > p { margin: 2px 0 2px 16px; }
  .buttons { display: flex; justify-content: flex-end; gap: 8px; margin-top: 18px; }
  tr.bad td { color: var(--qb-alert); }
  .plan tr.empty-slot { background: rgba(245, 184, 0, 0.16); }
  .plan td:last-child { white-space: normal; min-width: 280px; }
</style>"""
    % COMMON_CSS
)


def pre(text):
    return '<pre>%s</pre>' % html.escape(text)


def para(text):
    return '<p>%s</p>' % html.escape(text)


def warn(text):
    return '<div class="warn">%s</div>' % html.escape(text)


def help_body():
    """The "Help" text: headings with ordered or plain lists."""
    sections = [
        (
            _('What the plugin does'),
            'ul',
            [
                _(
                    'Puts your filament profiles into the Box slots. Just press the usual filament sync in Orca: '
                    'the plugin replaces the profiles with yours by itself.'
                ),
                _(
                    '"My profiles": here each of your profiles gets a code. The code links the profile to a spool '
                    'in the Box.'
                ),
                _(
                    '"Filament list on the printer" sends your filaments to the printer, so you can pick them on '
                    'its screen.'
                ),
                _('"Fluidd patch" brings back to Fluidd the Box controls QIDI removed.'),
            ],
        ),
        (
            _('How to bring the Box slots into the project'),
            'ol',
            [
                _('Your printer is added and connected in Orca, its profile is chosen on Prepare.'),
                (
                    _('On Prepare, in the Filament block, press the filament sync button.'),
                    'help_sync_button.webp',
                ),
                (
                    _(
                        'With no model on the plate Orca at once puts a filament for each Box slot into the project, '
                        '1A, 1B, 1C, 1D in order, with their colours. With a model the window "Synchronize AMS '
                        'Filament Information" opens. There Orca matches slots by type and colour, so identical slots '
                        '(same type and colour) come into the project as one filament. Open "Advanced settings", tick '
                        '"Add unused AMS filaments to filaments list." and press "Synchronize now".'
                    ),
                    'help_sync_dialog.webp',
                ),
                (
                    _(
                        'The plugin suggests profiles by slot code. To keep the current profile, choose the one marked '
                        '"in project". Red rows have no recommendation. You can choose a profile manually. Click "Apply". '
                        'Orca sets the colours during sync.'
                    ),
                    'help_sync_plan.webp',
                ),
                _('If the window did not show, press "Put into the project" in "Box slots".'),
            ],
            'help-slots',
        ),
        (
            _('How to add a new filament'),
            'ol',
            [
                _('Make the filament profile in Orca and save it.'),
                _('In "My profiles" choose "new own code" for it and press "Write codes".'),
                _('Orca asks about unsaved changes: press "Save".'),
                _(
                    'In "Filament list on the printer" press "Upload to the printer" (the first time "Connect" comes '
                    'first), then "Reboot": the printer screen and the Box see the new list only after a reboot. If '
                    'you pressed "Later", reboot the printer yourself when it is idle.'
                ),
                _('On the printer screen pick this filament for the slot (with the Fluidd patch, in Fluidd too).'),
                _('In Orca press the filament sync.'),
            ],
            'help-new',
        ),
        (
            _('What to choose in "Code"'),
            'ul',
            [
                _('"new own code" — a filament that is not in the printer\'s list.'),
                _(
                    "A code from the printer's list (QFA01 and so on) — your own profile for a filament that is "
                    'already in that list: QIDI, Generic, Bambu and others.'
                ),
                _('"— not for the Box" — the profile is not used with the Box.'),
                _('Do not change a code that is already in use: the printer knows the spool by it.'),
            ],
        ),
        (
            _('Variants: a second profile of the same filament'),
            'ol',
            [
                _(
                    'A variant is one more profile of a filament you already have, with settings of its own: a '
                    'stronger fan for small parts, other speeds. On the printer it is the same filament: it gets no '
                    'record and no code of its own.'
                ),
                _(
                    'Save a copy of the main profile in Orca under a new name: the same before " @", your own ending '
                    'after it, for example "U3PRINT ABS GeF @Qidi Q2 0.4 nozzle small".'
                ),
                (
                    _(
                        'In "My profiles" the copy and the main profile are orange, one code for two profiles. Mark '
                        'the main one under "Main" and press "Write codes": the copy moves under it as its variant, '
                        'with the code of the main profile. Code, vendor, type and first layer temperature stay those '
                        'of the main profile; anything else may differ.'
                    ),
                    'help_variants.webp',
                ),
                _(
                    'Box slots get the main profile; the window of the sync lists its variants too, and a variant '
                    'already in the project stays. A filament may have any number of variants.'
                ),
                _(
                    'Orange again — the main profile is deleted or a new copy came: mark the main one again. To make '
                    'a variant a filament of its own, choose "new own code" for it.'
                ),
            ],
            'help-variants',
        ),
        (
            _('Good to know'),
            'ul',
            [
                _(
                    'The plugin works only with the QIDI Q2 on firmware %s, the QIDI Plus 5 on firmware %s, the '
                    'QIDI Max4 on firmware %s and OrcaSlicer 2.5.2 or newer.'
                )
                % (FIRMWARE, PLUS5_FIRMWARE, MAX4_FIRMWARE),
                _('Nothing goes to the printer by itself: the plugin first shows in a window what changes.'),
                _(
                    '"Connect": the plugin needs access to folders on the printer. It is done once and Klipper '
                    'restarts once; after a firmware update connect again.'
                ),
                _(
                    '"Restore the factory list" puts back the list QIDI made. It refuses while a slot is set to one '
                    'of your filaments: set it to a factory filament on the printer screen first.'
                ),
                _(
                    'Spools are loaded and unloaded on the printer screen or in Fluidd with the Fluidd patch; the '
                    'plugin itself does not do it.'
                ),
                _('While the printer reboots the tab waits and updates by itself.'),
            ],
        ),
    ]
    return naming_html() + sections_html(sections)


def sections_html(sections):
    """Help blocks: (heading, 'ul' or 'ol', items[, id]); an item is a text or (text, picture in data/). The id is
    for the "Help" links of the tab sections."""

    def item(x):
        if isinstance(x, tuple):
            return '<li>%s%s</li>' % (html.escape(x[0]), picture(x[1]))
        return '<li>%s</li>' % html.escape(x)

    return ''.join(
        '<section class="hs"%s><h4>%s</h4><%s>%s</%s></section>'
        % (' id="%s"' % s[3] if len(s) > 3 else '', html.escape(s[0]), s[1], ''.join(item(x) for x in s[2]), s[1])
        for s in sections
    )


def picture(name):
    """A picture of data/ (WebP or PNG) inside the page: the page of Orca has no access to the plugin's files.

    Screenshots in the language of Orca: name.ru.webp for Russian, name.webp (English) for the others; when one of
    them is missing, the other is shown."""
    stem, ext = os.path.splitext(name)
    russian, english = os.path.join(Paths.data, stem + '.ru' + ext), os.path.join(Paths.data, name)
    order = (russian, english) if Lang.code == 'ru' else (english, russian)
    path = next((p for p in order if os.path.exists(p)), None)
    if path is None:
        return ''
    kind = 'webp' if name.endswith('.webp') else 'png'
    with open(path, 'rb') as f:
        data = base64.b64encode(f.read()).decode('ascii')
    return '<img class="shot" alt="" src="data:image/%s;base64,%s">' % (kind, data)


def fluidd_help():
    """What the Fluidd patch is, for the section of the tab."""
    return sections_html(
        [
            (
                _('What appears in Fluidd'),
                'ul',
                [
                    _(
                        'On the main page, a Box card: what is in each slot, which slot is in the head, humidity and '
                        'temperature in the Box.'
                    ),
                    _('The filament and colour of a slot can be changed right there, as on the printer screen.'),
                    (_('Slot buttons: load, unload, eject, re-read the tag.'), 'help_fluidd_card.webp'),
                    (
                        _(
                            'Printing from Fluidd opens a window that shows which filament of the file comes from which '
                            'slot. The slots are picked by themselves, you can change them.'
                        ),
                        'help_fluidd_print.webp',
                    ),
                    _('Plates 2, 3 and further print right, files get their pictures.'),
                ],
            ),
            (
                _('How to install'),
                'ol',
                [
                    _(
                        'The first time press "Connect": this is done once, takes under a minute, the printer must '
                        'not be printing. Then press "Install".'
                    ),
                    _('See in the window what changes and press "Install".'),
                ],
            ),
            (_('How to remove'), 'ul', [_('Press "Remove": Fluidd is as it came from the factory again.')]),
            (
                _('Good to know'),
                'ul',
                [
                    _('The plugin installs nothing by itself, only with the button.'),
                    _('If Fluidd is already open, reload the page to see the change now.'),
                    _(
                        'If someone has already changed Fluidd on the printer, the plugin does not touch it and says why.'
                    ),
                    _(
                        'A firmware update removes the patch. Install it again when the plugin supports the new firmware.'
                    ),
                    _(
                        'The print window picks slots by the filaments of the list on the printer. To have your '
                        'filaments there too, upload the list in "Filament list on the printer".'
                    ),
                ],
            ),
        ]
    )


def naming_html():
    """The structure of a profile name, large, with an example under each part; the first block of the help."""
    parts = (
        ('vendor', _('Vendor'), 'Elegoo'),
        ('filament', _('Filament'), 'PLA Matte'),
        ('printer', _('after " @" — not sent to the printer'), '@Qidi Q2 0.4 nozzle'),
    )
    scheme = ''.join(
        '<div class="part %s"><span class="label">%s</span><span class="value">%s</span></div>'
        % (cls, html.escape(label), html.escape(example))
        for cls, label, example in parts
    )
    notes = (
        _('The first word is the vendor: one word, exactly as in the Vendor field of the profile.'),
        _('The Vendor field of the profile must be filled in: without it the filament does not go to the printer.'),
        _(
            'The printer screen splits the name at the first space: "Elegoo" is the vendor, "PLA Matte" is the filament.'
        ),
        _('A profile can be renamed: its code stays, the printer gets the new name with the next upload.'),
    )
    return (
        '<section class="hs naming" id="help-naming"><h4>%s</h4><div class="scheme">%s</div><ul>%s</ul>%s</section>'
        % (
            html.escape(_('How to name a filament profile')),
            scheme,
            ''.join('<li>%s</li>' % html.escape(x) for x in notes),
            picture('help_naming.webp'),
        )
    )


class Window:
    """A modal HTML window of Orca; the calling (worker) thread waits for the answer."""

    @staticmethod
    def page(title, body, ok, cancel=None, ok_js='orca.submit({ok: true})'):
        """Title, ready HTML body, buttons at the bottom right. Orca zeroes the body margin: spacing is on .wrap.

        cancel=False — no second button (a window that only tells something)."""
        second = (
            ''
            if cancel is False
            else ' <button class="secondary" onclick="orca.submit({ok: false})">%s</button>'
            % html.escape(cancel or _('Cancel'))
        )
        return """<!doctype html><html><head><meta charset="utf-8">%s</head><body><div class="wrap"><h3>%s</h3>%s
<div class="buttons"><button onclick="%s">%s</button>%s</div>
</div></body></html>""" % (WINDOW_CSS, html.escape(title), body, html.escape(ok_js), html.escape(ok), second)

    @staticmethod
    def show(page, width, height):
        """Shows the page; returns what it passed to orca.submit(), or None when closed.

        Returns once Orca has destroyed the window. On macOS on_submit comes inside WebKit's message callback, while
        the window still holds the modal session of the whole app; a profile switch right after it (with Orca's
        "Transfer or discard changes" dialog) went into that session and crashed Orca. On Windows the window is gone
        by then anyway."""
        ui, done, result = orca.host.ui, threading.Event(), {}

        def on_submit(data):
            result['data'] = data
            done.set()

        kwargs = {'html': page, 'title': 'QIDI Box Sync', 'on_submit': on_submit, 'on_close': lambda *a: done.set()}
        if hasattr(ui, 'WINDOW_MODAL'):
            kwargs['style'] = ui.WINDOW_MODAL
        try:
            win = ui.create_window(width=width, height=height, **kwargs)
        except TypeError:
            win = ui.create_window(**kwargs)
        if threading.current_thread() is not threading.main_thread():
            done.wait(600)
            with contextlib.suppress(RuntimeError):  # already closed by the user
                if not done.is_set() and win.is_open():  # no answer in 10 minutes
                    win.close()
                # is_open() turns False only when Orca destroys the window
                end = time.time() + 5
                while win.is_open() and time.time() < end:
                    time.sleep(0.05)
            time.sleep(0.2)
        return result.get('data')

    @classmethod
    def confirm(cls, title, body, ok, cancel=None, height=640):
        """True when the first button was pressed."""
        return (cls.show(cls.page(title, body, ok, cancel), 820, height) or {}).get('ok')

    @classmethod
    def plan(cls, rows, note):
        """The plan of Box filaments -> project: rows of (filament ← slot, colour, printer, profile, how, no profile —
        red, choices, now, recommended, empty slot), one per project filament in order. choices — the profiles of the list under
        "Profile", the recommendation first (fewer than two: no list, the profile as text); now — the profile in
        the project; recommended — the profile of the slot.

        {number: profile chosen in its list} when Apply was pressed, or None when cancelled."""
        texts = {'kept': _('left as in the project'), 'hand': _('picked by hand')}

        def label(r, n):
            if n == r[7] and n == r[8]:
                return _('%s — in project, recommended') % n
            if n == r[7]:
                return _('%s — in project') % n
            return _('%s — recommended') % n if n == r[8] else n

        def profile(i, r):
            if len(r[6]) < 2:
                return html.escape(label(r, r[6][0]) if r[6] else str(r[3]))
            return '<select data-pick="%d" data-rec="%s" data-now="%s" data-how="%s">%s</select>' % (
                i + 1,
                html.escape(r[8] or ''),
                html.escape(r[7]),
                html.escape(r[4]),
                ''.join(
                    '<option value="%s"%s>%s</option>'
                    % (html.escape(n), ' selected' if n == r[3] else '', html.escape(label(r, n)))
                    for n in r[6]
                ),
            )

        trs = ''.join(
            '<tr%s><td>%s</td><td><span class="swatch" style="background:%s"></span></td><td>%s</td><td>%s</td>'
            '<td class="how">%s</td></tr>'
            % (
                ' class="empty-slot"' if r[9] else ' class="bad"' if r[5] else '',
                *(html.escape(str(x)) for x in r[:3]),
                profile(i, r),
                html.escape(str(r[4])),
            )
            for i, r in enumerate(rows)
        )
        heads = (_('Filament ← slot'), _('On the printer'), _('Profile'), _('Found by'))
        head = ''.join('<th>%s</th>' % html.escape(h) for h in heads[:1] + ('',) + heads[1:])
        # "Found by" follows the choice: the recommended profile keeps the reason of the match
        script = """<script>
var T = %s;
function how(s) {
  var row = s.closest('tr');
  var unresolved = !s.dataset.rec && s.value === s.dataset.now;
  row.classList.toggle('bad', unresolved);
  row.querySelector('.how').textContent = unresolved || s.value === s.dataset.rec ? s.dataset.how :
    s.value === s.dataset.now ? T.kept : T.hand;
}
document.querySelectorAll('[data-pick]').forEach(function (s) { s.onchange = function () { how(s); }; how(s); });
</script>""" % json.dumps(texts, ensure_ascii=False).replace('</', '<\\/')
        body = '<table class="plan"><tr>%s</tr>%s</table>%s%s' % (head, trs, para(note), script)
        ok_js = (
            'var p = {}; document.querySelectorAll("[data-pick]").forEach(function (s) { p[s.dataset.pick] = s.value; }); '
            'orca.submit({ok: true, picks: p})'
        )
        if any(len(r[6]) > 1 for r in rows):
            page = cls.page(_('Box filaments → Prepare'), body, _('Apply'), ok_js=ok_js)
        else:  # nothing to choose: the window only shows why
            page = cls.page(_('Box filaments → Prepare'), body, _('Close'), cancel=False)
        # the size by the text, measured on the window in Orca: about 7 px a character of the widest cell of each
        # column, a list a few more for its arrow; a row 36 px, with a list 44; the note under the table wraps at about
        # 100 characters a line
        cells = [
            (str(r[0]), str(r[2]), max([str(r[3])] + [label(r, n) + '    ' for n in r[6]], key=len), str(r[4]))
            for r in rows
        ]
        chars = sum(max([len(h)] + [len(c[k]) for c in cells]) for k, h in enumerate(heads))
        lines = -(-len(note) // 100)
        data = (
            cls.show(
                page, min(1500, 260 + 7 * chars), 210 + sum(44 if len(r[6]) > 1 else 36 for r in rows) + 21 * lines
            )
            or {}
        )
        if not data.get('ok'):
            return None
        return {int(n): name for n, name in (data.get('picks') or {}).items()}
