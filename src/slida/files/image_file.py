import logging
import os

from PySide6.QtCore import QSize
from PySide6.QtGui import QImageReader, QPixmap, QPixmapCache

from slida.debug import add_live_object, remove_live_object
from slida.v2.mixins import LogMixin


class ImageFile(LogMixin):
    path: str
    stat: os.stat_result
    error: Exception | None = None
    __is_valid: bool | None = None
    __latest_cache_key: str | None = None
    __size: QSize | None = None
    __validated: bool = False

    def __init__(self, path: str, stat: os.stat_result):
        self.path = path
        self.stat = stat
        add_live_object(id(self), self.__class__.__name__)

    @property
    def is_valid(self) -> bool:
        try:
            self.validate()
        except AssertionError:
            self.__is_valid = False
        else:
            self.__is_valid = True
        return self.__is_valid

    @property
    def qpixmap(self) -> QPixmap:
        pm = QPixmap()
        if not QPixmapCache.find(self.path, pm):
            reader = QImageReader(self.path)
            # reader.setAutoTransform(True)
            pm = QPixmap.fromImageReader(reader)
            if QPixmapCache.insert(self.path, pm):
                self.log(f"{self.path} inserted into qpixmap cache", level=logging.DEBUG)
            else:
                self.log(f"{self.path} NOT inserted into qpixmap cache. Wonder why?", level=logging.WARNING)
        return pm

    @property
    def ratio(self) -> float:
        size = self.size
        height = size.height()
        return size.width() / height if height else 0.0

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
        remove_live_object(id(self))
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
            # reader.setAutoTransform(True)
            reader.setScaledSize(size)
            pm = QPixmap.fromImageReader(reader)
            if QPixmapCache.insert(cache_key, pm):
                self.log(f"{cache_key} inserted into qpixmap cache")
            else:
                self.log(f"{cache_key} NOT inserted into qpixmap cache. Wonder why?", level=logging.WARNING)

        self.__latest_cache_key = cache_key
        return pm

    def scaled_width(self, height: float) -> float:
        return self.size.width() * (height / self.size.height())

    def validate(self):
        self.__validated = True
        reader = QImageReader(self.path)
        assert reader.canRead()
        # reader.setAutoTransform(True)
        size = reader.size()
        # size = reader.effectiveSize()
        self.log(f"{self.path}: size={reader.size()}, effectiveSize={reader.effectiveSize()}", level=logging.DEBUG)
        assert size.height() > 0
        assert size.width() > 0
        self.__size = size
