"""
This module defines the similarity algorithm between data models.
"""

import re
from datetime import datetime
from numpy import ndarray, asarray, full, arange, ascontiguousarray, float64
from rapidfuzz import fuzz, distance
from lap import lapjv

from src.core.basemodels import Album, Track

_CATNO_NUMBER_PAT = re.compile(r".*(\d{2,})")


def extract_track_titles(album: Album) -> str:
    if not album.tracks:
        return ""
    return "\n".join(f"{t.tracknumber}. {t.title}" for t in album.tracks)


def extract_track_artists(album: Album) -> str:
    if not album.tracks:
        return ""
    return "\n".join(f"{t.tracknumber}. {t.artist}" for t in album.tracks)


def date_str_to_int(date_str: str) -> int:
    """
    Convert date string to int.
    """
    if not date_str:
        return 0

    reference_date = datetime(1, 1, 1).date()

    parts = date_str.split('-') + [None, None]
    year, month, day = [int(x) if x and x.isdigit() else None for x in parts[:3]]

    if year and month and day:
        return (datetime(year, month, day).date() - reference_date).days
    if year and month:
        return (datetime(year, month, 15).date() - reference_date).days
    if year:
        return (datetime(year, 6, 1).date() - reference_date).days
    return 0


def _calc_date_similarity(s1: str, s2: str) -> float:
    """
    Calculate the similarity of two date strings.
    """
    if s1 == s2:
        return 100

    d, sim = 0, 0

    i1, i2 = list(map(date_str_to_int, (s1, s2)))
    diff = abs(i1 - i2)
    if diff <= 30: x = 85
    elif diff <= 90: x = 75
    elif diff <= 183: x = 60
    elif diff <= 366: x = 50
    else: x = 0

    d, sim = d + 1, sim + x * 1
    d, sim = d + 1, sim + distance.JaroWinkler.normalized_similarity(s1, s2) * 100 * 1

    sim = sim / d
    return sim


def _calc_catno_similarity(s1: str, s2: str) -> float:
    """
    Calculate the similarity of two catalognumbers.
    """
    if s1 == s2:
        return 100

    d, sim = 0, 0

    m1, m2 = list(map(_CATNO_NUMBER_PAT.search, (s1, s2)))
    if m1 and m2 and m1.group(1) == m2.group(1): x = 100
    else: x = 0
    d, sim = d + 1, sim + x * 1

    # 统一大小写
    d, sim = d + 4, sim + fuzz.ratio(s1.lower(), s2.lower()) * 4

    sim = sim / d
    return sim


def _calc_tracks_similarity(a1: Album, a2: Album) -> float:
    """
    Calculate the similarity of tracks of two album.
    """
    if hash(a1.tracks) == hash(a2.tracks):
        return 100

    d, sim = 0, 0

    l1, l2 = len(a1.tracks), len(a2.tracks)
    diff = abs(l1 - l2)
    if diff == 0: x = 100
    elif diff <= 3: x = 80
    elif diff <= 5: x = 60
    else: x = 0
    d, sim = d + 1, sim + x * 1

    # 统一大小写
    d, sim = d + 1, sim + fuzz.ratio(extract_track_titles(a1).lower(), extract_track_titles(a2).lower()) * 1

    if all(t.artist for t in a1.tracks) and all(t.artist for t in a2.tracks):
        d, sim = d + 1, sim + fuzz.ratio(extract_track_artists(a1).lower(), extract_track_artists(a2).lower()) * 1

    sim = sim / d
    return sim


def calc_album_similarity(a1: Album, a2: Album) -> float:
    """
    Calculate the similarity of two albums.
    """
    d, sim = 0, 0

    if a1.catalognumber and a2.catalognumber:
        d, sim = d + 1, sim + _calc_catno_similarity(a1.catalognumber, a2.catalognumber) * 1
    if a1.date and a2.date:
        d, sim = d + 1, sim + _calc_date_similarity(a1.date, a2.date) * 1
    # 统一大小写
    if a1.album and a2.album:
        d, sim = d + 1, sim + fuzz.ratio(a1.album.lower(), a2.album.lower()) * 1
    if a1.tracks and a2.tracks:
        d, sim = d + 2, sim + _calc_tracks_similarity(a1, a2) * 2

    sim = sim / d
    return sim


