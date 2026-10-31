import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import ModuleType
from typing import Union, Optional

from src.core.logger import logger
from src.core.settings import g_settings


_BIN_DIRECTORY = os.path.abspath("./bin")


def run_subprocess(cmd: list[str], stdout=subprocess.PIPE, stderr=subprocess.PIPE, 
                   check: bool = True, encoding: Optional[str] = None, new_window: bool = False, **kwargs
                   ) -> subprocess.CompletedProcess:
    """
    Like `subprocess.run` .

    1. Record the log before and after the execution of the command, and when there is a process error.

    :param check: When it is True and the process return value is not 0, an exception is thrown.
    :param new_window: whether a new window pops up under Windows system.
    """
    logger.debug(f"Begin to run cmd. {cmd}")

    # Windows create new console window
    if sys.platform == "win32":
        if new_window:
            creationflags = subprocess.CREATE_NEW_CONSOLE
            startupinfo = None
        else:
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = subprocess.SW_HIDE
            creationflags = 0
    else:
        startupinfo, creationflags = None, 0

    # `NotADirectoryError` exception will be thrown, 
    # if a path greater than 256 characters input as the `subprocess.Popen` `cwd` parameter.
    # soft link to temporary directory
    tmpdir = None
    if isinstance((cwd:= kwargs.get("cwd")), str):
        if len(cwd) >= 257:
            tmpdir = tempfile.TemporaryDirectory(prefix="run_subprocess_")
            d = os.path.join(tmpdir.name, "_")
            os.symlink(cwd, d, target_is_directory=True)
            kwargs["cwd"] = d
            logger.info(f"Parameter cwd exceeds 256 characters, replace it with a temp directory. {len(cwd)} {cwd}.")

    try:
        process = subprocess.run(cmd, stdout=stdout, stderr=stderr, check=check, 
                                 encoding=encoding, startupinfo=startupinfo, creationflags=creationflags, 
                                 **kwargs)
    except subprocess.CalledProcessError as e:
        if encoding:
            logger.debug(f"stdout: {e.stdout}")
            logger.debug(f"stderr: {e.stderr}")
        logger.error(f"Failed to run cmd. {cmd}", exc_info=1)
        raise
    finally:
        tmpdir and tmpdir.cleanup()

    logger.info(f"Succeed to run cmd. {cmd}")
    return process


# =============================================================================
# FFMpeg
# https://www.ffmpeg.org/documentation.html
# =============================================================================

def _require_ffmpeg() -> str:
    p = g_settings.ffmpeg_bin_path or os.path.join(_BIN_DIRECTORY, "ffmpeg", "ffmpeg.exe")
    if not os.path.isfile(p):
        raise FileNotFoundError("ffmpeg exe file not exist.")
    return p


def _require_ffprobe() -> str:
    p = g_settings.ffprobe_bin_path or os.path.join(_BIN_DIRECTORY, "ffmpeg", "ffprobe.exe")
    if not os.path.isfile(p):
        raise FileNotFoundError("ffprobe exe file not exist.")
    return p


def convert_audio_bytes_to_wav(audio_data: bytes, outfile: str = "") -> bytes:
    """
    :param outfile: output file
    """
    if not audio_data:
        raise ValueError(f"Empty audio data.")

    logger.info(f"Convert audio data to wav data. {len(audio_data)} bytes")

    cmd = [_require_ffmpeg(), "-i", "pipe:0", "-f", "wav", "-acodec", "pcm_s16le", "-ar", "44100", "-ac", "2", "-"]
    process = run_subprocess(cmd, input=audio_data)

    if outfile:
        outfile = os.path.abspath(outfile)
        Path(outfile).write_bytes(process.stdout)

    return process.stdout


def show_audio_stream_info(audio_input: Union[str, bytes]) -> dict:
    """
    :param audio_input: Audio file path of `str` type, or audio byte data of `bytes` type.
    """
    if not isinstance(audio_input, (str, bytes)):
        raise TypeError(f"audio_input is not str or bytes. {type(audio_input)}")
    if not audio_input:
        raise ValueError(f"Empty audio_input.")

    is_path = isinstance(audio_input, str)
    logger.info(f"Show audio stream info. {audio_input if is_path else ''}")
    if is_path:
        audio_input = os.path.abspath(audio_input)
        cmd = [_require_ffprobe(), "-v", "quiet", "-print_format", "json", "-show_streams", "-select_streams", "a", audio_input]
        process = run_subprocess(cmd)
    else:
        cmd = [_require_ffprobe(), "-i", "pipe:0", "-v", "quiet", "-print_format", "json", "-show_streams", "-select_streams", "a"]
        process = run_subprocess(cmd, input=audio_input)
    return json.loads(process.stdout)


