from PySide6.QtCore import QEasingCurve, QPoint
from PySide6.QtGui import QGradient, QLinearGradient

from slida.v2.qt.transitions.base import BaseGradientEffectTransition


class BlindsTransition(BaseGradientEffectTransition):
    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.OutSine

    def get_end_value(self) -> float:
        return 0

    def get_start_value(self) -> float:
        return 1

    def create_brush(self, progress: float) -> QGradient:
        brush = QLinearGradient(QPoint(0, 0), QPoint(50, 0))
        brush.setSpread(QGradient.Spread.RepeatSpread)

        return brush

    def get_transparent_pos(self, progress: float) -> float:
        return progress - 0.01
