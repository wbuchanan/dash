"""Helpers of ``test/test_stata_ticks.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_stata_ticks`` takes
them back by name."""
import os
import re
import sys
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, ".."))
sys.path.insert(0, _HERE)
import dash_render as dr  # noqa: E402
#: The smallest value sfi reads as a Stata missing value.
_STATA_MISSING = 8.98846567431158e307


class _FakeStata:
    """A stand-in ``sfi`` whose ``SFIToolkit.stata`` is callable: it records
    each command and answers ``capture _natscale a b n`` with *answer(a, b,
    n)* -- ``(r(min), r(max), r(delta), r(n))``, or None for rc 459 with
    r() cleared.  *fail* raises inside ``stata`` for a command holding it."""

    def __init__(self, answer=None, fail=None):
        self.cmds = []
        sc, gl, st = {}, {}, {"rc": 0}
        me = self

        def stata(cmd):
            me.cmds.append(cmd)
            if fail and fail in cmd:
                raise RuntimeError("stata failed")
            m = re.match(r"capture _natscale (\S+) (\S+) (\d+)\Z", cmd)
            if m or cmd.startswith("capture _tsnatscale "):
                for k in ("min", "max", "delta", "n"):
                    sc.pop("r(%s)" % k, None)
                gl.pop("r(list)", None)
                got = (answer(float(m.group(1)), float(m.group(2)),
                              int(m.group(3))) if m and answer else None)
                st["rc"] = 459 if got is None else 0
                if got is not None:
                    sc.update(zip(("r(min)", "r(max)", "r(delta)", "r(n)"),
                                  got))
                return
            m = re.match(r"scalar (__dashrc[0-9a-f]+) = _rc\Z", cmd)
            if m:
                sc[m.group(1)] = float(st["rc"])
                return
            m = re.match(r"capture scalar drop (\S+)\Z", cmd)
            if m:
                sc.pop(m.group(1), None)

        class SFIToolkit:
            pass

        SFIToolkit.stata = staticmethod(stata)

        class Scalar:
            getValue = staticmethod(lambda n: sc.get(n))

        class Macro:
            getGlobal = staticmethod(lambda n: gl.get(n, ""))
            getLocal = staticmethod(lambda n: "")
            setGlobal = staticmethod(lambda n, v: gl.__setitem__(n, v))

        class Missing:
            isMissing = staticmethod(
                lambda v: v is not None and abs(v) >= _STATA_MISSING)

        self.SFIToolkit, self.Scalar, self.Macro = SFIToolkit, Scalar, Macro
        self.Missing = Missing
        self._sc, self._gl, self._st = sc, gl, st


def _ends(a, b, n):
    """An answer no model gives: the range's two ends."""
    return (a, b, b - a, 2.0)


def _oracle_reset(on=False):
    dr._DASH_STATA_ORACLE.update(on=on, calls=0, cache={}, rows=[])
