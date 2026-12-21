import inspect
from collections.abc import Callable
from typing import Any, Self


_NOT_SET = object()

type MaybeReactive[T] = Reactive[T] | T
type MaybeReactiveOrGetter[T] = Callable[[], T] | MaybeReactive[T]
type Watcher[T] = Callable[[], Any] | Callable[[T], Any] | Callable[[T, T | _NOT_SET], Any]


# TODO: Does not work with .copy() of the returned reactive
def watch[T](*reactives: Reactive, transform: Callable[[Any, ...], T], immediate: bool = False) -> Reactive[T]:
    def transform_wrapped():
        return transform(*(r() for r in reactives))

    computed_reactive = Reactive(transform_wrapped)

    def watcher():
        computed_reactive.set(transform_wrapped())

    for r in reactives:
        r.watch(watcher)
    if immediate:
        watcher()

    return computed_reactive


def deref[T](value: MaybeReactiveOrGetter[T]) -> T:
    if isinstance(value, Reactive):
        return value()
    if isinstance(value, Callable):
        return value()
    return value


class Reactive[T]:
    default: T | Callable[[], T]
    __value: T | _NOT_SET = _NOT_SET
    __watchers: list[Watcher[T]]

    def __init__(self, default: T | Callable[[], T]):
        self.default = default
        self.__watchers = []

    def __call__(self, value: T | None = None) -> T:
        if value is not None:
            self.set(value)

        if not self.is_set:
            self.__value = self.get_default()
        return self.__value

    def __repr__(self):
        return f"Reactive({self.__value})"

    @property
    def is_set(self):
        return self.__value is not _NOT_SET

    def copy(self, with_value: bool = False) -> Self:
        inst = self.__class__(default=self.default)
        if with_value:
            inst.set(self())
        return inst

    def get_default(self) -> T:
        if isinstance(self.default, Callable):
            return self.default()
        return self.default

    def set(self, value: T):
        old_value = self.__value

        if value != old_value:
            self.__value = value

            for watcher in self.__watchers:
                sig = inspect.signature(watcher)
                if len(sig.parameters) == 0:
                    watcher()
                elif len(sig.parameters) == 1:
                    watcher(value)
                elif len(sig.parameters) == 2:
                    watcher(value, old_value)

    def unwatch(self, watcher: Watcher[T]):
        if watcher in self.__watchers:
            self.__watchers.remove(watcher)

    def watch(self, watcher: Watcher[T]):
        if watcher not in self.__watchers:
            self.__watchers.append(watcher)
