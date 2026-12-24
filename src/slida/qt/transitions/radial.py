import random

from PySide6.QtCore import QEasingCurve, QPointF
from PySide6.QtGui import QGradient, QRadialGradient

from slida.qt.transitions.base import BaseGradientEffectTransition


class RadialTransition(BaseGradientEffectTransition):
    offset: tuple[float, float]
    softness = 0.1
    width: int = 50
    user_settings_keys = [("width", int)]

    def _str_rows(self) -> list[str]:
        return super()._str_rows() + [f"offset={self.offset}", f"width={self.width}"]

    def create_gradient(self) -> QGradient:
        rect = self.image_container.boundingRect()
        center = QPointF(rect.width() * self.offset[0], rect.height() * self.offset[1])
        gradient = QRadialGradient(center, self.width)
        gradient.setSpread(QGradient.Spread.RepeatSpread)

        return gradient

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.OutCirc

    def get_bg_pos(self, progress: float) -> float:
        return progress

    def setup(self):
        self.offset = random.random(), random.random()
