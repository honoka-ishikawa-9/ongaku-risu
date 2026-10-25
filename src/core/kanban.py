"""
Kanban Module.
"""

import os
from concurrent.futures import ThreadPoolExecutor
from enum import IntEnum, IntFlag
from functools import cached_property
from pathlib import Path
from typing import Optional

from attrs import define, field, validators

from src.core.basemodels import Album, TrackMark
from src.core.cache import with_persistent_cache
from src.core.storage import album_stemname, track_stemnames, dump_albums_to_toml, load_albums_from_toml, \
    COVER_FILENAME, ARCHIVE_EXTS
from src.external import archive_list, archive_read, archive_stats


cached_arch_list = lambda dstrar: with_persistent_cache(archive_list, os.path.normpath(dstrar), extra_key=os.stat(dstrar).st_mtime)
cached_arch_stats = lambda dstrar: with_persistent_cache(archive_stats, os.path.normpath(dstrar), extra_key=os.stat(dstrar).st_mtime)


class ResourceState(IntEnum):
    """Track/Album resource state."""
    LOSSLESS = 3

    LOSSY = 2

    PARTIAL = 1
    """This album has some audio resources, but some are missing."""

    MISSING = 0


_EXT_2_RESOURCE_STATE = {
    "": ResourceState.MISSING, 
    ".mp3": ResourceState.LOSSY, 
    ".flac": ResourceState.LOSSLESS
}


class MetadataState(IntFlag):
    """Album metadata state."""
    NONE         = 0b000000
    TITLE_EXIST  = 0b000001
    DATE_EXIST   = 0b000010
    CATNO_EXIST  = 0b000100
    TRACK_EXIST  = 0b001000
    ARTIST_EXIST = 0b010000
    COVER_EXIST  = 0b100000
    ALL_EXIST    = 0b111111


