"""
UTILITY FUNCTIONS 
based on standard libraries or third-party libraries 
and irrelevant to this project.
"""

import difflib
import msvcrt
import os
import time
import hashlib
from functools import wraps
from io import BytesIO
from pathlib import Path
from threading import Lock
from typing import Callable, Mapping, Any, Optional, Union

import av
import requests
import pyperclip
from PIL import Image
from mutagen.flac import FLAC, Picture
from mutagen.id3 import ID3, APIC, PictureType
from mutagen.mp3 import EasyMP3, MP3
from rich.table import Table
from rich.text import Text
from rich.progress import (
    BarColumn,
    DownloadColumn,
    Progress,
    TextColumn,
    TimeRemainingColumn,
    TransferSpeedColumn,
)


def retry(retries: int = 3, delay: int | float = 5) -> Callable:
    """
    Function retry decorator.

    :param retries: retry times
    :param delay: retry delay
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            attempt = 0
            while attempt < retries:
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    attempt += 1
                    time.sleep(delay)
                    if attempt == retries:
                        raise e
            return None
        return wrapper
    return decorator


class RateLimiter:
    """
    Function calls frequency limit decorator.

    :param interval: call interval
    """

    def __init__(self, interval: int | float) -> None:
        self._interval = interval
        self._last_call = 0
        self._lock = Lock()

    def __call__(self, func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            with self._lock:
                if 0 < (wait:= self._last_call + self._interval - time.time()):
                    time.sleep(wait)
                self._last_call = time.time()
            return func(*args, **kwargs)
        
        return wrapper


def legalize_filename(name: str) -> str:
    """
    1. Replace illegal symbols in the path with full-width symbols.
    2. Remove the spaces at the end of the path

    :param name: filename, such as 1.txt

    :raises ValueError: filename exceeds 256 characters.
    """
    name = str(name)
    if len(name) > 256:
        raise ValueError(f"File name exceeds 256 characters. {len(name)} {name}")

    for i, j in zip(r'\/:*?"<>|', "＼／：＊？＂＜＞｜"):
        name = name.replace(i, j)
        name = name.rstrip()
    return name


def dump_toml(obj: Mapping[str, Any], file: Optional[str] = None) -> str:
    """
    1. Flat list does not break and indent.

    :param obj: 
    :param file: save filepath
    :return text: 
    """
    from tomli_w._writer import Context, format_literal, ARRAY_TYPES

    def custom_format_inline_array(obj: tuple | list, ctx: Context, nest_level: int) -> str:
        if not obj:
            return "[]"
        item_indent = ctx.indent_str * (1 + nest_level)
        closing_bracket_indent = ctx.indent_str * nest_level

        if not any(isinstance(item, ARRAY_TYPES) for item in obj):
            return "[" + ", ".join(format_literal(item, ctx, nest_level=nest_level + 1) for item in obj) + f"]"
        
        return (
            "[\n"
            + ",\n".join(
                item_indent + format_literal(item, ctx, nest_level=nest_level + 1)
                for item in obj
            )
            + f",\n{closing_bracket_indent}]"
        )
    
    import tomli_w._writer
    old = tomli_w._writer.format_inline_array
    tomli_w._writer.format_inline_array = custom_format_inline_array
    try:
        text = tomli_w.dumps(obj)
    finally:
        tomli_w._writer.format_inline_array = old

    file and Path(file).write_text(text, encoding="utf-8")
    return text


def read_audio_cover(audio: str) -> bytes:
    """
    Read the audio cover data.

    :param audio: audio file, format [".mp3", ".flac"].
    """
    audio = Path(audio)
    if audio.suffix.lower() == ".flac":
        flac = FLAC(audio)
        if not flac.pictures:
            return b""
        return flac.pictures[0].data

    elif audio.suffix.lower() == ".mp3":
        mp3 = MP3(audio, ID3=ID3)
        apic_tag = next((t for t in mp3.tags.values() if isinstance(t, APIC)), None)
        if not apic_tag:
            return b""
        return apic_tag.data


def read_audio_tags(audio: str, standard: bool = True) -> dict[str, str]:
    """
    Read the audio `standard metadata tag`.

    `standard metadata tag`:
    1. include keys ["catalog number", "date", "album", "track number", "title", "artist"].
    2. The value is a string and // is a multivalued connector.

    :param audio: audio file, format [".mp3", ".flac"].
    :param standard: whether to return the `standard metadata tag`
    """
    audio = Path(audio)
    if audio.suffix.lower() == ".flac":
        tags = FLAC(audio).tags
    elif audio.suffix.lower() == ".mp3":
        tags = EasyMP3(audio).tags
    if tags is None:
        tags = {}
    if not standard:
        return dict(tags)
    standard_tags = {k: "//".join(tags.get(k, [])) 
                     for k in ["catalognumber", "date", "album", "tracknumber", "title", "artist"]}
    return standard_tags


def write_audio_tags(audio: str, 
                     cover: bytes = b"",
                     catalognumber: str = "", date: str = "", album: str = "",
                     tracknumber: str = "", title: str = "", artist: str = "") -> None:
    """
    Write audio metadata tags. 
    Update only incoming non-null labels.

    :param audio: Audio file, format [".mp3", ".flac"]
    """
    audio = Path(audio)

    tag_fields = ["catalognumber", "date", "album", "tracknumber", "title", "artist"]
    tags = {k: str(locals().get(k)) for k in tag_fields if locals().get(k)}

    if audio.suffix.lower() == ".flac":
        flac = FLAC(audio)
        flac.update(tags)

        if cover:
            pic = Picture()
            pic.type = PictureType.COVER_FRONT
            pic.mime = "image/png"
            pic.data = cover
            flac.clear_pictures()
            flac.add_picture(pic)

        flac.save()

    elif audio.suffix.lower() == ".mp3":
        mp3 = EasyMP3(audio)
        mp3.update(tags)
        mp3.save()

        if cover:
            id3 = ID3(audio)
            id3.delall("APIC")
            id3.add(APIC(encoding=3, desc="Cover", mime="image/png", type=PictureType.COVER_FRONT, 
                         data=cover))
            id3.save(audio)


PILLOW_IMG_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".bmp", 
                   ".tiff", ".webp", ".ico", ".svg", ".raw"}


def convert_to_png(data: bytes) -> bytes:
    """
    Convert picture byte data into PNG format byte data.

    :param data: original picture bytes
    """
    input_buffer = BytesIO(data)
    with Image.open(input_buffer) as img:
        img = img.convert("RGBA")
        output_buffer = BytesIO()
        img.save(output_buffer, format="PNG")
        return output_buffer.getvalue()


def get_text_diff_table(text1: str, text2: str, 
                    title: str = "", header1: str = "", header2: str = "") -> Table:
    """
    Compare the differences between two strings character by character, 
    and output them side by side in tabular form.

    :param title: table title
    :param header1: text1 title
    :param header2: text2 title
    """
    table = Table(show_header=bool(header1 or header2), title=title)
    table.add_column(Text.from_markup(header1, justify="center") if header1 else "", ratio=1, overflow="fold")
    table.add_column(Text.from_markup(header2, justify="center") if header2 else "", ratio=1, overflow="fold")

    lines1 = text1.splitlines()
    lines2 = text2.splitlines()
    max_lines = max(len(lines1), len(lines2))

    for i in range(max_lines):
        l1 = lines1[i] if i < len(lines1) else ""
        l2 = lines2[i] if i < len(lines2) else ""

        t1_rich = Text()
        t2_rich = Text()

        matcher = difflib.SequenceMatcher(None, l1, l2)
        for tag, i1, i2, j1, j2 in matcher.get_opcodes():
            if tag == 'equal':
                t1_rich.append(l1[i1:i2], style="dim")
                t2_rich.append(l2[j1:j2], style="dim")
            elif tag == 'replace':
                t1_rich.append(l1[i1:i2], style="black on red")
                t2_rich.append(l2[j1:j2], style="black on green")
            elif tag == 'delete':
                t1_rich.append(l1[i1:i2], style="black on red")
            elif tag == 'insert':
                t2_rich.append(l2[j1:j2], style="black on green")

        table.add_row(t1_rich, t2_rich)

    return table


def read_keyboard() -> bytes:
    """
    Blocking to get a keyboard key.
    """
    first = msvcrt.getch()
    if first in (b'\x00', b'\xe0'):
        second = msvcrt.getch()
        return first + second
    else:
        return first


def read_clipboard(keywords: list[str], block: bool = False) -> str:
    """
    Read clipboard.

    :param keywords: clipboard content must contain all keywords
    :param block: block util correct content is read
    """
    while True:
        text = pyperclip.paste()
        if all(x in text for x in keywords):
            return text
        if not block:
            return ""
        time.sleep(0.1)


def convert_audio_bytes_to_wav(audio_data: bytes, outfile: str = "") -> bytes:
    """
    :param outfile: output file
    """
    if not audio_data:
        raise ValueError(f"Empty audio data.")

    inp = BytesIO(audio_data)
    out = BytesIO()

    resampler = av.AudioResampler(format="s16", layout="stereo", rate=44100,)

    with av.open(inp, mode="r") as input_container, av.open(out, mode="w", format="wav") as output_container:
        output_stream = output_container.add_stream("pcm_s16le", rate=44100, layout="stereo")

        for frame in input_container.decode(audio=0):
            for resampled_frame in resampler.resample(frame):
                for packet in output_stream.encode(resampled_frame):
                    output_container.mux(packet)

        for packet in output_stream.encode(None):
            output_container.mux(packet)

    wav_data = out.getvalue()

    if outfile:
        outfile = os.path.abspath(outfile)
        Path(outfile).write_bytes(wav_data)

    return wav_data


def calculate_audio_md5(audio_input: Union[str, bytes]) -> str:
    """
    Do MD5 on PCM data decoded by audio.

    :param audio_input: Audio file path of `str` type, or audio byte data of `bytes` type.
    """
    if not isinstance(audio_input, (str, bytes)):
        raise TypeError(f"audio_input is not str or bytes. {type(audio_input)}")
    if not audio_input:
        raise ValueError(f"Empty audio_input.")

    is_path = isinstance(audio_input, str)

    md5 = hashlib.md5()

    source = audio_input if is_path else BytesIO(audio_input)
    with av.open(source, mode="r") as container:
        for packet in container.demux(container.streams.audio[0]):
            if packet.dts is None:
                continue
            md5.update(bytes(packet))

    return md5.hexdigest()


def download_file(url: str, dst_path: str, **kwargs) -> None:
    """
    :param url: 
    :param dst_path: destination file path
    :param kwargs: will passed to `requests.get`
    """
    dst_path = Path(dst_path)
    dst_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = dst_path.with_name(f"{dst_path.name}.part")

    try:
        with requests.get(url, stream=True, timeout=5, **kwargs) as resp:
            resp.raise_for_status()
            total_size = int(resp.headers.get("Content-Length") or 0)

            columns = [TextColumn("[bold blue]{task.fields[filename]}"), BarColumn(), 
                    DownloadColumn(), TransferSpeedColumn(), TimeRemainingColumn()]

            with Progress(*columns, transient=True) as progress:
                task_id = progress.add_task("download", filename=dst_path.name, total=total_size if total_size > 0 else None)
                with open(tmp_path, "wb") as f:
                    for chunk in resp.iter_content(chunk_size=64*1024):
                        if chunk:
                            f.write(chunk)
                            progress.update(task_id, advance=len(chunk))

        tmp_path.replace(dst_path)
    except Exception:
        tmp_path.is_file() and tmp_path.unlink()
        raise

