# viaheader 1.0.0 certification report

Branch `release/1.0.0`, PR #3. Certified code at `ffa25c6`; later commits change only this report and the CHANGELOG date.
Base: `09b74be` (0.2.0, the release on PyPI, byte for byte the same as `main`).

## Scorecard (final, at `ffa25c6`)

| # | Item | Verdict | Evidence |
| --- | --- | --- | --- |
| 1 | API reviewed for stability | PASS | Six exported names (`Hop`, `ViaError`, `append`, `build`, `has_loop`, `parse`), signatures, defaults and `Hop` fields pinned in `test_stable_api`; every change from 0.2.0 in CHANGELOG 1.0.0 and GUIDE |
| 2 | `__all__` exact | PASS | `test_contract` checks `__all__` against the public namespace; docs import public names only |
| 3 | Docstrings with runnable examples | PASS | All six names and both `Hop` properties carry `>>>` examples; module doctests, README and GUIDE examples run in `test_docs` |
| 4 | Typed end to end | PASS | `mypy --strict src tests` clean; `py.typed` in the wheel; strict external consumer against the installed wheel in `test_e2e_wheel` |
| 5 | Typed, documented, safe errors | PASS | `ViaError` with `line` and `position`; strict errors name reason, line and offset (`test_messages`); rejected values never echoed, type names cut at 40 characters, CLI usage errors fixed text (`test_safe_errors`) |
| 6 | Contract asserts the full promise | PASS | 427 tests: parsing, building, forwarding, loop detection, header blocks, CLI, failure paths |
| 7 | Real ground truth | PASS | RFC 9110, RFC 9112, RFC 3986 and MDN `content` at commit `ad5b5e3`, fetched and hash-checked against `tests/upstream/MANIFEST.json`; re-fetched 2026-12-11, byte-identical |
| 8 | Real e2e incl. PyPI upgrade | PASS | `test_e2e_wheel` on every interpreter: wheel built, installed in a fresh venv, both CLI entry points by subprocess, a real pipe, then PyPI 0.2.0 installed and upgraded in place with snapshot and pickle checks |
| 9 | Seeded fuzz, no crash, hang or blow-up | PASS | Seeded grammar, header-block and scanner oracles (below), fuzz of client-written prefixes, 256 KiB hostile shapes and comment depth 131,072 |
| 10 | Every interpreter on this PC | PASS | 427 passed, 0 skipped on each of eight builds (table below) |
| 11 | README | PASS | `twine check --strict` PASSED; examples executed; absolute links |
| 12 | CHANGELOG dated 1.0.0 | PASS | `## [1.0.0] - 2026-12-11`, the publish day |
| 13 | pyproject | PASS | 1.0.0, Production/Stable, Python 3.10 to 3.14, MIT, Homepage/Source/Issues/Changelog, keywords, no runtime dependencies |
| 14 | sdist and wheel contents | PASS | Inspected at `ffa25c6` (below) |
| 15 | Gates exit 0 alone | PASS | On a clean clone of `ffa25c6`: `ruff format --check .`, `ruff check .`, `mypy --strict src`, `pytest` each exit 0 (`pytest` alone: 413 passed, 14 skipped, the opt-in fetched-source and wheel tests) |
| 16 | Independent reviewer | PASS | Independent reviewer, 2026-12-11: items 1 to 16, 18 and 19 PASS on the certified code, nothing open |
| 17 | PR, trace guard | PASS | PR #3 from `release/1.0.0`, trace guard CLEAN, squash-merged into `main` as `d7c422c`, published to PyPI as 1.0.0 on 2026-12-11 |
| 18 | Mutation round | PASS | 30 mutations at `ffa25c6`, all killed (table below), including the two survivors of the 2026-12-11 lens E round; earlier rounds: 28 author mutations, 35 in lens rounds 1 and 2, and the ten survivors of lens rounds 3 to 5, each closed by a contract |
| 19 | Five QA lenses | PASS | Independent lenses a to e on 2026-12-11: a, c and e failed the first round (e: 55 of 57 mutations killed), every finding fixed in `ffa25c6` and re-verified PASS; b and d PASS (below) |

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

Clean clone of `ffa25c6`, fresh venv per interpreter, fetched sources enabled,
`VIAHEADER_E2E=1 VIAHEADER_E2E_PYPI=1`:

