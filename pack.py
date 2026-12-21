"""Packs the plugin to hand to other people: dist/qidi_box_sync.zip and dist/qidi_box_sync_any.whl.

The names carry no version: the release files keep the same names, so the links .../releases/latest/download/<name>
always give the latest one, and Orca, which keys a local plugin by the file name, replaces the old version on install.
_any is the "any system" mark Orca Cloud wants in the name; Orca builds the standard wheel name from METADATA itself.

    uv run python -B pack.py

The zip: the folder qidi_box_sync/ as Orca wants it in orca_plugins/ (the built file, locale/, data/), plus the license,
the notices and INSTALL.txt with how to put it in. Same files as install.py puts into Orca.

The wheel: for Orca Cloud, which takes one file only. Orca unpacks a wheel into a folder and imports its package, so
the package qidi_box_sync/ holds the built file as __init__.py and locale/, data/ next to it, as in the plugin
folder."""

import base64
import hashlib
import os
import zipfile

import build
import install

INSTALL = """QIDI Box Sync {version} - OrcaSlicer plugin for the QIDI Q2, Plus 5 and Max4 with the QIDI Box

Needs: OrcaSlicer 2.5.2 or newer, QIDI Q2 on firmware 01.01.03.04, QIDI Plus 5 on firmware 01.01.02.02
or QIDI Max4 on firmware 01.01.07.02, the printer added in Orca with its network address.

1. In OrcaSlicer: the menu ≡ next to File > Help > Show Configuration Folder (on macOS Help in the menu bar).
   Unpack the folder qidi_box_sync into orca_plugins there (create orca_plugins if there is none):
   you get orca_plugins/qidi_box_sync/qidi_box_sync.py
2. Restart OrcaSlicer, open Plugins (the menu ≡ next to File; on macOS File > Plugins), tick QIDI Box Sync.
3. Orca asks for permissions: allow them. The tab "QIDI Box Sync" appears next to Prepare, Preview, Device.
4. On the tab: "Help".

A new version: unpack it over the old folder.

The configuration folder, if Orca is not at hand:
   Windows   %APPDATA%\\OrcaSlicer
   macOS     ~/Library/Application Support/OrcaSlicer
   Linux     ~/.config/OrcaSlicer
   Flatpak   ~/.var/app/com.orcaslicer.OrcaSlicer/config/OrcaSlicer

Easier: the .whl file of the same release installs from Orca itself, without folders:
https://github.com/desishe/qidi-box-sync#install
Put in only one of the two: Orca counts the folder and the .whl as two plugins.

Your printer, your call: use the plugin at your own risk; the author takes no responsibility for damage
caused by misuse. You have been warned.

----

QIDI Box Sync {version} - плагин OrcaSlicer для QIDI Q2, Plus 5 и Max4 с QIDI Box

Нужно: OrcaSlicer 2.5.2 или новее, QIDI Q2 с прошивкой 01.01.03.04, QIDI Plus 5 с прошивкой 01.01.02.02
или QIDI Max4 с прошивкой 01.01.07.02, принтер добавлен в Orca с сетевым адресом.

1. В OrcaSlicer: меню ≡ рядом с «Файлом» > Помощь > Открыть папку слайсера (на macOS «Помощь» в строке меню).
   Распакуйте папку qidi_box_sync в orca_plugins внутри неё (если папки orca_plugins нет - создайте):
   должно получиться orca_plugins/qidi_box_sync/qidi_box_sync.py
2. Перезапустите OrcaSlicer, откройте «Плагины» (меню ≡ рядом с «Файлом»; на macOS Файл > Плагины),
   отметьте QIDI Box Sync.
3. Orca спросит разрешения - разрешите. Рядом с «Подготовкой», «Предпросмотром», «Принтером» появится
   вкладка «QIDI Box Sync».
4. На вкладке - «Как пользоваться».

Новая версия: распакуйте её поверх старой папки.

Папка слайсера, если Orca нет под рукой:
   Windows   %APPDATA%\\OrcaSlicer
   macOS     ~/Library/Application Support/OrcaSlicer
   Linux     ~/.config/OrcaSlicer
   Flatpak   ~/.var/app/com.orcaslicer.OrcaSlicer/config/OrcaSlicer

Проще: файл .whl из того же релиза ставится из самой Orca, без папок:
https://github.com/desishe/qidi-box-sync/blob/main/README.ru.md#установка
Ставьте что-то одно: папку и .whl Orca считает двумя разными плагинами.

Принтер ваш, и решения ваши: плагином вы пользуетесь на свой страх и риск, за поломки от неверного
обращения автор ответственности не несёт. Вас предупреждали.
"""


def wheel(values):
    """dist/qidi_box_sync_any.whl; values — the plugin header values of build.meta().

    Orca reads Name, Version, Summary and Author of METADATA and imports the package named after Name ("QIDI-Box-Sync"
    -> qidi_box_sync). RECORD lists every file with its hash, as in any wheel."""
    version = values['version']
    info = 'qidi_box_sync-%s.dist-info' % version
    files = []
    for src, rel in install.plugin_files():
        with open(src, 'rb') as f:
            files.append(('qidi_box_sync/' + ('__init__.py' if rel == 'qidi_box_sync.py' else rel), f.read()))
    metadata = [
        'Metadata-Version: 2.1',
        'Name: ' + values['name'].replace(' ', '-'),
        'Version: ' + version,
        'Summary: ' + values['description'],
        'Author: ' + values['author'],
        'Requires-Python: ' + values['requires-python'],
    ]
    files.append((info + '/METADATA', ('\n'.join(metadata) + '\n').encode('utf-8')))
    files.append(
        (info + '/WHEEL', b'Wheel-Version: 1.0\nGenerator: pack.py\nRoot-Is-Purelib: true\nTag: py3-none-any\n')
    )
    record = [
        '%s,sha256=%s,%d'
        % (name, base64.urlsafe_b64encode(hashlib.sha256(data).digest()).rstrip(b'=').decode(), len(data))
        for name, data in files
    ]
    files.append((info + '/RECORD', ('\n'.join(record + [info + '/RECORD,,']) + '\n').encode('utf-8')))
    path = os.path.join(build.ROOT, 'dist', 'qidi_box_sync_any.whl')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for name, data in files:
            z.writestr(name, data)
    return path


def main():
    install.tested_build()
    values = build.meta()[1]
    version = values['version']
    path = os.path.join(build.ROOT, 'dist', 'qidi_box_sync.zip')
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for src, rel in install.plugin_files():
            z.write(src, 'qidi_box_sync/' + rel)
        for name in ('LICENSE', 'THIRD_PARTY_NOTICES.md'):
            z.write(os.path.join(build.ROOT, name), name)
        z.writestr('INSTALL.txt', INSTALL.format(version=version).replace('\n', '\r\n'))
    for packed in (path, wheel(values)):
        with zipfile.ZipFile(packed) as z:
            for name in z.namelist():
                print(name)
        print('packed', os.path.relpath(packed, build.ROOT), os.path.getsize(packed), 'bytes')


if __name__ == '__main__':
    main()