def calc_track_similarity(t1: Track, t2: Track) -> float:
    """
    Calculate the similarity of two tracks.
    """
    d, sim = 0, 0

    # 统一大小写
    d, sim = d + 1, sim + fuzz.ratio(f"{t1.tracknumber}. {t1.title}".lower(), f"{t2.tracknumber}. {t2.title}".lower()) * 1
    if t1.artist and t2.artist:
        d, sim = d + 1, sim + fuzz.ratio(t1.artist.lower(), t2.artist.lower()) * 1

    sim = sim / d
    return sim


def _solve_max_assignment(sim_matrix: ndarray) -> tuple[ndarray, ndarray]:
    """Like scipy.optimize.linear_sum_assignment."""
    n_rows, n_cols = sim_matrix.shape
    max_val = float(sim_matrix.max())
    cost = max_val - sim_matrix

    if n_rows != n_cols:
        n = max(n_rows, n_cols)
        padded = full((n, n), float(cost.max()) + 1.0, dtype=float64)
        padded[:n_rows, :n_cols] = cost
        cost = padded

    _, x, _ = lapjv(ascontiguousarray(cost, dtype=float64), extend_cost=False)
    row_ind = arange(n_rows)
    col_ind = x[:n_rows]

    if n_rows != n_cols:
        valid = col_ind < n_cols
        row_ind = row_ind[valid]
        col_ind = col_ind[valid]

    return row_ind, col_ind


def albums_assignment(row_albums: list[Album], col_albums: list[Album], 
                      filter_catno: bool = False, filter_trackcount: bool = False
                      ) -> tuple[list[int], list[int], float, list[list[float]]]:
    """
    Album 模型 总相似度最大分配。

        c1 c2 c3 ... cm
    r1  
    r2  
    ...  
    rn  

    :param row_albums: 行 Album 模型列表
    :param col_albums: 列 Album 模型列表
    :param filter_catno: 是否过滤 catno 相同
    :param filter_trackcount: 是否过滤 tracks 数量相同
    :returns row_ind, col_ind, aver_similarity, sim_matrix: 
    """
    if not row_albums or not col_albums:
        return [], [], 0, []
    
    sim_matrix = asarray([[0] * len(col_albums) for _ in range(len(row_albums))])

    for i, ra in enumerate(row_albums):
        for j, ca in enumerate(col_albums):

            if filter_catno and ra.catalognumber != ca.catalognumber:
                continue
            if filter_trackcount and len(ra.tracks) != len(ca.tracks):
                continue

            sim_matrix[i, j] = calc_album_similarity(ra, ca)

    row_ind, col_ind = _solve_max_assignment(sim_matrix)

    # 按相似度 倒排
    pairs = sorted(zip(row_ind, col_ind, sim_matrix[row_ind, col_ind]),
                   key=lambda x: x[2],
                   reverse=True)
    row_ind, col_ind, _ = map(asarray, zip(*pairs))

    aver_similarity = sim_matrix[row_ind, col_ind].sum() / len(row_ind)

    return row_ind, col_ind, aver_similarity, sim_matrix


def tracks_assignment(row_tracks: list[Track], col_tracks: list[Track]
                      ) -> tuple[list[int], list[int], float, list[list[float]]]:
    """
    Track 模型 总相似度最大分配。
    
    :param row_tracks: 行 Track 模型列表
    :param col_tracks: 列 Track 模型列表
    :returns row_ind, col_ind, aver_similarity, sim_matrix: 
    """
    if not row_tracks or not col_tracks:
        return [], [], 0, []
    
    sim_matrix = [[calc_track_similarity(rt, ct) for ct in col_tracks] 
                    for rt in row_tracks]
    sim_matrix = asarray(sim_matrix)
    row_ind, col_ind = _solve_max_assignment(sim_matrix)
    aver_similarity = sim_matrix[row_ind, col_ind].sum() / len(row_ind)
    return row_ind, col_ind, aver_similarity, sim_matrix

