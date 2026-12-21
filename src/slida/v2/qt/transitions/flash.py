from PySide6.QtCore import QEasingCurve
from PySide6.QtGui import QColor

from slida.v2.qt.transitions.base import BaseOverlayTransition


class FlashTransition(BaseOverlayTransition):
    def get_start_value(self) -> float:
        return 0xFF

    def get_end_value(self) -> float:
        return 0

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.OutSine

    def on_progress(self, progress: float, raw_value: float):
        self.overlay.setBrush(QColor(0xFF, 0xFF, 0xFF, int(progress)))
