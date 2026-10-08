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


def _load_message() -> None:
    global g_message
    _data = {
        **_load_toml(Path("lang", "en.toml")),
        **_load_toml(Path("lang", f"{g_settings.language}.toml"))
    }

    g_message = SimpleNamespace(**_data)


_load_message()



