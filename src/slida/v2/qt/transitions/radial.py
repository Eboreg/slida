import random

from PySide6.QtCore import QEasingCurve, QPointF
from PySide6.QtGui import QGradient, QRadialGradient

from slida.v2.qt.transitions.base import BaseGradientEffectTransition


class RadialTransition(BaseGradientEffectTransition):
    offset: tuple[float, float]

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.OutCirc

    def get_transparent_pos(self, progress: float) -> float:
        return progress + 0.01

    def create_brush(self, progress: float) -> QGradient:
        rect = self.image_container.boundingRect()
        center = QPointF(rect.width() * self.offset[0], rect.height() * self.offset[1])
        brush = QRadialGradient(center, 25)
        brush.setSpread(QGradient.Spread.ReflectSpread)

        return brush

    def setup(self):
        self.offset = random.random(), random.random()
