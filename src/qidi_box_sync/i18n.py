"""Interface language: English in the code, Russian from the catalogue when Orca's language is Russian.

The catalogue is locale/ru/LC_MESSAGES/qidi_box_sync.po; the build turns it into locale/ru.json next to the plugin file
(English text -> Russian): plain text, which Orca Cloud's check reads, unlike a compiled .mo. The sources have no
ru.json: there the interface stays English."""

import json
import os

import orca

RU_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'locale', 'ru.json')


class Lang:
    """Orca's interface language. app_info() works only on the UI thread, so it is read there and remembered."""

    code = 'en'
    _ru: dict[str, str] | None = None

    @classmethod
    def remember(cls) -> None:
        try:
            code = str(orca.host.app_info().get('language', ''))
        except RuntimeError:  # not on the UI thread: keep the language read before
            return
        cls.code = 'ru' if code.lower().startswith('ru') else 'en'

    @classmethod
    def russian(cls) -> dict[str, str]:
        if cls._ru is None:
            try:
                with open(RU_FILE, encoding='utf-8') as f:
                    cls._ru = json.load(f)
            except FileNotFoundError:
                cls._ru = {}
        return cls._ru


def _(text: str) -> str:
    """Translation of an English interface text."""
    return Lang.russian().get(text, text) if Lang.code == 'ru' else text