@define(slots=True)
class AlbumKanban:
    """
    This class is a collection of statistical attributes of album, 
    such as the album's metadata status and physical resource status.
    """

    album: Album = field(validator=validators.instance_of(Album))

    album_dir: str = field(validator=validators.and_(validators.instance_of(str), validators.min_len(1)))
    """
    The album directory to be scanned. 
    Store audio track files without subdirectories. 
    High priority.
    """

    album_archive: str = field(validator=validators.and_(validators.instance_of(str), validators.min_len(1)))
    """The archive file of album directory to be scanned."""

    def __attrs_post_init__(self) -> None:
        self.album_dir = os.path.abspath(self.album_dir)
        self.album_archive = os.path.abspath(self.album_archive)

    @cached_property
    def cover_path(self) -> tuple[str, str]:
        """
        Cover file path tuple of the album.  
        When cover file is in album directory, or cover file not exist: (album_dir, filename).  
        When cover file is in album archive:                            (album_archive, filename).
        """
        if Path(self.album_dir, COVER_FILENAME).is_file():
            return self.album_dir, COVER_FILENAME
        if os.path.isfile(self.album_archive) and COVER_FILENAME in cached_arch_list(self.album_archive):
            return self.album_archive, COVER_FILENAME
        return self.album_dir, COVER_FILENAME

    @cached_property
    def track_paths(self) -> tuple[tuple[str, str], ...]:
        """
        Track file path tuples of the album.  
        When track file is in album directory:  (album_dir, filename).  
        When track file is in album archive:    (album_archive, filename).  
        When track file not exist:              (album_dir, stemname.placeholder)
        """
        stemnames = track_stemnames(self.album)

        # fill with meaningless suffix because
        # `track_resource_states` is judged according to the suffix
        stem2path = {n: (self.album_dir, f"{n}.placeholder") for n in stemnames}

        if os.path.isfile(self.album_archive):
            stem2path.update({Path(n).stem: (self.album_archive, n) for n in cached_arch_list(self.album_archive)})
        if os.path.isdir(self.album_dir):
            stem2path.update({Path(n).stem: (self.album_dir, n) for n in os.listdir(self.album_dir)})

        return tuple(stem2path[n] for n in stemnames)

    @cached_property
    def metadata_state(self) -> MetadataState:
        s = MetadataState.NONE

        if self.album.album:
            s |= MetadataState.TITLE_EXIST
        if self.album.date:
            s |= MetadataState.DATE_EXIST
        if self.album.catalognumber:
            s |= MetadataState.CATNO_EXIST
        if self.album.tracks:
            s |= MetadataState.TRACK_EXIST
            # all tracks have artist infomation 
            if all(t.artist for t in self.album.tracks):
                s |= MetadataState.ARTIST_EXIST
        if self.cover_path[0] == self.album_archive or Path(*self.cover_path).is_file():
            s |= MetadataState.COVER_EXIST

        return s

    @cached_property
    def track_metadata_states(self) -> tuple[MetadataState, ...]:
        no_artist = MetadataState.ALL_EXIST & ~MetadataState.ARTIST_EXIST
        return tuple((MetadataState.ALL_EXIST if t.artist else no_artist) for t in self.album.tracks)

    @cached_property
    def track_resource_states(self) -> tuple[ResourceState, ...]:
        return tuple(_EXT_2_RESOURCE_STATE.get(Path(p[1]).suffix.lower(), ResourceState.MISSING) for p in self.track_paths)

    @cached_property
    def resource_state(self) -> ResourceState:
        # if album have no tracks 
        if not self.album.tracks:
            s = ResourceState.MISSING
        elif all(self.track_resource_states):
            s = min(self.track_resource_states)
        elif any(self.track_resource_states):
            s = ResourceState.PARTIAL
        else:
            s = ResourceState.MISSING

        return s

    @cached_property
    def is_favourite(self) -> bool:
        return any(t.mark == TrackMark.FAVOURITE for t in self.album.tracks)

    @cached_property
    def track_file_stats(self) -> tuple[Optional[os.stat_result], ...]:
        arch_stats = cached_arch_stats(self.album_archive) if os.path.isfile(self.album_archive) else {}
        dir_stats = {p.name: p.stat() for p in Path(self.album_dir).iterdir()} if os.path.isdir(self.album_dir) else {}
        return tuple(arch_stats.get(p[1]) if p[0] == self.album_archive else dir_stats.get(p[1]) for p in self.track_paths)

    @cached_property
    def cover_file_stat(self) -> Optional[os.stat_result]:
        if self.cover_path[0] == self.album_archive:
            return cached_arch_stats(self.album_archive)[self.cover_path[1]]
        p = Path(*self.cover_path)
        return p.stat() if p.is_file() else None

    def read_path_bytes(self, p: tuple[str, str]) -> bytes:
        """
        Read the file byte data of the given p.
        Returns empty bytes when the file does not exist.

        :param p: `self.cover_path` or `self.track_path`
        """
        if p[0] == self.album_archive:
            return archive_read(*p)
        path = Path(*p)
        return path.read_bytes() if path.is_file() else b""

    def reload(self) -> None:
        self.__attrs_post_init__()
        self.clear_cache()

    def clear_cache(self) -> None:
        _list = ("cover_path", "track_paths", "metadata_state", "track_metadata_states", 
                 "track_resource_states", "resource_state", "is_favourite", 
                 "track_file_stats", "cover_file_stat")
        for name in _list:
            try:
                delattr(self, name)
            except AttributeError:
                pass


