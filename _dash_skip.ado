*! _dash_skip.ado -- WP-51 NB-2: the command a notebook cell runs in place of
*! graph export, combine, save or display when dash draws the cell's graphs.
*! dash_magic.py writes `_dash_skip <n> <the command as typed>', <n> being the
*! line's number in the notebook cell, or 0 inside a program body.  It prints
*! nothing; data, r(), e() and s() stay as they were; it appends <n> (never
*! 0) to the global dash__nbskip, which the notebook magic clears before the
*! cell runs and reads after it, so a failed cell names only the skips that ran.
program _dash_skip
    version 19
    gettoken line 0 : 0
    if "`line'" != "0" global dash__nbskip `"${dash__nbskip} `line'"'
end
