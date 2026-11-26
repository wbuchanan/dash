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


# ---------------------------------------------------------------------------
# Stages (ARCH-2): a long program's section moved into a program of its own,
# which takes and gives its locals through _dash_stg_get / _dash_stg_put.
# ---------------------------------------------------------------------------

_PROGRAM = re.compile(r"^program define (\w+)", re.M)
_STG = re.compile(r'^\s*mata: _dash_stg_(get|put)\("([^"]*)"\)\s*$')
_SET = re.compile(r"^\s*(?:capture\s+|quietly\s+|noisily\s+)*"
                  r"(?:local|tempname|tempvar|tempfile)\s+([A-Za-z_]\w*)\b(?!`)")
_SET_DYN = re.compile(r"^\s*(?:local|c_local)\s+([A-Za-z_]\w*)`")
_LOOP = re.compile(r"^\s*(?:foreach|forvalues)\s+(\w+)")
_GETTOKEN = re.compile(r"^\s*gettoken\s+(\w+)(?:\s+(\w+))?\s*:\s*(\w+)")
_MATA_SET = re.compile(r'st_local\("(\w+)"\s*,')
_MATA_READ = re.compile(r'st_local\("(\w+)"\)')
_MATA_DYN = re.compile(r'st_local\("(\w+)"\s*\+')
#: st_local("g_`k'") and st_local("g_`k'", ...): a run-time name whose
#: start is typed.
_MATA_DYN_READ = re.compile(r'st_local\("(\w+)`\w+\'"\)')
_MATA_DYN_SET = re.compile(r'st_local\("(\w+)`\w+\'"\s*,')
_READ = re.compile(r"`(?:macval\()?([A-Za-z_]\w*)\)?'")
_READ_DYN = re.compile(r"`+(?:macval\()?([A-Za-z_]\w*)`")
_READ_OF = re.compile(r"(?:of local|length local|copy local)\s+([A-Za-z_]\w*)\b(?!`)")
_READ_OF_DYN = re.compile(r"(?:of local|length local|copy local)\s+([A-Za-z_]\w*)`")
_CALL = re.compile(r"^\s*(?:capture\s+|noisily\s+|quietly\s+)*(_dash_\w+)\b")


def programs(ado):
    """``{name: [its lines, without the program and end lines]}``."""
    out, lines, name = {}, ado.split("\n"), None
    for line in lines:
        m = _PROGRAM.match(line)
        if m:
            name = m.group(1)
            out[name] = []
        elif line == "end":
            name = None
        elif name:
            out[name].append(line)
    return out


def _code(lines):
    return [ln for ln in lines
            if ln.strip() and not ln.strip().startswith("//")]


def stage_lists(body):
    """(takes, gives) of a stage: the words of the _dash_stg_get that
    opens *body* and of the _dash_stg_put that closes it; None when *body*
    is not a stage."""
    code = [ln for ln in _code(body) if not ln.strip().startswith("version ")]
    if len(code) < 2:
        return None
    first, last = _STG.match(code[0]), _STG.match(code[-1])
    if not (first and last and first.group(1) == "get"
            and last.group(1) == "put"):
        return None
    return first.group(2).split(), last.group(2).split()


def stages(ado):
    """``{stage name: (takes, gives)}`` for every stage of *ado*."""
    out = {}
    for name, body in programs(ado).items():
        lists = stage_lists(body)
        if lists:
            out[name] = lists
    return out


def stage_calls(ado, name):
    """The calls of stage *name*: ``[(caller, index of the call in the
    caller's lines, the list put before it, the list got after it)]``; a
    list is None when the line beside the call is not the hand-over."""
    out = []
    for caller, body in programs(ado).items():
        for i, line in enumerate(body):
            if line.strip() != name:
                continue
            before = _STG.match(body[i - 1]) if i else None
            after = _STG.match(body[i + 1]) if i + 1 < len(body) else None
            out.append((
                caller, i,
                before.group(2).split() if before and before.group(1) == "put" else None,
                after.group(2).split() if after and after.group(1) == "get" else None))
    return out


def covered(name, declared):
    """True when local *name* is one of *declared* or matches a family
    there (a word with a ``*``); *name* ending in ``*`` is a prefix whose
    whole family must be declared."""
    import fnmatch
    if name.endswith("*"):
        return any(d.endswith("*") and name[:-1].startswith(d[:-1])
                   for d in declared)
    return any(fnmatch.fnmatchcase(name, d) for d in declared)


