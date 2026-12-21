from typing import TYPE_CHECKING

from PySide6.QtCore import QEasingCurve
from PySide6.QtGui import QConicalGradient

from slida.v2.qt.transitions.base import BaseGradientEffectTransition


if TYPE_CHECKING:
    from PySide6.QtGui import QGradient


class ClockfaceTransition(BaseGradientEffectTransition):
    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.InOutSine

    def create_brush(self, progress: float) -> QGradient:
        return QConicalGradient(self.image_container.boundingRect().center(), 0)

    def get_start_value(self) -> float:
        return 1

    def get_end_value(self) -> float:
        return 0

    def get_transparent_pos(self, progress: float) -> float:
        return progress - 0.02
