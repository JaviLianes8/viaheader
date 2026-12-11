# viaheader 1.0.0 certification report

Branch `release/1.0.0`, PR #3. Certified code at `ac361be`; later commits change this report only.
Base: `09b74be` (0.2.0, the release on PyPI, byte for byte the same as `main`).

## Scorecard (final, at `ac361be`)

| # | Item | Verdict | Evidence |
| --- | --- | --- | --- |
| 1 | API reviewed for stability | PASS | Six exported names (`Hop`, `ViaError`, `append`, `build`, `has_loop`, `parse`), signatures, defaults and `Hop` fields pinned in `test_stable_api`; every change from 0.2.0 in CHANGELOG 1.0.0 and GUIDE |
| 2 | `__all__` exact | PASS | `test_contract` checks `__all__` against the public namespace; docs import public names only |
| 3 | Docstrings with runnable examples | PASS | All six names and both `Hop` properties carry `>>>` examples; module doctests, README and GUIDE examples run in `test_docs` |
| 4 | Typed end to end | PASS | `mypy --strict src tests` clean; `py.typed` in the wheel; strict external consumer against the installed wheel in `test_e2e_wheel` |
| 5 | Typed, documented, safe errors | PASS | `ViaError` with `line` and `position`; strict errors name reason, line and offset (`test_messages`); rejected values never echoed, type names cut at 40 characters, CLI usage errors fixed text (`test_safe_errors`) |
| 6 | Contract asserts the full promise | PASS | 390 tests: parsing, building, forwarding, loop detection, header blocks, CLI, failure paths |
| 7 | Real ground truth | PASS | RFC 9110, RFC 9112, RFC 3986 and MDN `content` at commit `ad5b5e3`, fetched and hash-checked against `tests/upstream/MANIFEST.json`; re-fetched 2026-12-11, byte-identical |
| 8 | Real e2e incl. PyPI upgrade | PASS | `test_e2e_wheel` on every interpreter: wheel built, installed in a fresh venv, both CLI entry points by subprocess, a real pipe, then PyPI 0.2.0 installed and upgraded in place with snapshot and pickle checks |
| 9 | Seeded fuzz, no crash, hang or blow-up | PASS | Seeded grammar, header-block and scanner oracles (below), fuzz of client-written prefixes, 256 KiB hostile shapes and comment depth 131,072 |
| 10 | Every interpreter on this PC | PASS | 390 passed, 0 skipped on each of eight builds (table below) |
| 11 | README | PASS | `twine check --strict` PASSED; examples executed; absolute links |
| 12 | CHANGELOG dated 1.0.0 | PASS | `## [1.0.0] - 2026-11-01` |
| 13 | pyproject | PASS | 1.0.0, Production/Stable, Python 3.10 to 3.14, MIT, Homepage/Source/Issues/Changelog, keywords, no runtime dependencies |
| 14 | sdist and wheel contents | PASS | Inspected at `ac361be` (below) |
| 15 | Gates exit 0 alone | PASS | On a clean clone of `ac361be`: `ruff format --check .`, `ruff check .`, `mypy --strict src`, `pytest` each exit 0 (`pytest` alone: 376 passed, 14 skipped, the opt-in fetched-source and wheel tests) |
| 16 | Independent reviewer | pending | Run by the maintainer |
| 17 | PR, trace guard | pending | PR #3 open from `release/1.0.0`; merge and PyPI publish by the maintainer |
| 18 | Mutation round | PASS | 26 mutations at `ac361be`, all killed (table below); earlier rounds: 28 author mutations, 35 in lens rounds 1 and 2, and the ten survivors of lens rounds 3 to 5, each closed by a contract |
| 19 | Five QA lenses | pending | Run by the maintainer |

## RFC 9110 Via grammar and RFC 9112 field parsing (items 6, 7, 9)

All run in the full suite on every interpreter below, with the fetched texts present:

- `test_sources`: the ABNF of `Via`, `received-protocol`, `received-by`, `pseudonym`,
  `protocol-version` and `comment` is extracted from the fetched RFC 9110 and must equal
  the grammar implemented; tchar, ctext and quoted-pair sets are checked character by
  character; the section 7.6.3 and section 5.6.1.2 examples parse; RFC 3986 `port`; RFC
  9112 obsolete line folding; the MDN examples.
- `test_grammar_property`: the strict parser against a reference grammar built from the
  fetched RFC 9110 rules, 30,000 generated values over three seeds.
- `test_scan_oracle`: strict and lenient parsing against a scanner written separately from
  RFC 9110 sections 5.6.2 to 5.6.5 and 7.6.3 and the documented recovery rules, 24,000
  generated field-line lists over three seeds and both modes (hops, or line and offset of
  the strict error).
- `test_header_block_oracle`: header blocks read as text and as bytes against an oracle of
  the RFC 9112 field model (`field-line`, `obs-fold`, CR before LF, last response of a
  chain), 21,000 generated streams, plus the CLI in both modes and the real command line
  reading stdin bytes; `test_the_oracle_rules_are_the_fetched_grammar` ties the oracle to
  the RFC 9112 and RFC 9110 text.
- `test_received_by_oracle`: received-by validation against an oracle written from RFC 9110
  section 7.6.3, with the RFC 7230 IP-literal form checked by `ipaddress`.

## Interpreters (items 8, 10)

Clean clone of `ac361be`, fresh venv per interpreter, fetched sources enabled,
`VIAHEADER_E2E=1 VIAHEADER_E2E_PYPI=1`:

| Interpreter | Origin | Result |
| --- | --- | --- |
| CPython 3.10.19 | uv build | 390 passed, 0 skipped |
| CPython 3.11.9 | python.org, py launcher | 390 passed, 0 skipped |
| CPython 3.12.12 | uv build | 390 passed, 0 skipped |
| CPython 3.13.2 | `C:\Python313` | 390 passed, 0 skipped |
| CPython 3.13.17 | python.org, py launcher | 390 passed, 0 skipped |
| CPython 3.14.2 | uv build | 390 passed, 0 skipped |
| CPython 3.14.2t (free-threaded) | uv build | 390 passed, 0 skipped |
| CPython 3.14.4 | WSL Ubuntu `python3.14` | 390 passed, 0 skipped |

The four launcher entries that pointed into a deleted scratch folder were not used; the
same versions were run from the uv builds above.

## Archives (item 14)

Built from a clean clone of `ac361be`; `twine check --strict` PASSED for both.

- Wheel `viaheader-1.0.0-py3-none-any.whl`, SHA-256
  `e652f2140c5b07e0dea30e97da792a52790b2f321cd5cf60d62b1be28298dcb2`: twelve modules,
  `py.typed`, entry point, metadata and `licenses/LICENSE`.
- Sdist `viaheader-1.0.0.tar.gz`, SHA-256
  `95cc5ef261acbbbcd407f8a10075b8c9121b67da307b2c01b4ae4de568470ab4`: `src`, the tests,
  `tests/upstream/MANIFEST.json` (metadata only), the fetch, check and release scripts,
  README, GUIDE, CHANGELOG, CONTRIBUTING, LICENSE, `requirements-dev.txt` and pyproject.
  No fetched RFC or MDN text, no caches, scratch files or this report.

## Mutation round (item 18), at `ac361be`

Each mutation applied alone to a fresh copy of the tree, bytecode writing off, the whole
suite run with `-x` and fetched sources present (CPython 3.13.17). Baseline green before
the round. 26 of 26 killed.

