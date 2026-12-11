"""The single exception type the library raises for values it cannot accept."""

from __future__ import annotations


class ViaError(ValueError):
    """A Via value or hop that breaks RFC 9110.

    ``line`` is the index of the field line and ``position`` the offset inside it where
    parsing failed; both are ``None`` for errors raised while building. The message
    names only the parts that are given: ``(line 0, offset 3)``, ``(offset 3)``,
    ``(line 0)`` or nothing.

    >>> from viaheader import ViaError, parse
    >>> try:
    ...     parse("1.1", strict=True)
    ... except ViaError as error:
    ...     print(error.line, error.position, isinstance(error, ValueError))
    0 3 True
    """

    line: int | None
    position: int | None

    def __init__(
        self, message: str, *, line: int | None = None, position: int | None = None
    ) -> None:
        parts = []
        if line is not None:
            parts.append(f"line {line}")
        if position is not None:
            parts.append(f"offset {position}")
        if parts:
            message = f"{message} ({', '.join(parts)})"
        super().__init__(message)
        self.line = line
        self.position = position
