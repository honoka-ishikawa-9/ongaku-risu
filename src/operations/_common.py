import re
from pathlib import Path

from src.core.basemodel_similarity import calc_album_similarity
from src.core.basemodels import Album, Track
from src.core.console import c_print, clear_screen, console, UserInputInterrupt
from src.core.i18n import g_message
from src.core.storage import dump_albums_to_toml, AUDIO_EXTS
from src.utils import get_text_diff_table, read_keyboard, read_audio_tags


def interactively_match_albums(a2candidates: dict[Album, list[Album]]) -> dict[Album, int]:
    """
    交互式匹配 album 模型。

    :param a2candidates: album to album candidates
    :return result: album to candidates 索引 j
    """
    # 相似度字典 {(album, candidate): float}
    similarity = {(a, c): calc_album_similarity(a, c) 
                  for a, cs in a2candidates.items() for c in cs}
    # 根据相似度排序
    for a, cs in a2candidates.items():
        cs.sort(key=lambda c: similarity[(a, c)], reverse=True)
    a2candidates = dict(sorted(a2candidates.items(), 
                               key=lambda item: similarity[(item[0], item[1][0])], 
                               reverse=True))
    albums = list(a2candidates.keys())

    # 第 i 个 album 第 j 个 candidate
    i, j = 0, 0
    max_i, max_j = len(a2candidates) - 1, None

    # 匹配结果字典 {album: j}
    result: dict[Album, int] = {}

    # 开始 匹配
    history = console.export_text(clear=True, styles=True)

    while True:
        clear_screen()

        a = albums[i]
        cs = a2candidates[a]
        max_j = len(cs) - 1

        text1 = "\n".join(dump_albums_to_toml([a]).splitlines()[1:])
        text2 = "\n".join(dump_albums_to_toml([cs[j]]).splitlines()[1:])

        bar = "[green]" + "█" * int(50 * len(result) / (max_i+1)) + "[/]"
        bar += "█" * int(50 * max(0, i+1-len(result)) / (max_i+1))
        bar = bar.ljust(50+10, "░")
        title = f"matched {len(result)} {bar} {max_i+1} total"

        header1 = f"←    NO. [cyan]{i+1}[/] / {max_i+1} album    →\n\n"
        header2 = "↑\n" \
                  + "✅ "*bool(result.get(a)==j) + f"NO. [cyan]{j+1}[/] / {max_j+1} candidate\n" \
                  + f"similarity: [cyan]{str(round(similarity[(a, cs[j])], 2))}[/]\n" \
                  + "↓"
        c_print(get_text_diff_table(text1, text2, title=title, header1=header1, header2=header2))

        c_print(g_message.UI_20260409_212301)

        inp = read_keyboard()

        if inp == b"\x1b":
            console.export_text(clear=False)
            clear_screen()
            print(history)
            raise UserInputInterrupt()

        if inp in (b"q", b"Q"):
            break

        if inp in (b"y", b"Y"):
            result[a] = j
            inp = b"\x00M"
        elif inp in (b"n", b"N"):
            result.pop(a, None)
            continue

        # ←
        if inp in (b"\x00K", b"\xe0K"):
            i = max(i - 1, 0)
            j = result.get(albums[i], 0)
        # →
        elif inp in (b"\x00M", b"\xe0M"):
            i = min(max_i, i + 1)
            j = result.get(albums[i], 0)
        # ↑
        elif inp in (b"\x00H", b"\xe0H"):
            j = max(j - 1, 0)
        # ↓
        elif inp in (b"\x00P", b"\xe0P"):
            j = min(max_j, j + 1)

    # 清空历史记录
    console.export_text(clear=True)
    clear_screen()
    print(history)

    return result

# "16/18"
TRACKNUMBER_PAT_1 = re.compile(r"(\d+)/(\d+)")
# "04. 戦車、乗ります!.flac", "04 - 戦車、乗ります!.flac"
_TRACK_PAT_1 = re.compile(r"^(\d{1,3})\s*[._-]\s*(.+)$")
# "01 センセイ布告.mp3"
_TRACK_PAT_2 = re.compile(r"^(\d{1,3})\s*(.+)$")


