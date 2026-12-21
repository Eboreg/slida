import argparse
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from slida import __version__
from slida.config import CombinedConfig, Config
from slida.qt.application_view import ApplicationView
from slida.transitions import TRANSITION_PAIRS


def main():
    transition_names = sorted(p.name for p in TRANSITION_PAIRS)
    parser = argparse.ArgumentParser(epilog=f"Available transitions: {', '.join(transition_names)}")

    try:
        Config.set_current(CombinedConfig.read())
    except Exception as e:
        parser.error(str(e))

    parser.add_argument("path", default="", nargs="*")
    parser.add_argument("--exclude", nargs="*", help="Files or directories to explicitly exclude from the slideshow")
    parser.add_argument("--list-transitions", action="store_true", help="List available transitions and exit")
    parser.add_argument("--print-config", action="store_true", help="Also print debug info about the current config")
    parser.add_argument("--version", "-V", action="store_true", help="Display version and quit")
    parser.add_argument("--pan", action="store_true")

    Config.current().extend_argument_parser(parser)
    args = parser.parse_args()
    custom_dirs = [d for d in [Path(p) for p in args.path] if d.is_dir()]

    if args.list_transitions:
        print("Available transitions:")
        for name in transition_names:
            print(f"  {name}")
        sys.exit()

    try:
        Config.set_current(CombinedConfig.read(args, custom_dirs))
        Config.current().check()
    except Exception as e:
        parser.error(str(e))

    if args.print_config:
        print(Config.current())
        sys.exit()

    if args.version:
        print("Slida v" + __version__)
        sys.exit()

    if not args.path:
        print("You need to set a path.", file=sys.stderr)
        sys.exit(1)

    app = QApplication([])
    app.setWindowIcon(QIcon(str(Path(__file__).parent / "slida.png")))
    app.setApplicationName("Slida v" + __version__)
    app.setQuitOnLastWindowClosed(True)

    slida = ApplicationView(args.path, exclude_paths=args.exclude, pan=args.pan)
    slida.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