| Interpreter | Origin | Result |
| --- | --- | --- |
| CPython 3.10.19 | uv build | 427 passed, 0 skipped |
| CPython 3.11.9 | python.org, py launcher | 427 passed, 0 skipped |
| CPython 3.12.12 | uv build | 427 passed, 0 skipped |
| CPython 3.13.2 | `C:\Python313` | 427 passed, 0 skipped |
| CPython 3.13.17 | python.org, py launcher | 427 passed, 0 skipped |
| CPython 3.14.2 | uv build | 427 passed, 0 skipped |
| CPython 3.14.2t (free-threaded) | uv build | 427 passed, 0 skipped |
| CPython 3.14.4 | WSL Ubuntu `python3.14` | 427 passed, 0 skipped |

The four launcher entries that pointed into a deleted scratch folder were not used; the
same versions were run from the uv builds above.

## Archives (item 14)

Built from a clean clone of `ffa25c6`; `twine check --strict` PASSED for both.

- Wheel `viaheader-1.0.0-py3-none-any.whl`, SHA-256
  `0fb75b7b145be0df75d8b35c2ceed3b6601779b41ba9aff07acbc45993a35b97`: twelve modules,
  `py.typed`, entry point, metadata and `licenses/LICENSE`.
- Sdist `viaheader-1.0.0.tar.gz`, SHA-256
  `7e784b93abc39224345f0c257be9ce63df55475d0e060263e8643cef713ad919`: `src`, the tests,
  `tests/upstream/MANIFEST.json` (metadata only), the fetch, check and release scripts,
  README, GUIDE, CHANGELOG, CONTRIBUTING, LICENSE, `requirements-dev.txt` and pyproject.
  No fetched RFC or MDN text, no caches, scratch files or this report.

## Mutation round (item 18), at `ffa25c6`

Each mutation applied alone to a fresh copy of the tree, bytecode writing off, the whole
suite run with `-x` and fetched sources present (CPython 3.13.17). Baseline green before
the round. 30 of 30 killed. V27 and V28 are the two lens E survivors of 2026-12-11,
V29 and V30 undo the two behaviour fixes of that round.

| Id | Mutation | File | Caught by |
| --- | --- | --- | --- |
| V01 | tchar loses `!` | `_chars.py` | `test_grammar_property::test_strict_parser_agrees_with_reference_grammar[9110]` |
| V02 | DEL accepted in field values | `_chars.py` | `test_build::test_a_comment_a_field_value_cannot_carry_is_refused[del\x7f]` |
| V03 | an empty token passes | `_chars.py` | `test_build::test_an_invalid_`received_by`_is_refused[]` |
| V04 | port check accepts letters | `_chars.py` | `test_build::test_an_invalid_`received_by`_is_refused[p:x]` |
| V05 | lenient mode keeps CR | `_scan.py` | `test_parse::test_cr_lf_and_nul_become_spaces_when_lenient` |
| V06 | strict skips the character check | `_scan.py` | `test_cli_folding::test_extra_carriage_return_before_crlf_is_rejected` |
| V07 | recovery searches for the comma one character late | `_scan.py` | `test_fuzz::test_a_client_prefix_never_changes_the_appended_entries` |
| V08 | no whitespace needed before received-by | `_scan.py` | `test_messages::test_each_strict_error_names_its_reason_line_and_offset` |
| V09 | strict accepts a comment glued to received-by | `_scan.py` | `test_grammar_property::test_strict_parser_agrees_with_reference_grammar[9110]` |
| V10 | junk after an entry accepted | `_scan.py` | `test_cli_input::test_errors_go_to_the_given_stream` |
| V11 | strict reads IP literals | `_scan.py` | `test_scan_oracle::test_the_parser_matches_the_reference_scanner[9110-True]` |
| V12 | port digits not consumed | `_scan.py` | `test_build::test_a_round_trip_keeps_the_text` |
| V13 | quoted-pair keeps the backslash | `_comment.py` | `test_build::test_comments_are_escaped_only_where_needed` |
| V14 | unterminated comment breaks at the line end, not its opening | `_comment.py` | `test_cli::test_strict_failure_exits_one_with_the_reason` |
| V15 | nested parenthesis closes the outer comment | `_comment.py` | `test_build::test_comments_are_escaped_only_where_needed` |
| V16 | build writes `HTTP/1.1` instead of `1.1` | `_build.py` | `test_build::test_build_drops_the_http_name_and_wraps_the_comment` |
| V17 | balanced parentheses escaped too | `_build.py` | `test_build::test_comments_are_escaped_only_where_needed` |
| V18 | IPv6 zone accepted in a legacy received-by | `_build.py` | `test_forward::test_an_invalid_name_is_refused[[fe80::1%eth0]]` |
| V19 | port 65536 accepted | `_model.py` | `test_limits::test_ports_are_tcp_port_numbers[p:65536-None]` |
| V20 | `drop_comments` ignored | `_forward.py` | `test_forward::test_drop_comments_removes_received_comments_only` |
| V21 | pseudonym lookup case sensitive | `_forward.py` | `test_docs::test_guide_examples_run` |
| V22 | own hop placed first | `_forward.py` | `test_docs::test_every_readme_example_runs_and_prints_its_comment` |
| V23 | obs-fold joined without a space | `_headers.py` | `test_cli::test_via_lines_joins_folded_lines_and_ignores_other_fields` |
| V24 | field name `Via :` accepted | `_headers.py` | `test_cli_folding::test_whitespace_suffixed_field_name_is_not_via` |
| V25 | only the first header block kept | `_headers.py` | `test_cli_input::test_the_last_response_of_a_redirect_chain_is_used` |
| V26 | every trailing CR stripped, not one | `_headers.py` | `test_cli_folding::test_extra_carriage_return_before_crlf_is_rejected` |
| V27 | build lets LF through in a comment (lens e) | `_build.py` | `test_injection::test_build_refuses_a_lone_cr_lf_or_nul_in_a_comment` |
| V28 | `is_port` accepts Unicode digits (lens e) | `_chars.py` | `test_injection::test_build_refuses_a_port_with_non_ascii_digits[\u0661]` |
| V29 | `ViaError` writes `line None` for a missing line | `_errors.py` | `test_stable_api::test_error_message_names_only_the_parts_that_exist` |
| V30 | `Hop.host` reads a non-string `received_by` | `_model.py` | `test_stable_api::test_host_and_port_of_a_non_string_received_by_are_a_type_error[None]` |

