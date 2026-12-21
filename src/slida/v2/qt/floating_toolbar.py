from collections.abc import Callable
from typing import TYPE_CHECKING

import qtawesome
from PySide6.QtCore import QMargins, QSize, Qt, Signal
from PySide6.QtWidgets import QGraphicsOpacityEffect, QHBoxLayout, QPushButton, QWidget

from slida.v2.controller import Controller
from slida.v2.mixins import LogMixin
from slida.v2.qt.variant_animation import VariantAnimation


if TYPE_CHECKING:
    from PySide6.QtCore import QEvent, QRectF
    from PySide6.QtGui import QEnterEvent
    from PySide6.QtWidgets import QLayout


class FloatingToolbar(QWidget, LogMixin):
    exit_clicked = Signal(bool)
    fullscreen_clicked = Signal(bool)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__controller = Controller.singleton()

        self.__fade_effect = QGraphicsOpacityEffect(self, opacity=1.0)
        self.__fade_anim = VariantAnimation(self, startValue=0.0, endValue=1.0, duration=150)
        self.__fade_anim.valueChanged.connect(lambda v: self.__fade_effect.setOpacity(v))
        self.setGraphicsEffect(self.__fade_effect)

        self.setStyleSheet("QPushButton { background-color: rgba(0, 0, 33, 100); padding: 10px }")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(QMargins())
        layout.setAlignment(Qt.AlignmentFlag.AlignHCenter)
        self.setLayout(layout)

        self.add_button("fa6s.backward-step", lambda: self.__controller.manual_advance(-1))
        self.__play_pause_button = self.add_button("fa6s.pause", self.__controller.toggle_auto_advance)
        self.add_button("fa6s.forward-step", lambda: self.__controller.manual_advance(1))
        self.add_button("fa6s.expand", lambda: self.fullscreen_clicked.emit(True))
        self.add_button("fa6s.xmark", lambda: self.exit_clicked.emit(True))

        self.__controller.show_ui_request.connect(self.on_show_ui_request)
        self.__controller.auto_advance_changed.connect(self.on_auto_advance_changed)
        self.__controller.scene_rect_changed.connect(self.on_scene_rect_changed)
        self.on_auto_advance_changed(self.__controller.auto_advance_active)

        self.adjustSize()

    def add_button(self, icon_name: str, clicked: Callable | None = None) -> QPushButton:
        icon = qtawesome.icon(icon_name)
        button = QPushButton(self)
        button.setIcon(icon)
        button.setIconSize(QSize(30, 30))
        self.layout().addWidget(button)
        if clicked is not None:
            button.clicked.connect(clicked)
        return button

    def enterEvent(self, event: QEnterEvent):
        self.__controller.toolbar_focused = True
        super().enterEvent(event)

    def layout(self) -> QLayout:
        layout = super().layout()
        assert layout
        return layout

    def leaveEvent(self, event: QEvent):
        self.__controller.toolbar_focused = False
        super().leaveEvent(event)

    def on_auto_advance_changed(self, value: bool):
        self.__play_pause_button.setIcon(qtawesome.icon("fa6s.pause" if value else "fa6s.play"))

    def on_scene_rect_changed(self, rect: QRectF):
        self.setFixedWidth(rect.toRect().width())
        self.move(0, rect.toRect().height() - self.height())

    def on_show_ui_request(self, show: bool):
        if not show and not self.underMouse():
            self.hide()
        elif show:
            self.show()

    def hide(self):
        if not self.isHidden():
            if not self.__fade_anim.is_running or self.__fade_anim.endValue() != 0.0:
                self.__fade_anim.stop()
                self.__fade_anim.setStartValue(1.0)
                self.__fade_anim.setEndValue(0.0)
                self.__fade_anim.start()
                self.__fade_anim.finished.connect(lambda: QWidget.hide(self), Qt.ConnectionType.SingleShotConnection)

    def show(self):
        if self.isHidden():
            if not self.__fade_anim.is_running or self.__fade_anim.endValue() != 1.0:
                self.__fade_anim.stop()
                self.__fade_anim.setStartValue(0.0)
                self.__fade_anim.setEndValue(1.0)
                self.__fade_anim.start()
            super().show()
