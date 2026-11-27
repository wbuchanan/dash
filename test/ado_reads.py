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


_GK_LIST = re.compile(
    r"program define _dash_gk_list\n\s*version 19\n(?:\s*//.*\n)*\s*c_local _gk_all "
    r"((?:.*///\n)*.*)\n")


def gk_list(ado=None):
    """The graph-wide option keys: the one list, _dash_gk_list's, read from
    *ado* (default: dash.ado beside the tests)."""
    if ado is None:
        import os
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               "..", "dash.ado"), encoding="utf-8") as fh:
            ado = fh.read()
    return _GK_LIST.search(ado).group(1).replace("///", " ").split()


def copy_pairs(text):
    """The (s() key, local name) pairs *text* hands back by copy, in the
    order written: from the _dash_sret_copy runs and from the literal
    ``sreturn local <key> : copy local <name>`` lines."""
    found = []
    for m in _COPY_RUN.finditer(text):
        names = []
        words = "\n".join(ln for ln in m.group(2).split("\n")
                          if not ln.strip().startswith("//"))
        for word in words.replace("///", " ").split():
            # `_gk_all' is _dash_gk_list's list (the plot parser's run).
            names += gk_list() if word == "`_gk_all'" else [word]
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
#: A local set anywhere on a line (``if `x' local name ...`` too): the word
#: local, tempname, tempvar or tempfile and a name, where the word is not
#: the tail of ``: copy local``, ``: length local``, ``of local`` or
#: ``c_local`` (the last sets a local of the caller, not of this program).
_SET = re.compile(r"(?<![\w:])(?<!copy )(?<!length )(?<!of )(?<!in )"
                  r"(?:local|tempname|tempvar|tempfile)\s+"
                  r"([A-Za-z_]\w*)\b(?!`)")
_SET_DYN = re.compile(r"(?<![\w:])(?<!copy )(?<!length )(?<!of )(?<!in )"
                      r"local\s+([A-Za-z_]\w*)`")
_TEMPS = re.compile(r"(?<![\w:])(?:tempname|tempvar|tempfile)\s+([^\n]*)")
_LOOP = re.compile(r"^\s*(?:foreach|forvalues)\s+(\w+)")
_GETTOKEN = re.compile(r"^\s*gettoken\s+(\w+)(?:\s+(\w+))?\s*:\s*(\w+)")
#: Mata's st_local and, on a python: line, sfi's Macro.getLocal and
#: Macro.setLocal: each reads or sets a local of the running program.
_MATA_SET = re.compile(r'(?:st_local|setLocal)\("(\w+)"\s*,')
_MATA_READ = re.compile(r'(?:st_local|getLocal)\("(\w+)"\)')
_MATA_DYN = re.compile(r'st_local\("(\w+)"\s*\+')
#: st_local("g_`k'") and st_local("g_`k'", ...): a run-time name whose
#: start is typed.
_MATA_DYN_READ = re.compile(r'st_local\("(\w+)`\w+\'"\)')
_MATA_DYN_SET = re.compile(r'st_local\("(\w+)`\w+\'"\s*,')
_READ = re.compile(r"`(?:macval\()?([A-Za-z_]\w*)\)?'")
_READ_DYN = re.compile(r"`+(?:macval\()?([A-Za-z_]\w*)`")
_READ_OF = re.compile(r"(?:of local|length local|copy local)\s+([A-Za-z_]\w*)\b(?!`)")
_READ_OF_DYN = re.compile(r"(?:of local|length local|copy local)\s+([A-Za-z_]\w*)`")
#: `: list a in b', `: list uniq a', `: list a | b', `: list posof "x" in a':
#: the macro-list functions name locals without backticks.
_LIST_EXPR = re.compile(r":\s*list\s+([^'\n]*)")
_LIST_WORDS = {"uniq", "dups", "sort", "retokenize", "clean", "sizeof",
               "posof", "in"}


