import argparse
import logging
from collections.abc import Callable, Iterable, Iterator
from os import PathLike
from typing import Any, ClassVar, Literal, Self, TypeAliasType, cast, get_args, get_origin

import yaml

from slida.mixins import LogMixin
from slida.qt.transitions.pair import get_transition_pair_names
from slida.reactive import _NOT_SET, _NOT_SET_TYPE, Reactive, watch
from slida.types import AnimationStyle, AspectRatioStyle, FileOrder, SettingType, Validator


class ReactiveSetting[T](Reactive[T], LogMixin):
    __default_validators: list[Validator[T]]
    __validators: list[Validator[T]]
    arg_name: str | None
    attr_name: str | None = None
    choices: list[T] | None = None
    group: str | None
    help: str | None
    no_argparse: bool
    positional: bool
    required: bool
    short_arg_name: str | None
    type: SettingType[T]

    def __init__(
        self,
        default: T | Callable[[], T],
        arg_name: str | None = None,
        choices: T | Iterable[T] | None = None,
        group: str | None = None,
        help: str | None = None,
        no_argparse: bool = False,
        positional: bool = False,
        required: bool = False,
        short_arg_name: str | None = None,
        type: SettingType[T] | None = None,
        validators: list[Validator[T]] | None = None,
    ):
        super().__init__(default)
        self.__validators = validators or []
        self.__default_validators = []
        self.required = required
        self.positional = positional
        self.help = help
        self.group = group

        if type is None:
            if hasattr(self, "type"):
                type = self.type
            else:
                type = cast(type[T], str)
        self.type = type

        if arg_name:
            arg_name = arg_name.lstrip("-")
        self.arg_name = arg_name

        if short_arg_name:
            short_arg_name = short_arg_name.lstrip("-")
        self.short_arg_name = short_arg_name

        self.__default_validators.append(type_validator(self.type))
        if required:
            self.__default_validators.append(validate_is_set)

        if isinstance(type, TypeAliasType) and get_origin(type.__value__) is Literal:
            choices = list(get_args(type.__value__))
        elif get_origin(type) is Literal:
            choices = list(get_args(type))
        if choices is not None:
            if isinstance(choices, Iterable):
                self.choices = list(choices)
            else:
                self.choices = [choices]
            self.__default_validators.append(choice_validator(self.choices))

        self.no_argparse = no_argparse

    def __set_name__(self, owner, name: str):
        self.attr_name = name

    def add_argument(self, parser: argparse._ActionsContainer):
        kwargs = {}

        if not get_origin(self.type) and not isinstance(self.type, TypeAliasType) and self.type is not list:
            kwargs["type"] = self.type
        if self.choices:
            kwargs["choices"] = self.choices
        if help := self.get_help_text():
            kwargs["help"] = help
        if self.type is list:
            kwargs["nargs"] = "*"

        parser.add_argument(*self.get_argparse_names(), **kwargs)

    def copy(self, with_value: bool = False) -> Self:
        inst = self.__class__(
            arg_name=self.arg_name,
            choices=self.choices.copy() if self.choices is not None else None,
            default=self.default,
            group=self.group,
            help=self.help,
            no_argparse=self.no_argparse,
            positional=self.positional,
            required=self.required,
            short_arg_name=self.short_arg_name,
            type=self.type,
            validators=self.__validators.copy(),
        )
        inst.attr_name = self.attr_name
        if with_value and self.is_set:
            inst.set(self(), no_validate=True)
        return inst

    def get_arg_name(self) -> str:
        arg_name = self.arg_name or self.attr_name
        if not arg_name:
            raise ValueError()
        return arg_name

    def get_argparse_names(self) -> list[str]:
        arg_name = self.get_arg_name().replace("_", "-")
        if not self.positional:
            arg_name = f"--{arg_name}"
        arg_names = [arg_name]
        if self.short_arg_name:
            arg_names.append(f"-{self.short_arg_name.replace('_', '-')}")
        return arg_names

    def get_help_text(self) -> str | None:
        if not self.positional:
            default = self.get_default()
            if self.help:
                return f"{self.help} (default: {default})"
            return f"default: {default}"
        return self.help

    def parse_args(self, args: argparse.Namespace, no_validate: bool = True):
        arg_name = self.get_arg_name().replace("-", "_")
        if arg_name in args:
            value = getattr(args, arg_name)
            if value is not None and not (self.positional and not value):
                self.set(value, no_validate=no_validate)

    def parse_dict(self, data: dict, no_validate: bool = True):
        arg_name = self.get_arg_name().replace("-", "_")
        if arg_name in data:
            value = data[arg_name]
            self.log(f"Setting {arg_name}={value}", level=logging.DEBUG)
            self.set(value, no_validate=no_validate)

    def set(self, value: Any, **kwargs):
        no_validate = kwargs.pop("no_validate", False)
        if not no_validate:
            errors = self.validate(value)
            assert len(errors) == 0, f"[{self.get_arg_name()}] validation errors for value '{value}': {errors}"
        super().set(value, **kwargs)

    def validate(self, value: T | _NOT_SET_TYPE = _NOT_SET) -> list[AssertionError]:
        errors: list[AssertionError] = []

        if value is _NOT_SET:
            value = self._value

        for validator in self.__validators + self.__default_validators:
            try:
                validator(value)
            except AssertionError as e:
                errors.append(e)

        return errors


