"""
Global Settings Module.
"""

import json
import logging
from pathlib import Path

from attrs import define, field, validators, fields
from cattrs import Converter


SETTINGS_FILE = Path("./settings.json")

_LOG_LEVELS = (logging.DEBUG, logging.INFO, logging.WARNING)
_LANGUAGES = ("en", "zh", "ja", "ko", "es", "fr", "de", "it", "pt")
_UI_COLOR_THEMES = ("light", "dark")
_UI_FONT_SIZES = tuple(range(8, 16))


_converter = Converter()


# read only
@define(frozen=True, slots=True)
class _Settings:
    language: str = field(default="zh", validator=validators.in_(_LANGUAGES))

    metadata_directory: str = field(default="", validator=validators.instance_of(str))
    resource_directory: str = field(default="", validator=validators.instance_of(str))

    ui_color_theme: str = field(default="light", validator=validators.in_(_UI_COLOR_THEMES))

    ui_font_size: int = field(default=9, validator=validators.in_(_UI_FONT_SIZES))
    ui_font_family: str = field(default="JetBrains Mono", validator=validators.instance_of(str))

    log_level: int = field(default=logging.INFO, validator=validators.in_(_LOG_LEVELS))

    cov_sources: str = field(default="amazonmusic,applemusic,itunes,ototoy,kkbox,lastfm,musicbrainz,discogs,soundcloud", 
                                validator=validators.instance_of(str))
    cov_country: str = field(default="jp", validator=validators.instance_of(str))

    ffmpeg_bin_path: str = field(default="", validator=validators.instance_of(str))
    ffprobe_bin_path: str = field(default="", validator=validators.instance_of(str))
    pngquant_bin_path: str = field(default="", validator=validators.instance_of(str))
    libarchive_bin_path: str = field(default="", validator=validators.instance_of(str))
    winrar_bin_path: str = field(default="", validator=validators.instance_of(str))
    pgsql_bin_path: str = field(default="", validator=validators.instance_of(str))

    lastfm_api_key: str = field(default="", validator=validators.instance_of(str))
    shiqianjiang_api_key: str = field(default="", validator=validators.instance_of(str))

    @classmethod
    def structure_from(cls, data: dict) -> "_Settings":
        # replaced invalid values with default values
        for attr in fields(cls):
            name = attr.name
            if name in data:
                try:
                    attr.validator and attr.validator(None, attr, data[name])
                except Exception as e:
                    print(f"Invalid field value: {name}")
                    print(e)
                    data.pop(name)

        return _converter.structure(data, cls)


if not SETTINGS_FILE.is_file():
    g_settings = _Settings()
else:
    try:
        g_settings = _Settings.structure_from(json.loads(SETTINGS_FILE.read_text(encoding="utf-8")))
    except Exception as e:
        print(f"Failed to parse settings file. {e}")
        g_settings = _Settings()


SETTINGS_FILE.write_text(json.dumps(_converter.unstructure(g_settings), ensure_ascii=False, indent=4))



