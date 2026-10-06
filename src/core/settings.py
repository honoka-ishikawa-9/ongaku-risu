"""
Global Settings Module.
"""

import os
import sys
import logging
from pathlib import Path

executable = Path(sys.argv[0])

# change the current working directory
if executable.suffix == ".py":
    os.chdir(Path(__file__).parent.parent.parent)
else:
    os.chdir(executable.parent)

import rtoml
from attrs import define, field, validators, fields
from cattrs import Converter


SETTINGS_FILE = Path("./settings.toml")

_LOG_LEVELS = (logging.DEBUG, logging.INFO, logging.WARNING, logging.ERROR, logging.FATAL)
_LANGUAGES = ("en", "zh-CN", "ja", "ko")
_COLOR_THEMES = ("dark", "light")


# read only
@define(slots=True, frozen=True)
class _Settings:

    # global settings constants
    TMP_DIRECTORY = os.path.abspath("tmp")
    LOG_DIRECTORY = os.path.join(TMP_DIRECTORY, "log")
    CACHE_DIRECTORY = os.path.join(TMP_DIRECTORY, "cache")
    REQUESTS_CACHE_DIRECTORY = os.path.join(TMP_DIRECTORY, "requests_cache")

    BIN_DIRECTORY = os.path.abspath("bin")
    ALBUM_DB_PGDATA = os.path.join(TMP_DIRECTORY, "album_database")
    ALBUM_DB_PGPORT = 55431

    # global settings variables
    log_level: int = field(default=20, validator=validators.in_(_LOG_LEVELS))
    language: str = field(default="zh-CN", validator=validators.in_(_LANGUAGES))

    metadata_directory: str = field(default="D:/ongaku-metadata", converter=os.path.abspath)
    resource_directory: str = field(default="D:/ongaku-resource", converter=os.path.abspath)

    ui_color_theme: str = field(default="light", validator=validators.in_(_COLOR_THEMES))
    ui_font_size: int = field(default=9, validator=validators.gt(0))
    ui_font_family: str = field(default="JetBrains Mono", validator=validators.instance_of(str))
    ui_cov_sources: str = field(default="amazonmusic,applemusic,itunes,ototoy,kkbox,lastfm,musicbrainz,discogs,soundcloud", 
                                validator=validators.instance_of(str))
    ui_cov_country: str = field(default="jp", validator=validators.instance_of(str))

    lastfm_api_key: str = field(default="", validator=validators.instance_of(str))

    ffmpeg_bin_path: str = field(default="./bin/ffmpeg/ffmpeg.exe", converter=os.path.abspath)
    ffprobe_bin_path: str = field(default="./bin/ffmpeg/ffprobe.exe", converter=os.path.abspath)
    pngquant_bin_path: str = field(default="./bin/ffmpeg/pngquant.exe", converter=os.path.abspath)
    libarchive_bin_path: str = field(default="./bin/WinRAR/Rar.exe", converter=os.path.abspath)
    winrar_bin_path: str = field(default="./bin/WinRAR/Rar.exe", converter=os.path.abspath)
    pgsql_bin_path: str = field(default="./bin/pgsql/bin", converter=os.path.abspath)

    @classmethod
    def load(cls) -> "_Settings":
        if not SETTINGS_FILE.exists():
            obj = cls()
            return obj

        try:
            text = SETTINGS_FILE.read_text(encoding="utf-8")
            data = rtoml.loads(text)
        except Exception as e:
            print(f"Failed to parse settings file. {text} {e}")
            return cls()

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

        converter = Converter()
        return converter.structure(data, cls)


g_settings = _Settings.load()






