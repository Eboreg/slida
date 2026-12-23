import inspect
from collections.abc import Callable
from typing import Any, Self, cast


_NOT_SET_TYPE = type("sentinel", (object,), {"__str__": lambda _: "_NOT_SET"})
_NOT_SET = _NOT_SET_TYPE()

type MaybeReactive[T] = Reactive[T] | T
type MaybeReactiveOrGetter[T] = Callable[[], T] | MaybeReactive[T]
type Watcher[T] = Callable[[], Any] | Callable[[T], Any] | Callable[[T, T | _NOT_SET_TYPE], Any]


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
    _value: T | _NOT_SET_TYPE = _NOT_SET
    _watchers: list[Watcher[T]]

    def __init__(self, default: T | Callable[[], T]):
        self.default = default
        self._watchers = []

    def __call__(self, value: T | None = None, **kwargs) -> T:
        if value is not None:
            self.set(value, **kwargs)
        if not self.is_set:
            return self.get_default()
        return cast(T, self._value)

    def __repr__(self):
        return f"Reactive({self._value})"

    @property
    def is_set(self):
        return self._value is not _NOT_SET

    def copy(self, with_value: bool = False) -> Self:
        inst = self.__class__(default=self.default)
        if with_value and self.is_set:
            inst.set(self())
        return inst

    def get_default(self) -> T:
        if isinstance(self.default, Callable):
            return self.default()
        return self.default

    def set(self, value: T, **kwargs):
        old_value = self._value

        if value != old_value:
            self._value = value

            for watcher in self._watchers:
                sig = inspect.signature(watcher)
                if len(sig.parameters) == 0:
                    cast(Callable[[], Any], watcher)()
                elif len(sig.parameters) == 1:
                    cast(Callable[[T], Any], watcher)(value)
                elif len(sig.parameters) == 2:
                    cast(Callable[[T, T | _NOT_SET_TYPE], Any], watcher)(value, old_value)

    def unwatch(self, watcher: Watcher[T]):
        if watcher in self._watchers:
            self._watchers.remove(watcher)

    def watch(self, watcher: Watcher[T]):
        if watcher not in self._watchers:
            self._watchers.append(watcher)
