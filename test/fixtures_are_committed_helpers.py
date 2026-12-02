"""Helpers of ``test/test_fixtures_are_committed.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_fixtures_are_committed`` takes
them back by name."""
#: The five _meta keys every JSON fixture carries (WP-32 regenerated the 50
#: that lacked one through their generators).
META_KEYS = ("stata_version", "born_date", "dash_commit", "extracted",
             "source")
