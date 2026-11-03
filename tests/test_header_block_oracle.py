"""The header-block reader against an independent oracle written from the RFC 9112 grammar.

The oracle is hand-written in this file from RFC 9112 sections 2.2, 5 and 5.2 and RFC 9110
section 5.6.3 (labelled as derived, not copied). It shares no code with the reader: it
splits the whole block at LF, recognises a Via field line with one regular expression
and replaces each obs-fold by a substitution over the logical line. Seeded generated
blocks draw from the full whitespace alphabet so whitespace rules are pinned as a family.
"""

from __future__ import annotations

import io
import json
import os
import random
import re
import subprocess
import sys
from pathlib import Path

import pytest
from test_sources import _rule

from viaheader import ViaError, parse
from viaheader._cli import main
from viaheader._headers import read_headers

_FIELD = re.compile(r"[Vv][Ii][Aa]:(.*)", re.S)
_FOLD = re.compile(r"[ \t]*\n[ \t]*")
_OUTER_OWS = re.compile(r"\A[ \t]+|[ \t]+\Z")

LATIN1_SPACES = "\t\n\x0b\x0c\r\x1c\x1d\x1e\x1f \x85\xa0"
UNICODE_SPACES = "\u1680\u180e\u2000\u2003\u2007\u200a\u200b\u2028\u2029\u202f\u205f\u3000\ufeff"
NAMES = ["Via", "via", "VIA", "vIa", "Via ", "Via\t", "Via\xa0", "\xa0Via", "\x0bVia", "X-Via"]
NAMES += ["Vias", "Vi", "", "V\u0130a", "Via\u2000", "Via\x85", "HTTP/1.1 200 Via"]
CONTENT = '1.1 a b c ( ) ( ) \\ , , / : 9 HTTP/ "' + "".join(
    map(chr, [*range(0x20), 0x7F, 0xE9, 0xFF])
)
ENDS = ["\n", "\r\n", "\r\n", "\r\r\n", "\n\r"]


def oracle(text: str) -> list[str]:
    """The unfolded Via values of the last response, from the grammar alone."""
    lines = [re.sub(r"\r\Z", "", line) for line in text.split("\n")]
    if text.endswith("\n") or not text:
        lines.pop()  # A final LF ends the last line; nothing follows it.
    at = 0
    while at < len(lines) and lines[at] == "":
        at += 1
    values: list[str] = []
    while True:
        values, active = [], False
        while at < len(lines) and lines[at] != "":
            line = lines[at]
            at += 1
            if line[0] in " \t":
                if active:
                    values[-1] += "\n" + line
                continue
            match = _FIELD.fullmatch(line)
            active = match is not None
            if match is not None:
                values.append(match.group(1))
        while at < len(lines) and lines[at] == "":
            at += 1
        result = [_OUTER_OWS.sub("", _FOLD.sub(" ", value)) for value in values]
        if at >= len(lines) or not lines[at].startswith("HTTP/"):
            return result
        at += 1  # The status line of the next response carries no field.


def _piece(rng: random.Random, spaces: str) -> str:
    alphabet = CONTENT + spaces
    return "".join(rng.choice(alphabet) for _ in range(rng.randrange(0, 14)))


def generate(rng: random.Random, spaces: str) -> str:
    """A block over the alphabet: responses, field lines, folds, line ends and bodies."""
    names = [name for name in NAMES if max(spaces) > "\xff" or max(name, default="") <= "\xff"]
    out = [rng.choice(["", "", "\n", "\r\n\r\n", "\r\n \r\n"])]
    for response in range(rng.randrange(1, 4)):
        if response or rng.random() < 0.5:
            out.append(rng.choice(["HTTP/1.1 200 OK", "HTTP/2 301", "HTTP/"]) + rng.choice(ENDS))
        for _ in range(rng.randrange(0, 7)):
            if rng.random() < 0.35:
                lead = rng.choice([" ", "\t", "  ", " \t", "\t ", rng.choice(spaces)])
                out.append(lead + _piece(rng, spaces) + rng.choice(ENDS))
            else:
                name = rng.choice(names)
                colon = rng.choice([":", ":", ":", "", "::"])
                out.append(name + colon + _piece(rng, spaces) + rng.choice(ENDS))
        out.append(rng.choice(["\n", "\r\n"]) * rng.randrange(1, 3))
    out.append(rng.choice(["", "", "body\nVia: 1.1 forged\n", "HTT", "\rHTTP/1.1 200\n", "x"]))
    text = "".join(out)
    return text[: rng.randrange(len(text) + 1)] if rng.random() < 0.15 else text


@pytest.mark.parametrize("seed", [9112, 9110, 20261102, 7])
def test_text_streams_match_the_oracle(seed: int) -> None:
    rng = random.Random(seed)
    for _ in range(3_000):
        text = generate(rng, LATIN1_SPACES + UNICODE_SPACES)
        assert read_headers(io.StringIO(text)) == oracle(text), repr(text)


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_byte_streams_match_the_oracle(seed: int) -> None:
    rng = random.Random(seed)
    for _ in range(3_000):
        data = generate(rng, LATIN1_SPACES).encode("latin-1")
        assert read_headers(io.BytesIO(data)) == oracle(data.decode("latin-1")), repr(data)


def _expected(values: list[str], strict: bool) -> tuple[int, object]:
    try:
        hops = parse(values, strict=strict)
    except ViaError as error:
        return 1, f"viaheader: {error}\n"
    return 0, [
        {
            "protocol": hop.protocol,
            "version": hop.version,
            "received_by": hop.received_by,
            "host": hop.host,
            "port": hop.port,
            "comment": hop.comment,
        }
        for hop in hops
    ]


@pytest.mark.parametrize("strict", [False, True])
def test_the_command_line_prints_the_hops_of_the_oracle_values(strict: bool) -> None:
    rng = random.Random(110 + strict)
    argv = ["--strict"] if strict else []
    for _ in range(1_500):
        text = generate(rng, LATIN1_SPACES + UNICODE_SPACES)
        out, err = io.StringIO(), io.StringIO()
        status = main(argv, stdin=io.StringIO(text), stdout=out, stderr=err)
        got = json.loads(out.getvalue()) if status == 0 else err.getvalue()
        assert (status, got) == _expected(oracle(text), strict), repr(text)


def test_the_real_command_line_reads_stdin_bytes_like_the_oracle() -> None:
    rng = random.Random(5_9112)
    env = {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}
    for _ in range(8):
        data = generate(rng, LATIN1_SPACES).encode("latin-1")
        result = subprocess.run(
            [sys.executable, "-m", "viaheader"],
            input=data,
            capture_output=True,
            env=env,
            timeout=60,
            check=False,
        )
        assert (result.returncode, result.stderr) == (0, b""), repr(data)
        assert json.loads(result.stdout) == _expected(oracle(data.decode("latin-1")), False)[1]


def test_the_oracle_rules_are_the_fetched_grammar(rfc9110: str, rfc9112: str) -> None:
    assert _rule(rfc9112, "field-line") == 'field-name ":" OWS field-value OWS'
    assert _rule(rfc9112, "obs-fold") == "OWS CRLF RWS"
    assert _rule(rfc9110, "OWS") == "*( SP / HTAB )"
    assert _rule(rfc9110, "RWS") == "1*( SP / HTAB )"
    assert "replace each received obs-fold with one or more SP" in " ".join(rfc9112.split())
    assert "ignore any preceding CR" in " ".join(rfc9112.split())
