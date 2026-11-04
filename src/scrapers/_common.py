import os
from collections import Counter

from src.core.basemodels import Album, Disc
from src.core.logger import logger


def expand_catno(catno: str) -> list[str]:
    """
    将省略的 catno 扩展成 catno 列表。
    1. catno 为空时返回空列表。
    2. catno 无法解析时返回 [catno] 。
    3. 扩展后 catno 数量与 disc_count 不相等时返回 [catno] 。

    :param catno: 形如 SVWC-70509, SVWC-70509~12
    """
    if not catno or catno.upper() in ["N/A", "N／A"]:
        return []

    if catno.count("~") == 0:
        logger.info(f"No need to expand catno: {[catno]}")
        return [catno]

    # https://vgmdb.net/album/121652 EYCA-13872~4/B~C 多个 ~
    if catno.count("~") > 1:
        logger.warning(f"Failed to parse catno. {[catno]}")
        return [catno]

    base_catno, r2 = catno.split("~")
    digit_length = len(r2)
    prefix, r1 = base_catno[:-len(r2)], base_catno[-len(r2):]

    # SVWC-70509~12
    if r1.isdigit() and r2.isdigit():
        r1, r2 = int(r1), int(r2)
        catnos = [prefix + str(r).zfill(digit_length) for r in range(r1, r2 + 1)]
    # MAO-01A~D
    elif r1.isalpha() and r2.isalpha() and len(r1) == 1 and len(r2) == 1:
        catnos = [prefix + chr(c) for c in range(ord(r1.upper()), ord(r2.upper()) + 1)]
    else:
        logger.warning(f"Failed to parse catno. {[catno]}")
        catnos = [catno]

    logger.info(f"Expanded {[catno]} to {catnos}")
    return catnos


def collapse_catnos(catnos: list[str]) -> str:
    """
    将 catno 列表折叠。
    1. catnos 为空列表时返回空字符串。
    2. catnos 无法解析时返回 ", ".join(catnos) 。

    :param catnos: 形如 ["SVWC-70509", "SVWC-70510", "SVWC-70511"]
    """
    if len(catnos) <= 1:
        logger.info(f"No need to collapse catnos: {[catnos]}")
        return catnos[0] if catnos else ""

    catnos.sort()
    prefix = os.path.commonprefix(catnos)

    if not prefix:
        logger.warning(f"Failed to collapse catnos, no common prefix. {[catnos]}")
        return ", ".join(catnos)

    r1, r2 = catnos[0][len(prefix):], catnos[-1][len(prefix):]

    # musicbrainz
    if (r1.isdigit() and r2.isdigit()) or (r1.isalpha() and r2.isalpha()):
        collapesd = f"{prefix}{r1}~{r2}"
        logger.info(f"Collapsed {[catnos]} to {collapesd}")
        return collapesd

    logger.warning(f"Failed to collapse catnos. {[catnos]}")
    return ", ".join(catnos)


def split_multi_disc_album(catnos: list[str], date: str, album_title: str, discs: list[Disc], link: str) -> list[Album]:
    """
    将多碟专辑拆分为独立的专辑。

    | catno | discs | Album |   | |
    |-------|-------|-------|---|-|
    | 0     | 0     | 1     |   | 1 张专辑，无 catno 无 tracks |
    | 0     | 1     | 1     |   | 1 张专辑，无 catno |
    | 0     | n     | n     |   | n 张专辑，无 catno |
    | 1     | 0     | 1     |   | 1 张专辑，无 tracks |
    | 1     | 1     | 1     |   | 1 张专辑 |
    | 1     | n     | n     |   | n 张专辑 |
    | n     | 0     | 1     |   | 1 张专辑，无 tracks |
    | n     | 1     | 1     | x | 1 张专辑，无法确定 catno |
    | n     | n     | n     |   | n 张专辑 |
    | n     | n < m | m     | x | m 张专辑，无法确定 catno |
    | n     | n > m | n     | x | m 张专辑，无法确定 catno |
    """
    logger.info(f"catnos: {catnos}, {len(discs)} discs: {[d.title for d in discs]}")
    if len(catnos) <= 1 and len(discs) <= 1:
        albums = [Album(catalognumber=catnos[0] if catnos else "", date=date, album=album_title,
                                tracks=discs[0].tracks if discs else [], links=[link])]
    elif len(catnos) <= 1:
        albums = [Album(catalognumber=catnos[0] if catnos else "", date=date,
                                    album=f"{album_title} {d.title}", tracks=d.tracks, links=[link])
                    for d in discs]
    elif len(discs) == 0:
        albums = [Album(catalognumber=collapse_catnos(catnos), date=date, album=album_title, tracks=[], links=[link])]
    elif len(catnos) == len(discs):
        albums = [Album(catalognumber=c, date=date, album=f"{album_title} {d.title}", tracks=d.tracks, links=[link])
                    for c, d in zip(catnos, discs)]
    else:
        collapsed_catno = collapse_catnos(catnos)
        albums = [Album(catalognumber=collapsed_catno, date=date, album=f"{album_title} {d.title}", 
                        tracks=d.tracks, links=[link])
                    for d in discs]

    # 处理同名专辑
    _count = Counter([a.album for a in albums])
    for i, a in enumerate(albums):
        if _count[a.album] > 1:
            a.album += f" Disc {i+1}"

    logger.info(f"Split multi discs album to {len(albums)} albums. {[(a.catalognumber, a.album) for a in albums]}")

    return albums