def local_events(lines, c_locals=None, mata=None):
    """What each code line of *lines* does to locals, in order:
    ``[(line index, reads, sets)]``.  A name built at run time is given as
    its fixed start and ``*`` (``g_*`` for ``g_`k'``).  *c_locals* maps a
    program to the locals it sets in its caller, *mata* (``mata_sets``)
    a Mata function to those it sets in the program that calls it."""
    out = []
    for i, line in enumerate(lines):
        t = line.strip()
        if not t or t.startswith("//") or _STG.match(line):
            continue
        reads = set(_READ.findall(line)) | set(_MATA_READ.findall(line)) \
            | set(_READ_OF.findall(line))
        reads |= {p + "*" for p in _READ_DYN.findall(line)}
        reads |= {p + "*" for p in _READ_OF_DYN.findall(line)}
        dyn = {p + "*" for p in _MATA_DYN.findall(line)}
        reads |= {p + "*" for p in _MATA_DYN_READ.findall(line)}
        sets = set(_MATA_SET.findall(line))
        sets |= {p + "*" for p in _MATA_DYN_SET.findall(line)}
        m = _SET.match(line)
        if m:
            sets.add(m.group(1))
        m = _SET_DYN.match(line)
        if m:
            sets.add(m.group(1) + "*")
        m = _LOOP.match(line)
        if m:
            sets.add(m.group(1))
        m = _GETTOKEN.match(line)
        if m:
            sets |= {g for g in m.groups()[:2] if g}
            reads.add(m.group(3))
        m = _CALL.match(line)
        if m and c_locals and m.group(1) in c_locals:
            named = c_locals[m.group(1)]
            sets |= named - {NAMED_BY_CALLER}
            if NAMED_BY_CALLER in named:
                sets |= _bare_words(line)
        # A run-time name in Mata is read and may be set: both.
        reads |= dyn
        if mata and "mata:" in line:
            for fn in _MATA_CALL.findall(line):
                named = mata.get(fn, set())
                sets |= named - {NAMED_BY_CALLER}
                if NAMED_BY_CALLER in named:
                    given = _mata_named(line)
                    sets |= given
                    reads |= {g for g in given if g.endswith("*")}
        # One Mata line may set a local and then read it: not a read of
        # what came before the line.
        for name in list(reads & sets):
            at_set = line.find('st_local("%s",' % name)
            at_read = line.find('st_local("%s")' % name)
            if 0 <= at_set < at_read and ("`%s'" % name) not in line:
                reads.discard(name)
        out.append((i, reads, sets))
    return out


#: In ``{program: names}``, the mark that the program also sets a local
#: whose name its caller gives it (``c_local `name' ...``).
NAMED_BY_CALLER = "<named by its caller>"
_BARE = re.compile(r"^[A-Za-z_]\w*$")


def c_locals(ado):
    """``{program: the fixed names it sets in its caller}``, with
    ``NAMED_BY_CALLER`` among them when it sets a name it is given."""
    out = {}
    for name, body in programs(ado).items():
        names = set()
        for line in _code(body):
            names |= set(re.findall(r"\bc_local\s+([A-Za-z_]\w*)\b(?!`)", line))
            if re.search(r"\bc_local\s+`", line):
                names.add(NAMED_BY_CALLER)
        out[name] = names
    return out


_MATA_FN = re.compile(r"^(?:[A-Za-z]\w*[ \t]+)+(_dash_\w+)\(", re.M)


def mata_sets(mata):
    """``{Mata function: the locals it sets in the program that calls it}``:
    the fixed names of its own ``st_local("name", ...)`` calls, and
    ``NAMED_BY_CALLER`` when it sets a local whose name is an argument
    (``st_local(name, ...)``).  Read from the library's source."""
    out = {}
    heads = list(_MATA_FN.finditer(mata))
    for k, m in enumerate(heads):
        end = heads[k + 1].start() if k + 1 < len(heads) else len(mata)
        body = mata[m.end():end]
        stop = body.find("\n}\n")
        body = body if stop < 0 else body[:stop]
        names = set(re.findall(r'st_local\("(\w+)"\s*,', body))
        if re.search(r"st_local\(\s*[A-Za-z_]\w*\s*(?:\[[^\]]*\])?\s*,", body):
            names.add(NAMED_BY_CALLER)
        out.setdefault(m.group(1), set()).update(names)
    return out


_MATA_CALL = re.compile(r"\b(_dash_\w+)\(")
_MATA_NAME_ARG = re.compile(r'"(\w+)(`\w+\')?"')


def _mata_named(line):
    """The locals a Mata call on *line* may set because it is given their
    names as text: ``"_ntc"`` gives ``_ntc``, ``"g_`gk'"`` the family
    ``g_*``.  Texts inside st_local() and st_global() are not names
    handed over."""
    text = re.sub(r"st_(?:local|global|strscalar)\([^()]*\)", " ", line)
    out = set()
    for word, macro in _MATA_NAME_ARG.findall(text):
        if macro:
            out.add(word + "*")
        elif word.startswith("_"):
            out.add(word)
    return out


def _bare_words(call_line):
    """The plain words a call passes outside any quotes: the local names
    it may be giving the program to set."""
    text = re.sub(r"`\"(?:[^\n])*?\"'|\"[^\"\n]*\"", " ", call_line)
    words = text.split()[1:]
    return {w for w in words if _BARE.match(w)}


def undeclared_reads(body, takes, c_local_map=None, mata=None):
    """The locals a stage reads before it sets them that *takes* does not
    cover, sorted."""
    seen, bad = set(), set()
    for _i, reads, sets in local_events(body, c_local_map, mata):
        for name in reads:
            if name in seen or covered(name, takes):
                continue
            if name.endswith("*") and any(
                    s.endswith("*") and s[:-1] == name[:-1] for s in seen):
                continue
            # A member of a family the stage has set by a run-time name.
            if any(s.endswith("*") and name.startswith(s[:-1]) for s in seen):
                continue
            bad.add(name)
        seen |= sets
    return sorted(bad)


def undeclared_gives(body, gives, later, c_local_map=None, mata=None):
    """The locals a stage sets that the lines *later* (the caller's, after
    the call) read and *gives* does not cover, sorted."""
    made = set()
    for _i, _reads, sets in local_events(body, c_local_map, mata):
        made |= sets
    read_later = set()
    for line in later:
        m = _STG.match(line)
        if m and m.group(1) == "put":
            read_later |= set(m.group(2).split())
    for _i, reads, _sets in local_events(later, c_local_map, mata):
        read_later |= reads
    bad = set()
    for name in made:
        if covered(name, gives):
            continue
        if name in read_later or any(covered(name, [r]) for r in read_later
                                     if r.endswith("*")):
            bad.add(name)
    return sorted(bad)