def calculate_audio_md5(audio_input: Union[str, bytes]) -> str:
    """
    :param audio_input: Audio file path of `str` type, or audio byte data of `bytes` type.
    """
    if not isinstance(audio_input, (str, bytes)):
        raise TypeError(f"audio_input is not str or bytes. {type(audio_input)}")
    if not audio_input:
        raise ValueError(f"Empty audio_input.")

    is_path = isinstance(audio_input, str)
    logger.info(f"Calculate audio md5. {audio_input if is_path else ''}")
    if is_path:
        audio_input = os.path.abspath(audio_input)
        cmd = [_require_ffmpeg(), "-i", audio_input, "-map", "0:a", "-c", "copy", "-f", "md5", "-"]
        process = run_subprocess(cmd)
    else:
        cmd = [_require_ffmpeg(), "-i", "pipe:0", "-map", "0:a", "-c", "copy", "-f", "md5", "-"]
        process = run_subprocess(cmd, input=audio_input)
    return process.stdout.decode("utf-8")


# =============================================================================
# PNGQuant
# https://pngquant.org/
# =============================================================================

def _require_pngquant() -> str:
    p = g_settings.pngquant_bin_path or os.path.join(_BIN_DIRECTORY, "pngquant", "pngquant.exe")
    if not os.path.isfile(p):
        raise FileNotFoundError("pngquant exe file not exist.")
    return p


def compress_png_file(png_path: str) -> None:
    """
    Compressed png file in the original location.
    """
    png_path = os.path.abspath(png_path)
    logger.info(f"Compress png. {png_path}")
    cmd = [_require_pngquant(), "--force", "--output", png_path, "--", png_path]
    run_subprocess(cmd)


# =============================================================================
# WinRAR
# =============================================================================

def _require_winrar() -> str:
    p = g_settings.winrar_bin_path
    if not p or not os.path.isfile(p):
        raise FileNotFoundError("winrar exe file not exist.")
    return p


def _make_rar(dstrar: str, srcdir: str) -> None:
    """
    a       add files to compressed files
    -@      disable file list
    -ams    retains compressed file metadata
    -cfg-   ignore default configuration files and environment variables
    -m0     compression only
    -qo+    add Quick Open Information
    -r      contains subfiles
    -rr5    add 5% data recovery record
    -scf    UTF-8 character set
    -s-     disable solid compression
    -ts     save file time
    """
    if not os.path.isdir(srcdir):
        raise NotADirectoryError(f"path is not a directory. {srcdir}")
    
    srcdir, dstrar = os.path.abspath(srcdir), os.path.abspath(dstrar)
    logger.info(f"Archive to rar. {srcdir} -> {dstrar}")

    cmd = ([_require_winrar(), "a", "-@", "-ams", "-cfg-", "-m0", "-r", "-rr5", "-qo+", "-scf", "-s-", "-ts"] + 
           [dstrar, "*"])
    run_subprocess(cmd, cwd=srcdir)


def _add_rar(dstrar: str, srcfiles: list[str]) -> None:
    """
    Add files into rar.
    Will overwrite the file with the same name that already exists.

    -ep     add a file without path information. Flat.
    """
    if not all(map(os.path.isfile, srcfiles)):
        raise FileNotFoundError(f"path is not a file. {srcfiles}")
    
    srcfiles, dstrar = list(map(os.path.abspath, srcfiles)), os.path.abspath(dstrar)
    logger.info(f"Add to rar. {srcfiles} -> {dstrar}")

    cmd = ([_require_winrar(), "a", "-@", "-ams", "-cfg-", "-ep", "-m0", "-rr5", "-qo+", "-scf", "-s-", "-ts"] + 
           [dstrar] + srcfiles)
    run_subprocess(cmd)


def _rar_list(dstrar: str) -> list[str]:
    """
    lb       lists bare file names with path, one per line, without any additional information.
    -scf     specify UTF-8 charset
    """
    dstrar = os.path.abspath(dstrar)
    logger.info(f"List rar files. {dstrar}")

    cmd = [_require_winrar(), "lb", "-scf", dstrar]
    process = run_subprocess(cmd, encoding="utf-8")
    files = [l for l in process.stdout.split("\n") if l]
    logger.debug(f"files: {files}")
    return files


def _rar_stats(dstrar: str) -> dict[str, os.stat_result]:
    """
    lt       displays the detailed file information in multiline mode.
    -scf     specify UTF-8 charset
    """
    dstrar = os.path.abspath(dstrar)
    logger.info(f"Stat file from rar. {dstrar}")

    cmd = [_require_winrar(), "lt", "-scf", dstrar]
    process = run_subprocess(cmd, encoding="utf-8")

    _dict = {}
    for block in process.stdout.split("\n\n"):
        lines = block.strip().split("\n")
        if len(lines) < 12:
            continue
        name = lines[0].split(": ", maxsplit=1)[-1]
        size = lines[2].split(": ", maxsplit=1)[-1]

        if name and size:
            _dict[name] = os.stat_result((0,)*6 + (int(size),) + (0,)*3)

    logger.debug(f"stats: {_dict}")
    return _dict


