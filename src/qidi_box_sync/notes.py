"""Orca's serialized setting values and the box_code line of the filament notes."""

import re

CODE_LINE_RE = re.compile(r'^[ \t]*box_code:[ \t]*(\S*)[ \t]*$', re.MULTILINE)  # a line of the filament notes
# a second profile of a filament (its own fan, speeds): the code of the main profile, no record of its own
VARIANT_LINE_RE = re.compile(r'^[ \t]*box_variant:[ \t]*yes[ \t]*$', re.MULTILINE)
CODE_RE = re.compile(r'QF[A-Z]\d\d')  # QF<letter><two digits>: the form tags of the new format carry
OUR_LETTER = 'D'  # our own filaments are QFDnn; the letter is free at QIDI and in other projects


def unescape(value):
    """Plain text of the first element of a serialized string option (Orca's unescape_strings_cstyle)."""
    value = str(value or '').strip()
    if not value.startswith('"'):
        return value.split(';')[0]
    out, i = [], 1
    while i < len(value) and value[i] != '"':
        c = value[i]
        if c == '\\' and i + 1 < len(value):
            i += 1
            c = {'n': '\n', 'r': '\r'}.get(value[i], value[i])
        out.append(c)
        i += 1
    return ''.join(out)


def escape(text):
    """Serialized form of one string for tx.set (Orca's escape_strings_cstyle)."""
    return '"' + text.replace('\\', '\\\\').replace('"', '\\"').replace('\r', '\\r').replace('\n', '\\n') + '"'


def first_value(value):
    """First element of a serialized vector option (filament_type, printer_model, ...) as plain text."""
    value = value[0] if isinstance(value, (list, tuple)) and value else value or ''
    return str(value).split(';')[0].strip().strip('"')


def with_code(text, code):
    """Notes text with the box_code line set to code; code None removes the line. A new line goes first, an existing
    one keeps its place."""
    if code is None:
        return re.sub(r'^[ \t]*box_code:.*(?:\r?\n|$)', '', text, count=1, flags=re.MULTILINE)
    if CODE_LINE_RE.search(text):
        return CODE_LINE_RE.sub('box_code: ' + code, text, count=1)
    return 'box_code: ' + code + ('\n' + text if text else '')


def with_variant(text, variant):
    """Notes text with the box_variant line right after the box_code line, or without it."""
    # the line with the line break before it: the last line of the notes leaves no empty line behind
    text = re.sub(r'\r?\n[ \t]*box_variant:[^\r\n]*|^[ \t]*box_variant:[^\r\n]*(?:\r?\n|$)', '', text)
    if not variant:
        return text
    return CODE_LINE_RE.sub(lambda m: m.group(0) + '\nbox_variant: yes', text, count=1)


def base_name_of(name):
    """Profile name without the printer: "Elegoo PLA Matte @Qidi Q2 0.4 nozzle" -> "Elegoo PLA Matte"."""
    return name.split(' @')[0]


def norm_colour(colour):
    """'#ffffffff', '"FFFFFF"' -> 'FFFFFF'."""
    return str(colour).strip().strip('"').lstrip('#')[:6].upper()
