import logging
import os

from klaatu_python.utils import format_file_size
from PySide6.QtCore import QSize
from PySide6.QtGui import QImageReader, QPixmap, QPixmapCache

from slida.v2.debug import add_live_object, remove_live_object
from slida.v2.mixins import LogMixin


class ImageFile(LogMixin):
    path: str
    stat: os.stat_result
    error: Exception | None = None
    __latest_cache_key: str | None = None
    __size: QSize | None = None
    __validated: bool = False

    def __init__(self, path: str, stat: os.stat_result):
        self.path = path
        self.stat = stat

    @property
    def size(self) -> QSize:
        assert self.__validated, "You need to run ImageFile.validate() first"
        assert self.__size is not None
        return self.__size

    def __eq__(self, other):
        return isinstance(other, self.__class__) and other.path == self.path

    def __hash__(self):
        return hash(self.path)

    def __repr__(self):
        return f"<ImageFile path={self.path}>"

    def deleteLater(self):
        remove_live_object(self)
        if self.__latest_cache_key:
            self.log(f"Removing {self.__latest_cache_key} from qpixmap cache", level=logging.DEBUG)
            QPixmapCache.remove(self.__latest_cache_key)

    def get_pixmap(self, size: QSize) -> QPixmap:
        cache_key = f"{self.path}-{size.width()}x{size.height()}"
        pm = QPixmap()

        if self.__latest_cache_key and self.__latest_cache_key != cache_key:
            self.log(f"Removing {self.__latest_cache_key} from qpixmap cache", level=logging.DEBUG)
            QPixmapCache.remove(self.__latest_cache_key)

        if not QPixmapCache.find(cache_key, pm):
            reader = QImageReader(self.path)
            reader.setAutoTransform(True)
            reader.setScaledSize(size)
            pm = QPixmap.fromImageReader(reader)
            if QPixmapCache.insert(cache_key, pm):
                add_live_object(self)
                self.log(f"{cache_key} inserted into qpixmap cache", level=logging.DEBUG)
            else:
                self.log(
                    f"{cache_key} ({format_file_size(self.stat.st_size)}) NOT inserted into qpixmap cache. Wonder why?"
                )

        self.__latest_cache_key = cache_key
        return pm

    def validate(self):
        self.__validated = True
        reader = QImageReader(self.path)
        assert reader.canRead(), "cannot read image"
        reader.setAutoTransform(True)
        size = reader.effectiveSize()
        assert size.height() > 0, "height is 0"
        assert size.width() > 0, "width is 0"
        self.__size = size
