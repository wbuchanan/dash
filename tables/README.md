# The tables

Three tab-separated files describe every option, sub-option and plot type
dash knows.  They are the hand-edited source; `scripts/gen_tables.py`
writes the lists the code reads from them, and dash never opens them when
it runs.

| File | One row is | Rows |
|---|---|---|
| `options.tsv` | an option of a plot or of the graph | 298 |
| `suboptions.tsv` | a sub-option, once in each family that takes it | 312 |
| `plot_types.tsv` | a plot type | 44 |

## To add an option or a plot type

1. Add one row.
2. Run `python3.14 scripts/gen_tables.py` (it rewrites `dash.ado`,
   `dash_parse.mata` and `dash_render.py` between their marker lines).
3. Write the code that draws it, the help entry and the tests.

`python3.14 scripts/gen_tables.py --check` changes nothing and says whether
the three files are what the tables give.  `test/test_tables_generated.py`
runs the same check; `test/test_tables_agree.py` holds every list, written
by the generator or still by hand, to the tables.

Never edit text between `BEGIN table <id>` and `END table <id>`, nor the
plot types on a line that ends in `types: <list>`: edit the row.

## How a cell is read

- A cell with several entries separates them by one blank.
- Where a list's order is not the table's row order the entry carries its
  place: `<place>`, `<place>:<value>`, or `<list>.<place>` when a consumer
  keeps several lists.  A named list is `<name>:<place>`.
- A place written `+` (`+`, `4.+`, `<name>:+`) is the end of the list, so a
  new row needs no renumbering.

## `options.tsv`

| Column | Meaning | Written into |
|---|---|---|
| `name` | the option's full name, lower case | |
| `declare` | its `syntax` declaration; the capitals are the shortest spelling | the two `syntax` statements |
| `arg` | what it takes (`string`, `string asis`), empty for a word | the same |
| `plot_syntax`, `graph_syntax` | its place in the plot parser's and the graph parser's `syntax` | `syntax.plot`, `syntax.graph` |
| `graph_key` | its place in the graph-wide key list | `graph_keys` |
| `plot_return`, `graph_return` | `<list>.<place>` in the parser's `sreturn` lists | `return.plot.<n>`, `return.graph.<n>` |
| `json` | its place in the keys written to a plot's record | `json_keys` |
| `p_drop` | its place among the keys `p()` drops | by hand |
| `stylelist` | its place among the style-list options | `stylelist_keys`, `p_keys` |
| `rule_plot`, `rule_graph` | `<place>:<rule>`, its value check | `rules.plot`, `rules.graph` |
| `rule_applies` | `<place>:<types>`, where twoway takes it | `scripts/gen_applicability_table.py`, from measured truth |
| `rule_flag` | `<group>.<place>:<types>` for a flag | `rules.flags` |
| `rule_value`, `rule_onevalue` | a value list; where one value only | `rules.values`, `rules.onevalue` |
| `dash_only` | its place among the words twoway does not have | by hand (the rows hold messages) |
| `repeat` | how twoway treats a second copy | by hand (`_dash_rep_cat`) |
| `subopt_family` | the family of sub-options it reads | by hand (`_dash_so_family`) |
| `py_sets` | `<constant>:<place>` for each renderer constant naming it | that constant |

## `suboptions.tsv`

`family`, `name`, `abbrev` (shortest spelling), `stage`, `kind` (`a` takes
an argument, `w` a word, `r` a region), `star`, `check`: the rows of
`_dash_so_rows` (`suboptions.<family>`).  `py_sets` as above.

## `plot_types.tsv`

| Column | Meaning | Written into |
|---|---|---|
| `name`, `abbrev` | the type and its shortest spelling; the row order is the abbreviation table's | `abbreviations` |
| `aliases` | other spellings twoway takes | `aliases` |
| `mapper` | `Y` when `GlyphMapper` has a `map_<name>` method | checked, not written |
| `families` | `<family>:<place>` in `_dash_plottype_families` | `families` |
| `py_sets` | `<constant>:<place>` for each renderer constant listing it | that constant |
| `lists` | `<list>:<place>` for each list of types written where it is used | every line tagged `types: <list>` and every `types.<list>` block |

A new plot type's row names every family, constant and list it belongs
to.  To see what a list is for, search the three files for
`types: <list>` or `types.<list>`.

## `first_words.tsv`

The first words after `dash` that are graph types of their own, one row a
word (or a pair of words).

| Column | Meaning | Written into |
|---|---|---|
| `word` | the first word in full, lower case | `first_words` |
| `word2` | the second word in full, or empty (`graph bar`) | the same |
| `min` | the spellings of `word` (see below) | the same |
| `min2` | the same for `word2`; empty when `word2` is | the same |
| `key` | the internal key of the type | the same |
| `program` | the entry program | the same |
| `chooser` | empty, or the name of a rule that picks the key from the model in memory | the same |
| `active` | `1` when the row is routed, else `0` | the same |
| `bokeh_min` | the lowest Bokeh the type needs, or empty | the same |

A `min` cell holding one entry is the shortest spelling: any prefix of the
word from that length on is taken.  A cell holding several entries is the
closed list of spellings and no other prefix is taken (`gr graph`: Stata
takes `gr` and `graph`, and neither `gra` nor `grap`).  Words are matched in
lower case as typed.

The block `first_words` is written twice: the rows of `_dash_first_words()`
in `dash_parse.mata`, and the entries of `_FIRST_WORDS` in `dash_magic.py`.
The generator refuses a table in which a key or a pair of words stands
twice, a cell has the wrong form, or a one-word row is spelled as a twoway
plot type or a dash subcommand is.

To add a graph type of its own: add a row with `active` 0, run the
generator, write the entry program's family code, then set `active` to 1 in
the commit that lands the drawing code.

## `cmd_options.tsv`

One row is an option that only the Stata command takes, for the four
commands that are also twoway plot types (histogram, kdensity, lowess,
lpoly; WP-54).  The rows are the measured ones:
`test/fixtures/cmd_only_options_truth.json`, written by
`scripts/extract_cmd_only_truth.do`.

| Column | Meaning | Written into |
|---|---|---|
| `command` | the command | `_dash_cmd_only()` in `dash_cmd.mata` |
| `name` | the option in full | the same |
| `min` | its shortest spelling on the command | the same |
| `takes_value` | `required` or `never` | the same |
| `switch` | `1`: typed, it asks for the command's picture; `0`: read only beside another of these (`stopts()`, `se()`) | the same |
| `active` | `1` once the code that draws it has landed; until then the option is twoway's refusal | the same |
