[English](README.md) | Русский

# QIDI Box Sync

Плагин OrcaSlicer для QIDI Q2 с QIDI Box. Всё на вкладке **Q2 QidiBox** в Orca.

- **Слоты Box** — после штатной синхронизации пластиков Orca ставит в проект ваши профили пластика, подобранные по
  коду каждого слота.
- **Мои профили** — даёт вашим профилям пластика коды Box (`box_code: <код>` в заметках пластика).
- **Список пластиков на принтере** — собирает список, который знают экран принтера и Box (выбранная часть встроенного
  списка QIDI и ваши пластики), и отправляет его на принтер, сначала показав, что изменится.
- **Fluidd patch** — возвращает во Fluidd карточку Box и выбор слотов при печати, которые QIDI убрала в прошивке
  01.01.03.04, а Moonraker отдаёт у файлов печати верную пластину и миниатюры.

На принтер ничего не уходит само: каждое изменение сначала показывается в окне.

**Работает только с QIDI Q2 на прошивке 01.01.03.04 и OrcaSlicer 2.5.2 или новее.** Интерфейс на английском и
русском.

> Принтер ваш, и решения ваши: плагином вы пользуетесь на свой страх и риск, а за поломки от неверного обращения автор
> ответственности не несёт. Мы вас предупреждали.

## Установка

Последняя версия, со страницы [Releases](https://github.com/desishe/qidi-box-sync/releases/latest):

- [qidi_box_sync_any.whl](https://github.com/desishe/qidi-box-sync/releases/latest/download/qidi_box_sync_any.whl) —
  плагин одним файлом, ставится из самой Orca;
- [qidi_box_sync.zip](https://github.com/desishe/qidi-box-sync/releases/latest/download/qidi_box_sync.zip) — тот же
  плагин папкой, чтобы положить руками.

Ставьте что-то одно: папку и .whl Orca считает двумя разными плагинами.

**Файл .whl** — одинаково на Windows, macOS и Linux:

1. В OrcaSlicer откройте «Файл > Плагины».
2. Откройте стрелку у «Установить плагин», выберите «Установить локальный плагин» и укажите файл .whl.
3. Orca спросит разрешения — разрешите. Рядом с «Подготовкой», «Предпросмотром», «Принтером» появится вкладка
   **Q2 QidiBox**.

Новая версия: поставьте новый .whl так же, он заменит старый. Orca снова спросит разрешения.

**Архив zip:**

1. В OrcaSlicer: «Помощь > Открыть папку слайсера». Распакуйте папку `qidi_box_sync` в `orca_plugins` внутри неё
   (если папки `orca_plugins` нет — создайте): должно получиться `orca_plugins/qidi_box_sync/qidi_box_sync.py`.
2. Перезапустите OrcaSlicer, откройте «Файл > Плагины» и отметьте QIDI Box Sync.
3. Разрешите то, что спросит Orca, как выше.

Новая версия: распакуйте её поверх старой папки.

Папка слайсера, если Orca нет под рукой:

| Система | Папка |
|---|---|
| Windows | `%APPDATA%\OrcaSlicer` |
| macOS | `~/Library/Application Support/OrcaSlicer` |
| Linux | `~/.config/OrcaSlicer` |
| Linux, Flatpak | `~/.var/app/com.orcaslicer.OrcaSlicer/config/OrcaSlicer` |

## Документация

Та же справка, что на вкладке, по её разделам:

- [Слоты Box](docs/ru/box-slots.md)
- [Мои профили](docs/ru/my-profiles.md)
- [Список пластиков на принтере](docs/ru/filament-list.md)
- [Fluidd patch](docs/ru/fluidd-patch.md) и как он устроен: [Fluidd patch изнутри](docs/ru/fluidd-patch-inside.md)

## Скриншоты

Слоты Box: плагин подбирает ваши профили по коду каждого слота и показывает замены; красные строки — без профиля.

![Пластики Box → «Подготовка»](src/qidi_box_sync/data/help_sync_plan.ru.webp)

Карточка Box во Fluidd: пластик и цвет слота, кнопки слота — загрузить, выгрузить, извлечь, перечитать метку.

![Карточка Box во Fluidd](src/qidi_box_sync/data/help_fluidd_card.ru.webp)

Печать из Fluidd: какой пластик файла из какого слота пойдёт; слоты подбираются сами.

![Печать из Fluidd](src/qidi_box_sync/data/help_fluidd_print.ru.webp)

## Устройство

```
src/qidi_box_sync/   плагин: модули, data/, locale/ (русский перевод, .po)
tests/               unittest без Orca (поддельный модуль orca), tests/data/
fluidd/              карточка Fluidd: проект Vue 2 + Vite, dist/box.js уходит на принтер
moonraker/           metadata.py для Moonraker: наш и заводской
build.py             собирает модули в один файл плагина для Orca (dist/), компилирует перевод
install.py           запускает тесты, собирает и копирует плагин в Orca
```

## Разработка

Python через [uv](https://docs.astral.sh/uv/), стиль и проверки — ruff:

```
uv sync
uv run ruff check . && uv run ruff format --check .
uv run python -B -m unittest discover -s tests -t tests
uv run python install.py      # в %APPDATA%\OrcaSlicer\orca_plugins\qidi_box_sync\
```

Потом в Orca: Plugins → QIDI Box Sync → Reload (перезапуск не нужен).

Карточка Fluidd (Node.js нужен, только если её меняете):

```
cd fluidd
npm install
npm run build                 # fluidd/dist/box.js, хранится в репозитории
```

Переводы: английские строки — в коде, русские — в `src/qidi_box_sync/locale/ru/LC_MESSAGES/qidi_box_sync.po`;
сборка падает, если у строки нет перевода.

## Лицензия

GPL-3.0-or-later, см. `LICENSE`. Части других проектов и их лицензии — `THIRD_PARTY_NOTICES.md`.
