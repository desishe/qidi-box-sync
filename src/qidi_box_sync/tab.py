"""The QIDI Box tab of Orca's main window: slots, your profiles with their codes, the filament list on the printer."""

import html
import json

from .actions import BaseUpload, CodeEditor
from .fluidd import FluiddFix
from .i18n import _
from .matching import ProfileMatcher
from .orca_app import OrcaApp
from .printer import Printer
from .windows import COMMON_CSS, fluidd_help, help_body

TAB_CSS = """
  html, body { height: 100%; }
  [hidden] { display: none !important; }
  .layout { display: flex; min-height: 100%; }
  .side { flex: none; width: 230px; padding: 18px 0; border-right: 1px solid var(--qb-border); }
  .side h2 { padding: 0 18px 4px; }
  .side #status { display: block; padding: 0 18px 2px; font-size: 12px; }
  .side #link { display: block; padding: 0 18px 2px; font-size: 12px; }
  .side #fw { display: block; padding: 0 18px 14px; font-size: 12px; }
  .side .nav { display: block; width: 100%; text-align: left; white-space: normal; padding: 9px 18px;
               background: transparent; color: var(--orca-fg); border: 0; border-left: 3px solid transparent;
               border-radius: 0; }
  .side .nav:hover:not(:disabled) { background: var(--qb-card); border-color: transparent;
                                    border-left-color: var(--qb-border); }
  .side .nav.active, .side .nav.active:hover:not(:disabled) { background: var(--qb-card);
                                    border-left-color: var(--orca-accent); font-weight: 600; }
  .side #refresh { margin: 18px 18px 0; }
  .tab { flex: 1; padding: 18px 24px 28px; max-width: 1000px; }
  .card { border: 1px solid var(--qb-border); border-radius: 6px; padding: 14px 18px 16px; margin: 0 0 16px;
          background: var(--qb-card); }
  .head { display: flex; align-items: flex-start; justify-content: space-between; gap: 20px; margin-bottom: 8px; }
  .head p { margin: 3px 0 0; max-width: 680px; }
  .head-buttons { display: flex; flex: none; gap: 8px; }
  .card table { width: 100%; }
  .card th:last-child, .card td:last-child { padding-right: 0; }
  .card td:last-child { white-space: normal; }
  .result { border-left: 3px solid var(--qb-ok); padding: 8px 12px; margin: 0 0 16px; white-space: pre-line;
            background: var(--qb-card); }
  .result.error { border-left-color: var(--qb-alert); }
  .level-ok { color: var(--qb-ok); } .level-warn { color: var(--qb-warn); } .level-error { color: var(--qb-alert); }
  .level-wait { color: var(--qb-muted); }
  .card.help > h3 { margin-bottom: 18px; }
  .vendors { margin: 6px 0 10px; }
  .vendors .label { margin: 0 0 4px; }
  .vendor { display: flex; align-items: flex-start; gap: 6px; padding: 2px 0; }
  .vendor > input { margin: 4px 0 0; }
  .vendor details { flex: 1; }
  .vendor summary { color: var(--orca-fg); }
  .vendor .items { display: grid; grid-template-columns: repeat(auto-fill, minmax(230px, 1fr)); gap: 2px 16px;
                   padding: 6px 0 8px 4px; }
  .vendor .items label { cursor: pointer; }
  .vendor .items label.locked { color: var(--qb-muted); cursor: default; }
  .vendor .items input { vertical-align: middle; margin: 0 4px 0 0; }
  .vendors .all { display: block; cursor: pointer; }
  .vendors .all input { vertical-align: middle; margin: 0 6px 0 0; }
  .restore { margin-top: 14px; padding-top: 12px; border-top: 1px solid var(--qb-line); }
  .fluidd-help { margin-top: 22px; }
  .spools { margin: -4px 0 8px; max-width: 680px; }
  a[data-goto] { color: var(--qb-ok); }
  .head .links { white-space: nowrap; }
  .disclaimer { font-size: 12px; margin: 4px 0 0; max-width: 680px; }
  #invalid ul { margin: 4px 0 10px; } #invalid li { margin: 2px 0; }
  tr.conflict td { color: var(--qb-warn); }
  td.variant { padding-left: 6px; }
  /* the bent arrow drawn, not a character: Orca's font has no ↳ */
  td.variant::before { content: ''; display: inline-block; width: 8px; height: 8px; margin: 0 8px 4px 4px;
                       border-left: 1px solid var(--qb-muted); border-bottom: 1px solid var(--qb-muted); }
  .clash { font-size: 12px; white-space: normal; max-width: 420px; margin-top: 2px; }
"""

