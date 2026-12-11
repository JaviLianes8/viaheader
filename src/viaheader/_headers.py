"""Read the Via fields of successive header blocks without consuming an ignored body.

The field syntax is RFC 9112 section 5 and it lives here only: a line ends at LF, with
one CR before it removed; ``field-line = field-name ":" OWS field-value OWS``; a line
starting with SP or HTAB is an ``obs-fold = OWS CRLF RWS`` continuing the field above
it. OWS and RWS are SP and HTAB alone, so every other character is field content.
"""

from __future__ import annotations

import io
from typing import BinaryIO, TextIO

from ._chars import OWS, WHITESPACE

# Field names match without regard to case (RFC 9110 section 5.1) and nothing else:
# "Via :" is not Via, since whitespace before the colon is not part of the syntax.
_VIA = frozenset(v + i + a for v in "vV" for i in "iI" for a in "aA")


def via_lines(block: str) -> list[str]:
    """The Via values of the last response, with folded lines joined."""
    return read_headers(io.StringIO(block))


def _text(raw: str | bytes) -> str:
    # Header bytes map one to one to code points, independent of the terminal encoding.
    return raw.decode("latin-1") if isinstance(raw, bytes) else raw


def _content(line: str) -> str:
    """A read line without its LF and at most one CR before it (RFC 9112 section 2.2)."""
    if line.endswith("\n"):
        line = line[:-1]
    return line[:-1] if line.endswith("\r") else line


def _unfold(pieces: list[str]) -> str:
    """One field value: every obs-fold becomes one SP and the outer OWS is dropped.

    ``pieces`` are the text after the colon and then each continuation line. The SP and
    HTAB around a line break belong to its obs-fold, so each piece loses them before the
    single SP joins it; nothing inside a piece changes.
    """
    return " ".join(piece.strip(OWS) for piece in pieces).strip(OWS)


def _next_response(stream: TextIO | BinaryIO) -> bool:
    prefix = ""
    while prefix != "HTTP/":
        char = _text(stream.read(1))
        if not char:
            return False
        prefix += char
        if prefix in ("\n", "\r\n"):
            prefix = ""
        elif prefix != "\r" and not "HTTP/".startswith(prefix):
            return False
    return True


def read_headers(stream: TextIO | BinaryIO) -> list[str]:
    """The unfolded Via values of the last header block, stopping at EOF or a body."""
    fields: list[list[str]] = []
    state = "start"
    in_via = False
    while True:
        if state == "between":
            if not _next_response(stream):
                break
            stream.readline()
            fields, state = [], "header"
            continue
        raw = _text(stream.readline())
        if not raw:
            break
        line = _content(raw)
        if state == "start":
            if line == "":
                continue
            state = "header"
        if line == "":
            state, in_via = "between", False
        elif line[0] in WHITESPACE:
            if in_via:
                fields[-1].append(line)
        else:
            name, colon, value = line.partition(":")
            in_via = bool(colon) and name in _VIA
            if in_via:
                fields.append([value])
    return [_unfold(pieces) for pieces in fields]
