"""build, append and has_loop refuse line breaks in comments and non-ASCII port digits."""

from __future__ import annotations

import pytest

from viaheader import Hop, ViaError, append, build, has_loop

BREAKS = ["a\nX-Admin: 1", "a\rX-Admin: 1", "\n", "\r", "a\r\nX-Admin: 1", "a\x00b"]
# U+0661 ARABIC-INDIC DIGIT ONE, U+FF11 FULLWIDTH DIGIT ONE, U+00B9 SUPERSCRIPT ONE
FOREIGN_DIGITS = ["\u0661", "\uff11", "\u00b9", "8\u0660"]


@pytest.mark.parametrize("comment", BREAKS)
def test_build_refuses_a_lone_cr_lf_or_nul_in_a_comment(comment: str) -> None:
    with pytest.raises(ViaError, match="cannot carry"):
        build([Hop("p", "1.1", comment=comment)])


@pytest.mark.parametrize("comment", BREAKS)
def test_append_refuses_a_lone_cr_lf_or_nul_in_its_own_comment(comment: str) -> None:
    with pytest.raises(ViaError, match="cannot carry"):
        append("1.0 a", Hop("p", "1.1", comment=comment))


@pytest.mark.parametrize("digit", FOREIGN_DIGITS)
def test_build_refuses_a_port_with_non_ascii_digits(digit: str) -> None:
    with pytest.raises(ViaError, match="received-by is not a token"):
        build([Hop(f"edge:{digit}", "1.1")])


@pytest.mark.parametrize("digit", FOREIGN_DIGITS)
def test_append_refuses_its_own_port_with_non_ascii_digits(digit: str) -> None:
    with pytest.raises(ViaError, match="received-by is not a token"):
        append(None, Hop(f"edge:{digit}", "1.1"))


@pytest.mark.parametrize("digit", FOREIGN_DIGITS)
def test_a_pseudonyms_key_with_non_ascii_port_digits_is_refused(digit: str) -> None:
    with pytest.raises(ViaError, match="pseudonyms key is not a host without a port"):
        append("1.1 edge", Hop("me", "1.1"), pseudonyms={f"edge:{digit}": "fw"})


@pytest.mark.parametrize("digit", FOREIGN_DIGITS)
def test_has_loop_refuses_a_name_with_non_ascii_port_digits(digit: str) -> None:
    with pytest.raises(ViaError, match="proxy name is not a host or pseudonym"):
        has_loop("1.1 edge", f"edge:{digit}")