TAB_JS = """
var T = __TEXTS__;
var S = {};
var OPEN = {};
var BUTTONS = ['refresh', 'refresh_slots', 'sync', 'write', 'upload', 'restore', 'fluidd_install', 'fluidd_remove'];
function $(id) { return document.getElementById(id); }
function esc(s) {
  return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}
function busy(on, cmd) {
  BUTTONS.forEach(function (id) { $(id).disabled = on; });
  $('status').textContent = on ? (T['doing_' + cmd] || T.loading) : (S.ip || '');
  if (on) return;
  $('write').disabled = !(S.codes || []).length;
  ['sync', 'upload', 'restore'].forEach(function (id) { $(id).disabled = !!S.waiting; });
  $('restore').disabled = !(S.base && S.base.can_restore);
  // no access to the printer yet: the button first sets the printer up
  $('upload').textContent = S.base && S.base.needs_setup ? T.setup : T.upload;
  $('fluidd_install').textContent = S.fluidd && S.fluidd.needs_setup ? T.setup : T.install;
  $('fluidd_install').disabled = !(S.fluidd && S.fluidd.can_install);
  $('fluidd_remove').disabled = !(S.fluidd && S.fluidd.can_remove);
  $('link').textContent = S.online === undefined ? '' : '● ' + (S.waiting ? T.rebooting : S.online ? T.online : T.offline);
  $('link').className = S.waiting ? 'muted' : S.online ? 'level-ok' : 'level-error';
  var fw = S.waiting ? null : S.firmware;
  $('fw').textContent = fw ? T.fw.replace('%s', fw.version || T.fw_unknown) : '';
  $('fw').className = fw && fw.ok ? 'level-ok' : 'level-error';
}
function send(m) { busy(true, m.cmd); window.orca.postMessage(m); }
function head(cells) { return '<tr>' + cells.map(function (c) { return '<th>' + esc(c) + '</th>'; }).join('') + '</tr>'; }
function row(cells) { return '<tr>' + cells.map(function (c) { return '<td>' + c + '</td>'; }).join('') + '</tr>'; }
function muted(s) { return '<span class="muted">' + esc(s) + '</span>'; }
// a vendor row of the filament list: its checkbox, the filaments folded under it (attr: data-key or data-own)
function group(g, attr, open) {
  var on = g.items.filter(function (i) { return i.checked; }).length;
  return '<div class="vendor"><input type="checkbox" data-group' + (on === g.items.length ? ' checked' : '') +
    '><details data-open="' + esc(open) + '"' + (OPEN[open] ? ' open' : '') + '><summary>' + esc(g.vendor) + ' ' +
    muted(T.of.replace('%d', on).replace('%d', g.items.length)) + '</summary><div class="items">' +
    g.items.map(function (i) {
      return '<label' + (i.why ? ' class="locked" title="' + esc(i.why) + '"' : '') + '><input type="checkbox" ' +
        attr + '="' + esc(i.key) + '"' + (i.checked ? ' checked' : '') + (i.why ? ' disabled' : '') + '>' +
        esc(i.name) + '</label>';
    }).join('') + '</div></details></div>';
}
// the checkbox of a whole list: all built-in or all yours
function allBox(text) { return '<label class="label muted all"><input type="checkbox" data-all>' + esc(text) + '</label>'; }
// the vendor and whole-list checkboxes follow their filaments: ticked, empty or partly
function marks(id, attr) {
  function mark(box, scope) {
    var all = scope.querySelectorAll('[' + attr + ']'), on = scope.querySelectorAll('[' + attr + ']:checked').length;
    box.checked = all.length > 0 && on === all.length;
    box.indeterminate = on > 0 && on < all.length;
  }
  $(id).querySelectorAll('.vendor').forEach(function (row) { mark(row.querySelector('[data-group]'), row); });
  var whole = $(id).querySelector('[data-all]');
  if (whole) mark(whole, $(id));
}
function helpLink(anchor) {
  return '<a href="#" data-goto="help" data-anchor="' + esc(anchor) + '">' + esc(T.help) + '</a>';
}
function options(list, chosen) {
  return list.map(function (o) {
    return '<option value="' + esc(o[0]) + '"' + (o[0] === chosen ? ' selected' : '') + '>' + esc(o[1]) + '</option>';
  }).join('');
}
function profileRow(name) { return S.codes.filter(function (c) { return c.name === name; })[0]; }
// profiles of one name and code together: the main one (the radio) first, its variants under it
function codeRows(codes) {
  var seen = {}, out = [];
  codes.forEach(function (c) {
    if (!c.group) { out.push(c); return; }
    if (seen[c.group]) return;
    seen[c.group] = true;
    var g = codes.filter(function (x) { return x.group === c.group; });
    out = out.concat(g.filter(function (x) { return x.main; }), g.filter(function (x) { return !x.main; }));
  });
  return out;
}
function renderCodes() {
  var codes = S.codes || [];
  if (!codes.length) { $('codes').innerHTML = '<p class="muted">' + esc(S.codes_note) + '</p>'; return; }
  var list = codeRows(codes);
  $('codes').innerHTML = '<table>' + head([T.profile, T.type, T.code, T.main]) + list.map(function (c, i) {
    var main = c.group ? codes.filter(function (x) { return x.group === c.group && x.main; })[0] : null;
    var variant = main && main !== c, off = c.problem ? ' disabled' : '';
    // a variant takes the code of its main profile; it may still leave the Box or get a code of its own
    var select = variant ?
      '<select data-name="' + esc(c.name) + '" data-main="' + esc(main.name) + '"' + off + '>' +
        options([['variant', T.as_main.replace('%s', main.saved).replace('%s', c.name.split(' @')[0])], ['-', T.not_box], ['new', T.new_code]],
                c.vchosen || 'variant') +
        '</select>' :
      '<select data-name="' + esc(c.name) + '"' + off + '>' + options(c.options, c.chosen) + '</select>';
    // orange: a code the slot cannot tell apart, until the main profile is chosen or the code changed
    var out = '<tr' + (c.clash || c.group && !main ? ' class="conflict"' : '') + '><td' +
      (variant ? ' class="variant"' : '') + '>' + esc(c.name) +
      (c.problem ? '<div class="problem">' + esc(c.problem) + '</div>' : '') +
      (c.clash ? '<div class="clash">' + esc(c.clash) + '</div>' : '') + '</td><td>' + esc(c.type) + '</td><td>' +
      select + '</td><td>' + (c.group ? '<input type="radio" name="' + esc(c.group) + '" data-main="' +
      esc(c.name) + '"' + (c.main ? ' checked' : '') + off + '>' : '') + '</td></tr>';
    // a group without its main profile: the hint once, under its last row
    if (c.group && !main && (i === list.length - 1 || list[i + 1].group !== c.group)) {
      out += '<tr class="conflict"><td colspan="4">' + esc(c.pick) + ' ' + helpLink('help-variants') + '</td></tr>';
    }
    return out;
  }).join('') + '</table><p id="unsaved" class="level-warn" hidden>' + esc(T.unsaved) + '</p>';
  showUnsaved();
}
// a choice on the page that the profiles do not have yet: a reminder until "Write codes", gone when undone
function showUnsaved() {
  var radio = (S.codes || []).some(function (c) { return c.was !== undefined && c.was !== c.main; });
  var select = [].some.call(document.querySelectorAll('#codes select'), function (s) {
    return s.value !== (s.dataset.main ? 'variant' : profileRow(s.dataset.name).saved);
  });
  if ($('unsaved')) $('unsaved').hidden = !(radio || select);
}
// the selects as the person left them, before the table is drawn anew
function keep() {
  document.querySelectorAll('#codes select').forEach(function (s) {
    var c = profileRow(s.dataset.name);
    if (s.dataset.main) c.vchosen = s.value; else c.chosen = s.value;
  });
}
function showResult(r) {
  $('result').hidden = !r;
  if (r) { $('result').textContent = r.text; $('result').className = 'result ' + r.level; }
}
function render() {
  $('error').hidden = !S.error;
  $('error').textContent = S.error || '';
  $('main').hidden = !!S.error;
  showResult(S.result);
  if (S.error) return;
  renderSlots();
  renderCodes();
  // no printer or a firmware the plugin does not know: the reason instead of the list
  var b = S.problem ? {text: S.problem, level: S.waiting ? 'wait' : 'error'} : S.base || {};
  $('vendors').innerHTML = (b.vendors || []).length ? allBox(T.factory) +
    b.vendors.map(function (g) { return group(g, 'data-key', g.vendor); }).join('') : '';
  // your filaments by vendor too; those without one under "No vendor", last
  var own = {};
  (b.ours || []).forEach(function (o) {
    var v = o.vendor || T.no_vendor;
    (own[v] = own[v] || []).push({key: o.key, name: o.vendor ? o.key.slice(o.vendor.length + 1) : o.key,
                                  checked: o.checked, why: o.why});
  });
  var vendors = Object.keys(own).sort(function (x, y) {
    return (x === T.no_vendor) - (y === T.no_vendor) || x.localeCompare(y);
  });
  $('ours').innerHTML = vendors.length ? allBox(T.ours) +
    vendors.map(function (v) { return group({vendor: v, items: own[v]}, 'data-own', 'own:' + v); }).join('') : '';
  marks('vendors', 'data-key');
  marks('ours', 'data-own');
  $('invalid').innerHTML = (b.invalid || []).length ? '<p class="label level-error">' + esc(T.invalid) + '</p><ul>' +
    b.invalid.map(function (i) { return '<li><b>' + esc(i.name) + '</b> — ' + esc(i.why) + '</li>'; }).join('') +
    '</ul>' : '';
  $('base').textContent = b.text || '';
  $('base').className = 'level-' + (b.level || 'ok');
  var f = S.problem ? {text: S.problem, level: S.waiting ? 'wait' : 'error'} : S.fluidd || {};
  $('fluidd').textContent = f.text || '';
  $('fluidd').className = 'level-' + (f.level || 'ok');
}
function renderSlots() {
  var problem = S.problem;
  $('slots').innerHTML = problem ? '<p class="' + (S.waiting ? 'muted' : 'level-error') + '">' + esc(problem) + '</p>' :
    '<table>' + head([T.slot, '', T.loaded, T.code, T.profile, T.found]) + (S.slots || []).map(function (s) {
      return row([esc(s.label), s.present ? '<span class="swatch" style="background:' + esc(s.color) + '"></span>' : '',
                  s.present ? esc(s.loaded) : muted(T.empty), esc(s.code), esc(s.profile),
                  // a spool without a profile: the reason in red, as in the window of the sync, with its help
                  s.present && !s.profile ? '<span class="level-error">' + esc(s.how) + '</span>' +
                    (s.help ? ' ' + helpLink(s.help) : '') : muted(s.how)]);
    }).join('') + '</table>' +
    // a spool without a profile for want of a turned on one: how to fix it, once under the table
    ((S.slots || []).some(function (s) { return s.present && !s.profile && !s.help; }) ?
      '<p class="level-error">' + esc(T.turn_on) + '</p>' : '');
}
var RECHECK = null;
window.orca.onMessage(function (m) {
  if (!m) return;
  if (m.type === 'notice') { showResult(m.result); busy(false); return; }
  // a long step of the running job: said in the sidebar and above the sections, the buttons stay off
  if (m.type === 'progress') { $('status').textContent = m.text; showResult({text: m.text, level: 'info'}); return; }
  // the slots read anew, the printer fine: only they change, the other sections stay as they are
  if (m.type === 'slots') {
    ['ip', 'online', 'firmware', 'slots'].forEach(function (key) { S[key] = m[key]; });
    busy(false);
    showResult(m.result);
    renderSlots();
    return;
  }
  S = m;
  (S.codes || []).forEach(function (c) { c.saved = c.chosen; });  // as written in the profiles
  busy(false);
  render();
  // the printer features are off (no connection, Klipper not ready, firmware not known yet): look again in 10 s;
  // Orca tells plugins nothing when the printer comes back
  clearTimeout(RECHECK);
  if (S.problem) RECHECK = setTimeout(function () { window.orca.postMessage({cmd: 'refresh'}); }, 10000);
});
$('refresh').onclick = function () { send({cmd: 'refresh'}); };
// with a problem shown the other sections wait for the printer too: then everything is read anew
$('refresh_slots').onclick = function () { send({cmd: S.problem ? 'refresh' : 'refresh_slots'}); };
function show(panel) {
  document.querySelectorAll('.nav').forEach(function (b) { b.classList.toggle('active', b.dataset.panel === panel); });
  document.querySelectorAll('[data-id]').forEach(function (p) { p.hidden = p.dataset.id !== panel; });
}
document.querySelectorAll('.nav').forEach(function (b) { b.onclick = function () { show(b.dataset.panel); }; });
// links in the texts to other sections of the tab; "Help" also scrolls to its block of the help. The tables are
// drawn anew with each state: one handler for their links too
document.addEventListener('click', function (e) {
  var a = e.target.closest('[data-goto]');
  if (!a) return;
  e.preventDefault();
  show(a.dataset.goto);
  if (a.dataset.anchor) $(a.dataset.anchor).scrollIntoView();
});
show('slots');
$('sync').onclick = function () { send({cmd: 'sync'}); };
$('upload').onclick = function () { send({cmd: 'upload'}); };
$('restore').onclick = function () { send({cmd: 'restore'}); };
$('fluidd_install').onclick = function () { send({cmd: 'fluidd_install'}); };
$('fluidd_remove').onclick = function () { send({cmd: 'fluidd_remove'}); };
[['vendors', 'data-key'], ['ours', 'data-own']].forEach(function (list) {
  var box = $(list[0]), attr = list[1];
  box.addEventListener('toggle', function (e) {
    if (e.target.dataset && e.target.dataset.open) OPEN[e.target.dataset.open] = e.target.open;
  }, true);
  box.onchange = function (e) {
    // a vendor or whole-list checkbox sets its filaments; locked ones (set on the printer) stay
    var scope = 'group' in e.target.dataset ? e.target.closest('.vendor') : 'all' in e.target.dataset ? box : null;
    if (scope) {
      scope.querySelectorAll('[' + attr + ']:not(:disabled)').forEach(function (i) { i.checked = e.target.checked; });
    }
    marks(list[0], attr);
    select();
  };
});
function select() {
  var keys = [], skipped = [];
  document.querySelectorAll('#vendors [data-key]:checked').forEach(function (i) { keys.push(i.dataset.key); });
  document.querySelectorAll('#ours [data-own]:not(:checked)').forEach(function (i) { skipped.push(i.dataset.own); });
  send({cmd: 'select', keys: keys, skipped: skipped});
}
// the main profile of a group chosen: the others become its variants, under it
$('codes').onchange = function (e) {
  if (e.target.type !== 'radio') { showUnsaved(); return; }
  keep();
  var name = e.target.dataset.main, group = profileRow(name).group;
  S.codes.forEach(function (c) {
    if (c.group !== group) return;
    if (c.was === undefined) c.was = c.main;  // as written in the profile
    c.main = c.name === name;
  });
  renderCodes();
};
$('write').onclick = function () {
  var r = {};
  document.querySelectorAll('#codes select').forEach(function (s) {
    var c = profileRow(s.dataset.name), v = s.value;
    if (v === 'variant') v = 'variant:' + s.dataset.main;
    // a variant of a group without a main profile, left as it is, stays a variant
    else if (!s.dataset.main && c.variant && !c.main && v === c.chosen) v = 'variant:';
    r[s.dataset.name] = v;
  });
  send({cmd: 'codes', codes: r});
};
send({cmd: 'refresh'});
"""


