[English](README.md) | Русский

# QIDI Box Sync

Плагин OrcaSlicer для принтеров QIDI с QIDI Box. Управление Box — на вкладке **Q2 QidiBox** в Orca.

| Принтер     | Прошивка    | Профиль принтера в Orca                              |
|-------------|-------------|------------------------------------------------------|
| QIDI Q2     | 01.01.03.04 | `Qidi Q2`                                            |
| QIDI Plus 5 | 01.01.02.02 | `Qidi X-Plus 5`                                      |
| QIDI Max4   | 01.01.07.02 | `Qidi X-Max 4` (на живом принтере ещё не проверялся) |

Другие версии прошивки не поддерживаются: плагин так и скажет и ничего на принтере не сделает. OrcaSlicer 2.5.2 или
новее.

- **Слоты Box** — после штатной синхронизации пластиков Orca ставит в проект ваши профили пластика, подобранные по
  коду каждого слота.
- **Мои профили** — даёт вашим профилям пластика коды Box (`box_code: <код>` в заметках пластика).
- **Список пластиков на принтере** — собирает список, который знают экран принтера и Box (выбранная часть встроенного
  списка QIDI и ваши пластики), и отправляет его на принтер, сначала показав, что изменится.
- **Fluidd patch** — возвращает во Fluidd карточку Box и выбор слотов при печати, а Moonraker отдаёт у файлов печати
  верную пластину и миниатюры.

На принтер ничего не уходит само: каждое изменение сначала показывается в окне.

Интерфейс на английском и русском.

Совместимость с QIDI Plus 5 внёс [Alexander Pron (pron82)](https://github.com/pron82).

> Принтер ваш, и решения ваши: плагином вы пользуетесь на свой страх и риск, за поломки от неверного обращения автор
> ответственности не несёт. Вас предупреждали.

## Установка

Одинаково на Windows, macOS и Linux:

1. Скачайте [qidi_box_sync_any.whl](https://github.com/desishe/qidi-box-sync/releases/latest/download/qidi_box_sync_any.whl)
   — последняя версия ([все релизы](https://github.com/desishe/qidi-box-sync/releases)).
2. В OrcaSlicer откройте «Плагины»: меню ≡ рядом с «Файлом» (на macOS «Файл > Плагины»). Там стрелка у
   «Установить плагин» > «Установить локальный плагин», затем сама кнопка, укажите файл.
3. Разрешите то, что спросит Orca. Рядом с «Подготовкой», «Предпросмотром», «Принтером» появится вкладка **Q2 QidiBox**.

Новый .whl ставится так же и заменяет старый. Чтобы положить плагин руками, есть
[qidi_box_sync.zip](https://github.com/desishe/qidi-box-sync/releases/latest/download/qidi_box_sync.zip) с
INSTALL.txt внутри. Ставьте что-то одно, .whl или zip: Orca считает их двумя разными плагинами.

## Документация

Та же справка, что на вкладке, по её разделам:

- [Слоты Box](docs/ru/box-slots.md)
- [Мои профили](docs/ru/my-profiles.md)
- [Список пластиков на принтере](docs/ru/filament-list.md)
- [Fluidd patch](docs/ru/fluidd-patch.md) и как он устроен: [Fluidd patch изнутри](docs/ru/fluidd-patch-inside.md)

## Слоты Box для «Upload and Print»

В расширенных настройках процесса выберите **QIDI Box print slots** в поле **Slicing Pipeline Plugin**. В окне
плагинов Orca запустите **Confirm QIDI Box print slots**, выберите занятый слот для каждого пластика на пластине и
проверьте команды. Сохраните файл или выберите **Upload and Print**. Назначения попадут и в обычный .gcode, и в
G-код внутри .gcode.3mf. Перед повторной печатью сохранённого файла после перестановки катушек проверьте слоты.
Если в стартовом G-коде уже задан другой слот для того же инструмента, Orca остановит экспорт и покажет конфликт.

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
