import logging
from typing import TYPE_CHECKING

import shiboken6
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QGraphicsScene, QGraphicsView, QSizePolicy

from slida.v2.controller import Controller
from slida.v2.debug import add_live_object, remove_live_object
from slida.v2.mixins import LogMixin
from slida.v2.qt.image_container import ImageContainer
from slida.v2.qt.transitions.pair import BaseTransitionPair, get_random_transition_pair_class


if TYPE_CHECKING:
    from PySide6.QtCore import QRectF
    from PySide6.QtGui import QMouseEvent

    from slida.v2.files.image_file import ImageFile


class ImageFrame(QGraphicsView, LogMixin):
    __image_container: ImageContainer | None = None
    __previous_image_container: ImageContainer | None = None
    __controller: Controller
    __transition_pair: BaseTransitionPair | None = None

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setFrameStyle(QFrame.Shape.NoFrame)
        self.setScene(QGraphicsScene(self))
        self.scene().setBackgroundBrush(Qt.GlobalColor.black)
        self.setMouseTracking(True)
        self.__controller = Controller.singleton()
        self.__controller.current_image_changed.connect(self.__on_current_image_changed)
        self.__controller.scene_rect_changed.connect(self.__on_scene_rect_changed)
        # self.__on_current_image_changed(self.__controller.current_image, caller="__init__")
        self.setSizePolicy(QSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Maximum))
        self.log(f"__init__, self.size={self.size()}", level=logging.DEBUG)
        add_live_object(self)
        self.destroyed.connect(self.__on_destroyed)

    def mouseMoveEvent(self, event: QMouseEvent):
        event.ignore()

    def __get_transition_pair_class(self) -> type[BaseTransitionPair] | None:
        if names := self.__controller.config.transitions():
            return get_random_transition_pair_class(names)
        return None

    def __on_destroyed(self):
        remove_live_object(self)
        self.__controller.current_image_changed.disconnect(self.__on_current_image_changed)
        self.__controller.scene_rect_changed.disconnect(self.__on_scene_rect_changed)

    def __on_scene_rect_changed(self, rect: QRectF):
        self.log(f"__on_scene_rect_changed, rect={rect}, self.size={self.size()}", level=logging.DEBUG)
        self.resize(rect.size().toSize())
        self.scene().setSceneRect(rect)

    def __on_current_image_changed(self, image: ImageFile, previous_image_idx: int):
        if self.__previous_image_container:
            self.__previous_image_container.deleteLater()
            self.scene().removeItem(self.__previous_image_container)
            shiboken6.delete(self.__previous_image_container)
        if self.__transition_pair:
            self.__transition_pair.deleteLater()

        self.__previous_image_container = self.__image_container
        self.__image_container = ImageContainer(
            image_file=image,
            loop_index=self.__controller.current_image_idx,
        )

        if transition_pair_class := self.__get_transition_pair_class():
            self.__transition_pair = transition_pair_class(
                self.__image_container,
                self.__previous_image_container,
                backwards=self.__controller.current_image_idx < previous_image_idx,
                parent=self,
            )
            self.__transition_pair.start()

        self.log(
            f"__on_current_image_changed: {image.path}, new image_container {id(self.__image_container)}, "
            f"size {image.size}, transition_pair={self.__transition_pair}",
            level=logging.DEBUG,
        )
        self.scene().addItem(self.__image_container)
