from PySide6.QtCore import QPoint
from PySide6.QtGui import QPixmap

from slida.v2.qt.transitions.squares import BaseSquaresTransition


class HorizontalWaterfallTransition(BaseSquaresTransition):
    def square_sorter(self, square: QPixmap, point: QPoint):
        return point.y(), point.x()


class VerticalWaterfallTransition(BaseSquaresTransition):
    def square_sorter(self, square: QPixmap, point: QPoint):
        return point.x(), point.y()
