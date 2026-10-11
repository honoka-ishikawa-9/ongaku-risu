"""
Multi Languages Message Module.
"""

from pathlib import Path
from types import SimpleNamespace

import rtoml

from src.core.settings import g_settings


g_message = SimpleNamespace()


def _load_toml(p: Path) -> dict:
    return rtoml.load(p) if p.is_file() else {}


def reload_g_message() -> None:
    _data = {
        **_load_toml(Path("lang", "en.toml")),
        **_load_toml(Path("lang", f"{g_settings.language}.toml"))
    }

    g_message.__dict__.clear()
    g_message.__dict__.update(_data)


reload_g_message()



