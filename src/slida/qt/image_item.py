import logging
from typing import TYPE_CHECKING, Literal

from PySide6.QtCore import QAbstractAnimation, Qt
from PySide6.QtWidgets import QGraphicsPixmapItem

from slida.controller import Controller
from slida.debug import add_live_object, remove_live_object
from slida.mixins import LogMixin
from slida.qt.animation import NoAnimation, PanAnimation, ZoomAnimation
from slida.qt.timeline import TimeLine
from slida.qt.utils import get_ratio, nice_easing_curve


if TYPE_CHECKING:
    from PySide6.QtCore import QPointF, QRectF, QSizeF

    from slida.files.image_file import ImageFile
    from slida.qt.animation import BaseAnimation
    from slida.qt.image_container import ImageContainer


class ImageItem(QGraphicsPixmapItem, LogMixin):
    image_file: ImageFile
    timeline: TimeLine | None = None

    __animation: BaseAnimation | None = None
    __controller: Controller

    __current_pos: QPointF | None = None
    __current_scale: float | None = None

    def __init__(self, image_file: ImageFile, parent: ImageContainer | None = None):
        # First we must set some variables:
        self.image_file = image_file
        self.__controller = Controller.singleton()
        # Adding transition_duration ms for the finishing fade-out:
        self.timeline = TimeLine(
            duration=self.__controller.config.interval_with_transition,
            loopCount=1,
            easingCurve=nice_easing_curve(),
            updateInterval=40,
        )

        super().__init__(parent=parent)

        if self.__controller.config.smooth_transformation():
            self.setTransformationMode(Qt.TransformationMode.SmoothTransformation)
        else:
            self.setTransformationMode(Qt.TransformationMode.FastTransformation)
        self.setShapeMode(QGraphicsPixmapItem.ShapeMode.BoundingRectShape)

        # Then we can connect some signals:
        self.timeline.valueChanged.connect(self.__on_timeline_value_changed)
        self.__controller.advance_animation.stateChanged.connect(self.__on_advance_animation_state_changed)
        self.__controller.scene_rect_changed.connect(self.__on_scene_rect_changed)

        # And initialize some stuff:
        self.__on_scene_rect_changed(self.__controller.scene_rect)
        self.__on_advance_animation_state_changed(self.__controller.advance_animation.state())
        add_live_object(self)

    def deleteLater(self):
        self.setZValue(0)

        if self.timeline:
            if self.timeline.is_valid and not self.timeline.is_stopped:
                self.timeline.stop()
            self.timeline.deleteLater()
            self.timeline = None

        self.__controller.scene_rect_changed.disconnect(self.__on_scene_rect_changed)
        self.__controller.advance_animation.stateChanged.disconnect(self.__on_advance_animation_state_changed)
        self.image_file.deleteLater()
        remove_live_object(self)

    def __get_animation_style(self, scene_rect: QRectF, image_size: QSizeF) -> Literal["pan", "zoom", "none"]:
        animation_style = self.__controller.config.animation()

        if animation_style == "variable":
            if abs(get_ratio(image_size) - get_ratio(scene_rect)) >= 2 / 3:
                return "pan"
            return "zoom"

        return animation_style

    def __on_advance_animation_state_changed(self, new_state: QAbstractAnimation.State):
        if self.timeline and self.timeline.is_valid:
            if new_state == QAbstractAnimation.State.Paused and self.timeline.is_running:
                self.timeline.setPaused(True)
            elif new_state == QAbstractAnimation.State.Running:
                self.timeline.setCurrentTime(self.__controller.advance_animation.currentLoopTime())
                self.timeline.start_or_resume()

    def __on_scene_rect_changed(self, rect: QRectF):
        if not rect.isEmpty():
            animation = self.__update_animation(
                scene_rect=rect,
                image_size=self.image_file.size.toSizeF(),
                reverse=self.__controller.reverse_motion,
            )
            self.log(str(animation), level=logging.DEBUG)
            pixmap = self.image_file.get_pixmap(animation.pixmap_size)
            pixmap.setDevicePixelRatio(animation.pixmap_device_pixel_ratio)
            self.setPixmap(pixmap)

        if self.timeline:
            self.__on_timeline_value_changed(self.timeline.currentValue())

    def __on_timeline_value_changed(self, value: float):
        if animation := self.__animation:
            pos = animation.pos(value)
            scale = animation.scale(value)

            if pos != self.__current_pos:
                self.setPos(pos)
                self.__current_pos = pos
            if scale != self.__current_scale:
                self.setScale(scale)
                self.__current_scale = scale

    def __update_animation(self, scene_rect: QRectF, image_size: QSizeF, reverse: bool) -> BaseAnimation:
        match self.__get_animation_style(scene_rect, image_size):
            case "pan":
                Animation = PanAnimation
            case "zoom":
                Animation = ZoomAnimation
            case "none":
                Animation = NoAnimation

        animation = self.__animation

        if (
            animation is None
            or type(animation) is not Animation
            or animation.scene_rect != scene_rect
            or animation.image_size != image_size
            or animation.reverse != reverse
        ):
            animation = Animation(scene_rect=scene_rect, image_size=image_size, reverse=reverse)
            if self.timeline:
                self.timeline.setEasingCurve(animation.easing_curve)

        self.__animation = animation
        return animation
