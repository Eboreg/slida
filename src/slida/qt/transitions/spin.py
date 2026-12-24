from PySide6.QtCore import QEasingCurve, Qt
from PySide6.QtGui import QTransform
from PySide6.QtWidgets import QGraphicsItem

from slida.qt.transitions.base import BaseTransition
from slida.qt.transitions.combo import BaseComboTransition
from slida.qt.transitions.size import SizeTransition


class SpinSpinTransition(BaseTransition):
    turns: int = 5
    user_settings_keys = [("turns", int)]

    def _str_rows(self) -> list[str]:
        return super()._str_rows() + [f"turns={self.turns}"]

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.Linear

    def get_end_value(self) -> float:
        return 0

    def get_start_value(self) -> float:
        return self.turns * 360

    def on_progress(self, progress: float, raw_value: float):
        size = self.image_container.boundingRect().size()
        t = QTransform()
        # 1. Translate so (0, 0) is in the view's center:
        t.translate(size.width() / 2, size.height() / 2)
        # 2. Do the transformation:
        t.rotate(progress, Qt.Axis.ZAxis, 0)
        # 3. Translate back so stuff renders where it should:
        t.translate(-size.width() / 2, -size.height() / 2)
        self.image_container.setTransform(t)

    def on_start(self) -> None:
        self.image_container.setFlags(QGraphicsItem.GraphicsItemFlag.ItemClipsChildrenToShape)
        self.image_container.image_item.setFlags(QGraphicsItem.GraphicsItemFlag.ItemClipsToShape)
        super().on_start()


class SpinSizeTransition(SizeTransition):
    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.InCubic


class SpinTransition(BaseComboTransition):
    child_classes = [SpinSpinTransition, SpinSizeTransition]
