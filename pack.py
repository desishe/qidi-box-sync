"""Packs the plugin into one zip to hand to other people: dist/qidi_box_sync-<version>.zip.

    python -I -B pack.py

Inside — the folder qidi_box_sync/ as Orca wants it in orca_plugins/ (the built file and data/), plus the license,
the notices and INSTALL.txt with how to put it in. Same files as install.py puts into Orca."""

import os
import zipfile

import build
import install

INSTALL = """QIDI Box Sync {version} - OrcaSlicer plugin for the QIDI Q2 with the QIDI Box

Needs: OrcaSlicer 2.5.2 or newer, QIDI Q2 on firmware 01.01.03.04, the printer added in Orca with its network address.

1. Unpack the folder qidi_box_sync into %APPDATA%\\OrcaSlicer\\orca_plugins\\
   (create orca_plugins if there is none): you get
   %APPDATA%\\OrcaSlicer\\orca_plugins\\qidi_box_sync\\qidi_box_sync.py
2. Start OrcaSlicer (or restart it), open File > Plugins, tick QIDI Box Sync to activate it.
3. Orca asks for permissions: allow them. The tab "Q2 QidiBox" appears next to Prepare, Preview, Device.
4. On the tab: "Help".

Your printer, your call: use the plugin at your own risk; the author takes no responsibility for damage
caused by misuse. You have been warned.

----

QIDI Box Sync {version} - плагин OrcaSlicer для QIDI Q2 с QIDI Box

Нужно: OrcaSlicer 2.5.2 или новее, QIDI Q2 с прошивкой 01.01.03.04, принтер добавлен в Orca с сетевым адресом.

1. Распакуйте папку qidi_box_sync в %APPDATA%\\OrcaSlicer\\orca_plugins\\
   (если папки orca_plugins нет - создайте): должно получиться
   %APPDATA%\\OrcaSlicer\\orca_plugins\\qidi_box_sync\\qidi_box_sync.py
2. Запустите OrcaSlicer (или перезапустите), откройте Файл > Плагины, отметьте QIDI Box Sync.
3. Orca спросит разрешения - разрешите. Рядом с «Подготовкой», «Предпросмотром», «Принтером» появится
   вкладка «Q2 QidiBox».
4. На вкладке - «Как пользоваться».

Принтер ваш, и решения ваши: плагином вы пользуетесь на свой страх и риск, а за поломки от неверного
обращения автор ответственности не несёт. Мы вас предупреждали.
"""


def main():
    install.tested_build()
    version = build.meta()[1]['version']
    path = os.path.join(build.ROOT, 'dist', 'qidi_box_sync-%s.zip' % version)
    with zipfile.ZipFile(path, 'w', zipfile.ZIP_DEFLATED) as z:
        for src, rel in install.plugin_files():
            z.write(src, 'qidi_box_sync/' + rel)
        for name in ('LICENSE', 'THIRD_PARTY_NOTICES.md'):
            z.write(os.path.join(build.ROOT, name), name)
        z.writestr('INSTALL.txt', INSTALL.format(version=version).replace('\n', '\r\n'))
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            print(name)
    print('packed', os.path.relpath(path, build.ROOT), os.path.getsize(path), 'bytes')


if __name__ == '__main__':
    main()
