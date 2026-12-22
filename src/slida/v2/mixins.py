import logging
import time


START_TIME = time.time()


class LogMixin:
    def log(self, message: str, caller: str | None = None, level: str | int = logging.INFO):
        from slida.v2.config import Config

        if isinstance(level, str):
            level = logging.getLevelNamesMapping()[level.upper()]

        if level >= Config.singleton().log_level_int:
            level_str = logging._levelToName[level][0] if level in logging._levelToName else str(level)
            messages = [
                f"[{level_str}]",
                f"[{self.__class__.__name__}({id(self)})]",
                f"[{(time.time() - START_TIME):.16f}]",
                message,
                f"[caller: {caller}]" if caller else None,
            ]
            print(" ".join(m for m in messages if m))
