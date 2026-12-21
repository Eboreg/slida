from typing import TYPE_CHECKING

from PySide6.QtCore import Property, QEasingCurve, QPointF, QPropertyAnimation, QRectF, QSizeF
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import (
    QGraphicsSceneResizeEvent,
    QGraphicsWidget,
    QStyleOptionGraphicsItem,
    QWidget,
)

from slida.debug import add_live_object, remove_live_object


if TYPE_CHECKING:
    from slida.files.manager import ImageFileManager
    from slida.qt.image_screen import ImageScreen
    from slida.transitions import Transition


# Will be manipulated via setProperty(), called by Transition.progress().
class ImageScreenWidget(QGraphicsWidget):
    __image_file_manager: "ImageFileManager"
    __image_screen: "ImageScreen"
    __qimage: QImage
    __screen_idx: int
    __transition: "Transition | None" = None
    __panimation: QPropertyAnimation
    __pan: float = 0.0
    __qimage_offset: QPointF
    __viewport_size: QSizeF

    def __init__(self, image_file_manager: "ImageFileManager", screen_idx: int, viewport_size: QSizeF):
        self.__screen_idx = screen_idx
        self.__image_file_manager = image_file_manager
        self.__qimage_offset = QPointF()
        self.__viewport_size = viewport_size
        self.update_image(viewport_size)
        print(f"ImageScreenWidget.__init__, viewport_size {viewport_size}, qimage.size {self.__qimage.size()}")
        # super().__init__(size=size)
        super().__init__(size=self.__qimage.size().toSizeF())
        self.__panimation = QPropertyAnimation(parent=self, targetObject=self)
        self.__panimation.setPropertyName(b"pan")
        self.__panimation.setEasingCurve(QEasingCurve.Type.InOutSine)
        add_live_object(id(self), self.__class__.__name__)

    @Property(float)
    def pan(self):  # type: ignore
        return self.__pan

    @pan.setter
    def pan(self, value: float):
        self.__pan = value
        end_y = self.__qimage.height() - self.size().height()
        end_x = self.__qimage.width() - self.size().width()
        # end_y = self.__qimage.height() - self.__viewport_size.height()
        # end_x = self.__qimage.width() - self.__viewport_size.width()
        if end_y >= -10 or end_x >= -10:
            new_offset = QPointF(int(end_x * value), int(end_y * value))
            if new_offset != self.__qimage_offset:
                self.__qimage_offset = new_offset
                self.update(self.rect())

    def deleteLater(self):
        if self.__transition:
            self.__transition.deleteLater()
        remove_live_object(id(self))
        super().deleteLater()

    def get_current_filenames(self) -> list[str]:
        return [i.path for i in self.__image_screen.images]

    def paint(self, painter: QPainter, option: QStyleOptionGraphicsItem, widget: QWidget | None = None):
        img_rect = QRectF(self.__qimage_offset, self.size())
        # print(
        #     f"image_screen_widget: painting portion '{img_rect}'\n"
        #     f"    of outer image {self.__image_screen.images} ({self.__qimage.size()})\n"
        #     f"    into {self.rect()}\n"
        #     f"    self.size={self.size()}"
        # )
        if self.__transition:
            self.__transition.paint(painter, self.__qimage, img_rect)
            # self.__transition.paint(painter, self.__qimage, self.__image_screen.inner_rect)
        else:
            # painter.drawImage(self.rect(), self.__qimage)
            painter.drawImage(self.rect().topLeft(), self.__qimage, img_rect)

    def resizeEvent(self, event: QGraphicsSceneResizeEvent):
        super().resizeEvent(event)
        if self.size() != self.__image_screen.bounds:
            self.__viewport_size = self.size()
            print(f"ImageScreenWidget.resizeEvent, size {self.size()}")
            self.update_image(self.size())

    def set_transition(self, transition: "Transition | None"):
        if self.__transition:
            self.__transition.deleteLater()
        if transition:
            transition.setParent(self)
        self.__transition = transition

    def start_pan(self, duration: int):
        # self.__panimation.setEndValue(-1 * (self.__qimage.height() - parent_size.height()))
        self.__panimation.setDuration(duration * 1000)
        self.__panimation.setEndValue(1.0)
        self.__panimation.start()

    def update_image(self, bounds: QSizeF):
        self.__image_screen = self.__image_file_manager.get_image_screen(self.__screen_idx, bounds)
        self.__qimage = self.__image_screen.get_outer_qimage()
