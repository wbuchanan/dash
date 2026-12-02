"""Helpers of ``test/test_tracking_documents.py`` that other test files use.

Moved here whole (ARCH-6) so that a test file imports helpers from a
helper module, never from another test file; ``test_tracking_documents`` takes
them back by name."""
import ast
import os
import re
_HERE = os.path.dirname(os.path.abspath(__file__))
_ENTRY = re.compile(r"^- \[(?P<mark>[ x])\] Title: (?P<title>\S.*)$")
_FIELD = re.compile(r"^  - (?P<name>File Names and Line Numbers|Description|"
                    r"Suggested fix|Resolution)(?P<qual> \([^()\n]*\))?: \S")


def _parse_bugs(text):
    """(entries, problems) for a BUGS.md text.

    An entry is a dict: ``line`` (1-based), ``closed``, ``title``,
    ``fields`` (name -> its text, continuation lines included), ``order``
    (the field names as they appear) and ``text`` (the whole entry).  A
    problem is a string naming a line that belongs to no entry or a line
    that looks like an entry and is not one.
    """
    entries, problems, cur, last = [], [], None, None
    for n, ln in enumerate(text.split("\n"), 1):
        m = _ENTRY.match(ln)
        if m:
            cur = {"line": n, "closed": m.group("mark") == "x",
                   "title": m.group("title").strip(), "fields": {},
                   "order": [], "lines": [ln]}
            entries.append(cur)
            last = None
            continue
        if not ln.strip():
            continue
        if ln.startswith("- ") or ln.startswith("-["):
            problems.append("line %d is not an entry header of the form "
                            "'- [x] Title: ...' or '- [ ] Title: ...': %r"
                            % (n, ln[:80]))
            cur = None
            continue
        if cur is None:
            problems.append("line %d belongs to no entry: %r" % (n, ln[:80]))
            continue
        cur["lines"].append(ln)
        f = _FIELD.match(ln)
        if f:
            last = f.group("name")
            cur["order"].append(last)
            cur["fields"][last] = cur["fields"].get(last, "") + ln
        elif ln.startswith("  - "):
            last = None            # a note between fields, allowed
        elif ln.startswith("    ") and last is not None:
            cur["fields"][last] += "\n" + ln
        elif not ln.startswith("    "):
            problems.append("line %d of the entry at line %d is neither a "
                            "field, a note nor a continuation: %r"
                            % (n, cur["line"], ln[:80]))
    for e in entries:
        e["text"] = "\n".join(e.pop("lines"))
    return entries, problems


def _test_files():
    return {f for f in os.listdir(_HERE)
            if os.path.isfile(os.path.join(_HERE, f))}


def _python_names(path):
    """{class name: set of method names, inherited from same-module bases
    included}, and the set of module-level function names."""
    with open(path, encoding="utf-8") as fh:
        tree = ast.parse(fh.read())
    own, bases, funcs = {}, {}, set()
    for node in tree.body:
        if isinstance(node, ast.ClassDef):
            own[node.name] = {b.name for b in node.body
                              if isinstance(b, (ast.FunctionDef,
                                                ast.AsyncFunctionDef))}
            bases[node.name] = [b.id for b in node.bases
                                if isinstance(b, ast.Name)]
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            funcs.add(node.name)

    # A served file (test_x_served.py) takes bases and reused tests from
    # its twin, test_x.py (split 27nov2026): a base it does not define is
    # looked up there, and ``test_a = _src.C.test_a`` in a class body
    # names a test of the class.
    twin = {}
    if path.endswith("_served.py") and os.path.isfile(
            path[:-len("_served.py")] + ".py"):
        twin = _python_names(path[:-len("_served.py")] + ".py")[0]
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                own[node.name] |= {
                    t.id for b in node.body if isinstance(b, ast.Assign)
                    for t in b.targets if isinstance(t, ast.Name)
                    and t.id.startswith("test")}
            elif isinstance(node, ast.Assign):
                funcs |= {t.id for t in node.targets
                          if isinstance(t, ast.Name) and t.id.startswith("test")}

    def methods(cls, seen=()):
        out = set(own.get(cls, ()))
        for b in bases.get(cls, ()):
            if b in own and b not in seen:
                out |= methods(b, seen + (cls,))
            elif b not in own:
                out |= twin.get(b, set())
        return out

    return {c: methods(c) for c in own}, funcs
