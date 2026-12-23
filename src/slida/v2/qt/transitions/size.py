from PySide6.QtCore import QEasingCurve

from slida.v2.qt.transitions.base import BaseTransition


class SizeTransition(BaseTransition):
    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        match self.role:
            case "in":
                return QEasingCurve.Type.OutBack
            case "out":
                return QEasingCurve.Type.InCubic

    def on_progress(self, progress: float, raw_value: float):
        self.image_container.setScale(progress)

    def on_start(self) -> None:
        size = self.image_container.boundingRect().size()
        self.image_container.setTransformOriginPoint(size.width() / 2, size.height() / 2)
        super().on_start()

    def setup(self):
        self.on_value_changed(0 if self.role == "in" else 1)
