from PySide6.QtCore import QEasingCurve, QPoint
from PySide6.QtGui import QGradient, QLinearGradient

from slida.qt.transitions.base import BaseGradientEffectTransition


class BlindsTransition(BaseGradientEffectTransition):
    softness = 0.1
    width: int = 50
    user_settings_keys = [("width", int)]

    def _str_rows(self) -> list[str]:
        return super()._str_rows() + [f"width={self.width}"]

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.OutSine

    def create_gradient(self) -> QGradient:
        gradient = QLinearGradient(QPoint(0, 0), QPoint(self.width, 0))
        gradient.setSpread(QGradient.Spread.RepeatSpread)
        return gradient
