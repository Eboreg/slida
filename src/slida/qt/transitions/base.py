import logging
from abc import abstractmethod
from types import UnionType
from typing import TYPE_CHECKING, Literal

from klaatu_python.utils import coerce_between
from PySide6.QtCore import QEasingCurve, Qt, QTimeLine
from PySide6.QtGui import QGradient
from PySide6.QtWidgets import QGraphicsEffect, QGraphicsItem, QGraphicsOpacityEffect

from slida.mixins import LogMixin
from slida.qt.image_overlay import ImageOverlay
from slida.qt.timeline import TimeLine


if TYPE_CHECKING:
    from slida.qt.image_container import ImageContainer


type TransitionRole = Literal["in", "out"]


class BaseTransition(TimeLine, LogMixin):
    """
    backwards: it's a transition for moving back one image (e.g. user pressed
    left arrow), rather than forward. Makes a difference to some transitions,
    but most will ignore it.
    """

    backwards: bool = False
    image_container: ImageContainer
    progress: float | None = None
    role: TransitionRole
    update_interval: int = 40
    user_settings: dict
    user_settings_keys: list[str | tuple[str, type | UnionType]] = []

    def __init__(
        self,
        image_container: ImageContainer,
        duration: int,
        role: TransitionRole = "in",
        backwards: bool = False,
        user_settings_keys: list[str | tuple[str, type | UnionType]] | None = None,
    ):
        self.role = role
        self.backwards = backwards
        self.image_container = image_container
        self.user_settings = {}

        if user_settings_keys:
            self.user_settings_keys += user_settings_keys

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
        self.apply_user_settings()
        self.setup()
        self.valueChanged.connect(self.on_value_changed)
        self.finished.connect(self.on_finished)
        # self.on_value_changed(0 if self.role == "in" else 1)

    def __str__(self) -> str:
        rows = [f"    {r}," for r in self._str_rows()]
        return f"{self.__class__.__name__}(\n" + "\n".join(rows) + "\n)"

    def _str_rows(self) -> list[str]:
        return [
            f"start_value={self.get_start_value()}",
            f"end_value={self.get_end_value()}",
            f"backwards={self.backwards}",
            f"role={self.role}",
            f"user_settings={self.user_settings}",
        ]

    @classmethod
    def get_user_settings_keys(cls) -> list[str | tuple[str, type | UnionType]]:
        """Do not override, set cls.user_settings_keys instead."""
        result = []

        for klass in cls.mro():
            if user_settings_keys := getattr(klass, "user_settings_keys", []):
                result.extend([key for key in user_settings_keys if key not in result])

        return result

    def apply_user_settings(self):
        for key in self.get_user_settings_keys():
            if isinstance(key, tuple):
                key, type = key
            else:
                type = None

            if key in self.user_settings:
                value = self.user_settings[key]
                if type is None or isinstance(value, type):
                    setattr(self, key, value)

    def deleteLater(self):
        self.valueChanged.disconnect(self.on_value_changed)
        self.finished.disconnect(self.on_finished)
        super().deleteLater()

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.Linear

    def get_end_value(self) -> float:
        return 1

    def get_start_value(self) -> float:
        return 0

    def on_finished(self): ...

    def on_progress(self, progress: float, raw_value: float): ...

    def on_start(self): ...

    def on_value_changed(self, value: float):
        start_value = self.get_start_value()
        delta = self.get_end_value() - start_value
        progress = start_value + (delta * value)

        if progress != self.progress:
            self.progress = progress
            self.on_progress(progress, value)

    def setup(self): ...

    def set_user_settings(self, value: dict):
        self.user_settings = value

    def start(self):
        self.apply_user_settings()
        self.on_start()
        self.on_value_changed(0 if self.role == "in" else 1)
        self.log(str(self), level=logging.DEBUG)
        super().start()


class BaseEffectTransition[ET: QGraphicsEffect](BaseTransition):
    effect: ET | None = None
    effect_type: type[ET]

    def create_effect(self) -> ET:
        return self.effect_type()

    def get_effect(self) -> ET:
        if self.effect:
            return self.effect

        effect = self.effect = self.create_effect()
        effect.setEnabled(True)
        self.get_effect_owner().setGraphicsEffect(effect)

        return effect

    def get_effect_owner(self) -> QGraphicsItem:
        return self.image_container

    def on_finished(self):
        self.get_effect_owner().setGraphicsEffect(None)  # type: ignore


class BaseGradientEffectTransition[BT: QGradient](BaseEffectTransition[QGraphicsOpacityEffect]):
    effect_type = QGraphicsOpacityEffect
    ignore_backwards: bool = False
    softness: float = 0.1
    user_settings_keys = [("softness", float | int)]

    def _str_rows(self) -> list[str]:
        return super()._str_rows() + [f"softness={self.softness}"]

    @abstractmethod
    def create_gradient(self) -> BT: ...

    def create_effect(self) -> QGraphicsOpacityEffect:
        effect = super().create_effect()
        effect.setOpacity(1)
        return effect

    def get_bg_pos(self, progress: float) -> float:
        if self.backwards and not self.ignore_backwards:
            return progress + (self.softness / 2)
        return progress - (self.softness / 2)

    def get_end_value(self) -> float:
        if self.backwards and not self.ignore_backwards:
            return 0 - self.softness
        return 1 + self.softness

    def get_start_value(self) -> float:
        if self.backwards and not self.ignore_backwards:
            return 1
        return 0

    def get_transparent_pos(self, progress: float) -> float:
        softness = max(self.softness, 0.0001)
        if self.backwards and not self.ignore_backwards:
            return progress - (softness / 2)
        return progress + (softness / 2)

    def on_progress(self, progress: float, raw_value: float):
        effect = self.get_effect()
        transparent_pos = coerce_between(self.get_transparent_pos(progress), 0, 1)
        bg_pos = coerce_between(self.get_bg_pos(progress), 0, 1)

        # black = where shit will show, transparent = where it will not
        gradient = self.create_gradient()
        gradient.setColorAt(transparent_pos, Qt.GlobalColor.transparent)
        gradient.setColorAt(bg_pos, Qt.GlobalColor.black)
        self.update_gradient(gradient, progress, transparent_pos, bg_pos)

        effect.setOpacityMask(gradient)

    def on_start(self):
        self.image_container.setBrush(Qt.GlobalColor.black)
        super().on_start()

    def update_gradient(self, gradient: BT, progress: float, transparent_pos: float, bg_pos: float): ...


class BaseOverlayTransition(BaseTransition):
    overlay: ImageOverlay

    def setup(self):
        self.overlay = ImageOverlay(self.image_container)


class NoopTransition(BaseTransition):
    def __str__(self) -> str:
        return "NoopTransition()"


class HideTransition(BaseTransition):
    def __str__(self) -> str:
        return "HideTransition()"

    def on_start(self):
        self.image_container.hide()
        super().on_start()
