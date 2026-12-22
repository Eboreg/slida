import random

from PySide6.QtCore import QEasingCurve, QPointF
from PySide6.QtGui import QGradient, QRadialGradient

from slida.v2.qt.transitions.base import BaseGradientEffectTransition


class RadialTransition(BaseGradientEffectTransition):
    offset: tuple[float, float]
    softness = 0.05

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.OutCirc

    def create_gradient(self) -> QGradient:
        rect = self.image_container.boundingRect()
        center = QPointF(rect.width() * self.offset[0], rect.height() * self.offset[1])
        gradient = QRadialGradient(center, 50)
        gradient.setSpread(QGradient.Spread.RepeatSpread)

        return gradient

    def setup(self):
        self.offset = random.random(), random.random()
