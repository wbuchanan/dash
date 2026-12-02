"""Helpers of ``test/test_extended_missing.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_extended_missing`` takes
them back by name."""
import os
import sys
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class _Missing:
    """sfi.Missing's numbers: . is 2^1023, .a .. .z the 26 after it."""
    _BASE = 8.98846567431158e307

    @classmethod
    def getValue(cls, val=None):
        if val in (None, "."):
            return cls._BASE
        return float(np.nextafter(cls._BASE, np.inf)) * (
            1 + (ord(val[1]) - ord("a") + 1) * 1e-15)


class _Sfi:
    """A stand-in for Stata's interface holding one numeric variable."""

    def __init__(self, raw):
        fake = self
        self.raw = raw

        class Data:
            @staticmethod
            def getObsTotal():
                return len(fake.raw)

            @staticmethod
            def isVarTypeString(v):
                return False

            @staticmethod
            def getVarType(v):
                return "byte"

            @staticmethod
            def isVarTypeStrL(v):
                return False

            @staticmethod
            def getVarIndex(v):
                return 0

            @staticmethod
            def get(var, missingval="default"):
                if missingval is None:
                    return [None if x >= _Missing._BASE else x
                            for x in fake.raw]
                return list(fake.raw)

            @staticmethod
            def getVarLabel(v):
                return ""

            @staticmethod
            def getFormattedValue(j, i, vl):
                # Stata's display text: a byte .a is "       .a" in %8.0g
                # (sfi's numeric reads give it as ".").
                x = fake.raw[i]
                if x < _Missing._BASE:
                    return "%8.0g" % x
                for c in "abcdefghijklmnopqrstuvwxyz":
                    if x == _Missing.getValue("." + c):
                        return "      ." + c
                return "       ."

        class ValueLabel:
            @staticmethod
            def getVarValueLabel(v):
                return ""

        class SFIToolkit:
            @staticmethod
            def stata(cmd):
                raise AssertionError(cmd)

        self.Data, self.ValueLabel, self.SFIToolkit = Data, ValueLabel, \
            SFIToolkit
        self.Missing = _Missing
