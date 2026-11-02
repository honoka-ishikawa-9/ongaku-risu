"""
Defines the text format for storing data models 
and the file name format for storing audio resources.
"""

import os
import hashlib
from pathlib import Path

import rtoml
from attrs import asdict
from cattrs import Converter

from src.core.basemodels import Album, TrackMark
from src.utils import legalize_filename, dump_toml

# accepted audio file format
AUDIO_EXTS = {".mp3", ".flac"}

# accepted album archive file format
# https://github.com/libarchive/libarchive/wiki/LibarchiveFormats
ARCHIVE_EXTS = {".rar", ".tar", ".iso", ".zip", ".7z"}

# stemname format of album directory/archive path
ALBUM_STEMNAME_FMT = "[{catalognumber}] [{date}] {album} [{trackcounts}]"

# stemname format of audio path
TRACK_STEMNAME_FMT = "{tracknumber}. {title}"

COVER_FILENAME = "cover.png"

# FLAC format cover is limited to 16 MiB.
MAX_COVER_FILESIZE = 16 * 1024 * 1024


def album_stemname(album: Album) -> str:
    """
    Return the stemname for the given album as defined in `ALBUM_STEMNAME_FMT`. 
    """
    name = ALBUM_STEMNAME_FMT.format(catalognumber=album.catalognumber, date=album.date, 
                                 album=album.album, trackcounts=len(album.tracks))
    name = legalize_filename(name)
    return name


def track_stemnames(album: Album) -> list[str]:
    """
    Return the track stemnames for the given album as defined in `TRACK_STEMNAME_FMT`. 
    """
    if not album.tracks:
        return []
    digit_length = len(str(len(album.tracks)))
    names = [f"{str(i+1).zfill(digit_length)}. {t.title}" for i, t in enumerate(album.tracks)]
    names = list(map(legalize_filename, names))
    return names


def dump_albums_to_toml(albums: list[Album], filepath: str = "") -> str:
    """
    Serialize a list of `Album` models to TOML format and optionally save to a file.

    1. sort in ascending order by `Album.date`.
    """
    obj = {}
    for a in sorted(albums, key=lambda a: a.date):
        d = asdict(a)
        d["tracks"] = [[t.tracknumber, t.title, t.artist, t.mark] for t in a.tracks]
        key = (a.catalognumber, a.date, a.album, *(t.title for t in a.tracks))
        obj[hashlib.md5((str(key)).encode()).hexdigest()] = d

    string = dump_toml(obj)

    if filepath:
        # file header comment
        comment_lines = []
        if os.path.isfile(filepath):
            text = Path(filepath).read_text(encoding="utf-8")
            for l in map(str.lstrip, text.splitlines()):
                if l.startswith('#'):
                    comment_lines.append(l.rstrip())
                else:
                    break
        header_comment = "\n".join((comment_lines or ["# "+"="*77, "# File Header Comment", "# "+"="*77]) + ["", "", ""])
        Path(filepath).write_text(header_comment + string)

    return string


def load_albums_from_toml(filepath: str) -> list[Album]:
    """
    Load and parse a list of `Album` models from a TOML file.
    """
    text = Path(filepath).read_text(encoding="utf-8")
    if not text:
        return []
    obj = rtoml.loads(text)
    ds = obj.values()
    for d in ds:
        # artist, mark field can be omitted
        for t in d["tracks"]:
            if len(t) == 2: t.append("")
            if len(t) == 3: t.append(TrackMark.UNKNOWN)
        d["tracks"] = [{"tracknumber": t[0], "title": t[1], "artist": t[2], "mark": t[3]} 
                       for t in d["tracks"]]
    converter = Converter()
    albums = [converter.structure(d, Album) for d in ds]
    return albums


