from typing import TYPE_CHECKING

from PySide6.QtCore import QPointF, QRectF, QSizeF
from PySide6.QtGui import QImage, QPainter, QPixmap, QPixmapCache

from slida.config.base import Config
from slida.qt.utils import get_centered_content_rect


if TYPE_CHECKING:
    from slida.files.image_file import ImageFile


"""
stretch == False: content fits the bounds precisely on at least one side, but
is not allowed to overflow (so there will likely be empty space)

stretch == True: content fits the bounds precisely on at least one side, but is
not allowed to leave empty space (so there will likely be overflow)
"""


class ImageScreen:
    bounds: QSizeF
    coverage: float
    can_fit_more: bool
    images: "tuple[ImageFile, ...]"
    inner_rect: QRectF

    __bounds_ratio: float
    __inner_qimage: QImage | None = None
    __outer_qimage: QImage | None = None
    __size: QSizeF
    __stretch: bool

    def __init__(self, bounds: QSizeF, stretch: bool = False, *images: "ImageFile"):
        self.bounds = bounds
        self.images = images
        self.__stretch = stretch
        self.__bounds_ratio = self.bounds.width() / self.bounds.height() if self.bounds.height() > 0 else 0.0
        self.__size = self.__get_size()
        images_ratio = self.__size.width() / self.__size.height() if self.__size.height() > 0 else 0.0
        if images_ratio > self.__bounds_ratio:
            self.coverage = self.__bounds_ratio / images_ratio if images_ratio else 0.0
        else:
            self.coverage = images_ratio / self.__bounds_ratio if self.__bounds_ratio else 0.0
        self.can_fit_more = self.__bounds_ratio - images_ratio >= 0.4
        self.inner_rect = get_centered_content_rect(bounds, self.__size)

    def get_outer_qimage(self) -> QImage:
        if self.__outer_qimage is None:
            qimage_size = self.bounds.toSize() if not self.__stretch else self.__size.toSize()
            self.__outer_qimage = QImage(qimage_size, QImage.Format.Format_RGB32)
            self.__outer_qimage.fill(Config.current().background.value)
            if not self.__size.isEmpty():
                qpainter = QPainter(self.__outer_qimage)
                content = self.__get_inner_qimage()
                print(
                    f"ImageScreen: painting inner image {content.size()} onto outer image "
                    f"{self.__outer_qimage.size()}: {self.images}"
                )
                qpainter.drawImage(self.inner_rect.topLeft(), content)
                qpainter.end()
        return self.__outer_qimage

    def __get_inner_qimage(self) -> QImage:
        if self.__inner_qimage is None:
            config = Config.current()
            self.__inner_qimage = QImage(self.__size.toSize(), QImage.Format.Format_RGB32)
            self.__inner_qimage.fill(config.background.value)
            qpainter = QPainter(self.__inner_qimage)
            left = 0
            height = self.__size.toSize().height()

            for image in self.images:
                cache_key = f"{image.path}:{height}"
                qpixmap = QPixmap()

                if not QPixmapCache.find(cache_key, qpixmap):
                    qpixmap = image.qpixmap.scaledToHeight(height)
                    QPixmapCache.insert(cache_key, qpixmap)

                qpainter.drawPixmap(QPointF(left, 0), qpixmap)
                left += qpixmap.width()

            qpainter.end()

        return self.__inner_qimage

    def __get_size(self) -> QSizeF:
        height = self.bounds.height()
        width = sum((f.scaled_width(self.bounds.height()) for f in self.images), 0.0)
        images_ratio = width / height if height > 0 else 0.0

        if self.__stretch:
            if images_ratio < self.__bounds_ratio:
                width = self.bounds.width()
                height = width / images_ratio if images_ratio > 0 else 0.0
        else:
            if width > self.bounds.width():
                height = self.bounds.height() * (self.bounds.width() / width)
                width = self.bounds.width()

        return QSizeF(width, height)
