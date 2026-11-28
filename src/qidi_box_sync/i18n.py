"""Interface language: English in the code, Russian by gettext when Orca's language is Russian.

The catalogue is locale/ru/LC_MESSAGES/qidi_box_sync.po; the build compiles it with Babel and puts the .mo into the
plugin file (MO_RU), since Orca loads the plugin as one file."""

import base64
import gettext
import io
import os

import orca

DOMAIN = 'qidi_box_sync'
LOCALE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'locale')
MO_RU: str | None = None  # base64 of the compiled Russian catalogue, set by the build


class Lang:
    """Orca's interface language. app_info() works only on the UI thread, so it is read there and remembered."""

    code = 'en'
    _ru: gettext.NullTranslations | None = None

    @classmethod
    def remember(cls) -> None:
        try:
            code = str(orca.host.app_info().get('language', ''))
        except RuntimeError:  # not on the UI thread: keep the language read before
            return
        cls.code = 'ru' if code.lower().startswith('ru') else 'en'

    @classmethod
    def russian(cls) -> gettext.NullTranslations:
        if cls._ru is None:
            if MO_RU:
                cls._ru = gettext.GNUTranslations(io.BytesIO(base64.b64decode(MO_RU)))
            else:
                cls._ru = gettext.translation(DOMAIN, localedir=LOCALE_DIR, languages=['ru'], fallback=True)
        return cls._ru


def _(text: str) -> str:
    """Translation of an English interface text."""
    return Lang.russian().gettext(text) if Lang.code == 'ru' else text