## QA lens round of 2026-12-11 (on `ac361be`)

Lenses b and d passed; lenses a, c and e failed (lens e: 55 of 57 mutations killed). Every
finding, and the non-blocking note of lens b, is fixed in `ffa25c6`, and lenses a, c and e
re-verified it PASS:

- a: README and GUIDE now list the fourth usage error, `give VALUE arguments or pipe a
  header block on stdin` (exit 2, no values and stdin a terminal; on Windows the NUL
  device counts as one).
- a: a directly built `ViaError("m", position=5)` read `m (line None, offset 5)`; the
  message now names only the parts given. Contract
  `test_stable_api::test_error_message_names_only_the_parts_that_exist`: two cases failed
  on `ac361be`, all five pass on `ffa25c6`.
- b (note): GUIDE states that field lines are never joined, a departure from RFC 9110
  section 5.3: `["1.0 a (x", "y)"]` is a strict error although `1.0 a (x, y)` is valid.
- c: `Hop(None, "1.1").host` and `.port` raised `AttributeError`; they now raise
  `TypeError("Hop.received_by must be a str")` as the GUIDE promises. Contract
  `test_stable_api::test_host_and_port_of_a_non_string_received_by_are_a_type_error`:
  four cases failed on `ac361be`, all pass on `ffa25c6`.
- e: two surviving mutations (a lone LF let through a built comment, Unicode digits
  accepted as a port) are killed by `tests/test_injection.py`: lone CR, LF and NUL in
  comments of `build` and `append`, and non-ASCII port digits in `build`, `append`,
  pseudonym keys and `has_loop` names. Both mutations re-applied: the earlier suite
  passed, the new contracts fail (V27, V28).

Every behaviour change is in CHANGELOG 1.0.0, README and GUIDE.

## Earlier QA rounds

Five author-run lens rounds on 2026-11-01 reported findings from lenses a, c and e; each
was fixed with a contract that failed first, and every reported mutation was re-applied
and killed. Fix commits: `5becf58`, `87b79ea`, `5b79529`, `daf9519`, `5725235`, then
`27a5785` (one RFC 9112 field model for header blocks, pinned against oracles) and
`bef2e99` (the reference scanner).