def _rar_read(dstrar: str, filename: str) -> bytes:
    """
    p       print file to stdout
    """
    dstrar = os.path.abspath(dstrar)
    logger.info(f"Read rar's file. {dstrar} {filename}")

    if not filename:
        return b""

    cmd = ([_require_winrar(), "p", dstrar, filename])
    process = run_subprocess(cmd)
    return process.stdout


# =============================================================================
# libarchive
# https://github.com/libarchive/libarchive/wiki/Examples
# =============================================================================

def _require_libarchive() -> ModuleType:
    p = g_settings.libarchive_bin_path or os.path.join(_BIN_DIRECTORY, "libarchive", "archive.dll")
    if not os.path.isfile(p):
        raise FileNotFoundError("libarchive binary file not exist.")
    os.environ["LIBARCHIVE"] = p
    import libarchive
    return libarchive


def _get_archive_format(dstarch: str) -> tuple:
    ext = dstarch.lower()
    if ext.endswith((".tar.gz", ".tgz")):
        return "pax", "gzip"
    elif ext.endswith(".tar.bz2"):
        return "pax", "bzip2"
    elif ext.endswith(".tar.xz"):
        return "pax", "xz"
    elif ext.endswith(".zip"):
        return "zip", None
    elif ext.endswith(".7z"):
        return "7zip", None
    else:
        return "zip", None


def make_archive(dstarch: str, srcdir: str) -> None:
    if Path(dstarch).suffix.lower() == ".rar":
        return _make_rar(dstarch, srcdir)

    libarchive = _require_libarchive()

    if not os.path.isdir(srcdir):
        raise NotADirectoryError(f"path is not a directory. {srcdir}")

    srcdir, dstarch = os.path.abspath(srcdir), os.path.abspath(dstarch)
    logger.info(f"Archive directory. {srcdir} -> {dstarch}")

    fmt, flt = _get_archive_format(dstarch)
    with libarchive.file_writer(dstarch, fmt, flt) as aw:
        aw.add_files(srcdir)


def archive_add(dstarch: str, srcfiles: list[str]) -> None:
    if Path(dstarch).suffix.lower() == ".rar":
        return _add_rar(dstarch, srcfiles)

    # formats like .tar.gz or .7z require rewriting the whole file to add new data
    libarchive = _require_libarchive()

    if not all(map(os.path.isfile, srcfiles)):
        raise FileNotFoundError(f"paths are not all files. {srcfiles}")
    
    srcfiles, dstarch = list(map(os.path.abspath, srcfiles)), os.path.abspath(dstarch)
    logger.info(f"Add to archive. {srcfiles} -> {dstarch}")

    fmt, flt = _get_archive_format(dstarch)

    original_cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmpdir:
        try:
            os.chdir(tmpdir)
            os.path.isfile(dstarch) and libarchive.extract_file(dstarch)
            for src in srcfiles:
                shutil.copy2(src, os.path.basename(src))
            with libarchive.file_writer(dstarch, fmt, flt) as aw:
                aw.add_files(*os.listdir("."))
        finally:
            os.chdir(original_cwd)


def archive_list(dstarch: str) -> list[str]:
    if Path(dstarch).suffix.lower() == ".rar":
        return _rar_list(dstarch)

    libarchive = _require_libarchive()

    dstarch = os.path.abspath(dstarch)
    logger.info(f"List archive files. {dstarch}")

    with libarchive.file_reader(dstarch) as ar:
        files = [entry.pathname for entry in ar]

    logger.debug(f"files: {files}")
    return files


def archive_read(dstarch: str, filename: str) -> bytes:
    """
    Read the file byte data from `dstarch`.
    Returns empty bytes when the `filename` does not exist.
    """
    if Path(dstarch).suffix.lower() == ".rar":
        return _rar_read(dstarch, filename)

    libarchive = _require_libarchive()

    dstarch = os.path.abspath(dstarch)
    logger.info(f"Read file from archive. {dstarch, filename}")

    with libarchive.file_reader(dstarch) as ar:
        for entry in ar:
            if entry.pathname == filename:
                return b"".join(entry.get_blocks())

    logger.info(f"Read failed. {filename} not in {dstarch}")
    return b""


def archive_stats(dstarch: str) -> dict[str, os.stat_result]:
    if Path(dstarch).suffix.lower() == ".rar":
        return _rar_stats(dstarch)

    libarchive = _require_libarchive()

    dstarch = os.path.abspath(dstarch)
    logger.info(f"Stat file from archive. {dstarch}")

    stats = {}
    with libarchive.file_reader(dstarch) as ar:
        for entry in ar:
            stats[entry.pathname] = os.stat_result((
                0, 0, 0, 0, 0, 0, entry.size, entry.mtime, entry.mtime, entry.ctime))

    logger.debug(f"stats: {stats}")
    return stats


