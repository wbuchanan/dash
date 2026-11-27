"""Sharing a test class's helpers with the file its served tests moved to.

The tests of the served application live in ``test_<x>_served.py`` beside
the saved page's ``test_<x>.py`` (split 27nov2026).  Where a class held
both kinds, its served tests moved and its helpers -- fixtures, setup
methods, class attributes, marks -- stayed.  The served file's class takes
them from here, without taking the saved page's tests along.
"""


def helpers_of(cls):
    """A class holding everything *cls* itself defines but its tests (no
    attribute whose name starts with ``test``), under *cls*'s bases."""
    body = {k: v for k, v in vars(cls).items()
            if not k.startswith("test") and k not in ("__dict__", "__weakref__")}
    return type(cls.__name__ + "Helpers", cls.__bases__, body)
