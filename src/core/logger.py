import gzip
import logging
import os
import shutil
import time
import uuid
from datetime import datetime
from functools import wraps
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Callable

from src.core.settings import g_settings

_LOG_DIRECTORY = os.path.abspath("./log")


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


class _CustomLogger:

    MAX_LOG_FILE_SIZE = 10 * 1024 * 1024
    LOG_FMT = "[%(asctime)s][%(levelname)s] %(message)s [%(funcName)s, %(filename)s, line %(lineno)d][process %(process)d, thread %(thread)d]"

    def __init__(self, name: str, level: int = logging.INFO, logdir: str = None) -> None:

        self.name = name

        self.logger = logging.getLogger(name)
        self.logger.setLevel(level)

        logdir and os.makedirs(logdir, exist_ok=True)
        self.logdir = logdir

        self._set_handler()

    def _set_handler(self) -> None:
        # remove all handlers
        for h in list(self.logger.handlers):
            self.logger.removeHandler(h)
            h.close()

        # output to file or sys.stderr
        if self.logdir:
            logfile = os.path.join(self.logdir, f"{self.name}.log")
            handler = _CompressedRotatingFileHandler(logfile, mode="a", encoding="utf-8", 
                                                    maxBytes=_CustomLogger.MAX_LOG_FILE_SIZE)
        else:
            handler = logging.StreamHandler()

        handler.setFormatter(logging.Formatter(self.LOG_FMT))
        self.logger.addHandler(handler)


_custom_logger = _CustomLogger("ongaku-risu", g_settings.log_level, _LOG_DIRECTORY)

logger = _custom_logger.logger


# =============================================================================
# LOGGER UTILITY FUNCTIONS
# =============================================================================

def logger_watched(level: int) -> Callable:
    """
    Function entry and exit log print decorator.
    
    :param level: Indent level. [1, 5]
    """
    level = max(1, min(level, 5))

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            logger.info(f"{'----' * level}> Start {func.__name__}.")
            st = time.time()
            result = func(*args, **kwargs)
            logger.info(f"{'----' * level}> End {func.__name__}, use {round(time.time() - st, 2)} s.")
            return result
        return wrapper
    
    return decorator


