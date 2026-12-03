"""The renderer's files, for the scripts and tests that read its source.

dash's renderer is dash_render.py -- the import guard and the loader -- and
its parts, the files dash_render_<name>.py beside it that the loader runs,
in order, in one namespace (ARCH-7).  A reader that looked for a text or a
definition in dash_render.py looks in all of them:

    files(root)       the paths, in load order
    names(root)       their base names
    text(root)        their texts joined: one text that holds every
                      definition, and parses (it does not compile: each
                      part states its own __future__ import)
    holder(needle)    the one file whose text holds *needle*
    tests(part)       the test files that hold the tests of a part's
                      functions, so a part's tests are run alone:
                      <pytest> $(<interpreter> scripts/render_parts.py --tests axes)

The parts are read from the loader's own tuple, through
dash_setup_lib.render_files, so nothing of the renderer runs here.
"""
import os
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def files(root=REPO):
    """The renderer's files under *root*, in load order: dash_render.py,
    then its parts."""
    lib = sys.modules.get("dash_setup_lib")
    if lib is None or not hasattr(lib, "render_files"):
        lib = sys.modules.get("_dash_setup_lib_parts")
    if lib is None:
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "_dash_setup_lib_parts", os.path.join(REPO, "dash_setup_lib.py"))
        lib = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(lib)
        sys.modules["_dash_setup_lib_parts"] = lib
    return lib.render_files(os.path.join(root, "dash_render.py"))


def names(root=REPO):
    """The base names of ``files(root)``."""
    return [os.path.basename(p) for p in files(root)]


def text(root=REPO):
    """The texts of ``files(root)``, joined in load order."""
    out = []
    for path in files(root):
        with open(path, encoding="utf-8") as fh:
            out.append(fh.read())
    return "".join(out)


def holder(needle, root=REPO):
    """The path of the one file of ``files(root)`` whose text holds
    *needle*.

    Raises:
        ValueError: No file holds it, or more than one does.
    """
    hit = []
    for path in files(root):
        with open(path, encoding="utf-8") as fh:
            if needle in fh.read():
                hit.append(path)
    if len(hit) != 1:
        raise ValueError("%d of the renderer's files hold %r"
                         % (len(hit), needle[:60]))
    return hit[0]


def tests(part, root=REPO):
    """The test files, sorted, that test/function_test_map.py names for
    the functions the part *part* defines (``"axes"``; ``"loader"`` is
    dash_render.py itself): the tests to run after a change to that part.

    Raises:
        ValueError: The renderer has no such part.
    """
    base = "dash_render.py" if part == "loader" else "dash_render_%s.py" % part
    if base not in names(root):
        raise ValueError("the renderer has no part %r" % part)
    for folder in (os.path.join(root, "scripts", "fncov"),
                   os.path.join(root, "test")):
        if folder not in sys.path:
            sys.path.insert(0, folder)
    import fncov_report
    import function_test_map
    held = fncov_report.render_inventory(os.path.join(root, "dash_render.py"))
    return sorted({node.split("::")[0]
                   for name, node in function_test_map.FUNCTIONS.items()
                   if held.get(name, {}).get("file") == base})


def main(argv=None):
    """``render_parts.py --joined`` writes ``text()`` to standard output:
    the one text the lint target checks, since a name one part uses and
    another defines is undefined in neither file's own sight.
    ``render_parts.py --tests <part>`` writes ``tests(part)``, a file a
    line."""
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 2 and argv[0] == "--tests":
        try:
            sys.stdout.write("".join(t + "\n" for t in tests(argv[1])))
        except ValueError as e:
            sys.stderr.write("render_parts.py: %s\n" % e)
            return 2
        return 0
    if argv != ["--joined"]:
        sys.stderr.write("usage: render_parts.py --joined | --tests <part>\n")
        return 2
    sys.stdout.write(text())
    return 0


if __name__ == "__main__":
    sys.exit(main())
