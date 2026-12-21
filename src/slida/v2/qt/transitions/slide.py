from abc import abstractmethod

from PySide6.QtCore import QEasingCurve

from slida.v2.qt.transitions.base import BaseTransition


class BaseSlideTransition(BaseTransition):
    @abstractmethod
    def get_base_start_value(self) -> float: ...

    def get_easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        match self.role:
            case "in":
                return QEasingCurve.Type.OutBack
            case "out":
                return QEasingCurve.Type.InBack

    def get_end_value(self) -> float:
        return 0

    def get_start_value(self) -> float:
        value = self.get_base_start_value()

        # Yes, it works out in the end.
        if self.backwards:
            value = -value
        if self.role == "out":
            value = -value

        return value


class HorizontalSlideTransition(BaseSlideTransition):
    def get_base_start_value(self) -> float:
        image_width = self.image_container.image_item.boundingRect().width() * self.image_container.image_item.scale()
        container_width = self.image_container.boundingRect().width()
        # 1.1x = arbitrary margin:
        image_offset = (container_width - (image_width * 1.1)) / 2
        return container_width - image_offset

    def on_progress(self, progress: float, raw_value: float):
        self.image_container.setX(progress)


class VerticalSlideTransition(BaseSlideTransition):
    def get_base_start_value(self) -> float:
        image_height = self.image_container.image_item.boundingRect().height() * self.image_container.image_item.scale()
        container_height = self.image_container.boundingRect().height()
        image_offset = (container_height - (image_height * 1.1)) / 2
        return container_height - image_offset

    def on_progress(self, progress: float, raw_value: float):
        self.image_container.setY(progress)
