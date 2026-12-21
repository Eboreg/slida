import math

from PySide6.QtCore import QEasingCurve
from PySide6.QtGui import QGradient, QRadialGradient

from slida.v2.qt.transitions.base import BaseGradientEffectTransition


class PlodeTransition(BaseGradientEffectTransition):
    """Plode = explode/implode."""

    def create_brush(self, progress: float) -> QGradient:
        rect = self.image_container.boundingRect()
        # - Vad är det som är vitt och kladdigt i matteboken?
        # - Pythagoras sats.
        corner_radius = math.sqrt(pow(rect.width() / 2, 2) + pow(rect.height() / 2, 2))

        return QRadialGradient(rect.center(), progress * corner_radius)

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        match self.role:
            case "in":
                return QEasingCurve.Type.OutSine
            case "out":
                return QEasingCurve.Type.InSine

    def get_transparent_pos(self, progress: float) -> float:
        return progress + 0.01
