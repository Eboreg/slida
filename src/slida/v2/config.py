import argparse
from collections.abc import Callable, Iterable, Iterator
from typing import Any, ClassVar, Literal, Self, SupportsFloat, get_args, get_origin

from slida.v2.reactive import Reactive, watch
from slida.v2.types import AnimationStyle, AspectRatioStyle


class ReactiveSetting[T](Reactive[T]):
    help: str | None = None
    required: bool
    type: type[T]
    choices: list[T] | None = None
    attr_name: str | None = None
    no_argparse: bool = False
    arg_name: str | None = None
    short_arg_name: str | None = None
    positional: bool
    __validators: list[Callable[[T], Any]]

    def __init__(
        self,
        default: T | Callable[[], T],
        validators: list[Callable[[T], Any]] | None = None,
        help: str | None = None,
        required: bool = False,
        type: type[T] | None = None,
        choices: Iterable[T] | None = None,
        no_argparse: bool = False,
        arg_name: str | None = None,
        short_arg_name: str | None = None,
        positional: bool = False,
    ):
        super().__init__(default)
        self.__validators = validators or []
        self.required = required
        self.positional = positional
        self.help = help
        if type is None:
            if hasattr(self, "type"):
                type = self.type
            else:
                type = str
        self.type = type
        self.arg_name = arg_name
        self.short_arg_name = short_arg_name
        self.__validators.append(type_validator(self.type))
        if get_origin(type) is Literal:
            choices = list(get_args(type))
        if choices is not None:
            self.choices = list(choices)
            self.__validators.append(choice_validator(self.choices))
        self.no_argparse = no_argparse
        self.post_init()

    def __set_name__(self, owner, name: str):
        self.attr_name = name

    def add_argument(self, parser: argparse.ArgumentParser):
        kwargs = {"default": self.get_default()}

        if not get_origin(self.type) and self.type is not list:
            kwargs["type"] = self.type
        if self.choices:
            kwargs["choices"] = self.choices
        if self.help:
            kwargs["help"] = self.help
        if self.required and not self.positional:
            kwargs["required"] = True
        if self.type is list:
            if self.required:
                kwargs["nargs"] = "+"
            else:
                kwargs["nargs"] = "*"

        parser.add_argument(*self.get_arg_names(), **kwargs)

    def copy(self, with_value: bool = False) -> Self:
        inst = self.__class__(
            default=self.default,
            validators=self.__validators.copy(),
            help=self.help,
            required=self.required,
            type=self.type,
            choices=self.choices.copy() if self.choices is not None else None,
            no_argparse=self.no_argparse,
            arg_name=self.arg_name,
            short_arg_name=self.short_arg_name,
            positional=self.positional,
        )
        inst.attr_name = self.attr_name
        if with_value:
            inst.set(self())
        return inst

    def get_arg_name(self) -> str:
        arg_name = self.arg_name or self.attr_name
        if not arg_name:
            raise ValueError()
        arg_name = arg_name.lstrip("-").replace("_", "-")
        if self.positional:
            return arg_name
        return f"--{arg_name}"

    def get_arg_names(self) -> list[str]:
        arg_names = [self.get_arg_name()]
        if self.short_arg_name:
            arg_names.append(f"-{self.short_arg_name.lstrip('-').replace('_', '-')}")
        return arg_names

    def parse_args(self, args: argparse.Namespace):
        arg_name = self.get_arg_name().lstrip("-").replace("-", "_")
        if arg_name in args:
            self.set(getattr(args, arg_name))

    def post_init(self): ...

    def set(self, value: T):
        self.validate(value)
        super().set(value)

    def validate(self, value: T):
        for validator in self.__validators:
            validator(value)


class ReactiveBoolSetting(ReactiveSetting[bool]):
    type = bool

    def add_argument(self, parser: argparse.ArgumentParser):
        default = self.get_default()
        kwargs = {"help": self.help} if self.help else {}
        parser.add_argument(self.get_arg_name(), action=argparse.BooleanOptionalAction, default=default, **kwargs)


