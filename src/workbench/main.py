import os
import sys
import traceback
from pathlib import Path

executable = Path(sys.argv[0])

# change the current working directory
# and append path for import
if executable.suffix == ".py":
    sys.path[0] = os.environ["PYTHONPATH"] = str(Path(__file__).parent.parent.parent)
    os.chdir(Path(__file__).parent.parent.parent)
else:
    os.chdir(executable.parent)

from src.core.console import c_ask, c_print, console, UserInputInterrupt
from src.core.logger import init_logger, logger
from src.core.settings import g_settings
from src.update import confirm_update

title2operation = {}

from src.workbench.scrape_metadata.scrape_metadata import OPERATION_TITLE, scrape_metadata
title2operation[OPERATION_TITLE] = scrape_metadata

from src.workbench.merge_albums import OPERATION_TITLE, merge_albums
title2operation[OPERATION_TITLE] = merge_albums

from src.workbench.shelve_audios import OPERATION_TITLE, shelve_audios
title2operation[OPERATION_TITLE] = shelve_audios

from src.workbench.export_favourites import OPERATION_TITLE, export_favourites
title2operation[OPERATION_TITLE] = export_favourites

from src.workbench.archive_albums import OPERATION_TITLE, archive_albums
title2operation[OPERATION_TITLE] = archive_albums


if __name__ == "__main__":
    init_logger("workbench", g_settings.log_level)
    confirm_update(silent=True)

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


