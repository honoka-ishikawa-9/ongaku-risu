"""
Multi Languages Message Module.
"""

from pathlib import Path
from types import SimpleNamespace

import rtoml
from attrs import fields

from src.core.settings import g_settings, _Settings, SETTINGS_FILE
from src.utils import dump_toml


def _load_toml(p: Path) -> dict:
    return rtoml.load(p) if p.is_file() else {}


_data = {
    **_load_toml(Path("lang", "en.toml")),
    **_load_toml(Path("lang", f"{g_settings.language}.toml"))
}


g_message = SimpleNamespace(**_data)


def _translate_settings_file(g_message) -> None:
    set2comment = {
        _Settings.log_level.__name__: g_message.SET_20260131_090300,
        _Settings.language.__name__: g_message.SET_20260131_090301,

        _Settings.metadata_directory.__name__: g_message.SET_20260131_090303,
        _Settings.resource_directory.__name__: g_message.SET_20260131_090304,

        _Settings.ui_color_theme.__name__: g_message.SET_20260131_090306,
        _Settings.ui_font_size.__name__: g_message.SET_20260131_090307,
        _Settings.ui_font_family.__name__: g_message.SET_20260131_090308,
        _Settings.ui_cov_sources.__name__: g_message.SET_20260131_090310,
        _Settings.ui_cov_country.__name__: g_message.SET_20260131_090310,

        _Settings.lastfm_api_key.__name__: g_message.SET_20260817_093209,

        _Settings.ffmpeg_exe_path.__name__: g_message.SET_20260817_093202,
        _Settings.ffprobe_exe_path.__name__: g_message.SET_20260817_093203,
        _Settings.pngquant_exe_path.__name__: g_message.SET_20260817_093204,
        _Settings.winrar_exe_path.__name__: g_message.SET_20260817_093205,
        _Settings.pgsql_bin_path.__name__: g_message.SET_20260817_093206,
    }

    lines = []

    for attr in fields(_Settings):
        name = attr.name
        comment = set2comment.get(name)
        if comment:
            # support multi lines comment
            lines.append("# " + comment.replace("\n", "\n# "))
        toml_str = dump_toml({name: getattr(g_settings, name)}).strip()
        lines.append(toml_str)
        lines.append("")

    text = "\n".join(lines)

    if not SETTINGS_FILE.is_file() or text != SETTINGS_FILE.read_text(encoding="utf-8"):
        SETTINGS_FILE.write_text(text, encoding="utf-8")


_translate_settings_file(g_message)

