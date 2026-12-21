from abc import abstractmethod
from typing import TYPE_CHECKING, Literal

from klaatu_python.utils import coerce_between
from PySide6.QtCore import QEasingCurve, Qt, QTimeLine
from PySide6.QtGui import QGradient
from PySide6.QtWidgets import QGraphicsEffect, QGraphicsItem, QGraphicsOpacityEffect

from slida.v2.mixins import LogMixin
from slida.v2.qt.image_container import ImageOverlay
from slida.v2.qt.timeline import TimeLine


if TYPE_CHECKING:
    from slida.v2.qt.image_container import ImageContainer


type TransitionRole = Literal["in", "out"]


class BaseTransition(TimeLine, LogMixin):
    """
    backwards: it's a transition for moving back one image (e.g. user pressed
    left arrow), rather than forward. Makes a difference to some transitions,
    but most will ignore it.
    """

    backwards: bool = False
    duration: int
    image_container: ImageContainer
    progress: float | None = None
    reverse: bool
    role: TransitionRole
    update_interval: int = 40

    def __init__(
        self,
        image_container: ImageContainer,
        duration: int,
        role: TransitionRole = "in",
        backwards: bool = False,
    ):
        self.role = role
        self.duration = duration
        self.backwards = backwards
        self.image_container = image_container

        match self.role:
            case "in":
                direction = QTimeLine.Direction.Forward
            case "out":
                direction = QTimeLine.Direction.Backward

        super().__init__(
            duration=duration,
            easingCurve=self.get_easing_curve(),
            updateInterval=self.update_interval,
            direction=direction,
        )
        self.setup()
        self.valueChanged.connect(self.on_value_changed)
        self.on_value_changed(0 if self.role == "in" else 1)

    def __str__(self) -> str:
        return (
            f"{self.__class__.__name__}(start_value={self.get_start_value()}, end_value={self.get_end_value()}, "
            f"role={self.role}, backwards={self.backwards}, duration={self.duration}, progress={self.progress})"
        )

    def deleteLater(self):
        self.valueChanged.disconnect(self.on_value_changed)
        super().deleteLater()

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.Linear

    def get_end_value(self) -> float:
        return 1

    def get_start_value(self) -> float:
        return 0

    def on_progress(self, progress: float, raw_value: float): ...

    def on_value_changed(self, value: float):
        start_value = self.get_start_value()
        delta = self.get_end_value() - start_value
        progress = start_value + (delta * value)

        if progress != self.progress:
            self.progress = progress
            self.on_progress(progress, value)

    def setup(self): ...


class BaseEffectTransition[ET: QGraphicsEffect](BaseTransition):
    effect_type: type[ET]

    def create_effect(self) -> ET:
        return self.effect_type()

    def get_effect(self) -> ET:
        effect_owner = self.get_effect_owner()
        effect = effect_owner.graphicsEffect()

        if not isinstance(effect, self.effect_type):
            effect = self.create_effect()
            effect_owner.setGraphicsEffect(effect)

        return effect

    def get_effect_owner(self) -> QGraphicsItem:
        return self.image_container

    def stop(self) -> None:
        super().stop()
        self.get_effect_owner().setGraphicsEffect(None)  # type: ignore


class BaseGradientEffectTransition(BaseEffectTransition[QGraphicsOpacityEffect]):
    effect_type = QGraphicsOpacityEffect

    @abstractmethod
    def create_brush(self, progress: float) -> QGradient: ...

    def get_bg_pos(self, progress: float) -> float:
        return progress

    def get_transparent_pos(self, progress: float) -> float:
        return progress

    def on_progress(self, progress: float, raw_value: float):
        effect = self.get_effect()
        brush = self.create_brush(progress)
        transparent_pos = coerce_between(self.get_transparent_pos(progress), 0, 1)
        bg_pos = coerce_between(self.get_bg_pos(progress), 0, 1)

        effect.setEnabled(True)
        effect.setOpacity(1.0)
        if transparent_pos <= 1.0:
            brush.setColorAt(transparent_pos, Qt.GlobalColor.transparent)
        if bg_pos <= 1.0:
            brush.setColorAt(bg_pos, Qt.GlobalColor.black)
        effect.setOpacityMask(brush)

    def start(self):
        self.image_container.setBrush(Qt.GlobalColor.black)
        super().start()


class BaseOverlayTransition(BaseTransition):
    overlay: ImageOverlay

    def setup(self):
        self.overlay = ImageOverlay(self.image_container)


class NoopTransition(BaseTransition): ...


class HideTransition(BaseTransition):
    def start(self):
        self.image_container.hide()
        super().start()
