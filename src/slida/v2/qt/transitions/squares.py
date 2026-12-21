import math
import random

from PySide6.QtCore import QRect, QRectF, Qt
from PySide6.QtGui import QBitmap, QPainter
from PySide6.QtWidgets import QGraphicsOpacityEffect

from slida.v2.controller import Controller
from slida.v2.qt.transitions.base import BaseEffectTransition


class RandomSquaresTransition(BaseEffectTransition[QGraphicsOpacityEffect]):
    bitmap: QBitmap
    controller: Controller
    effect_type = QGraphicsOpacityEffect
    rects: list[QRect]

    def create_effect(self) -> QGraphicsOpacityEffect:
        effect = QGraphicsOpacityEffect()
        effect.setOpacity(1)
        return effect

    def deleteLater(self):
        self.controller.scene_rect_changed.disconnect(self.setup_square_coords)
        super().deleteLater()

    def on_progress(self, progress: float, raw_value: float):
        effect = self.get_effect()
        painter = QPainter(self.bitmap)

        for rect in self.rects[: int(len(self.rects) * progress)]:
            square = QBitmap(rect.size())
            square.fill(Qt.GlobalColor.color1)
            painter.drawPixmap(rect.topLeft(), square)

        painter.end()
        effect.setOpacityMask(self.bitmap)

    def setup(self):
        super().setup()
        self.controller = Controller.singleton()
        self.controller.scene_rect_changed.connect(self.setup_square_coords)
        self.setup_square_coords(self.controller.scene_rect)

    def setup_square_coords(self, scene_rect: QRectF):
        rows = int(scene_rect.height() / 60)
        cols = int(scene_rect.width() / 60)
        width = math.ceil(scene_rect.width() / cols)
        height = math.ceil(scene_rect.height() / rows)
        rects = []

        for x in range(cols):
            for y in range(rows):
                rects.append(QRect(width * x, height * y, width, height))

        random.shuffle(rects)
        self.rects = rects
        self.bitmap = QBitmap(scene_rect.size().toSize())
        self.bitmap.fill(Qt.GlobalColor.color0)

    def start(self) -> None:
        self.image_container.setBrush(Qt.GlobalColor.black)
        super().start()
