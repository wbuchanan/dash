"""Helpers of ``test/test_scheme_review_fixes.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_scheme_review_fixes`` takes
them back by name."""
import os
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)


def _user_scheme(tmp_path, monkeypatch, name, lines):
    """Write a self-contained user .scheme file and make its directory the
    working directory, which is where a file reference is looked for."""
    path = tmp_path / name
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return name