class ReactiveBoolSetting(ReactiveSetting[bool]):
    type = bool

    def add_argument(self, parser: argparse._ActionsContainer):
        kwargs = {}
        if help := self.get_help_text():
            kwargs["help"] = help
        parser.add_argument(
            *self.get_argparse_names(),
            action=argparse.BooleanOptionalAction,
            **kwargs,
        )


class ReactiveAspectRatioStyleSetting(ReactiveSetting[AspectRatioStyle]):
    type = AspectRatioStyle

    def add_argument(self, parser: argparse._ActionsContainer):
        mgroup = parser.add_mutually_exclusive_group()
        mgroup.add_argument(
            "--landscape",
            "-l",
            action="store_true",
            default=None,
            help="only landscape-shaped images",
        )
        mgroup.add_argument(
            "--portrait",
            "-p",
            action="store_true",
            default=None,
            help="only portrait-shaped images",
        )
        mgroup.add_argument(
            "--respect-frame",
            "-r",
            action="store_true",
            default=None,
            help="only aspect ratios conforming to the current window",
        )

    def parse_args(self, args: argparse.Namespace, no_validate: bool = True):
        for arg in ("landscape", "portrait", "respect_frame"):
            if getattr(args, arg, False):
                self.set(arg, no_validate=no_validate)
                break

    def parse_dict(self, data: dict, no_validate: bool = True):
        arg_name = self.get_arg_name().replace("-", "_")
        if arg_name in data:
            self.set(data[arg_name].replace("-", "_"), no_validate=no_validate)
        else:
            for arg in ("landscape", "portrait", "respect_frame", "respect-frame"):
                if arg in data:
                    self.set(arg.replace("-", "_"), no_validate=no_validate)
                    break


def allow_not_set[T](validator: Callable[[T], Any]) -> Validator[T]:
    def wrapper(value: T | _NOT_SET_TYPE) -> None:
        if value is not _NOT_SET:
            validator(cast(T, value))

    return wrapper


def choice_validator[T](choices: list[T]) -> Validator[T]:
    @allow_not_set
    def validate(value: T) -> None:
        if isinstance(value, list):
            assert all(item in choices for item in value), f"{value} is not a subset of the valid choices: {choices}"
        else:
            assert value in choices, f"{value} is not one of the valid choices: {choices}"

    return validate


def number_validator(min_value: float | None = None, max_value: float | None = None) -> Validator[float]:
    @allow_not_set
    def validate(value: float) -> None:
        if min_value is not None:
            assert value >= min_value, f"{value} is lower than minimum ({min_value})"
        if max_value is not None:
            assert value <= max_value, f"{value} exceeds maximum ({max_value})"

    return validate


def type_validator[T](type: SettingType[T]) -> Callable[[Any], None]:
    @allow_not_set
    def validate(value: Any) -> None:
        if not isinstance(type, TypeAliasType):
            try:
                assert isinstance(value, type), f"{value} is not of type {type}"
            except TypeError:
                pass

    return validate


def validate_is_set(value: Any) -> None:
    assert value is not _NOT_SET, "value must be set"


@allow_not_set
def validate_non_empty_list(value: list) -> None:
    assert len(value) > 0, "empty list not allowed"


