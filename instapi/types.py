from typing import Any, SupportsInt, TypeVar

Credentials = tuple[str, str]
StrDict = dict[str, Any]
SupportsInt_co = TypeVar("SupportsInt_co", bound=SupportsInt, covariant=True)

__all__ = [
    "StrDict",
    "SupportsInt_co",
    "Credentials",
]
