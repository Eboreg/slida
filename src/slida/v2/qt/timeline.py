from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtCore import QTimeLine

from slida.v2.debug import add_live_object, remove_live_object
from slida.v2.reactive import Reactive, deref


if TYPE_CHECKING:
    from slida.v2.reactive import MaybeReactive


class TimeLine(QTimeLine):
    """Just a convenience wrapper."""

    def __init__(self, duration: MaybeReactive[int] = 1000, **kwargs) -> None:
        self.__duration = duration
        super().__init__(duration=deref(duration), **kwargs)
        if isinstance(duration, Reactive):
            duration.watch(self.setDuration)
        add_live_object(self)

    @property
    def is_running(self):
        return self.state() == QTimeLine.State.Running

    @property
    def is_stopped(self):
        return self.state() == QTimeLine.State.NotRunning

    @property
    def is_valid(self):
        return shiboken6.isValid(self)

    def deleteLater(self):
        remove_live_object(self)
        if isinstance(self.__duration, Reactive):
            self.__duration.unwatch(self.setDuration)
        super().deleteLater()

    def start_or_resume(self):
        state = self.state()
        if state == QTimeLine.State.Paused:
            self.setPaused(False)  # or self.resume()?
        elif state == QTimeLine.State.NotRunning:
            self.start()
