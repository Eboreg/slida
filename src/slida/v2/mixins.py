import time

from slida.v2.config import Config


START_TIME = time.time()


class LogMixin:
    def log(self, message: str, caller: str | None = None, level: int = 50):
        config = Config.singleton()

        if config.logging() and level >= config.log_level():
            messages = [f"[{self.__class__.__name__}({id(self)}) ({(time.time() - START_TIME):.16f})]", message]
            if caller:
                messages.append(f"[caller: {caller}]")
            print(" ".join(messages))
