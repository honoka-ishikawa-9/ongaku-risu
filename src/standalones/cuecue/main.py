import os
import sys
import traceback
from pathlib import Path

executable = Path(sys.argv[0])

# change the current working directory
# and append path for import
if executable.suffix == ".py":
    sys.path[0] = os.environ["PYTHONPATH"] = str(executable.parent.parent.parent.parent)
    os.chdir(Path(__file__).parent.parent.parent.parent)
else:
    os.chdir(executable.parent)

from src.core.console import c_print, c_ask, console, UserInputInterrupt
from src.core.logger import init_logger, logger
from src.core.settings import g_settings
from src.core.i18n import g_i18n
from src.external import open_in_explorer
from src.utils import read_keyboard
from src.standalones.cuecue.recode_text import recode_text


def check_cues_audio() -> None:
    pass


def delete_cues_audio() -> None:
    pass


title2operation = {}

title2operation[g_i18n.CLI_20251204_194720] = recode_text
title2operation[g_i18n.CLI_20261120_091201] = check_cues_audio
title2operation[g_i18n.CLI_20261120_091206] = delete_cues_audio


if __name__ == "__main__":
    init_logger("cuecue", g_settings.log_level)

    titles, operations = list(title2operation.keys()), list(title2operation.values())

    while True:
        prompt = "\n".join(f"{str(i+1).rjust(len(str(len(titles))))}. {m}" for i, m in enumerate(titles))
        try:
            number = c_ask(prompt, choices=range(1, len(titles)+1), return_type=int)
        except UserInputInterrupt:
            break
        number -= 1

        try:
            console.rule(f"{titles[number]} Start")
            func = operations[number]
            func()
        except UserInputInterrupt:
            continue
        except Exception as e:
            c_print(traceback.format_exc())
            logger.error("", exc_info=1)
            break
        finally:
            console.rule(f"{titles[number]} End")













