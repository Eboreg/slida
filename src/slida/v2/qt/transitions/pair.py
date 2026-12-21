import random
from typing import TYPE_CHECKING, ClassVar

from PySide6.QtCore import QObject

from slida.v2.config import Config
from slida.v2.debug import add_live_object, remove_live_object
from slida.v2.mixins import LogMixin
from slida.v2.qt.transitions import (
    BaseTransition,
    BlindsTransition,
    BlurTransition,
    ClockfaceTransition,
    FadeTransition,
    FlashTransition,
    HideTransition,
    HorizontalFlipTransition,
    HorizontalSlideTransition,
    NoopTransition,
    PlodeTransition,
    RadialTransition,
    RandomSquaresTransition,
    SizeTransition,
    VerticalFlipTransition,
    VerticalSlideTransition,
)


if TYPE_CHECKING:
    from slida.v2.qt.image_container import ImageContainer


class BaseTransitionPair(LogMixin, QObject):
    backwards: bool = False
    image_container_in: ImageContainer
    image_container_out: ImageContainer | None
    name: ClassVar[str]
    transition_class: ClassVar[type[BaseTransition] | tuple[type[BaseTransition], type[BaseTransition]]]
    transition_in: BaseTransition
    transition_out: BaseTransition | None

    def __init__(
        self,
        image_container_in: ImageContainer,
        image_container_out: ImageContainer | None = None,
        backwards: bool = False,
        parent: QObject | None = None,
    ):
        super().__init__(parent=parent)
        self.image_container_in = image_container_in
        self.image_container_out = image_container_out
        duration = self.get_duration()
        self.backwards = backwards

        if isinstance(self.transition_class, tuple):
            transition_in_class, transition_out_class = self.transition_class
        else:
            transition_in_class = transition_out_class = self.transition_class

        self.transition_in = transition_in_class(
            image_container=image_container_in,
            duration=duration,
            backwards=self.backwards,
        )
        self.transition_in.finished.connect(self.on_transition_in_finish)

        if image_container_out:
            self.transition_out = transition_out_class(
                image_container=image_container_out,
                duration=duration,
                backwards=self.backwards,
                role="out",
            )
            self.transition_out.finished.connect(self.on_transition_out_finish)
        else:
            self.transition_out = None

        add_live_object(self)

    def __str__(self) -> str:
        return (
            f"{self.__class__.__name__}(\n"
            f"    transition_in={self.transition_in},\n"
            f"    transition_out={self.transition_out}\n"
            ")"
        )

    def deleteLater(self) -> None:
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
        return Config.singleton().transition_duration()

    def on_transition_in_finish(self):
        if self.transition_in.is_valid:
            self.transition_in.finished.disconnect(self.on_transition_in_finish)

    def on_transition_out_finish(self):
        if self.transition_out and self.transition_out.is_valid:
            self.transition_out.finished.disconnect(self.on_transition_out_finish)
        if self.image_container_out:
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


class HorizontalFlipTransitionPair(SequentialTransitionPair):
    name = "hflip"
    transition_class = HorizontalFlipTransition


class VerticalFlipTransitionPair(SequentialTransitionPair):
    name = "vflip"
    transition_class = VerticalFlipTransition


class FadeTransitionPair(ParallelTransitionPair):
    name = "fade"
    transition_class = FadeTransition


class BlurTransitionPair(ParallelTransitionPair):
    name = "blur"
    transition_class = BlurTransition


class HorizontalSlideTransitionPair(ParallelTransitionPair):
    name = "hslide"
    transition_class = HorizontalSlideTransition


class VerticalSlideTransitionPair(ParallelTransitionPair):
    name = "vslide"
    transition_class = VerticalSlideTransition


class PlodeTransitionPair(SequentialTransitionPair):
    name = "plode"
    transition_class = PlodeTransition


class BlindsTransitionPair(ParallelTransitionPair):
    name = "blinds"
    transition_class = (BlindsTransition, NoopTransition)


class ClockfaceTransitionPair(ParallelTransitionPair):
    name = "clockface"
    transition_class = (ClockfaceTransition, NoopTransition)


class RadialTransitionPair(ParallelTransitionPair):
    name = "radial"
    transition_class = (RadialTransition, NoopTransition)


class SizeTransitionPair(SequentialTransitionPair):
    name = "size"
    transition_class = SizeTransition


class FlashTransitionPair(ParallelTransitionPair):
    name = "flash"
    transition_class = (FlashTransition, HideTransition)


class RandomSquaresTransitionPair(ParallelTransitionPair):
    name = "random-squares"
    transition_class = (RandomSquaresTransition, NoopTransition)


TRANSITION_PAIR_CLASSES: list[type[BaseTransitionPair]] = [
    BlindsTransitionPair,
    BlurTransitionPair,
    ClockfaceTransitionPair,
    FadeTransitionPair,
    FlashTransitionPair,
    HorizontalFlipTransitionPair,
    HorizontalSlideTransitionPair,
    PlodeTransitionPair,
    RadialTransitionPair,
    RandomSquaresTransitionPair,
    SizeTransitionPair,
    VerticalFlipTransitionPair,
    VerticalSlideTransitionPair,
]

for pair in TRANSITION_PAIR_CLASSES:
    assert len([p for p in TRANSITION_PAIR_CLASSES if p.name == pair.name]) == 1, (
        f"Duplicate transition pair name: {pair.name}"
    )


def get_random_transition_pair_class() -> type[BaseTransitionPair]:
    # return RandomSquaresTransitionPair
    # return random.choice([BlindsTransitionPair, HorizontalSlideTransitionPair])
    return random.choice(TRANSITION_PAIR_CLASSES)
