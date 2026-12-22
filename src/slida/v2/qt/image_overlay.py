from PySide6.QtWidgets import QGraphicsItem, QGraphicsRectItem

from slida.v2.controller import Controller
from slida.v2.mixins import LogMixin


class ImageOverlay(QGraphicsRectItem, LogMixin):
    def __init__(self, parent: QGraphicsItem):
        controller = Controller.singleton()
        super().__init__(controller.scene_rect, parent=parent)
        controller.scene_rect_changed.connect(self.setRect)