def _list_reads(line):
    """The locals the macro-list functions on *line* read by name."""
    out = set()
    for expr in _LIST_EXPR.findall(line):
        expr = re.sub(r"`\"[^\n]*?\"'|\"[^\"\n]*\"|`[^']*'", " ", expr)
        out |= {w for w in re.findall(r"[A-Za-z_]\w*", expr)
                if w not in _LIST_WORDS}
    return out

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
        if not t or t.startswith("//"):
            continue
        hand = _STG.match(line)
        if hand:
            # A hand-over: get sets the named locals here, put reads them.
            names = set(hand.group(2).split())
            out.append((i, set(), names) if hand.group(1) == "get"
                       else (i, names, set()))
            continue
        reads = set(_READ.findall(line)) | set(_MATA_READ.findall(line)) \
            | set(_READ_OF.findall(line))
        reads |= _list_reads(line)
        reads |= {p + "*" for p in _READ_DYN.findall(line)}
        reads |= {p + "*" for p in _READ_OF_DYN.findall(line)}
        dyn = {p + "*" for p in _MATA_DYN.findall(line)}
        reads |= {p + "*" for p in _MATA_DYN_READ.findall(line)}
        sets = set(_MATA_SET.findall(line))
        sets |= {p + "*" for p in _MATA_DYN_SET.findall(line)}
        code = line.split(" //", 1)[0]
        sets |= set(_SET.findall(code))
        sets |= {p + "*" for p in _SET_DYN.findall(code)}
        for more in _TEMPS.findall(code):
            # tempname a b c makes every word.
            sets |= {w for w in more.split() if _BARE.match(w)}
            sets |= {w.split("`")[0] + "*" for w in more.split()
                     if "`" in w and w.split("`")[0]}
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
                if NAMED_BY_CALLER in named or READS_BY_NAME in named:
                    given = _mata_named(line)
                    # A local named as text is read by a function that
                    # reads by name, set by one that sets by name.
                    if READS_BY_NAME in named:
                        reads |= given
                    else:
                        reads |= {g for g in given if g.endswith("*")}
                    if NAMED_BY_CALLER in named:
                        sets |= given
                sets -= {READS_BY_NAME}
        # One Mata line may set a local in one statement and read it in a
        # later one (after a ;): not a read of what came before the line.
        # st_local("x", st_local("x") + ...) reads the old value first.
        for name in list(reads & sets):
            at_set = line.find('st_local("%s",' % name)
            at_read = line.find('st_local("%s")' % name)
            if (0 <= at_set < at_read and ";" in line[at_set:at_read]
                    and line.count('st_local("%s")' % name) == 1
                    and ("`%s'" % name) not in line):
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


#: In ``{function: names}``, the mark that the function reads a local whose
#: name its caller gives it (``st_local(name)``).
READS_BY_NAME = "<reads a local it is named>"


def _mata_built_sets(body):
    """The families a Mata function sets under a name it builds:
    ``st_local("_seg_" + strofreal(i), text)`` gives ``_seg_*``.  A call
    with no second argument reads the local and gives nothing."""
    found = set()
    for m in re.finditer(r'st_local\("(\w+)"\s*\+', body):
        depth, i = 0, m.end()
        while i < len(body):
            ch = body[i]
            if ch == "(":
                depth += 1
            elif ch == ")":
                if depth == 0:
                    break
                depth -= 1
            elif ch == "," and depth == 0:
                found.add(m.group(1) + "*")
                break
            i += 1
    return found


def mata_sets(mata):
    """``{Mata function: the locals it sets in the program that calls it}``:
    the fixed names of its ``st_local("name", ...)`` calls;
    ``NAMED_BY_CALLER`` when it sets a local whose name is an argument
    (``st_local(name, ...)``); ``READS_BY_NAME`` when it reads one
    (``st_local(name)``).  What a function it calls does counts as its
    own.  Read from the library's source."""
    out, calls = {}, {}
    heads = list(_MATA_FN.finditer(mata))
    for k, m in enumerate(heads):
        end = heads[k + 1].start() if k + 1 < len(heads) else len(mata)
        body = mata[m.end():end]
        stop = body.find("\n}\n")
        body = body if stop < 0 else body[:stop]
        names = set(re.findall(r'st_local\("(\w+)"\s*,', body))
        names |= _mata_built_sets(body)
        if re.search(r"st_local\(\s*[A-Za-z_]\w*\s*(?:\[[^\]]*\])?\s*,", body):
            names.add(NAMED_BY_CALLER)
        if re.search(r"st_local\(\s*[A-Za-z_]\w*\s*(?:\[[^\]]*\])?\s*\)", body):
            names.add(READS_BY_NAME)
        out.setdefault(m.group(1), set()).update(names)
        calls.setdefault(m.group(1), set()).update(
            c for c in re.findall(r"\b(_dash_\w+)\(", body) if c != m.group(1))
    changed = True
    while changed:
        changed = False
        for fn, called in calls.items():
            for c in called:
                more = out.get(c, set()) - out[fn]
                if more:
                    out[fn] |= more
                    changed = True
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
        elif _BARE.match(word):
            out.add(word)
    return out


