"""Exercise the thumbnail fix against the Q2 factory file when the firmware snapshot is present."""

import __future__

import ast
import asyncio
import logging
import os
import shutil
import tempfile
import unittest
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

from moonraker.thumbnail_move import transform

FACTORY = (
    Path(__file__).resolve().parents[2]
    / 'backup/fw_01.01.03.04/new/home/qidi/moonraker/moonraker/components/file_manager/file_manager.py'
)


class MetadataDB(dict):
    def move_batch(self, old_keys, new_keys):
        for old, new in zip(old_keys, new_keys, strict=True):
            self[new] = self.pop(old)


class ThumbnailPatchTest(unittest.IsolatedAsyncioTestCase):
    def test_rejects_other_sources(self):
        with self.assertRaisesRegex(ValueError, 'unrecognized factory'):
            transform(b'# custom Moonraker', True)
        with self.assertRaisesRegex(ValueError, 'unrecognized factory'):
            transform(b'# custom Moonraker', False)

    @unittest.skipUnless(FACTORY.is_file(), 'no Q2 factory file_manager.py snapshot')
    async def test_q2_file_rename_and_move(self):
        factory = FACTORY.read_bytes()
        patched = transform(factory, True)
        self.assertNotEqual(patched, factory)
        self.assertEqual(transform(patched, True), patched)
        self.assertEqual(transform(patched, False), factory)

        # Load the real Moonraker methods without importing the printer's services.
        tree = ast.parse(patched)
        storage = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'MetadataStorage')
        methods = {'insert', '_move_thumbnails', '_move_qidi_thumbnails', 'move_file_metadata'}
        storage.body = [node for node in storage.body if getattr(node, 'name', None) in methods]
        module = ast.Module(body=[storage], type_ignores=[])
        namespace = {
            'os': os,
            'asyncio': asyncio,
            'shutil': shutil,
            'logging': logging,
            'deepcopy': deepcopy,
        }
        exec(compile(module, str(FACTORY), 'exec', flags=__future__.annotations.compiler_flag), namespace)  # noqa: S102
        for before, after, plate, already_moved in (
            ('old.gcode.3mf', 'new.gcode.3mf', 'plate_3.png', True),
            ('old.gcode.3mf', 'new.gcode.3mf', 'plate_2.png', False),
            ('source/old.gcode.3mf', 'other/deeper/new.gcode.3mf', 'plate_4.png', False),
            ('source/old.gcode', 'other/new.gcode', 'thumb.png', False),
        ):
            with self.subTest(before=before, after=after, plate=plate), tempfile.TemporaryDirectory() as folder:
                root = Path(folder)
                (root / after).parent.mkdir(parents=True, exist_ok=True)
                ordinary = before.endswith('.gcode')
                if ordinary:
                    old_png = (root / before).parent / '.thumbs' / plate
                    new_png = (root / after).parent / '.thumbs' / plate
                    relative = '.thumbs/' + plate
                else:
                    old_png = root / '.thumbs' / before.removesuffix('.3mf') / plate
                    new_png = root / '.thumbs' / after.removesuffix('.3mf') / plate
                    relative = old_png.relative_to(root).as_posix()  # factory parser output
                png = new_png if already_moved else old_png
                png.parent.mkdir(parents=True)
                png.write_bytes(b'test image')
                storage = namespace['MetadataStorage']()
                storage.gc_path = folder
                storage.server = SimpleNamespace(
                    get_event_loop=lambda: SimpleNamespace(run_in_thread=asyncio.to_thread),
                )
                storage.metadata = {}
                storage.mddb = MetadataDB()
                storage.insert(before, {'thumbnails': [{'relative_path': relative, 'size': 10}]})

                await storage.move_file_metadata(before, after)

                self.assertNotIn(before, storage.mddb)
                self.assertEqual(storage.metadata[after], storage.mddb[after])
                thumb = storage.mddb[after]['thumbnails'][0]
                self.assertEqual(((root / after).parent / thumb['relative_path']).resolve(), new_png)
                self.assertEqual(thumb['size'], 10)
                self.assertEqual(new_png.read_bytes(), b'test image')
                self.assertFalse(old_png.exists())
