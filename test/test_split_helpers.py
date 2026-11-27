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
