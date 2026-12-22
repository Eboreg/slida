import math

import numpy as np
from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QBitmap, QPainter
from PySide6.QtWidgets import QGraphicsOpacityEffect

from slida.v2.controller import Controller
from slida.v2.qt.transitions.base import BaseEffectTransition


class BaseSquaresTransition(BaseEffectTransition[QGraphicsOpacityEffect]):
    bitmap: QBitmap
    controller: Controller
    effect_type = QGraphicsOpacityEffect
    rects: list[QRect]
    square_size = 40

    def create_effect(self) -> QGraphicsOpacityEffect:
        effect = super().create_effect()
        effect.setOpacity(1)
        return effect

    def deleteLater(self):
        self.controller.scene_rect_changed.disconnect(self.setup_rects)
        super().deleteLater()

    def get_rect_weight(self, rect: QRect) -> float:
        return 1

    def on_progress(self, progress: float, raw_value: float):
        effect = self.get_effect()
        painter = QPainter(self.bitmap)

        for rect in self.rects[: int(len(self.rects) * progress)]:
            square = QBitmap(rect.size())
            square.fill(Qt.GlobalColor.color1)
            painter.drawPixmap(rect.topLeft(), square)

        painter.end()
        effect.setOpacityMask(self.bitmap)

    def order_rects(self, rects: list[QRect]) -> list[QRect]:
        if self.backwards:
            return rects[::-1]
        return rects

    def setup(self):
        self.controller = Controller.singleton()
        self.controller.scene_rect_changed.connect(self.setup_rects)
        self.setup_rects(self.controller.scene_rect)

    def setup_rects(self, scene_rect: QRectF):
        rows = int(scene_rect.height() / self.square_size)
        cols = int(scene_rect.width() / self.square_size)
        width = math.ceil(scene_rect.width() / cols)
        height = math.ceil(scene_rect.height() / rows)
        rects = []

        for y in range(rows):
            for x in range(cols):
                rects.append(QRect(width * x, height * y, width, height))

        self.rects = self.order_rects(rects)
        self.bitmap = QBitmap(scene_rect.size().toSize())
        self.bitmap.fill(Qt.GlobalColor.color0)

    def start(self) -> None:
        self.image_container.setBrush(Qt.GlobalColor.black)
        super().start()


class RandomSquaresTransition(BaseSquaresTransition):
    def get_rect_weight(self, rect: QRect) -> float:
        return pow(rect.y() * 0.01, 3) + 1

    def order_rects(self, rects: list[QRect]) -> list[QRect]:
        weights = np.array([self.get_rect_weight(rect) for rect in rects])
        weight_sum = np.sum(weights, dtype=np.float64)
        p = weights / weight_sum
        if not self.backwards:
            p = p[::-1]
        new_rects = [rects[idx] for idx in np.random.choice(range(len(rects)), size=len(rects), replace=False, p=p)]
        return new_rects
