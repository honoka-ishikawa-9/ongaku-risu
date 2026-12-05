import os
import sys
import shutil
from datetime import datetime
from pathlib import Path
from functools import cache

import requests

executable = Path(sys.argv[0])

# change the current working directory
# and append path for import
if executable.suffix == ".py":
    sys.path[0] = os.environ["PYTHONPATH"] = str(Path(__file__).parent.parent)
    os.chdir(Path(__file__).parent.parent)
    # fake executable path
    executable = Path(Path(__file__).parent.parent, "fake.exe")
else:
    os.chdir(executable.parent)

from src.core.console import c_ask, c_print
from src.core.i18n import g_i18n
from src.version import __version__
from src.utils import download_file, read_keyboard
from src.standalones.hardlink_copy import _hardlink_copy_dir
from src.external import require_7z, _extract_7z


_LATEST_RELEASE_PAGE = "https://github.com/honoka-ishikawa-9/ongaku-risu/releases/latest"

_HEADERS = {"User-Agent": "Ongaku-Risu-Updater"}


@cache
def _get_latest_version() -> tuple[str, str]:
    resp = requests.get(_LATEST_RELEASE_PAGE, headers=_HEADERS, allow_redirects=True, timeout=5)
    final_url = resp.url or _LATEST_RELEASE_PAGE
    if not "/releases/tag/" in final_url:
        raise RuntimeError("Failed to redirect to latest release page.")
    tag_name = final_url.split("/releases/tag/")[1].split("/")[0]
    version = tag_name.lstrip("vV")
    # define in .github\workflows\main.yml
    asset_name = f"Ongaku-Risu-Windows-{version}.7z"
    download_url = f"https://github.com/honoka-ishikawa-9/ongaku-risu/releases/download/{tag_name}/{asset_name}"
    return version, download_url


def confirm_update(silent: bool = False) -> bool:
    """
    Return True if new version exist and user confirm.
    """
    latest_version, _ = _get_latest_version()
    if __version__ == latest_version:
        not silent and c_print(g_i18n.CLI_20261201205309.format(__version__))
        return False
    c_print(g_i18n.CLI_20261201205300.format(__version__))
    c_print(g_i18n.CLI_20261201205301.format(latest_version))
    return c_ask(g_i18n.CLI_20261201205306, choices=["Y", "N"], default="N") == "Y"


def update() -> None:
    if not confirm_update():
        c_print(g_i18n.CLI_20261201205305)
        read_keyboard()
        return

    _, download_url = _get_latest_version()
    asset_file = Path("tmp", download_url.split("/")[-1])
    c_print(g_i18n.CLI_20261201205307.format(download_url, asset_file.absolute()))
    download_file(download_url, asset_file, headers=_HEADERS, allow_redirects=True)

    dst_dir = executable.parent.parent / asset_file.stem
    if dst_dir.is_dir():
        dst_dir = dst_dir.with_name(dst_dir.name + datetime.now().strftime("%Y%m%d-%H%M%S"))
    require_7z(ask_if_not_exist=True)
    _extract_7z(asset_file, dst_dir)
    asset_file.unlink()
    c_print(g_i18n.CLI_20261201205308.format(asset_file))

    c_print(g_i18n.CLI_20261201205303)
    _hardlink_copy_dir(Path(executable.parent, "caches"), Path(dst_dir, "caches"))
    _hardlink_copy_dir(Path(executable.parent, "database"), Path(dst_dir, "database"))
    _hardlink_copy_dir(Path(executable.parent, "log"), Path(dst_dir, "log"))
    _hardlink_copy_dir(Path(executable.parent, "tmp"), Path(dst_dir, "tmp"))
    os.link(Path(executable.parent, "settings.json"), Path(dst_dir, "settings.json"))

    c_print(g_i18n.CLI_20261201205304.format(dst_dir, executable.parent))
    c_print(g_i18n.CLI_20261201205305)
    read_keyboard()


if __name__ == "__main__":
    update()

















