import os
import sys
from pathlib import Path

executable = Path(sys.argv[0])

# change the current working directory
# and append path for import
if executable.suffix == ".py":
    sys.path[0] = os.environ["PYTHONPATH"] = str(executable.parent.parent.parent)
    os.chdir(Path(__file__).parent.parent.parent)
else:
    os.chdir(executable.parent)

from src.core.console import c_print, c_ask, console, clear_screen
from src.core.i18n import g_i18n
from src.external import open_in_explorer
from src.utils import read_keyboard

OPERATION_TITLE = g_i18n.OP_20251204_194720


TEXT_ENCODINGS = ["ascii", "big5", "big5hkscs", "cp037", "cp273", "cp424", "cp437", "cp500", "cp720", "cp737", "cp775", 
                  "cp850", "cp852", "cp855", "cp856", "cp857", "cp858", "cp860", "cp861", "cp862", "cp863", "cp864", 
                  "cp865", "cp866", "cp869", "cp874", "cp875", "cp932", "cp949", "cp950", "cp1006", "cp1026", "cp1125", 
                  "cp1140", "cp1250", "cp1251", "cp1252", "cp1253", "cp1254", "cp1255", "cp1256", "cp1257", "cp1258", 
                  "euc_jp", "euc_jis_2004", "euc_jisx0213", "euc_kr", "gb2312", "gbk", "gb18030", "hz", "iso2022_jp", 
                  "iso2022_jp_1", "iso2022_jp_2", "iso2022_jp_2004", "iso2022_jp_3", "iso2022_jp_ext", "iso2022_kr", 
                  "latin_1", "iso8859_2", "iso8859_3", "iso8859_4", "iso8859_5", "iso8859_6", "iso8859_7", "iso8859_8", 
                  "iso8859_9", "iso8859_10", "iso8859_11", "iso8859_13", "iso8859_14", "iso8859_15", "iso8859_16", 
                  "johab", "koi8_r", "koi8_t", "koi8_u", "kz1048", "mac_cyrillic", "mac_greek", "mac_iceland", 
                  "mac_latin2", "mac_roman", "mac_turkish", "ptcp154", "shift_jis", "shift_jis_2004", "shift_jisx0213", 
                  "utf_32", "utf_32_be", "utf_32_le", "utf_16", "utf_16_be", "utf_16_le", "utf_7", "utf_8", "utf_8_sig"]

PREFERRED_ENCODINGS = ["utf_8_sig", "utf_8", "shift_jis", "shift_jis_2004", "big5hkscs", "cp932", "shift_jisx0213", 
                       "utf_16", "utf_16_le", "gbk", "gb18030"]

ENCODINGS = PREFERRED_ENCODINGS + list(set(TEXT_ENCODINGS) - set(PREFERRED_ENCODINGS))


def recode_text():
    directory = c_ask(g_i18n.OP_20251204_194722, return_type=Path)
    suffixs_str = c_ask(g_i18n.OP_20251204_194723, default=".cue")
    suffixs = set(map(str.lower, map(str.strip, suffixs_str.split(","))))
    result_prefix = c_ask(g_i18n.OP_20251204_194724, default="__recoded_utf_8__")

    files = [f for f in Path(directory).rglob("*") 
             if f.is_file() and 
             f.suffix.lower() in suffixs and 
             not f.name.startswith(result_prefix) and 
             not (f.parent / f"{result_prefix}{f.name}").is_file()]

    if not files:
        c_print(g_i18n.OP_20260413_155200)
        return

    # 第 i 个 文件 第 j 个 编码
    i, j = 0, 0
    max_i, max_j = len(files) - 1, len(ENCODINGS) - 1

    # j 的方向，取值为 -1 或 1
    dir_j = 1

    # 编码结果
    result_encodings = [""] * len(files)

    # 开始 匹配
    _history = console.export_text(clear=True, styles=True)

    while True:
        try:
            # 文件 i 以编码 j 读取
            text = files[i].read_text(ENCODINGS[j])
        except Exception:
            j = max(0, min(j + dir_j, max_j))
            if (dir_j == -1 and j > 0) or (dir_j == 1 and j < max_j):
                continue

        clear_screen()
        c_print(text)
        console.rule()
        c_print(f"NO. [cyan]{j+1}[/] / {max_j+1} encodings: {ENCODINGS[j]}" + ("✅️" if result_encodings[i] else ""), markup=True)
        c_print(f"NO. [cyan]{i+1}[/] / {max_i+1} files:     {files[i]}", markup=True)
        c_print("")
        console.rule()
        c_print(g_i18n.OP_20251204_194725)

        inp = read_keyboard()

        if inp in (b"q", b"Q", b"\x1b"):
            break

        if inp in (b"y", b"Y"):
            # 确认编码
            result_file = files[i].parent / f"{result_prefix}{files[i].name}"
            result_file.write_text(text, encoding="utf_8")
            result_encodings[i] = ENCODINGS[j]
            ENCODINGS.insert(0, ENCODINGS.pop(j))
            inp = b"\x00M"
        elif inp in (b"p", b"P"):
            open_in_explorer(files[i])

        # ← →
        if inp in (b"\x00K", b"\xe0K", b"\x00M", b"\xe0M"):
            # ←
            if inp in (b"\x00K", b"\xe0K"):
                i = max(0, i - 1)
            # →
            elif inp in (b"\x00M", b"\xe0M"):
                i = min(i + 1, max_i)
            j = ENCODINGS.index(result_encodings[i]) if result_encodings[i] else 0
            dir_j = 1
        # ↑
        elif inp in (b"\x00H", b"\xe0H"):
            dir_j = -1
            j = max(0, j + dir_j)
        # ↓
        elif inp in (b"\x00P", b"\xe0P"):
            dir_j = 1
            j = min(j + dir_j, max_j)

    # 清空历史记录
    console.export_text(clear=True)
    clear_screen()
    print(_history)


if __name__ == "__main__":
    recode_text()
