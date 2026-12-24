from collections.abc import Callable
from types import UnionType
from typing import Any, Literal, TypeAliasType

from slida.reactive import _NOT_SET_TYPE


type AnimationStyle = Literal["pan", "zoom", "variable", "none"]
type AspectRatioStyle = Literal["any", "landscape", "portrait", "respect_frame"]
type FileOrder = Literal["name", "created", "modified", "random", "size"]
type SettingType[T] = type[T] | UnionType | TypeAliasType
type Validator[T] = Callable[[T | _NOT_SET_TYPE], Any]