@define(slots=True)
class ThemeKanban:

    theme_metadata_file: str = field(validator=validators.and_(validators.instance_of(str), validators.min_len(1)))

    theme_resource_dir: str = field(validator=validators.and_(validators.instance_of(str), validators.min_len(1)))
    """Store album directory or album archive without subdirectories. """

    album_kanbans: tuple[AlbumKanban, ...] = field(init=False)

    def __attrs_post_init__(self) -> None:
        self.theme_metadata_file = os.path.abspath(self.theme_metadata_file)
        self.theme_resource_dir = os.path.abspath(self.theme_resource_dir)

        albums = load_albums_from_toml(self.theme_metadata_file)
        album_dirs = [os.path.join(self.theme_resource_dir, album_stemname(a)) for a in albums]

        album_archives = []
        for a in albums:
            # use zip format as default 
            arch_path = os.path.join(self.theme_resource_dir, f"{album_stemname(a)}.zip")
            for ext in ARCHIVE_EXTS:
                p = os.path.join(self.theme_resource_dir, f"{album_stemname(a)}{ext}")
                if os.path.isfile(p):
                    arch_path = p
                    break
            album_archives.append(arch_path)

        self.album_kanbans = tuple(AlbumKanban(*args) for args in zip(albums, album_dirs, album_archives))

    @cached_property
    def theme_name(self) -> str:
        return Path(self.theme_metadata_file).stem

    @cached_property
    def all_marked(self) -> bool:
        """Are all track with existing resources marked."""
        result = all(s == ResourceState.MISSING or t.mark != TrackMark.UNKNOWN 
                          for ak in self.album_kanbans 
                          for t, s in zip(ak.album.tracks, ak.track_resource_states))
        return result

    @cached_property
    def collecting_progress(self) -> tuple[int, int]:
        states = [s != ResourceState.MISSING for ak in self.album_kanbans for s in ak.track_resource_states]
        if states: return sum(states), len(states)
        return 0, 0

    @cached_property
    def marking_progress(self) -> tuple[int, int]:
        marks = [t.mark != TrackMark.UNKNOWN for ak in self.album_kanbans for t in ak.album.tracks]
        if marks: return sum(marks), len(marks)
        return 0, 0

    @cached_property
    def start_date(self) -> str:
        """Earliest album date."""
        dates = list(sorted(filter(None, (ak.album.date for ak in self.album_kanbans))))
        return dates[0] if dates else ""

    @cached_property
    def end_date(self) -> str:
        """Latest album date."""
        dates = list(sorted(filter(None, (ak.album.date for ak in self.album_kanbans))))
        return dates[-1] if dates else ""

    def save_metadata_file(self) -> None:
        albums = [ak.album for ak in self.album_kanbans]
        dump_albums_to_toml(albums, self.theme_metadata_file)

    def reload(self) -> None:
        self.__attrs_post_init__()
        self.clear_cache()

    def clear_cache(self) -> None:
        [ak.clear_cache() for ak in self.album_kanbans]
        _list = ("all_marked", "collecting_progress", "marking_progress", "start_date", "end_date")
        for name in _list:
            try:
                delattr(self, name)
            except AttributeError:
                pass


@define(slots=True)
class Kanban:

    metadata_dir: str = field(validator=validators.and_(validators.instance_of(str), validators.min_len(1)))

    resource_dir: str = field(validator=validators.and_(validators.instance_of(str), validators.min_len(1)))

    theme_kanbans: tuple[ThemeKanban, ...] = field(init=False)

    def __attrs_post_init__(self) -> None:
        self.metadata_dir = os.path.abspath(self.metadata_dir)
        self.resource_dir = os.path.abspath(self.resource_dir)

        # nested directories are allowed
        # resource_dir and metadata_dir should have the same structure
        mdfs = list(Path(self.metadata_dir).rglob("*.toml")) if os.path.isdir(self.metadata_dir) else []
        paths = [os.path.join(self.resource_dir, f.relative_to(self.metadata_dir).with_suffix("")) for f in mdfs]

        if mdfs:
            # default max_workers = process_cpu_count + 4
            with ThreadPoolExecutor() as executor:
                self.theme_kanbans = tuple(executor.map(ThemeKanban, mdfs, paths))
        else:
            self.theme_kanbans = tuple()

    @cached_property
    def collecting_progress(self) -> tuple[int, int]:
        if not self.theme_kanbans:
            return 0, 0
        colls, totals = list(zip(*(tk.collecting_progress for tk in self.theme_kanbans)))
        return sum(colls), sum(totals)

    @cached_property
    def marking_progress(self) -> tuple[int, int]:
        if not self.theme_kanbans:
            return 0, 0
        marks, totals = list(zip(*[tk.marking_progress for tk in self.theme_kanbans]))
        return sum(marks), sum(totals)

    def reload(self) -> None:
        self.__attrs_post_init__()
        self.clear_cache()

    def clear_cache(self) -> None:
        [tk.clear_cache() for tk in self.theme_kanbans]
        _list = ("collecting_progress", "marking_progress")
        for name in _list:
            try:
                delattr(self, name)
            except AttributeError:
                pass



