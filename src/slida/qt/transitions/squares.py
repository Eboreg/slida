import math
from typing import TYPE_CHECKING

import numpy as np
from PySide6.QtCore import QPoint, QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPixmap
from PySide6.QtWidgets import QGraphicsOpacityEffect

from slida.controller import Controller
from slida.qt.transitions.base import BaseEffectTransition


if TYPE_CHECKING:
    from _typeshed import SupportsRichComparison


class BaseSquaresTransition(BaseEffectTransition[QGraphicsOpacityEffect]):
    """
    softness=1 means that the "fadeout width" equals the total number of
    squares; when progress=0.5, the 1st square will have opacity~=1 and the
    last one opacity~=0.

    At softness=0, the fadeout width is 0, so at progress=0.5, the middle
    square will have opacity=1 and the next one opacity=0.

    For any softness value, progress=1 still means all squares have opacity=1,
    and progress=0 means they have opacity=0.
    """

    controller: Controller
    effect_type = QGraphicsOpacityEffect
    softness: float = 0.5
    square_size = 40
    squares: list[tuple[QPixmap, QPoint]]
    user_settings_keys = [("softness", float | int), ("square_size", int)]

    def _str_rows(self) -> list[str]:
        return super()._str_rows() + [f"softness={self.softness}", f"square_size={self.square_size}"]

    def create_effect(self) -> QGraphicsOpacityEffect:
        effect = super().create_effect()
        effect.setOpacity(1)
        return effect

    def deleteLater(self):
        self.controller.scene_rect_changed.disconnect(self.setup_squares)
        super().deleteLater()

    def on_progress(self, progress: float, raw_value: float):
        effect = self.get_effect()
        bitmap = QPixmap(self.controller.scene_rect.size().toSize())
        bitmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(bitmap)

        total_count = len(self.squares)
        fadeout_width = total_count * self.softness
        op0_idx = progress * (total_count + fadeout_width)
        op1_idx = op0_idx - fadeout_width

        for idx, (square, point) in enumerate(self.squares):
            if idx < op1_idx:
                opacity = 1
            elif idx < op0_idx:
                opacity = 1 - (idx - op1_idx) / (op0_idx - op1_idx)
            else:
                break
            color = QColor(Qt.GlobalColor.color1)
            color.setAlphaF(opacity)
            square.fill(color)
            painter.drawPixmap(point, square)

        painter.end()
        effect.setOpacityMask(bitmap)

    def order_squares(self, squares: list[tuple[QPixmap, QPoint]]) -> list[tuple[QPixmap, QPoint]]:
        return sorted(squares, key=lambda s: self.square_sorter(s[0], s[1]), reverse=self.backwards)

    def setup(self):
        self.controller = Controller.singleton()
        self.controller.scene_rect_changed.connect(self.setup_squares)

    def setup_squares(self, scene_rect: QRectF):
        rows = int(scene_rect.height() / self.square_size)
        cols = int(scene_rect.width() / self.square_size)
        width = math.ceil(scene_rect.width() / cols)
        height = math.ceil(scene_rect.height() / rows)
        squares = []

        for y in range(rows):
            for x in range(cols):
                square = QPixmap(width, height)
                square.fill(Qt.GlobalColor.color1)
                squares.append((square, QPoint(width * x, height * y)))

        self.squares = self.order_squares(squares)

    def square_sorter(self, square: QPixmap, point: QPoint) -> SupportsRichComparison:
        return 1

    def on_start(self) -> None:
        self.setup_squares(self.controller.scene_rect)
        self.image_container.setBrush(Qt.GlobalColor.black)


class RandomSquaresTransition(BaseSquaresTransition):
    def get_square_weight(self, square: QPixmap, point: QPoint) -> float:
        return pow(point.y() * 0.01, 3) + 1

    def order_squares(self, squares: list[tuple[QPixmap, QPoint]]) -> list[tuple[QPixmap, QPoint]]:
        weights = np.array([self.get_square_weight(*square) for square in squares])
        weight_sum = np.sum(weights, dtype=np.float64)
        p = weights / weight_sum
        if not self.backwards:
            p = p[::-1]
        new_squares = [
            squares[idx] for idx in np.random.choice(range(len(squares)), size=len(squares), replace=False, p=p)
        ]
        return new_squares