_DISPLAY = re.compile(
    r"\bdi(?:s(?:p(?:l(?:a(?:y)?)?)?)?)?[ \t]+(?:as[ \t]+\w+[ \t]+)?`?\"")
_CASE_ID = re.compile(r"(?<![A-Za-z0-9_-])([A-Z][A-Z0-9]{0,5}(?:-[A-Z]+)*"
                      r"-\d{1,3}[a-z]?)(?![A-Za-z0-9_])")


def _code_lines(text):
    for ln in text.split("\n"):
        s = ln.lstrip()
        if s.startswith("*") or s.startswith("//"):
            continue
        yield ln


def _displayed_cases(text):
    """The case ids a certification script displays: a display statement
    whose string starts with the id (then " PASS", a space or a colon),
    or a call whose first argument is the id to a program the script
    defines that displays its first argument followed by " PASS" -- itself
    or through another such program it hands the argument to."""
    ids = set()
    lines = list(_code_lines(text))
    for ln in lines:
        for m in _DISPLAY.finditer(ln):
            c = _CASE_ID.match(ln, m.end())
            if c and re.match(r"(?: PASS|[ \t:])", ln[c.end():]):
                ids.add(c.group(1))
    progs, prog, body = {}, None, []
    for ln in lines:
        m = re.match(r"^\s*program\s+(?:define\s+)?(\w+)", ln)
        if m:
            prog, body = m.group(1), []
            continue
        if prog and re.match(r"^\s*end\s*$", ln):
            src = "\n".join(body)
            args = re.search(r"^\s*args\s+(\w+)", src, re.M)
            progs[prog] = (args.group(1) if args else "1", src)
            prog = None
            continue
        if prog:
            body.append(ln)
    helpers = {p for p, (first, src) in progs.items()
               if re.search(r"`%s'\s+PASS" % re.escape(first), src)}
    grew = True
    while grew:
        grew = False
        for p, (first, src) in progs.items():
            if p in helpers:
                continue
            for q in re.findall(r"^\s*(\w+)\s+\"?`%s'\"?(?=\s|$)"
                                % re.escape(first), src, re.M):
                if q in helpers:
                    helpers.add(p)
                    grew = True
                    break
    for ln in lines:
        m = re.match(r"^\s*(\w+)\s+\"?([A-Z][A-Z0-9]{0,5}(?:-[A-Z]+)*"
                     r"-\d{1,3}[a-z]?)\"?(?=\s|$)", ln)
        if m and m.group(1) in helpers:
            ids.add(m.group(2))
    return ids
_FILE_REF = re.compile(r"(?<![\w/.-])(?:test/)?(test_\w+\.(?:py|cscript|do))"
                       r"(?!\w)")
_NODE_REF = re.compile(r"(test_\w+\.py)::(\w+)(?:::(\w+))?")
_CLASS_REF = re.compile(r"(?<![\w.])(Test[A-Z]\w+)")


def _acknowledged_gone(text, name):
    return re.search(re.escape(name) + r"[`']?\s+no longer exists", text)


