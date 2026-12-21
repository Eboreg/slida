from typing import TYPE_CHECKING

from PySide6.QtWidgets import QGraphicsRectItem

from slida.v2.controller import Controller
from slida.v2.debug import add_live_object, remove_live_object
from slida.v2.mixins import LogMixin
from slida.v2.qt.image_item import ImageItem


if TYPE_CHECKING:
    from PySide6.QtCore import QRectF
    from PySide6.QtWidgets import QGraphicsItem

    from slida.v2.files.image_file import ImageFile


class ImageOverlay(QGraphicsRectItem, LogMixin):
    def __init__(self, parent: QGraphicsItem):
        controller = Controller.singleton()
        super().__init__(controller.scene_rect, parent=parent)
        controller.scene_rect_changed.connect(self.setRect)


class ImageContainer(QGraphicsRectItem, LogMixin):
    image_item: ImageItem
    scene_rect: QRectF

    __controller: Controller
    __image_idx: int

    def __init__(self, image_file: ImageFile, loop_index: int):
        self.__controller = Controller.singleton()
        self.__image_idx = loop_index
        self.scene_rect = self.__controller.scene_rect

        super().__init__(self.scene_rect)
        self.setZValue(10)

        self.image_item = ImageItem(parent=self, image_file=image_file)

        self.__controller.scene_rect_changed.connect(self.__on_scene_rect_changed)
        add_live_object(self)

    def boundingRect(self) -> QRectF:
        return self.scene_rect

    def deleteLater(self):
        self.setZValue(0)

        for child in self.childItems():
            if isinstance(child, ImageItem):
                child.deleteLater()

        self.__controller.scene_rect_changed.disconnect(self.__on_scene_rect_changed)
        remove_live_object(self)

    def __on_scene_rect_changed(self, rect: QRectF):
        self.scene_rect = rect
