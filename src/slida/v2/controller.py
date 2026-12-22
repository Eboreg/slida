import logging
import random
from typing import TYPE_CHECKING, Self

from PySide6.QtCore import QObject, QRectF, Qt, Signal
from PySide6.QtGui import QPixmapCache
from PySide6.QtWidgets import QApplication

from slida.v2.debug import print_live_objects
from slida.v2.files.image_file import ImageFile
from slida.v2.mixins import LogMixin
from slida.v2.qt.utils import get_ratio, nice_easing_curve
from slida.v2.qt.variant_animation import VariantAnimation


if TYPE_CHECKING:
    from slida.v2.config import Config


class NoImageFoundError(Exception): ...


class Controller(QObject, LogMixin):
    __auto_advance_active: bool = True
    __current_image_idx: int = -1
    __current_image_offset: int = 0
    __current_image: ImageFile
    __images: list[ImageFile]
    __last_ordered_count: int = 0
    __reverse_motion: bool = False
    __scene_ratio: float = 0.0
    __scene_rect: QRectF = QRectF()
    __started: bool = False

    advance_animation: VariantAnimation
    config: Config
    instance: Self | None = None
    toolbar_focused: bool = False

    auto_advance_changed = Signal(bool)
    current_image_changed = Signal(ImageFile, int)
    scene_rect_changed = Signal(QRectF)
    show_ui_request = Signal(bool)

    @property
    def auto_advance_active(self) -> bool:
        return self.__auto_advance_active

    @auto_advance_active.setter
    def auto_advance_active(self, value: bool):
        if value != self.__auto_advance_active:
            if value:
                self.advance_animation.start()
            else:
                self.advance_animation.pause()
            self.__auto_advance_active = value
            self.auto_advance_changed.emit(value)

    @property
    def current_image(self) -> ImageFile:
        return self.__current_image

    @property
    def current_image_idx(self) -> int:
        return self.__current_image_idx

    @property
    def reverse_motion(self) -> bool:
        return self.__reverse_motion

    @property
    def scene_rect(self) -> QRectF:
        return self.__scene_rect

    @scene_rect.setter
    def scene_rect(self, value: QRectF):
        old_value = self.__scene_rect
        if value.width() != old_value.width() or value.height() != old_value.height():
            self.__scene_rect = value
            self.__scene_ratio = get_ratio(value)
            self.scene_rect_changed.emit(value)

    def __init__(self, *args, **kwargs):
        from slida.v2.config import Config

        super().__init__(*args, **kwargs)
        self.__images = []
        self.config = Config.singleton()
        self.advance_animation = VariantAnimation(
            self,
            startValue=0.0,
            endValue=1.0,
            easingCurve=nice_easing_curve(),
            duration=self.config.interval,
        )
        self.advance_animation.setLoopCount(-1)
        self.advance_animation.currentLoopChanged.connect(self.__advance)
        QPixmapCache.setCacheLimit(30_000)

    def append_images(self, *value: ImageFile):
        self.__images.extend(value)

    def manual_advance(self, steps: int):
        # TODO: hur avancera manuellt då animationen är pausad?
        start_loop = self.advance_animation.currentLoop() + steps
        start_time = self.config.interval() * start_loop
        self.advance_animation.setCurrentTime(start_time)

    def show_ui(self):
        QApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
        self.show_ui_request.emit(True)

    def order_images(self, force: bool = False):
        if force or len(self.__images) / 2 >= self.__last_ordered_count:
            order = self.config.order()
            reverse = self.config.reverse()
            idx = self.__current_image_idx
            images = self.__images[idx + 1 :]
            self.log(f"ordering {len(images)} images by: {order}", level=logging.DEBUG)

            match order:
                case "created":
                    images = sorted(images, key=lambda i: i.stat.st_ctime, reverse=reverse)
                case "modified":
                    images = sorted(images, key=lambda i: i.stat.st_mtime, reverse=reverse)
                case "name":
                    images = sorted(images, key=lambda i: i.path.lower(), reverse=reverse)
                case "random":
                    random.shuffle(images)
                case "size":
                    images = sorted(images, key=lambda i: i.stat.st_size, reverse=reverse)

            self.__images[idx + 1 :] = images
            self.__last_ordered_count = len(self.__images)

    def start(self):
        if self.__started:
            return

        self.__started = True
        self.log(
            f"using paths: {self.config.include()}, excluding paths: {self.config.exclude()}",
            level=logging.DEBUG,
        )
        self.log(f"aspect_ratio_style: {self.config.aspect_ratio_style()}", level=logging.DEBUG)

        if len(self.__images) == 0:
            self.log("No images found.", level=logging.WARNING)
        else:
            self.__advance(0)
            self.advance_animation.start()

    def toggle_auto_advance(self):
        self.auto_advance_active = not self.auto_advance_active

    def try_hide_ui(self):
        if self.toolbar_focused:
            return False
        QApplication.setOverrideCursor(Qt.CursorShape.BlankCursor)
        self.show_ui_request.emit(False)
        return True

    @classmethod
    def singleton(cls):
        if cls.instance is None:
            cls.instance = cls()
        return cls.instance

    def __advance(self, current_loop: int):
        previous_image_idx = self.__current_image_idx
        backwards = (current_loop + self.__current_image_offset) < previous_image_idx

        if current_loop % 10 == 0 and self.config.log_level_int <= logging.DEBUG:
            print_live_objects()

        try:
            self.__current_image, self.__current_image_idx, self.__current_image_offset = self.__get_next_image(
                current_loop,
                self.__current_image_offset,
                backwards,
            )
        except NoImageFoundError:
            self.log("NoImageFoundError", level=logging.WARNING)
        else:
            if self.config.alternating():
                self.__reverse_motion = not self.__reverse_motion
            self.current_image_changed.emit(self.__current_image, previous_image_idx)

    def __get_next_image(self, loop: int, offset: int, backwards: bool) -> tuple[ImageFile, int, int]:
        satisfied = False
        aspect_ratio_style = self.config.aspect_ratio_style()

        while self.__images and not satisfied:
            image_idx = (loop + offset) % len(self.__images)

            if image_idx == self.__current_image_idx:
                # Have we looped all the way around without finding any
                # suitable image?
                raise NoImageFoundError

            image = self.__images[image_idx]

            try:
                image.validate()
            except AssertionError as e:
                self.log(f"Validation error for {image.path}: {e}", level=logging.ERROR)
            else:
                image_ratio = get_ratio(image.size)
                if aspect_ratio_style == "portrait":
                    satisfied = image_ratio <= 1
                elif aspect_ratio_style == "landscape":
                    satisfied = image_ratio >= 1
                elif aspect_ratio_style == "respect_frame":
                    if self.__scene_ratio and image_ratio:
                        ratio_quota = image_ratio / self.__scene_ratio
                        if ratio_quota > 1:
                            ratio_quota = 1 / ratio_quota
                        satisfied = ratio_quota > 0.75
                    else:
                        satisfied = True
                else:
                    satisfied = True

                if satisfied:
                    return image, image_idx, offset

            if backwards:
                offset -= 1
            else:
                offset += 1

        raise NoImageFoundError
