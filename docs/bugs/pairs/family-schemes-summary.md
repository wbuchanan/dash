# graph bar and graph dot under the 25 other schemes (WP-53 SC-1)

Measured 09dec2026 with scripts/corpus/pairs.py over
scripts/corpus/family_scheme_pairs.jsonl: Stata's picture against dash's
for "graph bar price, over(rep78) over(foreign)" and "graph dot mpg,
over(rep78)" under each scheme but stcolor, the first series in magenta so
the shapes can be found, and "graph hbar price, over(rep78)" under
economist.  A pair cannot be told apart (D89) when the shapes' edges are
within 2 px, or their centre within 2% of the graph and their size within
10%.

The first run found one pair that can be told apart, sch-economist-dot:
the markers 21 px (9.9% of the graph) from Stata's, the categories on the
right, the value axis below.  It is fixed (BUGS.md, "graph dot and graph
hbar under the economist scheme"); the row below is the pair after the
fix.  All 51 pairs now read "cannot be seen (D89)".

| pair | edges, px | centre, % of graph | size, % | verdict |
| --- | --- | --- | --- | --- |
| sch-economist-bar | 3 | 0.95 | 1.9 | cannot be seen (D89) |
| sch-economist-dot | 1 | 0.47 | 0.0 | cannot be seen (D89) |
| sch-economist-hbar | 2 | 0.5 | 1.2 | cannot be seen (D89) |
| sch-meta-bar | 4 | 0.52 | 1.6 | cannot be seen (D89) |
| sch-meta-dot | 1 | 0.09 | 0.8 | cannot be seen (D89) |
| sch-s1color-bar | 3 | 0.52 | 0.8 | cannot be seen (D89) |
| sch-s1color-dot | 1 | 0.13 | 0.7 | cannot be seen (D89) |
| sch-s1manual-bar | 5 | 1.09 | 3.4 | cannot be seen (D89) |
| sch-s1manual-dot | 1 | 0.22 | 1.3 | cannot be seen (D89) |
| sch-s1mono-bar | 3 | 0.52 | 0.8 | cannot be seen (D89) |
| sch-s1mono-dot | 1 | 0.13 | 0.7 | cannot be seen (D89) |
| sch-s1rcolor-bar | 3 | 0.52 | 0.8 | cannot be seen (D89) |
| sch-s1rcolor-dot | 1 | 0.09 | 0.8 | cannot be seen (D89) |
| sch-s2color-bar | 3 | 0.52 | 0.8 | cannot be seen (D89) |
| sch-s2color-dot | 1 | 0.13 | 0.7 | cannot be seen (D89) |
| sch-s2color8-bar | 3 | 0.52 | 0.8 | cannot be seen (D89) |
| sch-s2color8-dot | 1 | 0.13 | 0.7 | cannot be seen (D89) |
| sch-s2gcolor-bar | 5 | 1.09 | 3.4 | cannot be seen (D89) |
| sch-s2gcolor-dot | 2 | 0.43 | 1.4 | cannot be seen (D89) |
| sch-s2gmanual-bar | 5 | 1.09 | 3.4 | cannot be seen (D89) |
| sch-s2gmanual-dot | 2 | 0.43 | 1.4 | cannot be seen (D89) |
| sch-s2manual-bar | 5 | 1.09 | 3.4 | cannot be seen (D89) |
| sch-s2manual-dot | 2 | 0.43 | 1.4 | cannot be seen (D89) |
| sch-s2mono-bar | 3 | 0.52 | 0.8 | cannot be seen (D89) |
| sch-s2mono-dot | 1 | 0.13 | 0.7 | cannot be seen (D89) |
| sch-sj-bar | 2 | 0.2 | 1.9 | cannot be seen (D89) |
| sch-sj-dot | 2 | 0.4 | 1.3 | cannot be seen (D89) |
| sch-stcolor-alt-bar | 3 | 0.52 | 0.8 | cannot be seen (D89) |
| sch-stcolor-alt-dot | 2 | 0.17 | 1.4 | cannot be seen (D89) |
| sch-stcolor-meta-bar | 6 | 0.81 | 1.8 | cannot be seen (D89) |
| sch-stcolor-meta-dot | 2 | 0.14 | 1.1 | cannot be seen (D89) |
| sch-stcolor-mv-bar | 3 | 0.52 | 0.8 | cannot be seen (D89) |
| sch-stcolor-mv-dot | 2 | 0.17 | 1.4 | cannot be seen (D89) |
| sch-stcoloralias-bar | 6 | 0.81 | 1.8 | cannot be seen (D89) |
| sch-stcoloralias-dot | 2 | 0.14 | 1.1 | cannot be seen (D89) |
| sch-stgcolor-alt-bar | 5 | 1.09 | 3.4 | cannot be seen (D89) |
| sch-stgcolor-alt-dot | 2 | 0.29 | 2.2 | cannot be seen (D89) |
| sch-stgcolor-bar | 5 | 1.09 | 3.4 | cannot be seen (D89) |
| sch-stgcolor-dot | 1 | 0.13 | 1.4 | cannot be seen (D89) |
| sch-stgcolor-meta-bar | 5 | 1.09 | 3.4 | cannot be seen (D89) |
| sch-stgcolor-meta-dot | 1 | 0.13 | 1.4 | cannot be seen (D89) |
| sch-stgcolor-mv-bar | 5 | 1.09 | 3.4 | cannot be seen (D89) |
| sch-stgcolor-mv-dot | 2 | 0.29 | 2.2 | cannot be seen (D89) |
| sch-stmono1-bar | 6 | 0.81 | 1.8 | cannot be seen (D89) |
| sch-stmono1-dot | 2 | 0.14 | 1.1 | cannot be seen (D89) |
| sch-stmono2-bar | 6 | 0.81 | 1.8 | cannot be seen (D89) |
| sch-stmono2-dot | 2 | 0.14 | 1.1 | cannot be seen (D89) |
| sch-stsj-bar | 2 | 0.2 | 1.9 | cannot be seen (D89) |
| sch-stsj-dot | 2 | 0.4 | 1.3 | cannot be seen (D89) |
| sch-sttrans-bar | 6 | 0.81 | 1.8 | cannot be seen (D89) |
| sch-sttrans-dot | 1 | 0.12 | 0.5 | cannot be seen (D89) |