| Id | Mutation | File | Caught by |
| --- | --- | --- | --- |
| V01 | tchar loses `!` | `_chars.py` | `test_grammar_property::test_strict_parser_agrees_with_reference_grammar` |
| V02 | DEL accepted in field values | `_chars.py` | `test_build::test_a_comment_a_field_value_cannot_carry_is_refused` |
| V03 | an empty token passes | `_chars.py` | `test_build::test_an_invalid_received_by_is_refused` |
| V04 | port check accepts letters | `_chars.py` | `test_build::test_an_invalid_received_by_is_refused[p:x]` |
| V05 | lenient mode keeps CR | `_scan.py` | `test_parse::test_cr_lf_and_nul_become_spaces_when_lenient` |
| V06 | strict skips the character check | `_scan.py` | `test_cli_folding::test_extra_carriage_return_before_crlf_is_rejected` |
| V07 | recovery searches for the comma one character late | `_scan.py` | `test_fuzz::test_a_client_prefix_never_changes_the_appended_entries` |
| V08 | no whitespace needed before received-by | `_scan.py` | `test_messages::test_each_strict_error_names_its_reason_line_and_offset` |
| V09 | strict accepts a comment glued to received-by | `_scan.py` | `test_grammar_property::test_strict_parser_agrees_with_reference_grammar` |
| V10 | junk after an entry accepted | `_scan.py` | `test_cli_input::test_errors_go_to_the_given_stream` |
| V11 | strict reads IP literals | `_scan.py` | `test_scan_oracle::test_the_parser_matches_the_reference_scanner` |
| V12 | port digits not consumed | `_scan.py` | `test_build::test_a_round_trip_keeps_the_text` |
| V13 | quoted-pair keeps the backslash | `_comment.py` | `test_build::test_comments_are_escaped_only_where_needed` |
| V14 | unterminated comment breaks at the line end, not its opening | `_comment.py` | `test_cli::test_strict_failure_exits_one_with_the_reason` |
| V15 | nested parenthesis closes the outer comment | `_comment.py` | `test_build::test_comments_are_escaped_only_where_needed` |
| V16 | build writes `HTTP/1.1` instead of `1.1` | `_build.py` | `test_build::test_build_drops_the_http_name_and_wraps_the_comment` |
| V17 | balanced parentheses escaped too | `_build.py` | `test_build::test_comments_are_escaped_only_where_needed` |
| V18 | IPv6 zone accepted in a legacy received-by | `_build.py` | `test_forward::test_an_invalid_name_is_refused[[fe80::1%eth0]]` |
| V19 | port 65536 accepted | `_model.py` | `test_limits::test_ports_are_tcp_port_numbers[p:65536-None]` |
| V20 | `drop_comments` ignored | `_forward.py` | `test_forward::test_drop_comments_removes_received_comments_only` |
| V21 | pseudonym lookup case sensitive | `_forward.py` | `test_docs::test_every_readme_example_runs_and_prints_its_comment` |
| V22 | own hop placed first | `_forward.py` | `test_docs::test_every_readme_example_runs_and_prints_its_comment` |
| V23 | obs-fold joined without a space | `_headers.py` | `test_cli::test_via_lines_joins_folded_lines_and_ignores_other_fields` |
| V24 | field name `Via :` accepted | `_headers.py` | `test_cli_folding::test_whitespace_suffixed_field_name_is_not_via` |
| V25 | only the first header block kept | `_headers.py` | `test_cli_input::test_the_last_response_of_a_redirect_chain_is_used` |
| V26 | every trailing CR stripped, not one | `_headers.py` | `test_cli_folding::test_extra_carriage_return_before_crlf_is_rejected` |

## Earlier QA rounds

Five author-run lens rounds on 2026-11-01 reported findings from lenses a, c and e; each
was fixed with a contract that failed first, and every reported mutation was re-applied
and killed. Fix commits: `5becf58`, `87b79ea`, `5b79529`, `daf9519`, `5725235`, then
`27a5785` (one RFC 9112 field model for header blocks, pinned against oracles) and
`bef2e99` (the reference scanner). The independent lens verdicts (item 19) and the
reviewer (item 16) are pending.
