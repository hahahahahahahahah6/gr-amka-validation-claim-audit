# Greek social security claim audit

This tool compares selected documentation statements about AMKA with static Python call evidence. It does not execute the inspected project or establish whether a number belongs to a real person. Install with `python3 -m pip install .` or run from source:

```sh
PYTHONPATH=src python3 -m gr_amka_validation_claim_audit audit /path/to/project --json
```

The scanner reads the root README and Markdown under docs, excluding fenced blocks. It recognizes fixed wordings; other phrasing and context can be missed. Negative matches take precedence over overlapping positive matches. Calls to `stdnum.gr.amka.validate` or `stdnum.gr.amka.is_valid` and selected generic methods count as evidence; imports alone do not. Calls only in tests reduce a missing-production finding to MEDIUM. Examples, fixtures and documentation source files do not count. Static name resolution cannot prove a call executes or that a generic method checks the intended number. Review findings manually.

Example statements and finding identifiers:

```text
validate amka number
no amka validation
documented-gr-amka-validation-claim-false
documented-no-gr-amka-validation-claim-false
```

`--ignore` suppresses comma-separated finding identifiers and may be repeated. `--fail-on` takes comma-separated finding identifiers. Exit status is 0 for no findings, 2 for findings, and 1 for errors or a finding selected by `--fail-on`. `--verbose` prints diagnostics; with JSON these go to stderr.

For python-stdnum 2.2, the number has 11 digits: six for the birth date (DDMMYY), four for a serial, and a Luhn check digit. The tenth digit indicates sex: odd for M and even for F. The library checks format, length, checksum, then birth date, in that order. It strips spaces and hyphens anywhere during compaction. The module exposes `validate`, `is_valid`, `compact`, `clean`, `get_birth_date`, and `get_gender`, but no `format` or `calc_check_digit`. This scanner does not reimplement it.

Run tests with `python3 -m unittest discover -s tests -v`. Upstream tests skip when python-stdnum is unavailable. The package requires Python 3.9 or newer and has no runtime dependencies.
