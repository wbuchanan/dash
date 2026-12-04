"""Stand-ins that let the code-graph index read the Stata and Mata sources.

    <interpreter> scripts/gitnexus_standin.py

The index tool reads no Stata and no Mata, so a program of ``dash.ado`` or
a function of ``dash_parse.mata`` is not a symbol in it.  This writes, for
every tracked ``.ado`` and ``.mata`` file, a Python file of the same number
of lines under ``gitnexus_standin/``: each program or function is a ``def``
on the line its definition is on, each body line is the source line as a
comment, and a body line that names another program or function calls it
(line 1 imports, by name, what the file calls in another stand-in).
The index then holds the names, their lines (valid in the real file), their
text and their calls.  The calls are found by name, so one made through a
macro is not seen and a name inside a message counts as a call.

Run before every re-index; the folder is not tracked.
"""
import os
import re
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = "gitnexus_standin"

_PROGRAM = re.compile(r"^[ \t]*program[ \t]+(?:define[ \t]+)?(\w+)")
_NOT_A_NAME = {"drop", "dir", "list", "define"}
_END = re.compile(r"^[ \t]*end[ \t]*$")
_FUNCTION = re.compile(r"^[A-Za-z][\w \t]*?\b(\w+)[ \t]*\(")
_MATA_WORDS = {"if", "for", "while", "else", "return", "mata", "struct",
               "class", "function", "version", "end"}
_WORD = re.compile(r"[A-Za-z_]\w*")
_CALLED = re.compile(r"([A-Za-z_]\w*)[ \t]*\(")


def sources():
    """The tracked .ado and .mata files, as repository paths."""
    out = subprocess.run(["git", "-C", REPO, "ls-files", "*.ado", "*.mata"],
                         check=True, capture_output=True, text=True).stdout
    return sorted(p for p in out.split("\n") if p)


def stand_in_name(path):
    """The stand-in's module name for the source file *path*."""
    return re.sub(r"\W", "_", path)


def read_lines(path):
    """The lines of the source file *path*, without their line ends."""
    with open(os.path.join(REPO, path), encoding="utf-8",
              errors="replace") as fh:
        return fh.read().split("\n")


def _comment(line):
    """*line* as the text of a Python comment (never a line break)."""
    return line.replace("\r", "").rstrip()


def ado_spans(lines):
    """``[(first, last, name)]``: the 0-based lines of each program."""
    out, i = [], 0
    while i < len(lines):
        m = _PROGRAM.match(lines[i])
        if m and m.group(1) not in _NOT_A_NAME:
            j = i + 1
            while j < len(lines) and not _END.match(lines[j]):
                j += 1
            out.append((i, min(j, len(lines) - 1), m.group(1)))
            i = j
        i += 1
    return out


def mata_spans(lines):
    """``[(first, last, name)]``: the 0-based lines of each Mata function:
    a definition starts at the margin and its signature reaches a ``{``
    before any ``;``; it ends at the next ``}`` at the margin."""
    out, i = [], 0
    while i < len(lines):
        m = _FUNCTION.match(lines[i])
        if m and m.group(1) not in _MATA_WORDS and \
                "=" not in lines[i][:m.end()]:
            k, opened = i, False
            while k < len(lines) and k < i + 15:
                code = lines[k].split("//")[0].rstrip()
                if ";" in code:
                    break
                if code.endswith("{"):
                    opened = True
                    break
                k += 1
            if opened:
                j = k + 1
                while j < len(lines) and not lines[j].startswith("}"):
                    j += 1
                out.append((i, min(j, len(lines) - 1), m.group(1)))
                i = j
        i += 1
    return out


def is_comment(line):
    """Whether the source line is only a Stata or Mata comment."""
    s = line.lstrip()
    return s.startswith("*") or s.startswith("//")


def calls(line, own, programs, functions):
    """The names the body line calls: a known program as a whole word, or a
    known Mata function before a parenthesis; never the caller *own*."""
    if is_comment(line):
        return []
    code = line.split("//")[0]
    found = [w for w in _WORD.findall(code) if w in programs]
    found += [w for w in _CALLED.findall(code) if w in functions]
    out = []
    for w in found:
        if w != own and w not in out:
            out.append(w)
    return out


def foreign(lines, spans, programs, functions, home, own_module):
    """``{module: names}``: the names this file's bodies call that another
    stand-in defines (a named import is what the index resolves; it does
    not follow ``import *``)."""
    out = {}
    for first, last, name in spans:
        for i in range(first + 1, last):
            for g in calls(lines[i], name, programs, functions):
                if home.get(g) and home[g] != own_module:
                    out.setdefault(home[g], set()).add(g)
    return out


def stand_in(lines, spans, programs, functions, imports):
    """The stand-in's lines for one source file."""
    out = ["# " + _comment(l) if l.strip() else "" for l in lines]
    if imports and lines:
        out[0] = "%s  # %s" % ("; ".join(
            "from %s import %s" % (m, ", ".join(sorted(imports[m])))
            for m in sorted(imports)), _comment(lines[0]))
    for first, last, name in spans:
        out[first] = "def %s():  # %s" % (name, _comment(lines[first]))
        for i in range(first + 1, last):
            got = calls(lines[i], name, programs, functions)
            text = _comment(lines[i])
            if got:
                out[i] = "    %s  # %s" % ("; ".join(g + "()" for g in got), text)
            elif text.strip():
                out[i] = "    # " + text
        if last > first:
            out[last] = "    return  # " + _comment(lines[last])
    return out


def build():
    """Write every stand-in; return ``{path: number of definitions}``."""
    files = {p: read_lines(p) for p in sources()}
    spans = {p: (ado_spans(l) if p.endswith(".ado") else mata_spans(l))
             for p, l in files.items()}
    programs = {n for p in spans if p.endswith(".ado")
                for _f, _l, n in spans[p]} - {"dash"}
    functions = {n for p in spans if p.endswith(".mata")
                 for _f, _l, n in spans[p]}
    folder = os.path.join(REPO, OUT)
    os.makedirs(folder, exist_ok=True)
    wanted = set()
    home = {n: stand_in_name(p) for p in spans for _f, _l, n in spans[p]}
    for p, lines in files.items():
        text = "\n".join(stand_in(lines, spans[p], programs, functions,
                                  foreign(lines, spans[p], programs,
                                          functions, home, stand_in_name(p))))
        name = stand_in_name(p) + ".py"
        wanted.add(name)
        target = os.path.join(folder, name)
        old = None
        if os.path.exists(target):
            with open(target, encoding="utf-8") as fh:
                old = fh.read()
        if old != text:
            with open(target, "w", encoding="utf-8") as fh:
                fh.write(text)
    for f in os.listdir(folder):
        if f.endswith(".py") and f not in wanted:
            os.remove(os.path.join(folder, f))
    return {p: len(spans[p]) for p in files}


def main():
    for path, n in sorted(build().items()):
        sys.stdout.write("%s: %d definitions\n" % (path, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
