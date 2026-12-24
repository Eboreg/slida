import math

from PySide6.QtCore import QEasingCurve
from PySide6.QtGui import QRadialGradient

from slida.qt.transitions.base import BaseGradientEffectTransition


class PlodeTransition(BaseGradientEffectTransition[QRadialGradient]):
    """Plode = explode/implode."""

    corner_radius: float
    softness = 0.05
    ignore_backwards = True

    def _str_rows(self) -> list[str]:
        return super()._str_rows() + [f"corner_radius={self.corner_radius}"]

    def create_gradient(self) -> QRadialGradient:
        rect = self.image_container.boundingRect()
        return QRadialGradient(rect.center(), self.corner_radius)

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        match self.role:
            case "in":
                return QEasingCurve.Type.OutSine
            case "out":
                return QEasingCurve.Type.InSine

    def setup(self):
        rect = self.image_container.boundingRect()
        # - Vad är det som är vitt och kladdigt i matteboken?
        # - Pythagoras sats.
        self.corner_radius = math.sqrt(pow(rect.width() / 2, 2) + pow(rect.height() / 2, 2))
        self.on_value_changed(0 if self.role == "in" else 1)

    def update_gradient(self, gradient: QRadialGradient, progress: float, transparent_pos: float, bg_pos: float):
        gradient.setRadius(progress * self.corner_radius)