def tab_page():
    """HTML of the tab. Orca calls get_ui() once; the data comes in messages, the page asks for it on load."""
    texts = {
        'loading': _('Reading the printer…'),
        'doing_sync': _('Putting the profiles in…'),
        'doing_codes': _('Writing the codes…'),
        'doing_upload': _('Uploading the list…'),
        'doing_restore': _('Restoring the factory list…'),
        'doing_select': _('Counting the changes…'),
        'setup': _('Connect'),
        'upload': _('Upload to the printer'),
        'install': _('Install'),
        'doing_fluidd_install': _('Installing the Fluidd patch…'),
        'doing_fluidd_remove': _('Removing the Fluidd patch…'),
        'fw': _('Firmware %s'),
        'online': _('connected'),
        'offline': _('no connection'),
        'rebooting': _('rebooting'),
        'fw_unknown': _('not known'),
        'slot': _('Slot'),
        'loaded': _('On the printer'),
        'code': _('Code'),
        'profile': _('Profile'),
        'found': _('Found by'),
        'type': _('Type'),
        'empty': _('empty'),
        'factory': _('Built-in QIDI Box list:'),
        'of': _('%d of %d'),
        'ours': _('User presets:'),
        'no_vendor': _('No vendor'),
        'turn_on': _('A profile not turned on in Orca: turn it on with "Add/Remove filament" in the filament list.'),
        'invalid': _('Not sent to the printer until fixed:'),
        'help': _('Help'),
        'main': _('Main'),
        'as_main': _('%s — variant of %s'),
        'not_box': _('— not for the Box'),
        'new_code': _('new own code'),
        'unsaved': _('Not written yet: press "Write codes".'),
    }

    def goto(text, anchor):
        """A link to a block of "Help" (anchor — its id)."""
        return '<a href="#" data-goto="help" data-anchor="%s">%s</a>' % (anchor, html.escape(text))

    def section(panel, title, hint, button_id, button, content, links=(), refresh=''):
        # links: (text, id of the block of "Help"), at the end of the hint, kept on one line; refresh — id of a
        # Refresh button of the section, before its button
        more = ' <span class="links">%s</span>' % ' · '.join(goto(*x) for x in links) if links else ''
        buttons = '<button id="%s">%s</button>' % (button_id, html.escape(button))
        if refresh:
            buttons = '<div class="head-buttons"><button class="secondary" id="%s">%s</button>%s</div>' % (
                refresh,
                html.escape(_('Refresh')),
                buttons,
            )
        return (
            '<section class="card" data-id="%s"><div class="head"><div><h3>%s</h3><p class="muted">%s%s</p></div>'
            '%s</div>%s</section>' % (panel, html.escape(title), html.escape(hint), more, buttons, content)
        )

    panels = (
        ('slots', _('Box slots')),
        ('codes', _('My profiles')),
        ('base', _('Filament list on the printer')),
        ('fluidd', 'Fluidd patch'),
        ('help', _('Help')),
    )
    nav = ''.join(
        '<button class="nav" data-panel="%s">%s</button>' % (panel, html.escape(title)) for panel, title in panels
    )
    body = ''.join(
        (
            section(
                'slots',
                _('Box slots'),
                _(
                    "What is loaded and which of your profiles fits each spool. Orca's filament sync "
                    'puts these profiles into the project by itself; the button does the same right '
                    'now.'
                ),
                'sync',
                _('Put into the project'),
                '<p class="muted spools">%s</p><div id="slots"></div>'
                % html.escape(
                    _(
                        'Spools in the Box are handled on the printer screen or in the %s that the Fluidd patch installs.'
                    )
                ).replace('%s', '<a href="#" data-goto="fluidd">%s</a>' % html.escape(_('Fluidd panel'))),
                ((_('Help'), 'help-slots'),),
                'refresh_slots',
            ),
            section(
                'codes',
                _('My profiles'),
                _(
                    'A code links your profile to a spool in the Box. Name the profile "Vendor Filament": '
                    'the first word is the vendor. After changing codes, update the filament list on the printer.'
                ),
                'write',
                _('Write codes'),
                '<div id="codes"></div>',
                ((_('Naming rules'), 'help-naming'), (_('Help'), 'help-new')),
            ),
            section(
                'base',
                _('Filament list on the printer'),
                _(
                    'Built from the QIDI Box list built into the printer and your filaments with their vendors. '
                    'The printer screen and the Box know only filaments from this list.'
                ),
                'upload',
                _('Upload to the printer'),
                '<div id="vendors" class="vendors"></div><div id="ours" class="vendors"></div><div id="invalid"></div>'
                '<p id="base"></p>'
                '<div class="restore"><button class="secondary" id="restore">%s</button></div>'
                % html.escape(_('Restore the factory list')),
                ((_('Help'), 'help-new'),),
            ),
            section(
                'fluidd',
                'Fluidd patch',
                _('Brings back to Fluidd the Box controls QIDI removed.'),
                'fluidd_install',
                _('Install'),
                '<p id="fluidd"></p><div class="restore"><button class="secondary" id="fluidd_remove">%s</button></div>'
                '<div class="fluidd-help">%s</div>' % (html.escape(_('Remove')), fluidd_help()),
            ),
            '<section class="card help" data-id="help"><h3>%s</h3>%s</section>' % (html.escape(_('Help')), help_body()),
        )
    )
    script = TAB_JS.replace('__TEXTS__', json.dumps(texts, ensure_ascii=False).replace('</', '<\\/'))
    return """<!doctype html><html><head><meta charset="utf-8"><style>%s%s</style></head><body><div class="layout">
<nav class="side"><h2>QIDI Box Sync</h2><span id="status" class="muted"></span><span id="link"></span><span id="fw"></span>%s
<button class="secondary" id="refresh">%s</button></nav>
<div class="tab"><div id="error" class="result error" hidden></div><div id="result" class="result" hidden></div>
<div id="main">%s</div><p class="disclaimer muted">%s</p></div></div><script>%s</script></body></html>""" % (
        COMMON_CSS,
        TAB_CSS,
        nav,
        html.escape(_('Refresh')),
        body,
        html.escape(
            _(
                'Your printer, your call: use the plugin at your own risk; the author takes no responsibility for '
                'damage caused by misuse. You have been warned.'
            )
        ),
        script,
    )


