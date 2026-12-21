import argparse
import importlib.metadata
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from slida.v2.config import Config
from slida.v2.qt.application_view import ApplicationView


def main():
    parser = argparse.ArgumentParser()

    config = Config.singleton()
    config.add_arguments(parser)
    config.parse_args(parser)

    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(Path(__file__).parent.parent.parent / "slida.png")))
    version = importlib.metadata.version("slida")
    app.setApplicationName(f"Slida v{version}")
    view = ApplicationView()
    view.show()
    app.exec()


if __name__ == "__main__":
    main()
