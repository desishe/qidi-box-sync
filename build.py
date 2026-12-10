"""Joins the modules of src/qidi_box_sync/ into one plugin file for OrcaSlicer: dist/qidi_box_sync.py.

    uv run build.py

Orca loads a local plugin as one .py file, so the modules are joined: their relative imports are dropped, the others
are gathered at the top. The Russian catalogue goes as dist/locale/ru.json next to the plugin file (English text ->
Russian, read by i18n.py).
Checks before writing: no top-level name is defined in two modules, every text passed to _() has a translation, the
result compiles.

Translations, the usual Babel workflow:
    uv run pybabel extract -k _ -o src/qidi_box_sync/locale/qidi_box_sync.pot src
    uv run pybabel update -i src/qidi_box_sync/locale/qidi_box_sync.pot -d src/qidi_box_sync/locale -D qidi_box_sync
then translate the new entries of locale/ru/LC_MESSAGES/qidi_box_sync.po."""

import ast
import json
import os
import sys
import tomllib

from babel.messages.extract import extract_from_dir
from babel.messages.pofile import read_po

ROOT = os.path.dirname(os.path.abspath(__file__))
PACKAGE = os.path.join(ROOT, 'src', 'qidi_box_sync')
PO_RU = os.path.join(PACKAGE, 'locale', 'ru', 'LC_MESSAGES', 'qidi_box_sync.po')
DIST = os.path.join(ROOT, 'dist', 'qidi_box_sync.py')
JSON_RU = os.path.join(ROOT, 'dist', 'locale', 'ru.json')
ORDER = [
    'i18n',
    'paths',
    'notes',
    'printer',
    'orca_app',
    'matching',
    'filament_base',
    'windows',
    'actions',
    'fluidd',
    'tab',
    'print_slots',
    'plugin',
]


def read(name: str) -> str:
    with open(os.path.join(PACKAGE, name), encoding='utf-8') as f:
        return f.read()


def meta() -> tuple[str, dict[str, str]]:
    """Docstring of the package and the plugin header values from pyproject.toml."""
    with open(os.path.join(ROOT, 'pyproject.toml'), 'rb') as f:
        project = tomllib.load(f)
    values = {
        'name': project['tool']['orcaslicer']['plugin']['name'],
        'description': project['project']['description'],
        'author': project['project']['authors'][0]['name'],
        'version': project['project']['version'],
        'requires-python': project['project']['requires-python'],
    }
    return ast.get_docstring(ast.parse(read('__init__.py'))) or '', values


def compiled_ru() -> tuple[dict[str, str], list[str]]:
    """(the Russian catalogue, English text -> Russian, texts of the code without a translation). Fuzzy entries are
    left out, as gettext did."""
    with open(PO_RU, 'rb') as f:
        catalog = read_po(f, locale='ru')
    used = {
        message
        for _file, _line, message, _comments, _context in extract_from_dir(
            PACKAGE, method_map=[('**.py', 'python')], keywords={'_': None}
        )
    }
    missing = sorted(m for m in used if not (catalog.get(m) and catalog.get(m).string))
    ru = {m.id: m.string for m in catalog if m.id and m.string and not m.fuzzy}
    return ru, missing


def top_level_names(tree: ast.Module) -> list[str]:
    names = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.ClassDef)):
            names.append(node.name)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names += [t.id for target in targets for t in ast.walk(target) if isinstance(t, ast.Name)]
    return names


def split_module(name: str) -> tuple[list[str], str, list[str], str]:
    """(absolute import lines, body without the docstring and the imports, top-level names, first docstring line)."""
    source = read(name + '.py')
    tree = ast.parse(source)
    lines = source.split('\n')
    drop: set[int] = set()
    imports = []
    doc = ast.get_docstring(tree) or ''
    if doc:
        node = tree.body[0]
        drop.update(range(node.lineno - 1, node.end_lineno or node.lineno))
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            drop.update(range(node.lineno - 1, node.end_lineno or node.lineno))
            if not (isinstance(node, ast.ImportFrom) and node.level):
                imports.append(ast.unparse(node))
    body = '\n'.join(line for i, line in enumerate(lines) if i not in drop).strip('\n')
    return imports, body, top_level_names(tree), doc.split('\n')[0]


def build() -> str:
    """The plugin file text. Raises SystemExit with the problems found."""
    doc, values = meta()
    missing = compiled_ru()[1]
    problems = []
    if missing:
        problems.append('no translation in ru.po:\n  ' + '\n  '.join(missing))

    imports: list[str] = []
    parts, owner = [], {}
    for name in ORDER:
        mod_imports, body, names, first_line = split_module(name)
        for n in names:
            if n in owner:
                problems.append(f'{n} is defined in {owner[n]} and in {name}')
            owner.setdefault(n, name)
        imports += [i for i in mod_imports if i not in imports]
        parts.append(f'# --- {name}: {first_line}\n\n{body}')
    if problems:
        sys.exit('build failed:\n' + '\n'.join(problems))

    def toml(s: str) -> str:
        return json.dumps(s, ensure_ascii=False)

    header = '\n'.join(
        [
            '# /// script',
            f'# requires-python = {toml(values["requires-python"])}',
            '# dependencies = []',
            '#',
            '# [tool.orcaslicer.plugin]',
            f'# name = {toml(values["name"])}',
            f'# description = {toml(values["description"])}',
            f'# author = {toml(values["author"])}',
            f'# version = {toml(values["version"])}',
            '# ///',
            f'"""{doc}\n\nBuilt by tools/orca_box_sync/build.py from src/qidi_box_sync/: edit the sources, not this file.\n"""',
        ]
    )
    std = sorted(i for i in imports if i != 'import orca')
    text = '{}\n\n{}\n\nimport orca\n\n\n{}\n'.format(header, '\n'.join(std), '\n\n\n'.join(parts))
    compile(text, DIST, 'exec')
    return text


def main() -> None:
    text = build()
    os.makedirs(os.path.dirname(DIST), exist_ok=True)
    with open(DIST, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    os.makedirs(os.path.dirname(JSON_RU), exist_ok=True)
    with open(JSON_RU, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(compiled_ru()[0], f, ensure_ascii=False, indent=0)
        f.write('\n')
    print('built', os.path.relpath(DIST, ROOT), '-', len(text.split('\n')), 'lines')


if __name__ == '__main__':
    main()