def _references(entry_text, on_disk):
    """(found, dangling) test references in an entry's text.  *found* is
    the list of references that resolve; *dangling* the ones that do not
    and that the entry does not record as gone."""
    found, dangling = [], []
    for f in sorted(set(_FILE_REF.findall(entry_text))):
        if f in on_disk["files"]:
            found.append(f)
        elif not _acknowledged_gone(entry_text, f):
            dangling.append(f)
    for f, a, b in _NODE_REF.findall(entry_text):
        node = "::".join(x for x in (f, a, b) if x)
        classes, funcs = on_disk["py"].get(f, ({}, set()))
        # file::Class::test, file::Class, file::function -- or
        # file::test for a test inside a class the entry did not name,
        # which names a test that exists, if not its pytest node id.
        ok = ((a in classes and (not b or b in classes[a]))
              or (not b and (a in funcs
                             or any(a in m for m in classes.values()))))
        if ok:
            found.append(node)
        elif not _acknowledged_gone(entry_text, b or a):
            dangling.append(node)
    for c in sorted(set(_CLASS_REF.findall(entry_text))):
        if c not in on_disk["classes"] and not _acknowledged_gone(
                entry_text, c):
            dangling.append(c)
    for c in sorted(set(_CASE_ID.findall(entry_text))):
        if c in on_disk["cases"]:
            found.append(c)
    return found, dangling
