"""Received-by validation against an oracle written from the grammar, through the public API.

Hand-written from RFC 9110 section 7.6.3 (received-by = pseudonym [ ":" port ], pseudonym =
token, port = *DIGIT) and, for names a proxy compares or renames, the RFC 7230 IP-literal
form "[" IPv6address "]" [ ":" port ] without a zone. Labelled as derived, not copied.
"""

from __future__ import annotations

import ipaddress
import random
import re
import string

import pytest

from viaheader import Hop, ViaError, append, build, has_loop

TOKEN = re.compile(r"[!#$%&'*+\-.^_`|~0-9A-Za-z]+")
PIECES = ["[", "]", ":", "%", "::1", "fe80::1", "::ffff:1.2.3.4", "1.2.3.4", "a", "Z", "0"]
PIECES += ["65535", "65536", "00080", "-", ".", "_", "~", "!", " ", "/", "eth0", "v", "@", ","]


def _ipv6(text: str) -> bool:
    try:
        ipaddress.IPv6Address(text)
    except ValueError:
        return False
    return "%" not in text


def oracle(text: str, legacy: bool) -> tuple[bool, str | None]:
    """Whether ``text`` is a received-by, and its port digits (None when absent)."""
    match = re.fullmatch(r"\[([^\]]*)\](?::([0-9]*))?", text)
    if legacy and match is not None and _ipv6(match.group(1)):
        return True, match.group(2)
    host, colon, port = text.partition(":")
    ok = TOKEN.fullmatch(host) is not None and all(c in string.digits for c in port)
    return ok, port if colon else None


def generate(rng: random.Random) -> str:
    if rng.random() < 0.4:
        inside = "".join(rng.choice(PIECES) for _ in range(rng.randrange(0, 3)))
        tail = "".join(rng.choice(PIECES) for _ in range(rng.randrange(0, 3)))
        return "[" + inside + "]" + tail
    return "".join(rng.choice(PIECES) for _ in range(rng.randrange(0, 6)))


@pytest.mark.parametrize("seed", [7_6_3, 7230, 9110])
def test_build_accepts_exactly_the_rfc_9110_received_by(seed: int) -> None:
    rng = random.Random(seed)
    for _ in range(3_000):
        text = generate(rng)
        valid, _ = oracle(text, legacy=False)
        try:
            written = build([Hop(text, "1.1")])
        except ViaError as error:
            assert not valid, text
            assert str(error) == "received-by is not a token with an optional port"
        else:
            assert valid and written == "1.1 " + text, text


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_has_loop_accepts_exactly_the_names_of_the_oracle(seed: int) -> None:
    rng = random.Random(seed)
    for _ in range(3_000):
        text = generate(rng)
        valid, port = oracle(text, legacy=True)
        too_big = valid and bool(port) and int(port or "0") > 65535
        try:
            found = has_loop("1.1 other", text)
        except ViaError as error:
            assert not valid or too_big, text
            reason = "proxy name is not a host or pseudonym with an optional port"
            if valid:
                reason = "proxy name has a port above 65535"
            assert str(error) == reason, text
        else:
            assert valid and not too_big and found is False, text


@pytest.mark.parametrize("seed", [4, 5])
def test_pseudonym_keys_are_exactly_the_hosts_without_a_port(seed: int) -> None:
    rng = random.Random(seed)
    for _ in range(3_000):
        text = generate(rng)
        valid, port = oracle(text, legacy=True)
        try:
            append(None, Hop("me", "1"), pseudonyms={text: "p"})
        except ViaError as error:
            assert not valid or port is not None, text
            assert str(error) == "pseudonyms key is not a host without a port"
        else:
            assert valid and port is None, text