class Config(LogMixin):
    __instance: ClassVar[Config | None] = None

    aspect_ratio_style = ReactiveAspectRatioStyleSetting("any", group="Aspect ratio")
    context_menu_actions = ReactiveSetting[list](list, type=list, no_argparse=True)
    interval = ReactiveSetting[int](
        10_000,
        type=int,
        short_arg_name="i",
        help="how long to display each image, in milliseconds",
    )
    log_level = ReactiveSetting[str](
        "info",
        type=str,
        short_arg_name="ll",
        choices=[v.lower() for v in logging.getLevelNamesMapping() if v != "NOTSET"],
    )
    smooth_transformation = ReactiveBoolSetting(False, help="costs some extra CPU, but maybe it looks nicer?")

    # Files
    await_scan = ReactiveBoolSetting(
        False,
        help="don't start slideshow until all files have been scanned",
        group="Files",
    )
    exclude = ReactiveSetting[list[str]](
        list,
        type=list,
        short_arg_name="e",
        group="Files",
        help="files/directories to exclude",
    )
    hidden = ReactiveBoolSetting(False, help="include hidden files and directories", group="Files")
    include = ReactiveSetting[list[str]](
        list,
        type=list,
        positional=True,
        required=True,
        group="Files",
        validators=[validate_non_empty_list],
        help="files/directories to include",
    )
    order = ReactiveSetting("random", type=FileOrder, short_arg_name="o", group="Files")
    recursive = ReactiveBoolSetting(True, help="go into subdirectories", group="Files")
    reverse = ReactiveBoolSetting(False, help="reverse order", group="Files")
    symlinks = ReactiveBoolSetting(True, help="include symlinked files & directories", group="Files")

    # Animations/transitions
    alt_direction = ReactiveBoolSetting(
        True,
        help="alternate zoom/pan direction",
        group="Animations/transitions",
    )
    animation = ReactiveSetting[AnimationStyle](
        "variable",
        type=AnimationStyle,
        short_arg_name="a",
        group="Animations/transitions",
        help="while showing an image",
    )
    max_zoom = ReactiveSetting(
        2.0,
        type=float | int,
        group="Animations/transitions",
        validators=[number_validator(min_value=1)],
        help="max zoom factor relative to 'fit size'",
    )
    transition_duration = ReactiveSetting(
        1_000,
        type=int,
        short_arg_name="td",
        help="time for transitions between images, in milliseconds",
        group="Animations/transitions",
    )
    transition_settings = ReactiveSetting[dict](dict, type=dict, no_argparse=True)
    transitions = ReactiveSetting[list[str]](
        get_transition_pair_names,
        type=list,
        short_arg_name="t",
        choices=get_transition_pair_names(),
        group="Animations/transitions",
        help="transitions between images",
    )

    @property
    def log_level_int(self) -> int:
        return logging.getLevelNamesMapping()[self.log_level().upper()]

    def __init__(self):
        for attrname, setting in self.get_reactives():
            setattr(self, attrname, setting.copy())

        self.interval_with_transition: Reactive[int] = watch(
            self.interval,
            self.transition_duration,
            transform=lambda i, t: i + t,
        )

    def __str__(self) -> str:
        rows = [f"{self.__class__.__name__}("]
        for attrname, setting in self.get_reactives():
            rows.append(f"    {attrname}={setting()},")
        rows.append(")")

        return "\n".join(rows)

    def add_arguments(self, parser: argparse.ArgumentParser):
        groups: dict[str, list[ReactiveSetting]] = {}

        for _, setting in self.get_reactives():
            if not setting.no_argparse:
                if setting.group:
                    group = groups.setdefault(setting.group, [])
                    group.append(setting)
                else:
                    setting.add_argument(parser)

        for groupname, settings in groups.items():
            group = parser.add_argument_group(title=groupname)
            for setting in settings:
                setting.add_argument(group)

    def get_reactives(self) -> Iterator[tuple[str, ReactiveSetting]]:
        for attrname in dir(self):
            if not attrname.startswith("_"):
                setting = getattr(self, attrname)
                if isinstance(setting, ReactiveSetting):
                    yield attrname, setting

    def parse_args(self, parser: argparse.ArgumentParser) -> argparse.Namespace:
        args = parser.parse_args()
        self.log(str(args), level=logging.DEBUG)
        for _, setting in self.get_reactives():
            if not setting.no_argparse:
                setting.parse_args(args)
        self.log(str(self), level=logging.DEBUG)
        return args

    def parse_yaml(self, file: PathLike):
        with open(file, mode="rt", encoding="utf8") as f:
            data = yaml.safe_load(f)

        assert isinstance(data, dict)
        data = {k.replace("-", "_"): v for k, v in data.items()}

        for _, setting in self.get_reactives():
            setting.parse_dict(data)

    def validate(self) -> list[tuple[str, AssertionError]]:
        errors: list[tuple[str, AssertionError]] = []

        for _, setting in self.get_reactives():
            arg_name = setting.get_arg_name()
            for error in setting.validate():
                errors.append((arg_name, error))

        return errors

    @staticmethod
    def singleton() -> Config:
        if Config.__instance is None:
            Config.__instance = Config()
        return Config.__instance
