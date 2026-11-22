import filecmp
import json
import os
import mmh3
import sys
import shutil
import time
from datetime import datetime
from pathlib import Path

executable = Path(sys.argv[0])

# change the current working directory
# and append path for import
if executable.suffix == ".py":
    sys.path[0] = os.environ["PYTHONPATH"] = str(executable.parent.parent.parent)
    os.chdir(Path(__file__).parent.parent.parent)
else:
    os.chdir(executable.parent)

from src.core.console import c_print, c_ask, with_track
from src.core.i18n import g_i18n

OPERATION_TITLE = g_i18n.CLI_20251204_195220

_FILENAME_INFO_FILE = "filename.json"


def _murmur_base85(data: str) -> str:
    BASE85 = (
        "0123456789"                         # 10 数字
        "abcdefghijklmnopqrstuvwxyz"         # 26 小写拉丁字母
        "αβγδεζηθικλμνξπρστυφχψω"           # 24 小写希腊字母
        "абвгдежзийклмнопрстуфхцч"           # 25 小写西里尔字母
    )

    # 取第一个 64-bit 整数 作为哈希值
    # signed=False 生成正整数 方便后续 Base62 编码
    hash_num = mmh3.hash64(data, seed=0, signed=False)[0]

    if hash_num == 0:
        return BASE85[0]

    res = []
    while hash_num > 0:
        hash_num, rem = divmod(hash_num, len(BASE85))
        res.append(BASE85[rem])

    return "".join(reversed(res))


def _to_hash_filepath(src: Path, dst: Path, s: Path) -> Path:
    """
    获取 hash 文件路径。

    :param src: 原始目录
    :param dst: 目标目录
    :param s: 原始目录中的文件或文件夹

    :return: 目标目录中对应的路径
    """
    parent = Path(dst, *(_murmur_base85(p) for p in s.parent.relative_to(src).parts))
    if s.is_file():
        return Path(parent, _murmur_base85(s.stem) + s.suffix)
    else:
        return Path(parent, _murmur_base85(s.name))


def _get_dirty_files(src: Path, dst: Path, use_hash: bool = False) -> list[Path]:
    """
    获取脏文件。
    在源中没有的文件，与源不同的文件，被认为是脏文件。

    :param src: 原始目录
    :param dst: 目标目录
    :param use_md5: 是否使用 md5 作为文件名
    """
    s_paths: set[Path] = set(src.rglob("*"))
    dirties: set[Path] = set(dst.rglob("*"))

    for s in s_paths:
        if use_hash:
            d = _to_hash_filepath(src, dst, s)
        else:
            d = Path(dst, s.relative_to(src))

        # 文件相同时
        if d in dirties and (d.is_dir() or filecmp.cmp(s, d)):
            dirties.remove(d)

    # 忽略映射文件
    hash_map_file = dst / _FILENAME_INFO_FILE
    dirties.discard(hash_map_file)

    return list(dirties)


def _hardlink_copy_dir(src: Path, dst: Path, use_hash: bool = False) -> tuple[int, int]:
    """
    硬链接克隆。

    :param src: 原始目录
    :param dst: 目标目录
    :param use_md5: 是否使用 md5 作为文件名

    :return: 文件数，目录数
    """
    # 广度优先顺序
    s_paths = list(src.rglob("*"))
    if use_hash:
        d_paths = [_to_hash_filepath(src, dst, s) for s in s_paths]
    else:
        d_paths = [Path(dst, s.relative_to(src)) for s in s_paths]

    s_paths, d_paths = [src] + s_paths, [dst] + d_paths

    sd_dirs = []
    file_count, dir_count = 0, 0
    for s, d in with_track(zip(s_paths, d_paths), desc="hardlink copy", total=len(s_paths)):
        if s.is_dir():
            d.mkdir(exist_ok=True)
            sd_dirs.append((s, d))
            dir_count += 1
            continue

        if not d.is_file():
            d.hardlink_to(s.resolve())
            shutil.copystat(s, d)
        file_count += 1

    # 倒序 复制目录元数据
    for s, d in with_track(reversed(sd_dirs), desc="change stat", total=len(sd_dirs)):
        shutil.copystat(s, d)

    # 写映射文件
    if use_hash:
        _map = {str(d.relative_to(dst)): str(s.relative_to(src)) for d, s in zip(d_paths, s_paths)}
        Path(dst, _FILENAME_INFO_FILE).write_text(json.dumps(_map, ensure_ascii=False, indent=4), encoding="utf-8")

    return file_count, dir_count

# 主函数

def hardlink_copy():
    src = c_ask(g_i18n.CLI_20251204_195222, return_type=Path)
    dst_parent = c_ask(g_i18n.CLI_20251204_195223, return_type=Path)
    use_hash = c_ask(g_i18n.CLI_20251204_195233, choices=["Y", "N"], default="N") == "Y"

    # 原始路径不存在
    if not src.exists():
        c_print(g_i18n.CLI_20251204_195224)
        return

    # 原始路径是文件
    if src.is_file():
        dst = dst_parent / src.name
        dst.hardlink_to(src.resolve())
        shutil.copystat(src, dst)
        c_print(g_i18n.CLI_20251204_195225.format(1, 0, 0))
        return

    # 原始路径是目录

    dst = dst_parent / src.name

    # 若目标是文件，或者用户不替换目录时，使用新位置克隆
    if dst.is_file() \
        or dst == src \
        or (dst.is_dir() and c_ask(g_i18n.CLI_20251204_195226.format(dst), choices=["Y", "N"], default="Y") == "N"):
        dst = dst_parent / f"{src.name}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"

    # 若目标存在，删除差异文件
    if dst.is_dir():
        dirties = list(reversed(_get_dirty_files(src, dst, use_hash)))
        if dirties:
            [c_print(f) for f in dirties]
            if c_ask(g_i18n.CLI_20251204_195227, choices=["Y", "N"], default="Y") == "N":
                return
            [p.unlink() if p.is_file() else p.rmdir() for p in dirties]

    st = time.time()

    c1, c2 = _hardlink_copy_dir(src, dst, use_hash)

    c_print(g_i18n.CLI_20251204_195225.format(c1, c2, time.time()-st))


if __name__ == "__main__":
    hardlink_copy()
