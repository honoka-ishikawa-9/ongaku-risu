"""
This module defines data models of music metadata.
"""

import re
from enum import IntEnum

from attrs import define, field, validators, setters


class TrackMark(IntEnum):
    UNKNOWN = 0
    LISTENED = 1
    FAVOURITE = 2


def _convert_string(value: str) -> str:
    """
    1. `str.strip`
    """
    return value.strip()


def _convert_string_tuple(value: tuple[str, ...]) -> tuple[str, ...]:
    """
    1. `_convert_string`
    2. Remove repeated elements.
    3. Sort in ascending order.
    """
    return tuple(sorted(set(map(_convert_string, value))))


def _convert_track_tuple(value: tuple["Track", ...]) -> tuple["Track", ...]:
    """
    1. Sort in ascending order by `Track.tracknumber`.
    """
    return tuple(sorted(value, key=lambda t: t.tracknumber))


@define(slots=True, unsafe_hash=True, on_setattr=[setters.convert, setters.validate])
class Track:
    """
    Track data model.

    :param tracknumber: 
    :param title: 
    :param artist: 
    :param mark: 
    """
    tracknumber: int = field(default=0, validator=validators.and_(validators.instance_of(int), validators.ge(0)))
    title: str = field(default="", converter=_convert_string, validator=validators.instance_of(str))
    artist: str = field(default="", converter=_convert_string, validator=validators.instance_of(str))
    mark: TrackMark = field(default=TrackMark.UNKNOWN, validator=validators.in_(TrackMark))


@define(slots=True, on_setattr=[setters.convert, setters.validate])
class Disc:
    """
    Disc data model.

    :param discnumber: 
    :param title: 
    :param tracks: `Track` models tuple. Sort in ascending order by `Track.tracknumber`.
    """
    discnumber: int = field(default=0, validator=validators.and_(validators.instance_of(int), validators.ge(0)))
    title: str = field(default="", converter=_convert_string, validator=validators.instance_of(str))
    tracks: tuple[Track, ...] = field(default=(), 
                                      converter=_convert_track_tuple,
                                      validator=validators.deep_iterable(
                                          member_validator=validators.instance_of(Track), 
                                          iterable_validator=validators.instance_of(tuple)))

    def __hash__(self) -> int:
        return hash((self.discnumber, self.title, tuple(map(hash, self.tracks))))


_DATE_PATTERN = re.compile(r"^$|^\d{4}$|^\d{4}-\d{2}$|^\d{4}-\d{2}-\d{2}$")


@define(slots=True, on_setattr=[setters.convert, setters.validate])
class Album:
    """
    Album data model.

    :param catalognumber: 
    :param date: Allowed patterns: ["","2005", "2005-01", "2005-01-01"].
    :param album: 
    :param tracks: `Track` models tuple. Sort in ascending order by `Track.tracknumber`.
    :param links: Links tuple. Sort in ascending order.
    """
    catalognumber: str = field(default="", converter=_convert_string, validator=validators.instance_of(str))
    date: str = field(default="", converter=_convert_string, validator=validators.matches_re(_DATE_PATTERN))
    album: str = field(default="", converter=_convert_string, validator=validators.instance_of(str))
    tracks: tuple[Track, ...] = field(default=(), 
                                      converter=_convert_track_tuple, 
                                      validator=validators.deep_iterable(
                                          member_validator=validators.instance_of(Track), 
                                          iterable_validator=validators.instance_of(tuple)))
    links: tuple[str, ...] = field(default=(),
                                   converter=_convert_string_tuple,
                                   validator=validators.deep_iterable(
                                       member_validator=validators.instance_of(str), 
                                       iterable_validator=validators.instance_of(tuple)))

    def __hash__(self) -> int:
        return hash((self.catalognumber, self.date, self.album, tuple(map(hash, self.tracks)), self.links))