#: GAPS4 (.ultraplan/sections/index.md PD-1..PD-4, Appendix A): the open
#: BUGS.md entry of each of the 236 registered items, by lead id, with its
#: exact title, one key per line in Appendix A order.  An item's closing
#: commit closes its entry in place and deletes its own key line.
#: GAPS4_WP and GAPS4_SECTION are permanent: each id's WP and section.
GAPS4_OPEN = {
}
GAPS4_WP = {
    'TR-2': 'WP-33',
    'TR-11': 'WP-33',
    'TR-23': 'WP-33',
    'BY-23': 'WP-33',
    'stat:PT-23': 'WP-33',
    'CV-16': 'WP-33',
    'syn:SD-20': 'WP-33',
    'GW-11': 'WP-33',
    'BY-24': 'WP-33',
    'AX-4': 'WP-34',
    'AX-2': 'WP-34',
    'AX-1': 'WP-34',
    'VF-2': 'WP-34',
    'VF-3': 'WP-34',
    'PIC-1': 'WP-34',
    'PIC-3': 'WP-34',
    'TR-4': 'WP-34',
    'DG-3': 'WP-34',
    'AX-3': 'WP-34',
    'plot:PT-13': 'WP-34',
    'MS-1': 'WP-35',
    'syn:SD-3': 'WP-35',
    'stat:PT-7': 'WP-35',
    'syn:SD-5': 'WP-35',
    'stat:PT-1': 'WP-35',
    'stat:PT-2': 'WP-35',
    'stat:PT-5': 'WP-35',
    'stat:PT-13': 'WP-35',
    'syn:SD-20a': 'WP-35',
    'syn:SD-20b': 'WP-35',
    'syn:SD-20c': 'WP-35',
    'syn:SD-20d': 'WP-35',
    'syn:SD-20e': 'WP-35',
    'stat:PT-6': 'WP-35',
    'stat:PT-8': 'WP-35',
    'stat:PT-9': 'WP-35',
    'stat:PT-14': 'WP-35',
    'basic:PT-8': 'WP-35',
    'basic:PT-9': 'WP-35',
    'basic:PT-13': 'WP-35',
    'DT-15': 'WP-35',
    'syn:SD-7': 'WP-35',
    'syn:SD-8': 'WP-35',
    'GW-2': 'WP-35',
    'GW-3': 'WP-35',
    'GW-4': 'WP-35',
    'sil:SD-8': 'WP-35',
    'syn:SD-22': 'WP-35',
    'DT-19': 'WP-35',
    'plot:PT-3': 'WP-35',
    'plot:PT-4': 'WP-35',
    'syn:SD-1': 'WP-35',
    'syn:SD-13': 'WP-35',
    'plat:PT-1': 'WP-36',
    'plat:PT-5': 'WP-36',
    'plat:PT-4': 'WP-36',
    'plat:PT-2': 'WP-36',
    'plat:PT-11': 'WP-36',
    'plat:PT-12': 'WP-36',
    'plat:PT-6': 'WP-36',
    'plat:PT-16': 'WP-36',
    'plat:PT-14': 'WP-36',
    'DG-14': 'WP-36',
    'DG-1': 'WP-37',
    'DG-5': 'WP-37',
    'TR-13': 'WP-37',
    'TR-13a': 'WP-37',
    'DG-8': 'WP-37',
    'stat:PT-12': 'WP-37',
    'stat:PT-16': 'WP-37',
    'DT-26': 'WP-37',
    'stat:PT-21': 'WP-37',
    'syn:SD-17': 'WP-38',
    'GW-12': 'WP-38',
    'ECO-1': 'WP-38',
    'ECO-4': 'WP-38',
    'GW-13': 'WP-38',
    'GW-14': 'WP-38',
    'GW-15': 'WP-38',
    'GW-16': 'WP-38',
    'GW-9': 'WP-38',
    'ECO-5': 'WP-38',
    'ECO-15': 'WP-38',
    'ECO-7': 'WP-38',
    'plat:PT-8': 'WP-40',
    'plat:PT-7': 'WP-40',
    'plat:PT-9': 'WP-40',
    'plat:PT-10': 'WP-40',
    'stat:PT-15': 'WP-40',
    'sil:SD-1': 'WP-40',
    'AX-16': 'WP-40',
    'sil:SD-11': 'WP-40',
    'sil:SD-12': 'WP-40',
    'sil:SD-13': 'WP-40',
    'BY-28': 'WP-41',
    'BY-1': 'WP-41',
    'BY-24a': 'WP-41',
    'BY-2': 'WP-41',
    'BY-27': 'WP-41',
    'BY-3': 'WP-41',
    'BY-4': 'WP-41',
    'BY-5': 'WP-41',
    'BY-6': 'WP-41',
    'BY-32': 'WP-41',
    'BY-12': 'WP-41',
    'BY-13': 'WP-41',
    'BY-14': 'WP-41',
    'BY-10': 'WP-41',
    'BY-16': 'WP-41',
    'BY-18': 'WP-41',
    'VF-6': 'WP-41',
    'GW-5': 'WP-41',
    'sil:SD-7': 'WP-41',
    'PIC-13': 'WP-41',
    'BY-7': 'WP-41',
    'TR-19': 'WP-41',
    'CV-8': 'WP-42',
    'CV-8a': 'WP-42',
    'CV-1': 'WP-42',
    'CV-3': 'WP-42',
    'CV-4': 'WP-42',
    'CV-2': 'WP-42',
    'CV-5': 'WP-42',
    'CV-6': 'WP-42',
    'CV-7': 'WP-42',
    'CV-11': 'WP-42',
    'CV-9': 'WP-42',
    'CV-10': 'WP-42',
    'CV-14': 'WP-42',
    'CV-15': 'WP-42',
    'LT-12': 'WP-42',
    'AX-12': 'WP-42',
    'sil:SD-4': 'WP-42',
    'CV-17': 'WP-42',
    'LT-22': 'WP-42',
    'LT-1': 'WP-43',
    'LT-4': 'WP-43',
    'LT-2': 'WP-43',
    'LT-3': 'WP-43',
    'LT-5': 'WP-43',
    'LT-6': 'WP-43',
    'LT-7': 'WP-43',
    'LT-8': 'WP-43',
    'LT-9': 'WP-43',
    'LT-10': 'WP-43',
    'LT-11': 'WP-43',
    'LT-13': 'WP-43',
    'LT-14': 'WP-43',
    'LT-15': 'WP-43',
    'LT-16': 'WP-43',
    'LT-17': 'WP-43',
    'LT-18': 'WP-43',
    'LT-19': 'WP-43',
    'LT-20': 'WP-43',
    'LT-21': 'WP-43',
    'PIC-11': 'WP-43',
    'MS-10': 'WP-43',
    'ST-14': 'WP-43',
    'LT-24': 'WP-43',
    'RH-13': 'WP-43',
    'AX-13': 'WP-44',
    'AX-5': 'WP-44',
    'AX-6': 'WP-44',
    'AX-7': 'WP-44',
    'AX-8': 'WP-44',
    'AX-9': 'WP-44',
    'AX-10': 'WP-44',
    'AX-11': 'WP-44',
    'AX-14': 'WP-44',
    'AX-15': 'WP-44',
    'AX-18': 'WP-44',
    'AX-20': 'WP-44',
    'AX-19': 'WP-44',
    'MS-14': 'WP-44',
    'MS-12': 'WP-44',
    'MS-11': 'WP-44',
    'MS-13': 'WP-44',
    'PIC-12': 'WP-44',
    'DG-6': 'WP-44',
    'DG-4': 'WP-44',
    'DG-9': 'WP-44',
    'DG-13': 'WP-44',
    'PIC-4': 'WP-45',
    'PIC-7': 'WP-45',
    'ST-1': 'WP-45',
    'ST-7': 'WP-45',
    'ST-15': 'WP-45',
    'ST-17': 'WP-45',
    'ST-10': 'WP-45',
    'ST-16': 'WP-45',
    'GW-6': 'WP-45',
    'ST-21': 'WP-45',
    'VF-4': 'WP-45',
    'GW-1': 'WP-45',
    'ST-22': 'WP-45',
    'GW-10': 'WP-45',
    'RH-1': 'WP-46',
    'RH-3': 'WP-46',
    'RH-5': 'WP-46',
    'RH-8': 'WP-46',
    'RH-9': 'WP-46',
    'RH-11': 'WP-46',
    'basic:PT-1': 'WP-47',
    'MS-7': 'WP-47',
    'MS-2': 'WP-47',
    'MS-3': 'WP-47',
    'MS-5': 'WP-47',
    'basic:PT-3': 'WP-47',
    'basic:PT-4': 'WP-47',
    'basic:PT-6': 'WP-47',
    'basic:PT-5': 'WP-47',
    'basic:PT-10': 'WP-47',
    'basic:PT-11': 'WP-47',
    'PIC-2': 'WP-47',
    'PIC-9': 'WP-47',
    'PIC-10': 'WP-47',
    'DG-12': 'WP-47',
    'PIC-16': 'WP-47',
    'PIC-17': 'WP-47',
    'MS-15': 'WP-47',
    'DG-7': 'WP-47',
    'basic:PT-15': 'WP-47',
    'LT-27': 'WP-48',
    'plot:PT-5': 'WP-48',
    'basic:PT-16': 'WP-48',
    'GW-22': 'WP-48',
    'syn:SD-15': 'WP-48',
    'RH-15': 'WP-48',
    'DT-29': 'WP-48',
    'ECO-16': 'WP-48',
    'DT-28': 'WP-48',
    'plot:PT-7': 'WP-49',
    'basic:PT-12': 'WP-49',
    'LT-25': 'WP-49',
    'plot:PT-6': 'WP-49',
    'plot:PT-11': 'WP-49',
}
GAPS4_SECTION = {
    'TR-2': '33-14',
    'TR-11': '33-10',
    'TR-23': '33-11',
    'BY-23': '33-12',
    'stat:PT-23': '33-13',
    'CV-16': '33-13',
    'syn:SD-20': '33-10',
    'GW-11': '33-11',
    'BY-24': '33-12',
    'AX-4': '34-01',
    'AX-2': '34-02',
    'AX-1': '34-03',
    'VF-2': '34-02',
    'VF-3': '34-04',
    'PIC-1': '34-05',
    'PIC-3': '34-06',
    'TR-4': '34-07',
    'DG-3': '34-08',
    'AX-3': '34-09',
    'plot:PT-13': '34-09',
    'MS-1': '35-01',
    'syn:SD-3': '35-02',
    'stat:PT-7': '35-03',
    'syn:SD-5': '35-03',
    'stat:PT-1': '35-04',
    'stat:PT-2': '35-04',
    'stat:PT-5': '35-04',
    'stat:PT-13': '35-03',
    'syn:SD-20a': '35-03',
    'syn:SD-20b': '35-03',
    'syn:SD-20c': '35-03',
    'syn:SD-20d': '35-03',
    'syn:SD-20e': '35-03',
    'stat:PT-6': '35-03',
    'stat:PT-8': '35-04',
    'stat:PT-9': '35-03',
    'stat:PT-14': '35-04',
    'basic:PT-8': '35-06',
    'basic:PT-9': '35-05',
    'basic:PT-13': '35-05',
    'DT-15': '35-07',
    'syn:SD-7': '35-03',
    'syn:SD-8': '35-06',
    'GW-2': '35-06',
    'GW-3': '35-06',
    'GW-4': '35-06',
    'sil:SD-8': '35-06',
    'syn:SD-22': '35-06',
    'DT-19': '35-08',
    'plot:PT-3': '35-09',
    'plot:PT-4': '35-09',
    'syn:SD-1': '35-09',
    'syn:SD-13': '35-09',
    'plat:PT-1': '36-01',
    'plat:PT-5': '36-04',
    'plat:PT-4': '36-03',
    'plat:PT-2': '36-04',
    'plat:PT-11': '36-04',
    'plat:PT-12': '36-04',
    'plat:PT-6': '36-04',
    'plat:PT-16': '36-04',
    'plat:PT-14': '36-04',
    'DG-14': '36-02',
    'DG-1': '37-01',
    'DG-5': '37-02',
    'TR-13': '37-03',
    'TR-13a': '37-06',
    'DG-8': '37-02',
    'stat:PT-12': '37-04',
    'stat:PT-16': '37-05',
    'DT-26': '37-05',
    'stat:PT-21': '37-05',
    'syn:SD-17': '38-01',
    'GW-12': '38-01',
    'ECO-1': '38-01',
    'ECO-4': '38-01',
    'GW-13': '38-02',
    'GW-14': '38-02',
    'GW-15': '38-02',
    'GW-16': '38-02',
    'GW-9': '38-02',
    'ECO-5': '38-02',
    'ECO-15': '38-01',
    'ECO-7': '38-01',
    'plat:PT-8': '40-02',
    'plat:PT-7': '40-01',
    'plat:PT-9': '40-02',
    'plat:PT-10': '40-02',
    'stat:PT-15': '40-02',
    'sil:SD-1': '40-02',
    'AX-16': '40-02',
    'sil:SD-11': '40-02',
    'sil:SD-12': '40-02',
    'sil:SD-13': '40-02',
    'BY-28': '41-01',
    'BY-1': '41-02',
    'BY-24a': '41-02',
    'BY-2': '41-03',
    'BY-27': '41-03',
    'BY-3': '41-04',
    'BY-4': '41-05',
    'BY-5': '41-05',
    'BY-6': '41-05',
    'BY-32': '41-05',
    'BY-12': '41-02',
    'BY-13': '41-04',
    'BY-14': '41-04',
    'BY-10': '41-06',
    'BY-16': '41-06',
    'BY-18': '41-05',
    'VF-6': '41-05',
    'GW-5': '41-05',
    'sil:SD-7': '41-03',
    'PIC-13': '41-04',
    'BY-7': '41-02',
    'TR-19': '41-02',
    'CV-8': '42-01',
    'CV-8a': '42-03',
    'CV-1': '42-02',
    'CV-3': '42-03',
    'CV-4': '42-04',
    'CV-2': '42-05',
    'CV-5': '42-04',
    'CV-6': '42-02',
    'CV-7': '42-02',
    'CV-11': '42-04',
    'CV-9': '42-05',
    'CV-10': '42-05',
    'CV-14': '42-05',
    'CV-15': '42-03',
    'LT-12': '42-03',
    'AX-12': '42-03',
    'sil:SD-4': '42-01',
    'CV-17': '42-01',
    'LT-22': '42-03',
    'LT-1': '43-01',
    'LT-4': '43-02',
    'LT-2': '43-03',
    'LT-3': '43-03',
    'LT-5': '43-02',
    'LT-6': '43-03',
    'LT-7': '43-03',
    'LT-8': '43-05',
    'LT-9': '43-05',
    'LT-10': '43-03',
    'LT-11': '43-06',
    'LT-13': '43-01',
    'LT-14': '43-05',
    'LT-15': '43-01',
    'LT-16': '43-05',
    'LT-17': '43-02',
    'LT-18': '43-05',
    'LT-19': '43-05',
    'LT-20': '43-06',
    'LT-21': '43-04',
    'PIC-11': '43-04',
    'MS-10': '43-04',
    'ST-14': '43-07',
    'LT-24': '43-05',
    'RH-13': '43-04',
    'AX-13': '44-01',
    'AX-5': '44-02',
    'AX-6': '44-02',
    'AX-7': '44-03',
    'AX-8': '44-02',
    'AX-9': '44-03',
    'AX-10': '44-03',
    'AX-11': '44-03',
    'AX-14': '44-02',
    'AX-15': '44-02',
    'AX-18': '44-04',
    'AX-20': '44-04',
    'AX-19': '44-03',
    'MS-14': '44-03',
    'MS-12': '44-05',
    'MS-11': '44-01',
    'MS-13': '44-01',
    'PIC-12': '44-01',
    'DG-6': '44-04',
    'DG-4': '44-04',
    'DG-9': '44-05',
    'DG-13': '44-03',
    'PIC-4': '45-01',
    'PIC-7': '45-01',
    'ST-1': '45-02',
    'ST-7': '45-03',
    'ST-15': '45-03',
    'ST-17': '45-03',
    'ST-10': '45-03',
    'ST-16': '45-03',
    'GW-6': '45-04',
    'ST-21': '45-04',
    'VF-4': '45-04',
    'GW-1': '45-04',
    'ST-22': '45-05',
    'GW-10': '45-05',
    'RH-1': '46-01',
    'RH-3': '46-02',
    'RH-5': '46-02',
    'RH-8': '46-02',
    'RH-9': '46-01',
    'RH-11': '46-01',
    'basic:PT-1': '47-01',
    'MS-7': '47-01',
    'MS-2': '47-02',
    'MS-3': '47-02',
    'MS-5': '47-02',
    'basic:PT-3': '47-02',
    'basic:PT-4': '47-03',
    'basic:PT-6': '47-03',
    'basic:PT-5': '47-03',
    'basic:PT-10': '47-04',
    'basic:PT-11': '47-05',
    'PIC-2': '47-06',
    'PIC-9': '47-06',
    'PIC-10': '47-06',
    'DG-12': '47-06',
    'PIC-16': '47-06',
    'PIC-17': '47-06',
    'MS-15': '47-06',
    'DG-7': '47-02',
    'basic:PT-15': '47-06',
    'LT-27': '48-01',
    'plot:PT-5': '48-01',
    'basic:PT-16': '48-01',
    'GW-22': '48-01',
    'syn:SD-15': '48-02',
    'RH-15': '48-02',
    'DT-29': '48-03',
    'ECO-16': '48-02',
    'DT-28': '48-02',
    'plot:PT-7': '49-01',
    'basic:PT-12': '49-02',
    'LT-25': '49-02',
    'plot:PT-6': '49-01',
    'plot:PT-11': '49-02',
}
#: The WPs whose closeout (step WE.2) has run, in run order; each WE
#: appends its own (TestGaps4Tracking::test_every_closed_wp_is_closed).
GAPS4_CLOSED_WPS = ("WP-33", "WP-34", "WP-35", "WP-36", "WP-37", "WP-38", "WP-40", "WP-41", "WP-42", "WP-43", "WP-44", "WP-45", "WP-46", "WP-47", "WP-48", "WP-49", "WP-50", "WP-51")
