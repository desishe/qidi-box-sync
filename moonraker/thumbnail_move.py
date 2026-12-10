"""Apply or remove the QIDI Q2 thumbnail rename fix in the factory file_manager.py."""

import hashlib
import os
import shutil
import sys
import tempfile
from pathlib import Path

FACTORY_SHA1 = 'd2d22c1431bd30cc9483b185fd1af520fba77977'
ANCHOR = b'    async def _move_thumbnails(\r\n'
BODY_ANCHOR = b'        for (prev_fname, new_fname, metadata) in records:\r\n'
DISPATCH = b'''            if prev_fname.lower().endswith(".gcode.3mf") and new_fname.lower().endswith(".gcode.3mf"):
                await self._move_qidi_thumbnails(prev_fname, new_fname, metadata)
                continue
'''.replace(b'\n', b'\r\n')
METHOD = b'''    async def _move_qidi_thumbnails(self, prev_fname, new_fname, metadata):
        prev_base = os.path.join(self.gc_path, ".thumbs", os.path.splitext(prev_fname)[0])
        new_base = os.path.join(self.gc_path, ".thumbs", os.path.splitext(new_fname)[0])
        new_dir = os.path.dirname(os.path.join(self.gc_path, new_fname))
        eventloop = self.server.get_event_loop()
        changed = False
        for thumb in metadata.get("thumbnails", []):
            path = thumb.get("relative_path") or ""
            plate = os.path.basename(path)
            if not (plate.startswith("plate_") and plate.endswith(".png") and plate[6:-4].isdigit()):
                continue
            old_path = os.path.join(prev_base, plate)
            new_path = os.path.join(new_base, plate)
            try:
                if old_path != new_path and os.path.isfile(old_path):
                    os.makedirs(new_base, exist_ok=True)
                    await eventloop.run_in_thread(shutil.move, old_path, new_path)
            except OSError:
                logging.exception(f"Error moving QIDI thumb from {old_path} to {new_path}")
                continue
            # QIDI may already have moved the PNG. The URL is relative to the moved print file's directory.
            new_relative = os.path.relpath(new_path, new_dir)
            if path != new_relative:
                thumb["relative_path"] = new_relative
                changed = True
        if changed and self.metadata.get(new_fname) is metadata:
            self.insert(new_fname, metadata)

'''.replace(b'\n', b'\r\n')


def transform(source, install):
    factory = source.replace(METHOD + ANCHOR, ANCHOR, 1)
    factory = factory.replace(BODY_ANCHOR + DISPATCH, BODY_ANCHOR, 1)
    if hashlib.sha1(factory).hexdigest() != FACTORY_SHA1:
        raise ValueError('unrecognized factory file_manager.py')
    if not install:
        return factory
    prefix, body = factory.split(ANCHOR, 1)
    return prefix + METHOD + ANCHOR + body.replace(BODY_ANCHOR, BODY_ANCHOR + DISPATCH, 1)


def main(action, target):
    path = Path(target)
    source = path.read_bytes()
    updated = transform(source, action == 'install')
    if updated == source:
        return
    fd, name = tempfile.mkstemp(dir=str(path.parent))
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(updated)
        shutil.copymode(str(path), name)
        os.replace(name, str(path))
    finally:
        if os.path.exists(name):
            os.unlink(name)


if __name__ == '__main__':
    if len(sys.argv) != 3 or sys.argv[1] not in ('install', 'remove'):
        sys.exit('usage: thumbnail_move.py install|remove file_manager.py')
    main(*sys.argv[1:])
