from typing import Generic, TypeVar

from PySide6.QtCore import (
    Property,
    QAbstractAnimation,
    QEasingCurve,
    QObject,
    QPropertyAnimation,
    QRectF,
    Signal,
    Slot,
)
from PySide6.QtGui import QImage, QPainter
from PySide6.QtWidgets import QGraphicsEffect, QGraphicsWidget

from slida.debug import add_live_object, remove_live_object


_ET = TypeVar("_ET", bound=QGraphicsEffect)


class Transition(QObject):
    animation: QAbstractAnimation
    name: str

    easing: QEasingCurve.Type = QEasingCurve.Type.Linear
    end_value: float = 1.0
    is_active: bool = False
    no_borders: bool = False
    parent_z: float | None = None
    property_name: str | None = None
    start_value: float = 0.0
    _progress: float

    started = Signal()
    finished = Signal()

    # parent = ImageScreenWidget, referenced by ImageView.__current_widget or
    # __next_widget
    def __init__(self, name: str, parent: QGraphicsWidget | None, duration: int):
        super().__init__(parent)
        self.name = name
        self._progress = self.start_value

        add_live_object(id(self), self.__class__.__name__)

        # TODO: nödvändig?
        self.setParent(parent)

        self.animation = self.create_animation(duration)

    @Property(float)  # type: ignore
    def progress(self):  # type: ignore
        return self._progress

    @progress.setter
    def progress(self, value: float):
        normalized = self.normalize_progress(value)

        if value != self._progress:
            self._progress = normalized

            if self.parent_z:
                self.parent().setVisible(True)
            self.on_progress(normalized)
            if self.property_name:
                # Set property on ImageScreenWidget
                self.parent().setProperty(self.property_name, normalized)

    def cleanup(self):
        self.animation.stateChanged.disconnect(self.__on_animation_state_changed)

    def create_animation(self, duration: int) -> QAbstractAnimation:
        animation = QPropertyAnimation(parent=self, targetObject=self)
        animation.setDuration(duration)
        animation.setEasingCurve(self.easing)
        animation.setStartValue(self.get_start_value())
        animation.setEndValue(self.get_end_value())
        animation.setPropertyName("progress".encode())
        animation.stateChanged.connect(self.__on_animation_state_changed)

        return animation

    def deleteLater(self):
        super().deleteLater()
        remove_live_object(id(self))

    def get_end_value(self) -> float:
        return self.end_value

    def get_start_value(self) -> float:
        return self.start_value

    def normalize_progress(self, value: float) -> float:
        return value

    def on_animation_finish(self): ...

    def on_animation_group_finish(self):
        self.is_active = False
        self.parent().setZValue(0.0)
        self.cleanup()

    def on_animation_group_start(self):
        self.is_active = True

    def on_animation_start(self): ...

    def on_progress(self, value: float): ...

    def paint(self, painter: QPainter, image: QImage, image_rect: QRectF):
        # painter.drawImage(self.parent().rect(), image)
        # painter.drawImage(QPointF(0, 0), image, self.parent().rect())
        # painter.drawImage(self.parent().rect().topLeft(), image, self.parent().rect())
        painter.drawImage(self.parent().rect().topLeft(), image, image_rect)

    def parent(self) -> QGraphicsWidget:
        parent = super().parent()
        assert isinstance(parent, QGraphicsWidget)

        return parent

    def setParent(self, parent: QObject | None):
        super().setParent(parent)
        if isinstance(parent, QGraphicsWidget):
            if self.property_name:
                parent.setProperty(self.property_name, self.get_start_value())
            if self.parent_z is not None:
                parent.setZValue(self.parent_z)
                parent.setVisible(False)

    @Slot(QAbstractAnimation.State, QAbstractAnimation.State)
    def __on_animation_state_changed(self, new_state: QAbstractAnimation.State, old_state: QAbstractAnimation.State):
        if new_state == QAbstractAnimation.State.Running and old_state != new_state:
            self.started.emit()
            self.on_animation_start()
        elif new_state == QAbstractAnimation.State.Stopped and old_state != new_state:
            try:
                self.finished.emit()
                self.on_animation_finish()
            except RuntimeError:
                pass


class EffectTransition(Transition, Generic[_ET]):
    effect_type: type[_ET]

    def create_effect(self, parent: QGraphicsWidget) -> _ET:
        return self.effect_type(parent)

    def get_effect(self) -> _ET:
        parent = self.parent()
        effect = parent.graphicsEffect()

        if not isinstance(effect, self.effect_type):
            effect = self.create_effect(parent)
            parent.setGraphicsEffect(effect)

        return effect

    def cleanup(self):
        super().cleanup()
        self.get_effect().setEnabled(False)