def analyze_track(track_file: str) -> Track:
    track_file: Path = Path(track_file)

    if not track_file.is_file():
        raise FileNotFoundError(f"Track file not exist. {track_file}")

    tags = read_audio_tags(str(track_file))
    tracknumber, title, artist = [tags[k] for k in ["tracknumber", "title", "artist"]]

    if match := TRACKNUMBER_PAT_1.search(tracknumber):
        tracknumber = match.group(1)

    # 优先使用音频元数据
    if match := _TRACK_PAT_1.search(track_file.stem):
        if not tracknumber.isdigit(): tracknumber = match.group(1)
        if not title: title = match.group(2)
    elif match := _TRACK_PAT_2.search(track_file.stem):
        if not tracknumber.isdigit(): tracknumber = match.group(1)
        if not title: title = match.group(2)
    tracknumber = int(tracknumber) if tracknumber.isdigit() else 0
    if not title: title = track_file.stem

    return Track(tracknumber=tracknumber, title=title, artist=artist)


# 按优先级排序
# 项目约定的命名 "[ANZX-6810] [2012-02-23] PERFECT IDOL 03 [4]"
_ALBUM_PAT_1 = re.compile(r"^\[([A-Za-z0-9-]+)\] \[([0-9.-]{4,10})\] (.+) \[\d+\]$")
# "[2021-01-02] SPCD Drama (flac)"
_ALBUM_PAT_2 = re.compile(r"^\[([0-9.-]{4,10})\]\s*(.+)$")
# "プリパラ プロミス! リズム! パラダイス! [210102]"
_ALBUM_PAT_3 = re.compile(r"^(.+)\[([0-9]{6})\]$")
# "[190911]プリパラ プロミス! リズム! パラダイス![320K]"
_ALBUM_PAT_4 = re.compile(r"^\[([0-9]{6})\](.+)$")
# "2007.09.27 Mayumi Gojo - Iridescent+"
_ALBUM_PAT_5 = re.compile(r"^([0-9.-]{4,10})\s*(.+)$")
# [EAC][160713] 「STARTING NOW!」／水樹奈々 (flac)
_ALBUM_PAT_6 = re.compile(r"^\[EAC\]\[([0-9]{6})\](.+)$")


def analyze_album(album_dir: str) -> Album:
    """
    :param directory: 扁平的专辑目录。仅分析它的表层音频文件
    """
    album_dir: Path = Path(album_dir)

    if not album_dir.is_dir():
        raise FileNotFoundError(f"Album dir not exist. {album_dir}")

    # 仅分析表层音频
    audios = [f for f in album_dir.rglob("*") if f.suffix.lower() in AUDIO_EXTS]

    if not audios:
        raise FileNotFoundError(f"No audio files in album dir. {album_dir}")

    tags = read_audio_tags(audios[0])
    catalognumber, date, album = [tags[k] for k in ["catalognumber", "date", "album"]]

    # 优先使用音频元数据
    if match := _ALBUM_PAT_1.search(album_dir.name):
        if not catalognumber: catalognumber = match.group(1)
        if not date or len(date) < len(match.group(2)): date = match.group(2)
        if not album: album = match.group(3)
    elif match := _ALBUM_PAT_2.search(album_dir.name):
        if not date or len(date) < len(match.group(1)): date = match.group(1)
        if not album: album = match.group(2)
    elif match := _ALBUM_PAT_3.search(album_dir.name):
        if not date: 
            d = match.group(2)
            date = f"20{d[:2]}-{d[2:4]}-{d[4:6]}"
        if not album: album = match.group(1)
    elif match := _ALBUM_PAT_4.search(album_dir.name):
        if not date: 
            d = match.group(1)
            date = f"20{d[:2]}-{d[2:4]}-{d[4:6]}"
        if not album: album = match.group(2)
    elif match := _ALBUM_PAT_5.search(album_dir.name):
        if not date or len(date) < len(match.group(1)): date = match.group(1)
        if not album: album = match.group(2)
    elif match := _ALBUM_PAT_6.search(album_dir.name):
        if not date: 
            d = match.group(1)
            date = f"20{d[:2]}-{d[2:4]}-{d[4:6]}"
        if not album: album = match.group(2)

    if not album: album = album_dir.name

    # date 字段替换常见字符
    date = re.sub(r"[./]", "-", date)

    tracks=[analyze_track(a) for a in audios]

    # date 异常
    try:
        album_model = Album(catalognumber=catalognumber, date=date, album=album, tracks=tracks)
    except Exception:
        album_model = Album(catalognumber=catalognumber, date="", album=album, tracks=tracks)

    return album_model




