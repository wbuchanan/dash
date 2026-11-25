"""Reading dash.ado's source in tests: which s() results a stretch of the
ado writes.

Since ARCH-2 (25nov2026) the parsers hand most of their options back
through one Mata call per run of names,

    local _sr_k title subtitle note ///
        caption name
    mata: _dash_sret_copy(st_local("_sr_k"), "g_")

where each used to write ``sreturn local g_title : copy local title`` and
so on, one line a name.  A test that pinned such a line asks these
functions instead, so it holds whichever way the name is written.
"""
import re

#: One run of names handed to _dash_sret_copy: the list, then the prefix.
_COPY_RUN = re.compile(
    r'local (_sr_\w+) ((?:[^\n]|\n)*?)\n[ \t]*mata: _dash_sret_copy\('
    r'st_local\("\1"\), "(\w*)"\)')
#: A literal line: sreturn local <key> : copy local <name>.
_COPY_LINE = re.compile(r"\bsreturn local (\w+)\s+: copy local (\w+)\b")
#: Any literal sreturn line.
_ANY_LINE = re.compile(r"\bsreturn local (\w+)\b")


def copy_pairs(text):
    """The (s() key, local name) pairs *text* hands back by copy, in the
    order written: from the _dash_sret_copy runs and from the literal
    ``sreturn local <key> : copy local <name>`` lines."""
    found = []
    for m in _COPY_RUN.finditer(text):
        names = m.group(2).replace("///", " ").split()
        found += [((m.start(), i), m.group(3) + n, n)
                  for i, n in enumerate(names)]
    for m in _COPY_LINE.finditer(text):
        found.append(((m.start(), 0), m.group(1), m.group(2)))
    found.sort(key=lambda f: f[0])
    return [(key, name) for _at, key, name in found]


def copies(text, name, key=None):
    """True when *text* hands the local *name* back as s(*key*) (default:
    s(*name*)) by copy."""
    return (key or name, name) in copy_pairs(text)


def sreturned(text):
    """Every s() key *text* writes: by a _dash_sret_copy run or by a
    literal ``sreturn local`` line of any form."""
    keys = {key for key, _name in copy_pairs(text)}
    return keys | set(_ANY_LINE.findall(text))
