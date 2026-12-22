from PySide6.QtCore import QEasingCurve, QPoint
from PySide6.QtGui import QLinearGradient

from slida.v2.qt.transitions.base import BaseGradientEffectTransition


class BaseBarTransition(BaseGradientEffectTransition):
    softness = 0.01

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.InOutQuad


class HorizontalBarTransition(BaseBarTransition):
    def create_gradient(self) -> QLinearGradient:
        return QLinearGradient(QPoint(0, 0), self.image_container.boundingRect().topRight())


class VerticalBarTransition(BaseBarTransition):
    def create_gradient(self) -> QLinearGradient:
        return QLinearGradient(QPoint(0, 0), self.image_container.boundingRect().bottomLeft())


class DiagonalBarTransition(BaseBarTransition):
    def create_gradient(self) -> QLinearGradient:
        return QLinearGradient(QPoint(0, 0), self.image_container.boundingRect().bottomRight())
