import mimetypes
import os
from typing import AnyStr, Iterator, Protocol

from PySide6.QtCore import QMutex, QObject, QThread, Signal

from slida.files.image_file import ImageFile
from slida.v2.config import Config
from slida.v2.mixins import LogMixin


class DirScanner:
    __exclude_paths: set[str]
    __root_paths: list[str]
    __visited_inodes: set[int]
    __recursive: bool
    __hidden: bool
    __symlinks: bool
    __max_size: int

    def scandir(self) -> Iterator[ImageFile]:
        for path in self.__root_paths:
            yield from self.__scandir(entry=os.path.abspath(path), is_root=True)

    def setup(
        self,
        root_paths: str | list[str],
        exclude_paths: list[str] | None = None,
        max_size: int = 0,
        recursive: bool = True,
        hidden: bool = False,
        symlinks: bool = True,
    ):
        self.__recursive = recursive
        self.__hidden = hidden
        self.__symlinks = symlinks
        self.__max_size = max_size
        self.__exclude_paths = set()
        self.__visited_inodes = set()
        self.__root_paths = root_paths if isinstance(root_paths, list) else [root_paths]

        for exclude in exclude_paths or []:
            exclude = os.path.abspath(exclude)
            self.__exclude_paths.add(exclude)
            if self.__is_symlink(exclude):
                self.__exclude_paths.add(os.path.realpath(exclude))

    def __inode(self, entry: os.DirEntry | str):
        if isinstance(entry, os.DirEntry):
            return entry.inode() if not self.__is_symlink(entry) else os.stat(entry.path).st_ino
        return os.stat(entry).st_ino

    def __is_dir(self, entry: os.DirEntry | str):
        return entry.is_dir() if isinstance(entry, os.DirEntry) else os.path.isdir(entry)

    def __is_file(self, entry: os.DirEntry | str):
        return entry.is_file() if isinstance(entry, os.DirEntry) else os.path.isfile(entry)

    def __is_symlink(self, entry: os.DirEntry | str):
        return entry.is_symlink() if isinstance(entry, os.DirEntry) else os.path.islink(entry)

    def __name(self, entry: os.DirEntry | str) -> str:
        return entry.name if isinstance(entry, os.DirEntry) else entry.split("/")[-1]

    def __path(self, entry: os.DirEntry | str) -> str:
        return entry.path if isinstance(entry, os.DirEntry) else entry

    def __realpath(self, entry: os.DirEntry | str):
        return os.path.realpath(entry.path) if isinstance(entry, os.DirEntry) else os.path.realpath(entry)

    def __scandir(self, entry: os.DirEntry | str, is_root: bool = False) -> Iterator[ImageFile]:
        if any(
            ex
            for ex in self.__exclude_paths
            if self.__path(entry).startswith(ex) or (is_root and self.__realpath(entry).startswith(ex))
        ):
            return

        if not is_root:
            if not self.__hidden and self.__name(entry).startswith("."):
                return
            if not self.__symlinks and self.__is_symlink(entry):
                return

        if self.__is_dir(entry):
            if is_root or self.__recursive:
                inode = self.__inode(entry)
                if inode not in self.__visited_inodes:
                    self.__visited_inodes.add(inode)
                    with os.scandir(entry) as dir:
                        for subentry in dir:
                            yield from self.__scandir(entry=subentry)

        elif self.__is_file(entry):
            mimetype = mimetypes.guess_file_type(self.__path(entry))
            if mimetype[0] is not None and mimetype[0].startswith("image/"):
                inode = self.__inode(entry)
                if inode not in self.__visited_inodes:
                    stat = self.__stat(entry)
                    self.__visited_inodes.add(inode)
                    if self.__max_size == 0 or stat.st_size <= self.__max_size:
                        yield ImageFile(path=self.__path(entry), stat=stat)

    def __stat(self, entry: os.DirEntry | str) -> os.stat_result:
        return entry.stat() if isinstance(entry, os.DirEntry) else os.stat(entry)


class DirEntryProto[T: AnyStr](Protocol):
    name: T
    path: T

    def inode(self) -> int: ...
    def is_dir(self) -> bool: ...
    def is_file(self) -> bool: ...
    def is_symlink(self) -> bool: ...
    def stat(self) -> os.stat_result: ...


