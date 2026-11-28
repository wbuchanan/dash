"""The number-format trial (ARCH-4, 28nov2026): four functions of the Stata
display-format writer in the restricted form of scripts/py2js.py, to see
whether rules that build and read text can have one definition.

They are the writer's text layer: they take text or whole numbers and give
text or whole numbers.  The digits themselves come from elsewhere (see
digits_r.py and the report)."""
from scripts.py2js import pmod

CODES = ["DAYNAME", "Dayname", "Month", "month", "a.m.", "A.M.", ".sss",
         "JJJ", "jjj", "Mon", "mon", "Day", "day", ".ss",
         "CC", "cc", "YY", "yy", "NN", "nn", "DD", "dd", "Da", "da",
         "WW", "ww", "HH", "Hh", "hH", "hh", "MM", "mm", "SS", "ss",
         "am", "AM", ".s",
         "h", "q"]


def group_thousands(digits):
    """*digits* with a comma before every third digit from the right."""
    out = ""
    n = len(digits)
    for i in range(n):
        if i > 0 and pmod(n - i, 3) == 0:
            out += ","
        out += digits[i]
    return out


def swap_decimal_comma(text):
    """*text* with its periods and commas exchanged (set dp comma)."""
    out = ""
    for i in range(len(text)):
        c = text[i]
        if c == ".":
            out += ","
        elif c == ",":
            out += "."
        else:
            out += c
    return out


def sci_decimals(width, exp_digits, dec, sig_digits):
    """The decimals an e format of *width* writes: what the width leaves
    after the sign, the leading digit, the period and the exponent; with an
    explicit *dec* no more than that (g reads a digit count below 2 as 2)."""
    base = width - 8
    floor = 0
    if exp_digits == 2:
        base = width - 7
        floor = 1
    if dec == 0:
        return max(base, floor)
    cap = dec
    if sig_digits is True:
        cap = max(dec, 2) - 1
    return max(min(cap, base), floor)


def tokenize_picture(picture):
    """A date picture as [kind, text] pairs: a code of CODES (the longest
    listed first), or a literal -- `!c' is c, `_' a blank, `+' nothing."""
    tokens = []
    i = 0
    n = len(picture)
    while i < n:
        c = picture[i]
        if c == "!" and i + 1 < n:
            tokens.append(["lit", picture[i + 1]])
            i += 2
            continue
        if c == "+":
            tokens.append(["lit", ""])
            i += 1
            continue
        if c == "_":
            tokens.append(["lit", " "])
            i += 1
            continue
        matched = None
        for code in CODES:
            if matched is None and picture.startswith(code, i):
                matched = code
        if matched is not None:
            tokens.append(["code", matched])
            i += len(matched)
        else:
            tokens.append(["lit", c])
            i += 1
    return tokens
