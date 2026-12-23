import random
from typing import TYPE_CHECKING, ClassVar

from PySide6.QtCore import QObject

from slida.v2.debug import add_live_object, remove_live_object
from slida.v2.mixins import LogMixin
from slida.v2.qt.transitions import (
    BaseTransition,
    BlindsTransition,
    BlurTransition,
    ClockfaceTransition,
    DiagonalBarTransition,
    DiagonalDoorTransition,
    FadeTransition,
    FlashTransition,
    HideTransition,
    HorizontalBarTransition,
    HorizontalDoorTransition,
    HorizontalFlipTransition,
    HorizontalSlideTransition,
    HorizontalWaterfallTransition,
    NoopTransition,
    PlodeTransition,
    RadialTransition,
    RandomSquaresTransition,
    SizeTransition,
    SpinTransition,
    VerticalBarTransition,
    VerticalDoorTransition,
    VerticalFlipTransition,
    VerticalSlideTransition,
    VerticalWaterfallTransition,
)


if TYPE_CHECKING:
    from slida.v2.config import Config
    from slida.v2.qt.image_container import ImageContainer


class BaseTransitionPair(LogMixin, QObject):
    config: Config
    name: ClassVar[str]
    transition_in_class: ClassVar[type[BaseTransition]]
    transition_out_class: ClassVar[type[BaseTransition]]

    backwards: bool = False
    image_container_in: ImageContainer
    image_container_out: ImageContainer | None
    transition_in: BaseTransition
    transition_out: BaseTransition | None

    def __init__(
        self,
        image_container_in: ImageContainer,
        image_container_out: ImageContainer | None = None,
        backwards: bool = False,
        parent: QObject | None = None,
    ):
        from slida.v2.config import Config

        super().__init__(parent=parent)

        self.config = Config.singleton()
        self.image_container_in = image_container_in
        self.image_container_out = image_container_out
        duration = self.get_duration()
        self.backwards = backwards
        user_settings = self.config.transition_settings().get(self.name, {})

        self.transition_in = self.transition_in_class(
            image_container=image_container_in,
            duration=duration,
            backwards=self.backwards,
        )
        self.transition_in.set_user_settings(user_settings)
        self.transition_in.finished.connect(self.on_transition_in_finish)

        if image_container_out:
            self.transition_out = self.transition_out_class(
                image_container=image_container_out,
                duration=duration,
                backwards=self.backwards,
                role="out",
            )
            self.transition_out.set_user_settings(user_settings)
            self.transition_out.finished.connect(self.on_transition_out_finish)
        else:
            self.transition_out = None

        self.config.transition_settings.watch(self.on_user_settings_changed)
        add_live_object(self)

    def __str__(self) -> str:
        return (
            f"{self.__class__.__name__}(\n"
            f"    transition_in={self.transition_in},\n"
            f"    transition_out={self.transition_out}\n"
            ")"
        )

    def deleteLater(self) -> None:
        self.config.transition_settings.unwatch(self.on_user_settings_changed)

        if self.transition_in.is_valid:
            if not self.transition_in.is_stopped:
                self.transition_in.stop()
            self.transition_in.deleteLater()

        if self.transition_out and self.transition_out.is_valid:
            if not self.transition_out.is_stopped:
                self.transition_out.stop()
            self.transition_out.deleteLater()

        remove_live_object(self)
        super().deleteLater()

    def get_duration(self) -> int:
        return self.config.transition_duration()

    def on_user_settings_changed(self, value: dict):
        user_settings = value.get(self.name, {})
        self.transition_in.set_user_settings(user_settings)
        if self.transition_out:
            self.transition_out.set_user_settings(user_settings)

    def on_transition_in_finish(self):
        if self.transition_in.is_valid:
            self.transition_in.finished.disconnect(self.on_transition_in_finish)

    def on_transition_out_finish(self):
        if self.transition_out and self.transition_out.is_valid:
            self.transition_out.finished.disconnect(self.on_transition_out_finish)
        if self.image_container_out:
            if self.image_container_out.image_item.timeline:
                self.image_container_out.image_item.timeline.stop()
            self.image_container_out.setVisible(False)

    def set_backwards(self, value: bool):
        self.backwards = value
        self.transition_in.backwards = value
        if self.transition_out:
            self.transition_out.backwards = value

    def start(self):
        if self.image_container_out:
            self.image_container_out.setZValue(0)


