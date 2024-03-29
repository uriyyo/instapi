from __future__ import annotations

from dataclasses import Field, asdict, dataclass, field, fields
from typing import AbstractSet, Any

from typing_extensions import Self, dataclass_transform

from ..types import StrDict


@dataclass_transform(
    field_specifiers=(field, Field),
)
class BaseModelMeta(type):
    def __new__(mcs, *args: Any, **kwargs: Any) -> Any:
        cls = super().__new__(mcs, *args, **kwargs)

        try:
            dataclass_kwargs = cls.Config.dataclass_kwargs
        except AttributeError:
            dataclass_kwargs = {}

        return dataclass(**{"frozen": True, **dataclass_kwargs})(cls)


class BaseModel(metaclass=BaseModelMeta):
    @classmethod
    def fields(cls) -> AbstractSet[str]:
        return {f.name for f in fields(cls)} - {"__dataclass_fields__"}

    @classmethod
    def create(cls, data: Any) -> Self:
        # noinspection PyArgumentList
        return cls(**{k: data[k] for k in cls.fields() if k in data})

    def as_dict(self) -> StrDict:
        """
        Convert model into native instagram representation.
        Should be overridden at delivered classes if model
        has specific representation.

        :return: native instagram representation
        """
        return {key: value.as_dict() if isinstance(value, BaseModel) else value for key, value in asdict(self).items()}


class Entity(BaseModel):
    pk: int = field(repr=False)

    def __hash__(self) -> int:
        return hash(self.pk)

    def __int__(self) -> int:
        return self.pk

    @classmethod
    def create(cls, data: StrDict) -> Self:
        return super().create(data)


__all__ = [
    "BaseModel",
    "Entity",
]
