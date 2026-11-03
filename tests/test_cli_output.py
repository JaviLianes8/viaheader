"""The command line's exact output: JSON layout, help, usage errors and a closed stdout."""

from __future__ import annotations

import errno
import io
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

from viaheader._cli import main

USAGE = "usage: viaheader [-h] [--strict] [VALUE ...]\n"
DESCRIPTION = (
    "Print the hops of HTTP Via values as JSON. Without VALUE arguments, read a header "
    "block (for example the output of curl -sI) and use its Via lines."
)
SRC = str(Path(__file__).resolve().parents[1] / "src")


def test_hops_print_as_indented_json_with_a_final_newline() -> None:
    out = io.StringIO()
    assert main(["1.1 a:80 (c)", "FTP/2 b"], stdout=out) == 0
    first = '    "protocol": "HTTP",\n    "version": "1.1",\n    "received_by": "a:80",\n'
    first += '    "host": "a",\n    "port": 80,\n    "comment": "c"\n'
    second = '    "protocol": "FTP",\n    "version": "2",\n    "received_by": "b",\n'
    second += '    "host": "b",\n    "port": null,\n    "comment": null\n'
    assert out.getvalue() == "[\n  {\n" + first + "  },\n  {\n" + second + "  }\n]\n"


def test_port_zero_prints_as_zero_not_null() -> None:
    out = io.StringIO()
    main(["1.1 a:0", "1.1 b:"], stdout=out)
    assert '"port": 0,' in out.getvalue() and '"port": null,' in out.getvalue()


def test_no_hops_print_an_empty_list_line() -> None:
    out = io.StringIO()
    assert main([], stdin=io.StringIO(""), stdout=out) == 0
    assert out.getvalue() == "[]\n"


@pytest.mark.parametrize(
    ("argv", "reason"),
    [
        (["--nope"], "unrecognized arguments"),
        (["--strict=1"], "option does not accept a value"),
        (["--help=1"], "option does not accept a value"),
        (["--=private" + "x" * 100_000], "ambiguous option"),
    ],
)
def test_usage_errors_print_usage_and_one_reason(
    argv: list[str], reason: str, capsys: pytest.CaptureFixture[str]
) -> None:
    with pytest.raises(SystemExit) as caught:
        main(argv, stdin=io.StringIO(""), stdout=io.StringIO())
    assert caught.value.code == 2
    assert capsys.readouterr().err == f"{USAGE}viaheader: error: {reason}\n"


def test_a_terminal_without_values_is_a_usage_error(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    class Terminal(io.StringIO):
        def isatty(self) -> bool:
            return True

    monkeypatch.setattr(sys, "stdin", Terminal("Via: 1.1 unread\n"))
    with pytest.raises(SystemExit) as caught:
        main([], stdout=io.StringIO())
    assert caught.value.code == 2
    message = "give VALUE arguments or pipe a header block on stdin"
    assert capsys.readouterr().err == f"{USAGE}viaheader: error: {message}\n"


def test_help_names_the_program_its_arguments_and_their_meaning(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("COLUMNS", "400")
    with pytest.raises(SystemExit) as caught:
        main(["--help"])
    assert caught.value.code == 0
    text = capsys.readouterr().out
    assert text.startswith(USAGE + "\n" + DESCRIPTION + "\n")
    assert re.search(r"^  VALUE +a Via field line value$", text, re.M)
    assert re.search(r"^  --strict +reject values outside RFC 9110$", text, re.M)


def test_a_closed_stdout_pipe_exits_one_without_any_message() -> None:
    env = {**os.environ, "PYTHONPATH": SRC}
    comment = "c" * 300
    block = "".join(f"Via: 1.1 h{index} ({comment})\r\n" for index in range(2_000))
    child = subprocess.Popen(
        [sys.executable, "-m", "viaheader"],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=env,
    )
    assert child.stdin is not None and child.stdout is not None and child.stderr is not None
    child.stdout.close()
    child.stdin.write(block.encode("latin-1"))
    child.stdin.close()
    error = child.stderr.read()
    assert child.wait(timeout=60) == 1
    assert error == b""


@pytest.mark.parametrize(("platform", "status"), [("win32", 1), ("linux", None)])
def test_einval_on_output_is_a_closed_pipe_only_on_windows(
    platform: str, status: int | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    class Closed(io.StringIO):
        def write(self, text: str) -> int:
            raise OSError(errno.EINVAL, "closed")

    monkeypatch.setattr(sys, "platform", platform)
    if status is None:
        with pytest.raises(OSError):
            main(["1.1 a"], stdout=Closed())
    else:
        assert main(["1.1 a"], stdout=Closed()) == status


def test_a_closed_stdout_is_replaced_so_the_final_flush_cannot_fail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    class Closed(io.StringIO):
        def write(self, text: str) -> int:
            raise BrokenPipeError

    closed = Closed()
    monkeypatch.setattr(sys, "stdout", closed)
    assert main(["1.1 a"]) == 1
    assert sys.stdout is not closed
    sys.stdout.write("x")
    other = Closed()
    assert main(["1.1 a"], stdout=other) == 1
    assert sys.stdout is not other