def _bare_words(call_line):
    """The plain words a call passes outside any quotes: the local names
    it may be giving the program to set."""
    text = re.sub(r"`\"(?:[^\n])*?\"'|\"[^\"\n]*\"", " ", call_line)
    words = text.split()[1:]
    return {w for w in words if _BARE.match(w)}


def undeclared_reads(body, takes, c_local_map=None, mata=None, before=None):
    """The locals a stage reads that *takes* does not cover, sorted: those
    it reads before it sets them, and, when *before* (the caller's lines
    ahead of the call) is given, those it reads anywhere that the caller
    has set by then.  The second rule is for a local the stage sets only
    under a condition: its earlier value still counts."""
    seen, bad = set(), set()
    # The stage's own closing hand-over gives; it is not a read of
    # anything from before the stage.
    events = [(i, set() if _STG.match(body[i]) else reads, sets)
              for i, reads, sets in local_events(body, c_local_map, mata)]
    for _i, reads, sets in events:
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
    if before is not None:
        earlier = set()
        for _i, _reads, sets in local_events(before, c_local_map, mata):
            earlier |= sets
        sure = set()
        for i, reads, sets in events:
            for name in reads:
                if covered(name, takes) or name in sure:
                    continue
                if name in earlier or any(
                        e.endswith("*") and name.startswith(e[:-1])
                        for e in earlier):
                    bad.add(name)
            # Set for certain from here on: a loop's own variable, and a
            # plain set that no if or block of the stage can skip.
            line = body[i]
            if _LOOP.match(line):
                sure.add(_LOOP.match(line).group(1))
            elif re.match(r"^    (?:local|tempname|tempvar|tempfile|gettoken)\s", line):
                sure |= {n for n in sets if not n.endswith("*")}
    return sorted(bad)


def undeclared_gives(body, gives, later, c_local_map=None, mata=None):
    """The locals a stage sets that the lines *later* (the caller's, after
    the call) read and *gives* does not cover, sorted."""
    made = set()
    for i, _reads, sets in local_events(body, c_local_map, mata):
        # What the opening hand-over sets is taken, not made.
        if not _STG.match(body[i]):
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


def with_stages(ado, name):
    """The text of program *name* followed by the text of every stage it
    calls (and of theirs): what the program was before its sections became
    stages, for a test that asks whether the program does something."""
    body, bodies, todo, seen = programs(ado), [], [name], set()
    known = stages(ado)
    while todo:
        cur = todo.pop(0)
        if cur in seen or cur not in body:
            continue
        seen.add(cur)
        bodies.append("\n".join(body[cur]))
        todo += [ln.strip() for ln in body[cur] if ln.strip() in known]
    return "\n".join(bodies)


def inlined(ado, name):
    """The text of program *name* with each call of a stage replaced by
    the stage's own lines (and theirs): the program as it read before its
    sections became stages, in order, for a test that asks whether one
    step comes before another."""
    body, known = programs(ado), stages(ado)

    def lines(cur):
        out = []
        for ln in body[cur]:
            if ln.strip() in known and ln.strip() in body:
                out += lines(ln.strip())
            else:
                out.append(ln)
        return out
    return "\n".join(lines(name))


def lost_values(stage, takes, gives, before, c_locals=None, mata=None):
    """The locals a stage gives back that its caller had already set
    (*before*: the caller's lines above the call), that the stage does not
    take, and that it sets only inside a block: where the block does not
    run the stage gives back nothing and the caller's value is lost."""
    had = set()
    for _i, _reads, sets in local_events(before, c_locals, mata):
        had |= sets
    top = [ln for ln in stage if re.match(r"    \S", ln)]
    sure = set()
    for _i, _reads, sets in local_events(top, c_locals, mata):
        sure |= sets
    return sorted(g for g in gives if "*" not in g
                  and (g in had or covered(g, [h for h in had if "*" in h]))
                  and not covered(g, takes) and g not in sure)

