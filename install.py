"""Builds the plugin and copies it into OrcaSlicer: %APPDATA%\\OrcaSlicer\\orca_plugins\\qidi_box_sync\\.

    uv run python -B install.py

Then in Orca: Plugins, the QIDI Box Sync line, "Reload" (no restart needed). After a version change also "Refresh" at
the top: Orca reads the version from the file's header only when it rescans the plugins, "Reload" keeps the old one."""

import filecmp
import os
import shutil
import unittest

import build

TARGET = os.path.join(os.environ.get('APPDATA', ''), 'OrcaSlicer', 'orca_plugins', 'qidi_box_sync')
DATA = os.path.join(build.PACKAGE, 'data')
# the Fluidd patch. Our Fluidd card: fluidd/ is its build project (npm run build), dist/ holds what goes to the
# printer. moonraker/: our metadata.py and the factory one of firmware 01.01.03.04.
FLUIDD = os.path.join(build.ROOT, 'fluidd', 'dist')
MOONRAKER = {
    'metadata.py': os.path.join(build.ROOT, 'moonraker', 'metadata.py'),
    'metadata.factory': os.path.join(build.ROOT, 'moonraker', 'metadata.factory.py'),
    'thumbnail_move.py': os.path.join(build.ROOT, 'moonraker', 'thumbnail_move.py'),
}


def tested_build():
    """Runs the tests, then builds dist/qidi_box_sync.py. Stops when a test fails."""
    tests_dir = os.path.join(build.ROOT, 'tests')
    tests = unittest.defaultTestLoader.discover(tests_dir, top_level_dir=tests_dir)
    if not unittest.TextTestRunner(verbosity=0).run(tests).wasSuccessful():
        raise SystemExit('tests failed: not built')
    build.main()


def plugin_files():
    """(source, path inside the plugin folder) of everything the plugin needs: the built file, its translation and
    data/."""
    pairs = [(build.DIST, 'qidi_box_sync.py'), (build.JSON_RU, 'locale/ru.json')]
    pairs += [(os.path.join(DATA, f), 'data/' + f) for f in sorted(os.listdir(DATA))]
    pairs += [(os.path.join(FLUIDD, 'box.js'), 'data/fluidd/box.js')]
    pairs += [(src, 'data/moonraker/' + name) for name, src in MOONRAKER.items()]
    return pairs


def main():
    tested_build()
    # data/ and locale/ anew: a file gone from the sources (an old picture, the .mo of 1.0.1) must not stay
    for folder in ('data', 'locale'):
        shutil.rmtree(os.path.join(TARGET, folder), ignore_errors=True)
    for src, rel in plugin_files():
        dst = os.path.join(TARGET, *rel.split('/'))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(src, dst)
        if not filecmp.cmp(src, dst, shallow=False):
            raise SystemExit('copy differs: ' + dst)
        print('installed', rel)


if __name__ == '__main__':
    main()