class TabState:
    """What the tab shows, read from the printer and Orca; a dict for the page."""

    @staticmethod
    def collect(slots_only=False):
        """slots_only — the slots and the printer status alone, without the other sections; all of them when the
        printer has a problem."""
        bad = OrcaApp.unsupported_model()
        if bad:
            return {'error': bad}
        printer = OrcaApp.printer()
        status = printer.status()
        state = {'ip': printer.ip, 'online': status['online'], 'firmware': status['firmware']}
        if status['problem']:
            # the printer features are off: their sections tell why; the profiles and the help still work
            state['problem'] = status['problem']
        else:
            try:
                matcher = ProfileMatcher.for_printer()
                rows = []
                for s in printer.slots():
                    profile, how = matcher.find(s) if s['present'] else (None, '')
                    rows.append(
                        {
                            'label': s['label'],
                            'present': s['present'],
                            'code': s['code'] if s['present'] else '',
                            'color': '#' + s['color'].lstrip('#')[:6],
                            'loaded': '%s %s' % (s['vendor'], s['name']),
                            'profile': profile or '',
                            'how': how,
                            # no profile while some have the code: several main ones or only variants
                            'help': 'help-variants'
                            if s['present'] and not profile and any(p.code == s['code'] for p in matcher.profiles)
                            else '',
                        }
                    )
                state['slots'] = rows
                if slots_only:
                    state['type'] = 'slots'
                    return state
                state['base'] = BaseUpload.overview(printer, printer.assigned())
                state['fluidd'] = FluiddFix.overview(printer)
            except (OSError, ValueError, KeyError) as e:
                # e.g. Klipper going down for a reboot right after the check above: the tab re-checks in 10 s
                state['problem'] = _('Could not read the printer %s: %s') % (printer.ip, e)
        if 'problem' not in state:
            Printer.rebooted_at = 0.0  # the printer is back: from now on its errors are errors again
        elif Printer.rebooting():
            # the plugin has just rebooted it: no connection and a not yet known firmware are expected
            state['problem'] = _('The printer is rebooting. It takes a minute or two, the tab updates by itself.')
            state['waiting'] = True
        editor = CodeEditor()
        state['codes'] = editor.rows
        if not editor.rows:
            state['codes_note'] = _('No user filament profiles for the selected printer.')
        return state
