from PySide6.QtCore import QEasingCurve, QPoint, QPointF, QRectF
from PySide6.QtGui import QGradient, QLinearGradient

from slida.v2.qt.transitions.base import BaseGradientEffectTransition


class BaseDoorTransition(BaseGradientEffectTransition):
    softness = 0.01

    def create_gradient(self) -> QLinearGradient:
        rect = self.image_container.boundingRect()
        center = rect.center()
        gradient = QLinearGradient(center, self.get_end_point(rect))
        gradient.setSpread(QGradient.Spread.ReflectSpread)
        return gradient

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.OutCubic

    def get_end_point(self, rect: QRectF) -> QPoint: ...


class HorizontalDoorTransition(BaseDoorTransition):
    def get_end_point(self, rect: QRectF) -> QPoint:
        return QPointF(rect.width(), rect.center().y()).toPoint()


class VerticalDoorTransition(BaseDoorTransition):
    def get_end_point(self, rect: QRectF) -> QPoint:
        return QPointF(rect.center().x(), rect.height()).toPoint()
