"""
Multi Languages Message Module.
"""

import rtoml
import sys
from pathlib import Path
from types import SimpleNamespace

from src.core.settings import g_settings

executable = Path(sys.argv[0])

if executable.suffix == ".py":
    _LANG_DIRECTORY = "./locales"
else:
    _LANG_DIRECTORY = "./_internal/_locales"


def _load_toml(p: Path) -> dict:
    return rtoml.load(p) if p.is_file() else {}


def _load_i18n(lang: str) -> SimpleNamespace:
    data = {
        **_load_toml(Path(_LANG_DIRECTORY, "en.toml")),
        **_load_toml(Path(_LANG_DIRECTORY, f"{lang}.toml"))
    }

    return SimpleNamespace(**data)


g_i18n = _load_i18n(g_settings.language)



