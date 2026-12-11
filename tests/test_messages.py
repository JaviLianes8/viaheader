"""Every error the library raises, pinned by type and exact message, and none left unpinned.

The completeness test reads each message template that ``src`` passes to an exception and
requires a pinned case that produces it, so a new or reworded message cannot go untested.
"""

from __future__ import annotations

import ast
import re
from collections.abc import Callable
from pathlib import Path

import pytest

from viaheader import Hop, ViaError, append, build, has_loop, parse

SRC = Path(__file__).resolve().parents[1] / "src" / "viaheader"
ME = Hop("me", "1")

CASES: list[tuple[Callable[[], object], type[Exception], str]] = [
    (lambda: build([object()]), TypeError, "expected a Hop"),  # type: ignore[list-item]
    (lambda: build([Hop(1, "1.1")]), TypeError, "Hop.received_by must be a str"),  # type: ignore[arg-type]
    (lambda: build([Hop("a", 1)]), TypeError, "Hop.version must be a str"),  # type: ignore[arg-type]
    (lambda: build([Hop("a", "1", 1)]), TypeError, "Hop.protocol must be a str"),  # type: ignore[arg-type]
    (lambda: build([Hop("a", "1 1")]), ViaError, "protocol version is not a token"),
    (lambda: build([Hop("a", "1", "H T")]), ViaError, "protocol name is not a token"),
    (
        lambda: build([Hop("a b", "1")]),
        ViaError,
        "received-by is not a token with an optional port",
    ),
    (lambda: build([Hop("a", "1", comment=5)]), TypeError, "Hop.comment must be a str or None"),  # type: ignore[arg-type]
    (
        lambda: build([Hop("a", "1", comment="x\x7f")]),
        ViaError,
        "comment holds '\\x7f', which a field value cannot carry",
    ),
    (
        lambda: append(None, ME, pseudonyms=[1]),  # type: ignore[arg-type]
        TypeError,
        "pseudonyms must be a mapping of str hosts to str pseudonyms",
    ),
    (
        lambda: append(None, ME, pseudonyms={1: "x"}),  # type: ignore[dict-item]
        TypeError,
        "pseudonyms maps str hosts to str pseudonyms",
    ),
    (
        lambda: append(None, ME, pseudonyms={"a": 1}),  # type: ignore[dict-item]
        TypeError,
        "pseudonyms maps str hosts to str pseudonyms",
    ),
    (lambda: append(None, ME, pseudonyms={"a": "b c"}), ViaError, "pseudonym is not a token"),
    (
        lambda: append(None, ME, pseudonyms={"a:80": "b"}),
        ViaError,
        "pseudonyms key is not a host without a port",
    ),
    (lambda: has_loop("", 1), TypeError, "a proxy name must be a str"),  # type: ignore[arg-type]
    (
        lambda: has_loop("", "a b"),
        ViaError,
        "proxy name is not a host or pseudonym with an optional port",
    ),
    (lambda: has_loop("", "a:65536"), ViaError, "proxy name has a port above 65535"),
]
TEXT = "Via values are str; decode the header bytes as latin-1 first"
CASES += [
    (lambda: parse(b"x"), TypeError, TEXT),  # type: ignore[arg-type]
    (lambda: parse(bytearray(b"x")), TypeError, TEXT),  # type: ignore[arg-type]
    (lambda: parse(memoryview(b"x")), TypeError, TEXT),
    (lambda: parse([1]), TypeError, "each Via field line must be a str, not int"),  # type: ignore[list-item]
    (
        lambda: parse(["", type("N" * 50, (), {})()]),
        TypeError,
        "each Via field line must be a str, not " + "N" * 40,
    ),
]

STRICT = [
    (["1.1 a", "1.1 a\x00"], "invalid character '\\x00'", 1, 5),
    (["1.1 a (x"], "unterminated comment", 0, 6),
    (["1.1"], "expected whitespace after the received-protocol", 0, 3),
    (["1.1 a(x)"], "expected whitespace before the comment", 0, 5),
    (["1.1 a b"], "unexpected 'b' after the entry", 0, 6),
    (["x/"], "expected a protocol version after '/'", 0, 2),
    (["/1"], "expected a protocol version", 0, 0),
    (["1.1 a", "", "1.1 "], "expected a received-by host or pseudonym", 2, 4),
]
# Raised only on the lenient path, which drops the entry instead of reporting it: strict
# mode rejects the same characters first (first_invalid) and never reads an IP literal.
UNSURFACED = ["invalid character '\\x01' in a comment", "invalid IP literal"]


@pytest.mark.parametrize(("call", "kind", "message"), CASES)
def test_each_error_has_its_exact_type_and_message(
    call: Callable[[], object], kind: type[Exception], message: str
) -> None:
    with pytest.raises(Exception) as caught:
        call()
    assert type(caught.value) is kind
    assert str(caught.value) == message
    if isinstance(caught.value, ViaError):
        assert (caught.value.line, caught.value.position) == (None, None)


@pytest.mark.parametrize(("lines", "reason", "line", "offset"), STRICT)
def test_each_strict_error_names_its_reason_line_and_offset(
    lines: list[str], reason: str, line: int, offset: int
) -> None:
    with pytest.raises(ViaError) as caught:
        parse(lines, strict=True)
    assert str(caught.value) == f"{reason} (line {line}, offset {offset})"
    assert (caught.value.line, caught.value.position) == (line, offset)
    assert caught.value.args == (str(caught.value),)


def _templates() -> set[str]:
    """A regular expression for every literal message src hands to an exception."""
    found: set[str] = set()
    for path in SRC.glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if not isinstance(node, ast.Call) or not node.args:
                continue
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            if name not in ("TypeError", "ViaError", "_Broken", "Broken", "error"):
                continue
            message = node.args[-1] if name in ("_Broken", "Broken") else node.args[0]
            if isinstance(message, ast.Constant) and isinstance(message.value, str):
                found.add(re.escape(message.value))
            elif isinstance(message, ast.JoinedStr):
                found.add(
                    "".join(
                        re.escape(str(part.value)) if isinstance(part, ast.Constant) else ".+"
                        for part in message.values
                    )
                )
    return found


def test_every_message_in_the_source_is_pinned() -> None:
    pinned = [message for _, _, message in CASES]
    pinned += [f"{reason} (line {line}, offset {offset})" for _, reason, line, offset in STRICT]
    pinned += ["give VALUE arguments or pipe a header block on stdin"]  # test_cli_output.py
    templates = _templates()
    assert len(templates) >= 25
    position = r"( \(line \d+, offset \d+\))?"
    missing = {
        template
        for template in templates
        if not any(re.fullmatch(template + position, text) for text in pinned + UNSURFACED)
    }
    assert not missing


def test_the_unsurfaced_reasons_only_make_lenient_parsing_drop_the_entry() -> None:
    assert [hop.host for hop in parse("1.1 a (\x01), 1.1 [::1, 1.1 b")] == ["b"]
    with pytest.raises(ViaError, match=r"^invalid character '\\x01' \(line 0, offset 7\)$"):
        parse("1.1 a (\x01)", strict=True)
