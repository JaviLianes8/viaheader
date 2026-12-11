"""The data model for a single Via hop."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Hop:
    """One Via entry: an intermediary that received and forwarded the message.

    ``received_by`` is the host or pseudonym with an optional ``:port``. ``protocol`` is
    the protocol name, ``HTTP`` when the entry gives only a version; any spelling of
    ``HTTP``, and the empty string, are stored as ``HTTP``. ``comment`` is the decoded
    comment text (quoted-pairs resolved, nested parentheses kept) or ``None``.

    Construction stores fields without validating their syntax; ``build`` and
    ``append`` validate before writing. Instances are immutable and hashable.

    >>> from viaheader import Hop
    >>> Hop("edge:443", "1.1", "http") == Hop("edge:443", "1.1")
    True
    """

    received_by: str
    version: str
    protocol: str = "HTTP"
    comment: str | None = None

    def __post_init__(self) -> None:
        # Validate and serialize the same text even when a str subclass overrides methods.
        for field in ("received_by", "version", "protocol", "comment"):
            value = getattr(self, field)
            if isinstance(value, str):
                object.__setattr__(self, field, str.__str__(value))
        # Protocol names compare case-insensitively (RFC 9110 section 7.8) and the name is
        # omitted for HTTP, so one spelling keeps equality and round trips exact.
        if isinstance(self.protocol, str) and self.protocol.upper() in ("HTTP", ""):
            object.__setattr__(self, "protocol", "HTTP")

    @property
    def host(self) -> str:
        """The received-by without its port; ``TypeError`` when it is not a str.

        >>> from viaheader import Hop
        >>> Hop("edge:443", "1.1").host
        'edge'
        """
        if not isinstance(self.received_by, str):
            raise TypeError("Hop.received_by must be a str")
        if self.received_by.startswith("["):
            literal, bracket, _ = self.received_by.partition("]")
            return literal + bracket
        return self.received_by.partition(":")[0]

    @property
    def port(self) -> int | None:
        """The port, or ``None`` when absent, empty, malformed or above 65535.

        ``TypeError`` when ``received_by`` is not a str, as for ``host``.

        >>> from viaheader import Hop
        >>> Hop("edge:00443", "1.1").port
        443
        >>> Hop("edge:65536", "1.1").port is None
        True
        """
        rest = self.received_by[len(self.host) :]
        digits = rest[1:] if rest.startswith(":") else ""
        if not (digits.isascii() and digits.isdigit()):
            return None
        # Checking the length first keeps int() away from client-sized digit strings.
        significant = digits.lstrip("0")
        if len(significant) > 5:
            return None
        number = int(significant or "0")
        return number if number <= 65535 else None