# =============================================================================
# PostgreSQL
# https://www.postgresql.org/docs/current/index.html
# =============================================================================

def _require_initdb() -> str:
    p = os.path.join(g_settings.pgsql_bin_path, "initdb.exe") or os.path.join(_BIN_DIRECTORY, "pgsql", "bin", "initdb.exe")
    if not os.path.isfile(p):
        raise FileNotFoundError("pgsql initdb exe file not exist.")
    return p


def _require_pg_ctl() -> str:
    p = os.path.join(g_settings.pgsql_bin_path, "pg_ctl.exe") or os.path.join(_BIN_DIRECTORY, "pgsql", "bin", "pg_ctl.exe")
    if not os.path.isfile(p):
        raise FileNotFoundError("pgsql pg_ctl exe file not exist.")
    return p


def is_pgdata_inited(pgdata: str) -> bool:
    return Path(os.path.abspath(pgdata), "postgresql.conf").is_file()


def is_postgres_running(pgdata: str) -> bool:
    pgdata = os.path.abspath(pgdata)

    cmd = [_require_pg_ctl(), "-D", pgdata, "status"]
    process = run_subprocess(cmd, check=False)

    running = process.returncode == 0
    logger.info(f"Postgres is{' not'*running} running. {pgdata}")
    return running


def init_pgdata(pgdata: str, port: Optional[int] = None, inited_ok: bool = True) -> None:
    """
    Initialize PostgreSQL data directory。

    :param pgdata: 
    :param port: After inited, configure port in postgresql.conf 
    :param inited_ok: Ignored if pgdata has been inited

    --auth=trust        local trust  
    --encoding=UTF8       
    --no-locale         Equivalent to-locale = c, the default locale independent of specific language and region.  
    --nosync            Do not wait for the file to be safely written to disk.  
    --username=postgres Super user name  
    """
    pgdata = os.path.abspath(pgdata)
    if is_pgdata_inited(pgdata):
        if inited_ok:
            return
        else:
            raise RuntimeError(f"Already inited pgdata. {pgdata}")

    logger.info(f"Init pgdata. {pgdata}")

    cmd = [_require_initdb(), "--auth=trust", "--encoding=UTF8", "--no-locale", "--nosync", 
           "--username=postgres", "-D", pgdata]
    run_subprocess(cmd, encoding="utf-8")

    if port:
        with Path(pgdata, "postgresql.conf").open("a", encoding="utf-8") as f:
            f.write(f"\nport={port}\n")


def pg_ctl_start(pgdata: str, started_ok: bool = True) -> None:
    """
    :param pgdata: 
    :param started_ok: Ignored if pgdata has been started

    --silent        only print error
    """
    pgdata = os.path.abspath(pgdata)
    if is_postgres_running(pgdata):
        if started_ok:
            return
        else:
            raise RuntimeError(f"Already started pgdata. {pgdata}")

    logger.info(f"Start postgres. {pgdata}")

    cmd = [_require_pg_ctl(), "--silent", "-D", pgdata, "start"]
    # don't let postgres process inherit the output pipeline
    run_subprocess(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, encoding="utf-8")


def pg_ctl_stop(pgdata: str, stopped_ok: bool = True) -> None:
    """
    :param pgdata: 
    :param stopped_ok: Ignored if pgdata has been stopped

    --silent        only print error
    """
    pgdata = os.path.abspath(pgdata)
    if not is_postgres_running(pgdata):
        if stopped_ok:
            return
        else:
            raise RuntimeError(f"Already stopped pgdata. {pgdata}")

    logger.info(f"Stop postgres. {pgdata}")

    cmd = [_require_pg_ctl(), "--silent", "-D", pgdata, "stop"]
    run_subprocess(cmd, encoding="utf-8")


# =============================================================================
# Windows
# https://learn.microsoft.com/en-us/windows-server/administration/windows-commands/windows-commands
# =============================================================================

def open_in_explorer(path: str) -> None:
    """
    Open a folder or select a file in Explorer.

    :param path: file/folder path
    """
    path = os.path.abspath(path)
    if os.path.isfile(path):
        cmd = [f'explorer /select,"{path}"']
    elif os.path.isdir(path):
        cmd = [f'explorer "{path}"']
    else:
        raise FileNotFoundError(path)

    run_subprocess(cmd, check=False, shell=True)


# =============================================================================
# Extra
# =============================================================================

def calculate_rar_audio_md5(dstrar: str, filename: str) -> str:
    """
    Calculate the audio stream md5 in the compressed package.
    """
    return calculate_audio_md5(archive_read(dstrar, filename))


