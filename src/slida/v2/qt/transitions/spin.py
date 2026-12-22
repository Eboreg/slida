from PySide6.QtCore import QEasingCurve, Qt
from PySide6.QtGui import QTransform
from PySide6.QtWidgets import QGraphicsItem

from slida.v2.qt.transitions.base import BaseTransition


class SpinTransition(BaseTransition):
    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.InCubic

    def get_end_value(self) -> float:
        return 0

    def get_start_value(self) -> float:
        return 1800

    def on_progress(self, progress: float, raw_value: float):
        size = self.image_container.boundingRect().size()
        t = QTransform()
        # 1. Translate so (0, 0) is in the view's center:
        t.translate(size.width() / 2, size.height() / 2)
        # 2. Do the transformation:
        t.rotate(progress, Qt.Axis.ZAxis, 0)
        # 3. Translate back so stuff renders where it should:
        t.translate(-size.width() / 2, -size.height() / 2)
        self.image_container.setScale(raw_value)
        self.image_container.setTransform(t)

    def start(self) -> None:
        size = self.image_container.boundingRect().size()
        self.image_container.setTransformOriginPoint(size.width() / 2, size.height() / 2)
        self.image_container.setFlags(QGraphicsItem.GraphicsItemFlag.ItemClipsChildrenToShape)
        self.image_container.image_item.setFlags(QGraphicsItem.GraphicsItemFlag.ItemClipsToShape)
        super().start()
