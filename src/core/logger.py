import gzip
import logging
import os
import shutil
import uuid
from datetime import datetime
from logging.handlers import RotatingFileHandler
from pathlib import Path


_LOG_DIRECTORY = os.path.abspath("./log")
_MAX_LOG_FILE_SIZE = 10 * 1024 * 1024
_LOG_FMT = "[%(asctime)s][%(levelname)s] %(message)s [%(funcName)s, %(filename)s, line %(lineno)d][process %(process)d, thread %(thread)d]"


class _CompressedRotatingFileHandler(RotatingFileHandler):

    def doRollover(self) -> None:
        if self.stream:
            self.stream.close()
            self.stream = None

        base_file = Path(self.baseFilename)
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        rotated_file = base_file.with_stem(f"{base_file.stem}-{uuid.uuid4().hex[:8]}")

        try:
            base_file.rename(rotated_file)
        except Exception:
            pass
        else:
            with rotated_file.open("rb") as f_in:
                with gzip.open(str(base_file.with_stem(f"{base_file.stem}-{timestamp}")) + ".gz", "wb") as f_out:
                    shutil.copyfileobj(f_in, f_out)
            rotated_file.unlink()
        finally:
            self.mode = "a"
            self.stream = self._open()


# logger placeholder
logger = logging.getLogger("ongaku-risu")
logger.addHandler(logging.NullHandler())
logger.propagate = False


def init_logger(name: str = "ongaku-risu", level: int = logging.INFO) -> None:
    global logger

    logger = logging.getLogger(name)
    logger.setLevel(level)

    os.makedirs(_LOG_DIRECTORY, exist_ok=True)
    logfile = os.path.join(_LOG_DIRECTORY, f"{name}.log")
    handler = _CompressedRotatingFileHandler(filename=logfile, mode="a", encoding="utf-8",
                                             maxBytes=_MAX_LOG_FILE_SIZE)
    handler.setFormatter(logging.Formatter(_LOG_FMT))

    logger.addHandler(handler)



