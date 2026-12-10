"""A stand-in for Orca's `orca` module: just enough for the plugin to import and for the tests to feed it data."""

import sys
import types


class FakePreset:
    """orca.host.Preset: name, flags and serialized config values, as Orca's config_value gives them."""

    def __init__(self, name, config=None, user=False, system=False, visible=True, compatible=True, dirty=False):
        self.name, self.config = name, config or {}
        self._user, self.is_system, self.is_visible = user, system, visible
        self.is_compatible, self.is_dirty = compatible, dirty

    def is_user(self):
        return self._user

    def config_value(self, key):
        return serialize(self.config[key]) if key in self.config else None


def serialize(value):
    """Orca's opt_serialize: number vectors joined by ',', string vectors by ';', strings quoted when they need it
    (escape_strings_cstyle)."""
    if not isinstance(value, list):
        return str(value)

    def number(s):
        try:
            float(s)
        except ValueError:
            return False
        return True

    if value and all(number(s) for s in value):
        return ','.join(str(s) for s in value)

    def one(s):
        s = str(s)
        if s and not any(c in s for c in ' \t;\\"\r\n'):
            return s
        return '"' + s.replace('\\', '\\\\').replace('"', '\\"').replace('\r', '\\r').replace('\n', '\\n') + '"'

    return ';'.join(one(s) for s in value)


def install():
    """Puts a fake `orca` into sys.modules and returns it."""
    orca = types.ModuleType('orca')

    class Base:
        def get_config(self):
            return '{}'

    orca.base = Base
    orca.plugin = lambda cls: cls
    orca.script = types.SimpleNamespace(ScriptPluginCapabilityBase=Base)
    orca.pages = types.SimpleNamespace(PagesPluginCapabilityBase=Base)
    orca.slicing = types.SimpleNamespace(
        SlicingPipelineCapabilityBase=Base,
        Step=types.SimpleNamespace(psGCodePostProcess='psGCodePostProcess'),
    )
    orca.LifecycleEvent = types.SimpleNamespace(PresetSelected='PresetSelected')
    orca.ExecutionResult = types.SimpleNamespace(success=lambda text: text)
    orca.host = types.SimpleNamespace(app_info=lambda: {'language': 'en'})
    sys.modules['orca'] = orca
    return orca
