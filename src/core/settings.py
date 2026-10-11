"""
Global Settings Module.
"""

import os
import sys
import json
import logging
from pathlib import Path

executable = Path(sys.argv[0])

# change the current working directory
if executable.suffix == ".py":
    os.chdir(Path(__file__).parent.parent.parent)
else:
    os.chdir(executable.parent)

from attrs import define, field, validators, fields
from cattrs import Converter


SETTINGS_FILE = Path("./settings.json")

_LOG_LEVELS = (logging.DEBUG, logging.INFO, logging.WARNING)
_LANGUAGES = ("en", "zh", "ja", "ko", "es", "fr", "de", "it", "pt")
_COLOR_THEMES = ("light", "dark")


@define(slots=True)
class _Settings:

    _converter = Converter()

    #### global settings constants
    TMP_DIRECTORY = os.path.abspath("tmp")
    LOG_DIRECTORY = os.path.join(TMP_DIRECTORY, "log")
    CACHE_DIRECTORY = os.path.join(TMP_DIRECTORY, "cache")
    REQUESTS_CACHE_DIRECTORY = os.path.join(TMP_DIRECTORY, "requests_cache")

    BIN_DIRECTORY = os.path.abspath("bin")
    ALBUM_DB_PGDATA = os.path.join(TMP_DIRECTORY, "album_database")
    ALBUM_DB_PGPORT = 55431

    #### global settings variables
    language: str = field(default="zh", validator=validators.in_(_LANGUAGES))

    metadata_directory: str = field(default="D:/ongaku-metadata", converter=os.path.abspath)
    resource_directory: str = field(default="D:/ongaku-resource", converter=os.path.abspath)

    ui_color_theme: str = field(default="light", validator=validators.in_(_COLOR_THEMES))

    ui_font_size: int = field(default=9, validator=validators.gt(0))
    ui_font_family: str = field(default="JetBrains Mono", validator=validators.instance_of(str))

    log_level: int = field(default=logging.INFO, validator=validators.in_(_LOG_LEVELS))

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
    winterm_bin_path: str = field(default="", converter=os.path.abspath)

    @classmethod
    def load(cls) -> "_Settings":
        if not SETTINGS_FILE.exists():
            obj = cls()
            return obj

        try:
            data = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
        except Exception as e:
            print(f"Failed to parse settings file. {e}")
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

        return cls._converter.structure(data, cls)

    def save(self) -> None:
        data = self._converter.unstructure(self)
        SETTINGS_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=4))


g_settings = _Settings.load()






