import logging
import webbrowser
from typing import TYPE_CHECKING

from PySide6.QtCore import QPoint, QProcess, QRectF, QSize, Qt, QTimer
from PySide6.QtWidgets import QApplication, QLabel, QMainWindow, QMenu, QSizePolicy
from showinfm.showinfm import show_in_file_manager

from slida.controller import Controller
from slida.files.dir_scanner import DirScannerThread
from slida.mixins import LogMixin
from slida.qt.floating_toolbar import FloatingToolbar
from slida.qt.image_frame import ImageFrame


if TYPE_CHECKING:
    from PySide6.QtCore import QEvent
    from PySide6.QtGui import QCloseEvent, QContextMenuEvent, QKeyEvent, QMouseEvent, QResizeEvent
    from PySide6.QtWidgets import QLayout


class ApplicationView(QMainWindow, LogMixin):
    __hide_cursor_timer: QTimer
    __controller: Controller
    __dir_scanner_label: QLabel
    __dir_scanner_thread: DirScannerThread

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.__controller = Controller.singleton()

        self.setMouseTracking(True)
        self.setCentralWidget(ImageFrame(self))
        self.setContextMenuPolicy(Qt.ContextMenuPolicy.DefaultContextMenu)

        toolbar = FloatingToolbar(self)
        toolbar.fullscreen_clicked.connect(self.toggle_fullscreen)
        toolbar.exit_clicked.connect(self.close)

        self.__hide_cursor_timer = QTimer(self, singleShot=True, interval=2000)
        self.__hide_cursor_timer.timeout.connect(self.__on_cursor_timeout)

        self.__dir_scanner_label = QLabel(parent=self, alignment=Qt.AlignmentFlag.AlignCenter)
        self.__dir_scanner_label.setStyleSheet("* { background-color: rgba(0, 0, 33, 100) }")
        self.__dir_scanner_label.setSizePolicy(QSizePolicy.Policy.MinimumExpanding, QSizePolicy.Policy.Minimum)

        self.__dir_scanner_thread = DirScannerThread(self)
        self.__dir_scanner_thread.finished.connect(self.__on_dir_scanner_finished)
        if not self.__controller.config.await_scan():
            self.__dir_scanner_thread.batch_ready.connect(self.__on_dir_scanner_batch_ready)
        self.__dir_scanner_thread.current_dir.connect(self.__on_dir_scanner_current_dir_change)
        self.__dir_scanner_thread.start()
        self.log("Started scanning images", level=logging.DEBUG)

    def closeEvent(self, event: QCloseEvent):
        self.__dir_scanner_thread.requestInterruption()
        self.__dir_scanner_thread.wait()

    def contextMenuEvent(self, event: QContextMenuEvent):
        menu = QMenu(self)
        timer_was_active = self.__controller.auto_advance_active
        self.__controller.auto_advance_active = False
        QApplication.setOverrideCursor(Qt.CursorShape.ArrowCursor)
        self.__hide_cursor_timer.stop()

        def on_hide():
            self.__hide_cursor_timer.start()
            if timer_was_active:
                self.__controller.auto_advance_active = True

        menu.addAction("Toggle fullscreen [F11]", self.toggle_fullscreen)
        menu.addAction("Exit", self.close)
        menu.addSeparator()

        path = self.__controller.current_image.path
        menu.addSection(path)
        if "/" not in path:
            path = f"./{path}"
        viewer_action = menu.addAction("Open in default viewer")
        viewer_action.triggered.connect(lambda _, p=path: webbrowser.open(p))
        fm_action = menu.addAction("Show in file manager")
        fm_action.triggered.connect(lambda _, p=path: show_in_file_manager(p))
        self.__add_custom_menu_actions(menu, path)

        menu.aboutToHide.connect(on_hide)
        menu.exec(event.globalPos())

    def keyReleaseEvent(self, event: QKeyEvent):
        combo = event.keyCombination()

        if combo.keyboardModifiers() & Qt.KeyboardModifier.ControlModifier:
            ...
        else:
            if combo.key() == Qt.Key.Key_F11:
                self.toggle_fullscreen()
            elif combo.key() == Qt.Key.Key_Escape and self.isFullScreen():
                self.toggle_fullscreen()
            elif combo.key() == Qt.Key.Key_Left:
                self.__controller.manual_advance(-1)
            elif combo.key() == Qt.Key.Key_Right:
                self.__controller.manual_advance(1)
            elif combo.key() == Qt.Key.Key_Space:
                self.__controller.toggle_auto_advance()

    def layout(self) -> QLayout:
        layout = super().layout()
        assert layout
        return layout

    def leaveEvent(self, event: QEvent) -> None:
        self.__controller.toolbar_focused = False
        super().leaveEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent):
        super().mouseMoveEvent(event)
        self.__controller.show_ui()
        self.__hide_cursor_timer.start()

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() in (Qt.MouseButton.LeftButton, Qt.MouseButton.ForwardButton):
            self.__controller.manual_advance(1)
        elif event.button() in (Qt.MouseButton.MiddleButton, Qt.MouseButton.BackButton):
            self.__controller.manual_advance(-1)

    def resizeEvent(self, event: QResizeEvent):
        self.log(f"resizeEvent, self.size()={self.size()}, layout size={self.layout().geometry()}", level=logging.DEBUG)
        rect = QRectF(QPoint(), self.size())
        self.__controller.scene_rect = rect
        self.__dir_scanner_label.setFixedWidth(rect.toRect().width())
        self.__dir_scanner_label.move(0, int((rect.height() - self.__dir_scanner_label.height()) / 2))
        super().resizeEvent(event)

    def sizeHint(self) -> QSize:
        return QSize(800, 600)

    def toggle_fullscreen(self):
        self.setWindowState(self.windowState() ^ Qt.WindowState.WindowFullScreen)

    def __add_custom_menu_actions(self, menu: QMenu, path: str):
        def add_action(label: str, command: str):
            command, *args = command.split(" ")
            action = menu.addAction(label)
            action.triggered.connect(lambda _, p=path: self.__open_ext(command, *args, p))

        for file_action in self.__controller.config.context_menu_actions():
            if isinstance(file_action, dict):
                label = file_action.get("label")
                command = file_action.get("command")
                if isinstance(label, str) and isinstance(command, str):
                    add_action(label, command)

    def __on_cursor_timeout(self):
        if not self.__controller.try_hide_ui():
            self.__hide_cursor_timer.start()

    def __on_dir_scanner_batch_ready(self):
        image_files = self.__dir_scanner_thread.pop_image_files()
        self.__controller.append_images(*image_files)
        self.__controller.order_images()
        self.__controller.start()
        if not self.__hide_cursor_timer.isActive():
            self.__hide_cursor_timer.start()

    def __on_dir_scanner_current_dir_change(self, value: str):
        self.__dir_scanner_label.setText(f"{value}\n{self.__dir_scanner_thread.images_found} images found")

    def __on_dir_scanner_finished(self):
        self.__dir_scanner_label.hide()
        self.__on_dir_scanner_batch_ready()
        self.__controller.order_images(force=True)
        self.log("Finished scanning images", level=logging.DEBUG)
        if self.__dir_scanner_thread.images_found == 0:
            self.close()

    def __open_ext(self, program: str, *args: str):
        process = QProcess(self)
        process.setProgram(program)
        process.setArguments(args)
        process.startDetached()
