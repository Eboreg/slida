import argparse
import importlib.metadata
import sys
from pathlib import Path

import platformdirs
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from slida.config import Config
from slida.qt.application_view import ApplicationView


def main():
    version = importlib.metadata.version("slida")
    config = Config.singleton()

    parser = argparse.ArgumentParser()
    parser.add_argument("--config", "-c", type=str, help="path to config YAML file (will ignore the default ones)")
    parser.add_argument("--version", "-V", action="store_true", help="show version")
    config.add_arguments(parser)
    args = parser.parse_args()

    if args.version:
        print(f"Slida {version}")
        sys.exit(0)

    if args.config:
        config.parse_yaml(args.config)
    else:
        if (p := platformdirs.user_config_path("slida.yaml")).is_file():
            config.parse_yaml(p)
        if (p := Path("slida.yaml")).is_file():
            config.parse_yaml(p)

    config.parse_args(parser)

    if errors := config.validate():
        print("ERROR(S):")
        for arg_name, error in errors:
            print(f"  * {arg_name}: {error}")
        sys.exit(1)

    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(Path(__file__).parent.parent.parent / "slida.png")))
    app.setApplicationName(f"Slida v{version}")
    view = ApplicationView()
    view.show()
    app.exec()


if __name__ == "__main__":
    main()
