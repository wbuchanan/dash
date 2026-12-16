"""The known differences of dash's plot region under scale() from twoway's
(WP-33 section 33-11, GW-11; test/known_differences.py's rule, D-33-10.a).

Keys are ``"<command>:<side>:<check>"``: command A (``twoway scatter mpg
weight, title("T")``) or B (scatter and lfit with title, subtitle, ytitle,
xtitle and note), side top, left, bottom or right, and check ``slope``,
``intercept`` or ``linear`` of the side's inset (CSS px) fitted against
scale()'s factor over 0.5, 0.75, 1, 1.5 and 2 (D-33-11.e).  Each value is
the GAPS4 item that fixes the difference; the comment gives twoway's and
dash's measured numbers (Chrome, 528 px wide, 21oct2026) and the ruling
(D43, the maintainer's of 21oct2026).

``SCALE_FRAME_TWOWAY_KNOWN`` lists where twoway's own inset is not linear
in the factor and dash does not yet draw it so, under the item whose fix
must match it (D43: under scale(2) command B's legend is wider than the
plot, and twoway widens the plot column leftward; dash draws that since S3
batch 5, so the table is empty).  test/test_sizing.py::TestScaleFrameTruth checks
both tables' rows are live; test/test_scale_frame.py (release tier) checks
the comparison against SCALE_FRAME_KNOWN.
"""

# WP-43 LT-6 (batch 43.4) drew the legend's style(), size, offset,
# showindex and region styles; these legend-widening rows under scale()
# are none of them, so they stay as LT-6 (residual) until the item that
# draws twoway's widening takes them (reported to the orchestrator).
# WP-45 GW-6 (08nov2026): the comparison reads the graph region box, the
# scheme's margin drawn round the figure, so A:top, B:left and B:top's
# intercepts agree and their rows are gone; the other intercepts are
# Bokeh's own 5 px border inside the margin (GW-6's residual), gone
# since every figure's min_border is 0 (WP-45 GW-6, 08nov2026): the
# A:right and B:right intercept rows too (15.00 px against 13.46: the
# margin and the plot region outline's 1 px).  The
# A:bottom, A:left and B:bottom intercepts did not move (an axis side's
# border was never Bokeh's 5 px): an axis's room extrapolated to
# scale(0) keeps about 5 px twoway's does not, the residual BUGS.md
# "An axis's room under scale() keeps about 5 px that twoway's does not".
# WP-45 VF-4 residual (08nov2026): each title-family box takes twoway's
# room, its size plus its style's margin (_dash_title_standoffs), so
# A:top and B:top's slopes agree and their rows are gone.
# S3 batch 5, merged (20nov2026): two fixes meet here.  The plot column
# takes twoway's share for command B's legend at scale(2)
# (_dash_column_share, legend_box_truth.json sb_2), so B:left's slope
# agrees and dash's left inset is twoway's kinked one; and BokehJS's own
# 3 px after an axis's tick labels and after its title
# (AxisView._oriented_labels_extent, _axis_label_extent) are taken out of
# the title's standoff by the width scale (BUGS.md "An axis's room under
# scale() keeps about 5 px that twoway's does not"), so the A:bottom,
# A:left and B:bottom intercept rows are gone.  B:bottom:linear is not the
# legend: the bottom stack's tick lengths, standoffs and the legend's
# margin, padding and key height are whole px (Bokeh Int), rounded from
# the scaled values (2.5 to 2, 3.75 to 4, 7.5 to 8), where twoway's are not.
# S3 batch 11 (21nov2026): each side's whole-px sizes carry their
# roundings' remainders outward (_dash_stack_px), so the stack's total is
# its scaled total to the pixel and B:bottom is linear.
# 1 -> 0 rows: B:bottom:linear (twoway residual 0.04 / dash 1.86 px) gone.
SCALE_FRAME_KNOWN = {}

# 16dec2026: under bokeh 3.8.2 command B's bottom inset is 3.5 to 4.6 px
# more than twoway's at every scale (62.00 / 57.44 at 0.5 to 193.00 /
# 189.46 at 2), so its intercept is 18.31 px against 13.44.  The tree
# that recorded it as agreeing (046e1807, 21nov2026) gives the same
# 18.31 on this installation, so the installed packages moved it, not
# dash; about 1% of the graph's height.
SCALE_FRAME_DELIBERATE = {
    "B:bottom:intercept": "D88: a package version's difference is "
                          "not fixed (twoway 13.44 / dash 18.31 px)",
}

# S3 batch 5: twoway's B:left is not linear (its legend widens the plot
# column at scale(2)), and dash draws it so (test/test_legend_column.py
# checks the share against every measured row); test/test_sizing.py
# checks the kink is there.
SCALE_FRAME_TWOWAY_KNOWN = {}
