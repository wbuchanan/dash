"""helpers_of gives a served test class its saved twin's helpers and none
of its tests (test/split_helpers.py)."""
import pytest

from split_helpers import helpers_of


class _Base:
    shared = "base"


@pytest.mark.batch
class _Saved(_Base):
    KIND = "scatter"

    @pytest.fixture
    def spec(self):
        return {"type": self.KIND}

    def _twice(self, x):
        return 2 * x

    def test_saved(self):
        raise AssertionError("a saved-page test must not come along")


def test_helpers_of_keeps_helpers_marks_and_bases_and_drops_tests():
    h = helpers_of(_Saved)
    assert h.__name__ == "_SavedHelpers" and h.__bases__ == (_Base,)
    assert h.KIND == "scatter" and h.shared == "base"
    assert h()._twice(4) == 8
    assert not hasattr(h, "test_saved")
    assert [m.name for m in h.pytestmark] == ["batch"]
    assert "spec" in vars(h)


class TestASubclassUsesTheHelpers(helpers_of(_Saved)):
    def test_the_fixture_and_the_method_work(self, spec):
        assert spec == {"type": "scatter"} and self._twice(1) == 2


# ---- conftest._served_twin_rows: each format's rows in its own file ----

class _Item:
    def __init__(self, nodeid, params=None, guard=False):
        self.nodeid = nodeid
        if params is not None:
            self.callspec = type("CS", (), {"params": params})()
        self._guard = guard

    def get_closest_marker(self, name):
        return object() if self._guard else None


def test_twin_rows_keep_each_formats_rows_in_its_own_file():
    import conftest as C
    entry = {"arg": "mode", "served": ["served"], "saved": ["saved"],
             "other": True}
    listing = {"files": frozenset(["test/test_x_served.py"]),
               "tests": {"test/test_x.py": {"T::test_a": entry,
                                            "test_whole": True}}}
    items = [
        _Item("test/test_x.py::T::test_a[saved]", {"mode": "saved"}),
        _Item("test/test_x.py::T::test_a[served]", {"mode": "served"}),
        _Item("test/test_x_served.py::T::test_a[saved]", {"mode": "saved"}),
        _Item("test/test_x_served.py::T::test_a[served]", {"mode": "served"}),
        # a test written in the served file is not a reused one
        _Item("test/test_x_served.py::T::test_own[saved]", {"mode": "saved"}),
        # a whole entry is the suspension's business, not this rule's
        _Item("test/test_x.py::test_whole"),
        # a guard test keeps its served row while suspended
        _Item("test/test_x.py::T::test_a[served]", {"mode": "served"},
              guard=True),
    ]
    dropped = C._served_twin_rows(None, items, listing)
    assert [i.nodeid for i in dropped] == [
        "test/test_x.py::T::test_a[served]",
        "test/test_x_served.py::T::test_a[saved]"]
    assert len(items) == 5
