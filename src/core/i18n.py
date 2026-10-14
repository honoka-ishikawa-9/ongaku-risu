"""
Multi Languages Message Module.
"""

import os
from pathlib import Path
from types import SimpleNamespace

import rtoml

from src.core.settings import g_settings


_LANG_DIRECTORY = os.path.abspath("./locales")


def _load_toml(p: Path) -> dict:
    return rtoml.load(p) if p.is_file() else {}


def _load_i18n(lang: str) -> SimpleNamespace:
    data = {
        **_load_toml(Path(_LANG_DIRECTORY, "en.toml")),
        **_load_toml(Path(_LANG_DIRECTORY, f"{lang}.toml"))
    }

    return SimpleNamespace(**data)


g_i18n = _load_i18n(g_settings.language)



