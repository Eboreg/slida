import dataclasses
from collections.abc import Callable
from functools import cached_property
from typing import TYPE_CHECKING

from PySide6.QtCore import QEasingCurve, QPointF, QRectF, Qt

from slida.v2.controller import Controller
from slida.v2.qt.utils import get_ratio, nice_easing_curve


if TYPE_CHECKING:
    from collections.abc import Iterator

    from PySide6.QtCore import QSize, QSizeF


@dataclasses.dataclass
class BaseAnimation:
    image_size: QSizeF  # It's actually just the ratio that matters
    scene_rect: QRectF

    reverse: bool = False

    fill_size: QSizeF = dataclasses.field(init=False)
    fit_rect: QRectF = dataclasses.field(init=False)
    fit_scale: float = dataclasses.field(init=False)  # fit_rect size relative to fill_size
    max_scale: float = dataclasses.field(init=False)
    horizontal: bool = dataclasses.field(init=False)

    def __post_init__(self):
        fit_size = self.image_size.scaled(self.scene_rect.size(), Qt.AspectRatioMode.KeepAspectRatio)
        self.fit_rect = QRectF(QPointF(), fit_size)
        self.fit_rect.moveCenter(self.scene_rect.center())
        self.fill_size = self.image_size.scaled(self.scene_rect.size(), Qt.AspectRatioMode.KeepAspectRatioByExpanding)
        if fill_width := self.fill_size.width():
            self.fit_scale = fit_size.width() / fill_width
        else:
            self.fit_scale = 1
        self.horizontal = get_ratio(self.image_size) > get_ratio(self.scene_rect)
        self.max_scale = 1

    def __str__(self) -> str:
        rows = self._str_rows()
        return f"{self.__class__.__name__}(\n" + "\n".join(f"    {row}," for row in sorted(rows)) + "\n)"

    def _str_rows(self) -> Iterator[str]:
        for attr in dir(self):
            if attr.startswith("_"):
                continue
            value = getattr(self, attr)
            if not isinstance(value, Callable):
                yield f"{attr}={value}"

    @property
    def easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return nice_easing_curve()

    @cached_property
    def end_pos(self) -> QPointF:
        return self._end_pos() if not self.reverse else self._start_pos()

    @cached_property
    def end_scale(self) -> float:
        return self._end_scale() if not self.reverse else self._start_scale()

    @property
    def pixmap_device_pixel_ratio(self) -> float:
        return max(self.max_scale, 1)

    @cached_property
    def pixmap_size(self) -> QSize:
        return self.fill_size.toSize()

    @cached_property
    def start_pos(self) -> QPointF:
        return self._start_pos() if not self.reverse else self._end_pos()

    @cached_property
    def start_scale(self) -> float:
        return self._start_scale() if not self.reverse else self._end_scale()

    def pos(self, progress: float) -> QPointF:
        start_pos = self.start_pos
        delta = self.end_pos - start_pos
        return start_pos + (delta * progress)

    def scale(self, progress: float) -> float:
        start_scale = self.start_scale
        delta = self.end_scale - start_scale
        return start_scale + (delta * progress)

    def _end_pos(self) -> QPointF:
        return QPointF()

    def _end_scale(self) -> float:
        return 1

    def _start_pos(self) -> QPointF:
        return QPointF()

    def _start_scale(self) -> float:
        return 1


@dataclasses.dataclass
class ZoomAnimation(BaseAnimation):
    max_rect: QRectF = dataclasses.field(init=False)

    def __post_init__(self):
        super().__post_init__()
        controller = Controller.singleton()
        max_scale = self.max_scale = (controller.config.max_zoom() - 1) + self.fit_scale
        max_rect = self.max_rect = QRectF(QPointF(), self.fill_size * max_scale)
        max_rect.moveCenter(self.scene_rect.center())

    @property
    def easing_curve(self) -> QEasingCurve | QEasingCurve.Type:
        return QEasingCurve.Type.OutQuad if self.reverse else QEasingCurve.Type.InQuad

    @cached_property
    def pixmap_size(self) -> QSize:
        if self.max_scale > 1:
            return self.max_rect.size().toSize()
        return self.fill_size.toSize()

    def _end_pos(self) -> QPointF:
        return self.max_rect.topLeft()

    def _end_scale(self) -> float:
        return self.max_scale

    def _start_pos(self) -> QPointF:
        return self.fit_rect.topLeft()

    def _start_scale(self) -> float:
        return self.fit_scale


@dataclasses.dataclass
class PanAnimation(BaseAnimation):
    max_rect: QRectF = dataclasses.field(init=False)

    def __post_init__(self):
        super().__post_init__()
        max_scale = self.max_scale = min(1, self.fit_scale + 0.3)
        self.max_rect = QRectF(QPointF(), self.fill_size * max_scale)
        self.max_rect.moveCenter(self.scene_rect.center())

    def _end_pos(self) -> QPointF:
        if self.horizontal:
            return QPointF(-self.max_rect.width() + self.scene_rect.width(), self.max_rect.top())
        return QPointF(self.max_rect.left(), -self.max_rect.height() + self.scene_rect.height())

    def _end_scale(self) -> float:
        return self.max_scale

    def _start_pos(self) -> QPointF:
        if self.horizontal:
            return QPointF(0, self.max_rect.top())
        return QPointF(self.max_rect.left(), 0)

    def _start_scale(self) -> float:
        return self.max_scale