class FakeDirEntry:
    def __init__(self, path: str):
        self.path = os.path.abspath(path)
        self.name = path.split("/")[-1]

    def inode(self):
        return os.stat(self.path).st_ino

    def is_dir(self):
        return os.path.isdir(self.path)

    def is_file(self):
        return os.path.isfile(self.path)

    def is_symlink(self):
        return os.path.islink(self.path)

    def stat(self):
        return os.stat(self.path)


class DirScannerThread(QThread, LogMixin):
    __exclude_paths: set[str]
    __root_paths: list[str]
    __visited_inodes: set[int]
    __recursive: bool
    __hidden: bool
    __symlinks: bool
    __max_size: int
    __image_files: list[ImageFile]
    __mutex = QMutex()
    __batch_size: int = 100

    batch_ready = Signal()
    current_dir = Signal(str)
    images_found: int = 0
    # current_dir: str | None = None
    # queue = SimpleQueue[ImageFile | None]()

    def __init__(self, parent: QObject | None = None) -> None:
        super().__init__(parent)
        self.__max_size = 0
        self.__exclude_paths = set()
        self.__visited_inodes = set()
        self.__image_files = []

        config = Config.singleton()
        self.__root_paths = config.include_paths()
        self.__recursive = config.recursive()
        self.__hidden = config.hidden()
        self.__symlinks = config.symlinks()

        for exclude in config.exclude_paths():
            exclude = os.path.abspath(exclude)
            self.__exclude_paths.add(exclude)
            if os.path.islink(exclude):
                self.__exclude_paths.add(os.path.realpath(exclude))

    def pop_image_files(self) -> list[ImageFile]:
        self.__mutex.lock()
        value = list(self.__image_files)
        self.__image_files.clear()
        self.__mutex.unlock()
        return value

    def put_image_files(self, value: list[ImageFile]):
        self.__mutex.lock()
        for image_file in value:
            self.__image_files.append(image_file)
            self.images_found += 1
            if len(self.__image_files) == self.__batch_size:
                self.batch_ready.emit()
        self.__mutex.unlock()

    def __inode(self, entry: DirEntryProto):
        if isinstance(entry, os.DirEntry):
            return entry.inode() if not entry.is_symlink() else os.stat(entry.path).st_ino
        return os.stat(entry).st_ino

    def __scan(self, root: DirEntryProto[str]) -> None:
        entries = [root]
        image_files: list[ImageFile] = []
        is_root = True

        while entries:
            if self.isInterruptionRequested():
                return

            entry = entries.pop()

            if self.__should_exclude(entry, is_root=is_root):
                is_root = False
                continue

            if entry.is_dir():
                if is_root or self.__recursive:
                    inode = entry.inode()
                    if inode not in self.__visited_inodes:
                        self.__visited_inodes.add(inode)
                        self.current_dir.emit(entry.path)
                        with os.scandir(entry.path) as dir:
                            entries.extend(dir)

            elif entry.is_file():
                mimetype = mimetypes.guess_file_type(entry.path)
                if mimetype[0] is not None and mimetype[0].startswith("image/"):
                    inode = self.__inode(entry)
                    if inode not in self.__visited_inodes:
                        stat = entry.stat()
                        self.__visited_inodes.add(inode)
                        if self.__max_size == 0 or stat.st_size <= self.__max_size:
                            image_files.append(ImageFile(path=entry.path, stat=stat))

            if len(image_files) >= self.__batch_size:
                self.put_image_files(image_files)
                image_files = []

            is_root = False

        if image_files:
            self.put_image_files(image_files)

    def __should_exclude(self, entry: DirEntryProto[str], is_root: bool = False) -> bool:
        if not is_root:
            if not self.__hidden and entry.name.startswith("."):
                return True
            if not self.__symlinks and entry.is_symlink():
                return True

        for ex in self.__exclude_paths:
            if is_root:
                if os.path.realpath(entry.path).startswith(ex):
                    return True
            else:
                if entry.path.startswith(ex):
                    return True

        return False

    def run(self) -> None:
        for path in self.__root_paths:
            self.__scan(FakeDirEntry(path))
