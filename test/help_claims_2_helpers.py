"""Helpers of ``test/test_help_claims_2.py`` that other test files use.

Kept here once (ARCH-6): a helper is never repeated from file to file;
``test_help_claims_2`` takes them back by name."""


def _sub(tmp_path, name):
    p = tmp_path / name
    p.mkdir(exist_ok=True)
    return p