class ReactiveAspectRatioStyleSetting(ReactiveSetting[AspectRatioStyle]):
    type = AspectRatioStyle

    def add_argument(self, parser: argparse.ArgumentParser):
        default = self.get_default()
        group = parser.add_mutually_exclusive_group()
        group.add_argument("--landscape", "-l", action="store_true", default=default == "landscape")
        group.add_argument("--portrait", "-p", action="store_true", default=default == "portrait")
        group.add_argument("--respect-frame", "-r", action="store_true", default=default == "respect_frame")

    def parse_args(self, args: argparse.Namespace):
        for arg in ("landscape", "portrait", "respect_frame"):
            if getattr(args, arg, False):
                self.set(arg)
                break


def choice_validator[T](choices: list[T]):
    def validate(value: T):
        assert value in choices, f"{value} is not one of the valid choices: {choices}"

    return validate


def number_validator(min_value: float | None = None, max_value: float | None = None):
    def validate(value: float):
        if min_value is not None:
            assert value >= min_value, f"{value} is lower than minimum ({min_value})"
        if max_value is not None:
            assert value <= max_value, f"{value} exceeds maximum ({max_value})"

    return validate


def type_validator(type: type):
    def validate(value: Any):
        try:
            assert isinstance(value, type), f"{value} is not of type {type.__name__}"
        except TypeError:
            pass

    return validate


class Config:
    __instance: ClassVar[Config | None] = None

    alternating_motion = ReactiveBoolSetting(True, arg_name="alternating", help="alternating zoom/pan direction")
    animation_style = ReactiveSetting[AnimationStyle](
        "variable",
        type=AnimationStyle,
        arg_name="animation",
        short_arg_name="a",
    )
    aspect_ratio_style = ReactiveAspectRatioStyleSetting("any")
    exclude_paths = ReactiveSetting[list[str]](list, type=list, arg_name="exclude", short_arg_name="e")
    # hidden = Reactive[bool](False, help="Include hidden files and directories")
    hidden = ReactiveBoolSetting(False)
    include_paths = ReactiveSetting[list[str]](list, type=list, arg_name="include", positional=True, required=True)
    interval = ReactiveSetting[int](10_000, type=int, arg_name="interval", short_arg_name="i", help="in milliseconds")
    log_level = ReactiveSetting[int](50, validators=[number_validator(0, 50)], type=int, short_arg_name="ll")
    logging = ReactiveBoolSetting(True)
    max_zoom = ReactiveSetting[float](2.0, type=SupportsFloat)
    recursive = ReactiveBoolSetting(True)
    symlinks = ReactiveBoolSetting(True)
    transition_duration = ReactiveSetting[int](1_000, type=int, short_arg_name="td", help="in milliseconds")

    def __init__(self):
        for attrname, attr in self.get_reactives():
            setattr(self, attrname, attr.copy())

        self.interval_with_transition: Reactive[int] = watch(
            self.interval,
            self.transition_duration,
            transform=lambda i, t: i + t,
        )

    def __str__(self) -> str:
        rows = [f"{self.__class__.__name__}("]
        for attrname, attr in self.get_reactives():
            rows.append(f"    {attrname}={attr()},")
        rows.append(")")

        return "\n".join(rows)

    def add_arguments(self, parser: argparse.ArgumentParser):
        for _, attr in self.get_reactives():
            if not attr.no_argparse:
                attr.add_argument(parser)

    def get_reactives(self) -> Iterator[tuple[str, ReactiveSetting]]:
        for attrname in dir(self):
            if not attrname.startswith("__"):
                attr = getattr(self, attrname)
                if isinstance(attr, ReactiveSetting):
                    yield attrname, attr

    def parse_args(self, parser: argparse.ArgumentParser) -> argparse.Namespace:
        args = parser.parse_args()
        for _, attr in self.get_reactives():
            if not attr.no_argparse:
                attr.parse_args(args)
        return args

    @staticmethod
    def singleton() -> Config:
        if Config.__instance is None:
            Config.__instance = Config()
        return Config.__instance
