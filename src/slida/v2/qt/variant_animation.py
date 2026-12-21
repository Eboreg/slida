from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtCore import QAbstractAnimation, QVariantAnimation

from slida.v2.debug import add_live_object, remove_live_object
from slida.v2.reactive import Reactive, deref


if TYPE_CHECKING:
    from PySide6.QtCore import QObject

    from slida.v2.reactive import MaybeReactive


class VariantAnimation(QVariantAnimation):
    """Just a convenience wrapper."""

    def __init__(self, parent: QObject | None = None, duration: MaybeReactive[int] = 1000, **kwargs) -> None:
        self.__duration = duration
        super().__init__(parent, duration=deref(duration), **kwargs)
        if isinstance(duration, Reactive):
            duration.watch(self.setDuration)
        add_live_object(self)
        self.destroyed.connect(self.__on_destroyed)

    @property
    def is_paused(self):
        return self.state() == QAbstractAnimation.State.Paused

    @property
    def is_running(self):
        return self.state() == QAbstractAnimation.State.Running

    @property
    def is_stopped(self):
        return self.state() == QAbstractAnimation.State.Stopped

    @property
    def is_valid(self):
        return shiboken6.isValid(self)

    def start_or_resume(
        self,
        policy: QAbstractAnimation.DeletionPolicy = QAbstractAnimation.DeletionPolicy.KeepWhenStopped,
    ):
        if self.is_paused:
            self.resume()
        elif self.is_stopped:
            self.start(policy)

    def __on_destroyed(self):
        remove_live_object(self)
        if isinstance(self.__duration, Reactive):
            self.__duration.unwatch(self.setDuration)
