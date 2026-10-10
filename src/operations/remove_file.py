import shutil
import time
from pathlib import Path

from src.core.console import c_print, c_ask
from src.core.i18n import g_message

OPERATION_TITLE = g_message.OP_20251204_194320

# 主函数

def remove_file():
    given_path = c_ask(g_message.OP_20251204_194322, return_type=Path)

    if not given_path.exists():
        c_print(g_message.OP_20251204_194323)
        return

    if c_ask(g_message.OP_20251204_194324, choices=["Y","N"], default="N") == "N":
        return

    st = time.time()
    if given_path.is_symlink() or given_path.is_file():
        given_path.unlink()
    else:
        shutil.rmtree(given_path)

    c_print(g_message.OP_20251204_194325.format(time.time() - st))



if __name__ == "__main__":
    remove_file()