class ParallelTransitionPair(BaseTransitionPair):
    def start(self):
        super().start()
        self.transition_in.start()
        if self.transition_out:
            self.transition_out.start()


class SequentialTransitionPair(BaseTransitionPair):
    def get_duration(self) -> int:
        return super().get_duration() // 2

    def on_transition_out_finish(self):
        self.transition_in.start()
        super().on_transition_out_finish()

    def start(self):
        super().start()
        if self.transition_out:
            self.transition_out.start()
        else:
            self.transition_in.start()


def construct_pair(
    base: type[BaseTransitionPair],
    name: str,
    ttype_in: type[BaseTransition],
    ttype_out: type[BaseTransition],
) -> type[BaseTransitionPair]:
    return type(
        ttype_in.__name__ + "Pair",
        (base,),
        {"name": name, "transition_in_class": ttype_in, "transition_out_class": ttype_out},
    )


def construct_parallel_pair(name: str, ttype_in: type[BaseTransition], ttype_out: type[BaseTransition] | None = None):
    return construct_pair(ParallelTransitionPair, name, ttype_in, ttype_out or ttype_in)


def construct_sequential_pair(name: str, ttype: type[BaseTransition]):
    return construct_pair(SequentialTransitionPair, name, ttype, ttype)


TRANSITION_PAIR_CLASSES: set[type[BaseTransitionPair]] = set()

for args in [
    ("fade", FadeTransition),
    ("blur", BlurTransition),
    ("hslide", HorizontalSlideTransition),
    ("vslide", VerticalSlideTransition),
    ("blinds", BlindsTransition, NoopTransition),
    ("clockface", ClockfaceTransition, NoopTransition),
    ("radial", RadialTransition, NoopTransition),
    ("flash", FlashTransition, HideTransition),
    ("squares", RandomSquaresTransition, NoopTransition),
    ("spin", SpinTransition, NoopTransition),
    ("hbar", HorizontalBarTransition, NoopTransition),
    ("vbar", VerticalBarTransition, NoopTransition),
    ("dbar", DiagonalBarTransition, NoopTransition),
    ("hdoor", HorizontalDoorTransition, NoopTransition),
    ("vdoor", VerticalDoorTransition, NoopTransition),
    ("hwaterfall", HorizontalWaterfallTransition, NoopTransition),
    ("vwaterfall", VerticalWaterfallTransition, NoopTransition),
    ("ddoor", DiagonalDoorTransition, NoopTransition),
]:
    TRANSITION_PAIR_CLASSES.add(construct_parallel_pair(*args))

for args in [
    ("hflip", HorizontalFlipTransition),
    ("vflip", VerticalFlipTransition),
    ("plode", PlodeTransition),
    ("size", SizeTransition),
]:
    TRANSITION_PAIR_CLASSES.add(construct_sequential_pair(*args))

for pair in TRANSITION_PAIR_CLASSES:
    assert len([p for p in TRANSITION_PAIR_CLASSES if p.name == pair.name]) == 1, (
        f"Duplicate transition pair name: {pair.name}"
    )


def get_random_transition_pair_class(names: list[str] | None = None) -> type[BaseTransitionPair]:
    classes = []
    if names:
        classes = [p for p in TRANSITION_PAIR_CLASSES if p.name in names]
    return random.choice(classes or list(TRANSITION_PAIR_CLASSES))


def get_transition_pair_names() -> list[str]:
    names = [p.name for p in TRANSITION_PAIR_CLASSES]
    return sorted(names)
