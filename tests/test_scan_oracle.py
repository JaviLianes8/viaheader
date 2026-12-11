"""Strict and lenient parsing against a reference scanner written from the documented rules.

Hand-written from RFC 9110 sections 5.6.2 to 5.6.5 and 7.6.3 and the recovery rules in the
guide (labelled as derived, not copied). It shares no code with the parser: comments are
decoded by a depth counter from their own opening, not from a line-wide index. Rules:
an entry is ``[protocol "/"] version RWS received-by [RWS comment]``; it breaks at the
first character that cannot continue it, at its opening parenthesis for a comment that
never closes, and at the bracket of an IP literal that is not one. Strict mode first
rejects the first character a field value cannot hold, then the first break. Lenient
mode blanks CR, LF and NUL, also reads an RFC 7230 IP literal and a comment without
whitespace before it, drops a broken entry and resumes at the first comma at or after
its break.
"""

from __future__ import annotations

import ipaddress
import random
import string

import pytest

from viaheader import ViaError, parse

TCHAR = set("!#$%&'*+-.^_`|~" + string.digits + string.ascii_letters)
FIELD = {chr(c) for c in (9, *range(0x20, 0x7F), *range(0x80, 0x100))}
Hop = tuple[str, str, str, "str | None"]


class Broke(Exception):
    def __init__(self, at: int) -> None:
        self.at = at


def _take(line: str, pos: int, chars: set[str] | str) -> int:
    while pos < len(line) and line[pos] in chars:
        pos += 1
    return pos


def _comment(line: str, opening: int) -> tuple[str, int]:
    depth, at, text = 1, opening + 1, []
    while at < len(line):
        char = line[at]
        if char == "\\" and at + 1 < len(line):
            if line[at + 1] not in FIELD:
                raise Broke(at + 1)
            text.append(line[at + 1])
            at += 2
            continue
        if char not in FIELD:
            raise Broke(at)
        depth += {"(": 1, ")": -1}.get(char, 0)
        if depth == 0:
            return "".join(text), at + 1
        text.append(char)
        at += 1
    raise Broke(opening)


def _entry(line: str, pos: int, strict: bool) -> tuple[Hop, int]:
    end = _take(line, pos, TCHAR)
    if end == pos:
        raise Broke(pos)
    protocol, version, pos = "HTTP", line[pos:end], end
    if line[pos : pos + 1] == "/":
        end = _take(line, pos + 1, TCHAR)
        if end == pos + 1:
            raise Broke(end)
        protocol, version, pos = version, line[pos + 1 : end], end
    start = _take(line, pos, " \t")
    if start == pos:
        raise Broke(pos)
    if not strict and line[start : start + 1] == "[":
        close = line.find("]", start)
        literal = line[start + 1 : close]
        if close == -1 or set(literal) - set(string.hexdigits + ":.") or not _ipv6(literal):
            raise Broke(start)
        end = close + 1
    else:
        end = _take(line, start, TCHAR)
        if end == start:
            raise Broke(start)
    if line[end : end + 1] == ":":
        end = _take(line, end + 1, string.digits)
    received_by = line[start:end]
    gap, comment = _take(line, end, " \t"), None
    if line[gap : gap + 1] == "(":
        if strict and gap == end:
            raise Broke(end)
        comment, end = _comment(line, gap)
        gap = _take(line, end, " \t")
    if gap < len(line) and line[gap] != ",":
        raise Broke(gap)
    protocol = "HTTP" if protocol.upper() == "HTTP" else protocol
    return (received_by, version, protocol, comment), gap


def _ipv6(text: str) -> bool:
    try:
        ipaddress.IPv6Address(text)
    except ValueError:
        return False
    return True


def oracle(lines: list[str], strict: bool) -> list[Hop] | tuple[int, int]:
    """The hops, or the (line, offset) of the strict error."""
    hops: list[Hop] = []
    for index, line in enumerate(lines):
        bad = [at for at, char in enumerate(line) if char not in FIELD]
        if strict and bad:
            return index, bad[0]
        if not strict:
            line = line.replace("\r", " ").replace("\n", " ").replace("\0", " ")
        pos = 0
        while (pos := _take(line, pos, " \t")) < len(line):
            if line[pos] == ",":
                pos += 1
                continue
            try:
                hop, pos = _entry(line, pos, strict)
            except Broke as broke:
                if strict:
                    return index, broke.at
                pos = line.find(",", broke.at)
                if pos == -1:
                    break
                continue
            hops.append(hop)
    return hops


PROTOCOLS = ["1.1", "HTTP/2", "http/1.0", "ftp/1", "/1", "x/", "", "1.1/", "a/b/c"]
GAPS = [" ", "\t", "", "  ", " \t"]
NAMES = ["a", "a:80", "a:", "a:x", "[::1]", "[::1]:8", "[::1", "[zz]", "[::ffff:1.2.3.4]", ""]
NAMES += ["[fe80::1%eth0]", "[::1]x", "edge.example"]
COMMENTS = ["", " (x)", "(x)", " (a\\)b)", " ((n) m)", " (open", " (x\\", " (\x01)", " (\\\x01)"]
COMMENTS += [
    " (open",
    " (x, 1.1 b",
    " (caf\xe9)",
    " (\\(",
    " (a) (b)",
    " (\x01",
    " ((x)",
    " (\\\\)",
    " (\u0100)",
]
TAILS = ["", " ", " junk", "\x7f", "\t", "\r", "\0"]
NOISE = 'abc19./:;[]() ,\\\t\r\n\x00\x01\x7f\xe9"=_' + chr(0x100)


def generate(rng: random.Random) -> str:
    parts = []
    for _ in range(rng.randrange(0, 4)):
        parts.append(
            rng.choice(PROTOCOLS)
            + rng.choice(GAPS)
            + rng.choice(NAMES)
            + rng.choice(COMMENTS)
            + rng.choice(TAILS)
        )
    line = "".join(part + rng.choice([",", ", ", " ,", ",,", ""]) for part in parts)
    for _ in range(rng.choice([0, 0, 1, 2])):
        at = rng.randrange(len(line) + 1)
        line = line[:at] + rng.choice(NOISE) + line[at + rng.randrange(2) :]
    if rng.random() < 0.3:
        line += rng.choice([*NOISE, "(", "\x01", "\x7f", "\\\x01", "\\\x7f"])
    if rng.random() < 0.1:
        line = "".join(rng.choice(NOISE) for _ in range(rng.randrange(30)))
    return line


def _tuples(lines: list[str], strict: bool) -> list[Hop] | tuple[int, int]:
    try:
        hops = parse(lines, strict=strict)
    except ViaError as error:
        assert error.line is not None and error.position is not None
        return error.line, error.position
    return [(h.received_by, h.version, h.protocol, h.comment) for h in hops]


@pytest.mark.parametrize("strict", [False, True])
@pytest.mark.parametrize("seed", [9110, 7230, 2026])
def test_the_parser_matches_the_reference_scanner(seed: int, strict: bool) -> None:
    rng = random.Random(seed * 2 + strict)
    for _ in range(4_000):
        lines = [generate(rng) for _ in range(rng.randrange(1, 4))]
        assert _tuples(lines, strict) == oracle(lines, strict), lines
