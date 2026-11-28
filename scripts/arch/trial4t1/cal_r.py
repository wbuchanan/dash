"""Trial 4-T1, pair 2 (a format rule): a Stata date or period number as its
calendar parts, in the restricted form of scripts/py2js.py.  Today's
JavaScript (dash_fmt_calendar) reads the calendar from Date and today's
Python (_dash_fmt_calendar) from datetime; this one counts it out in whole
numbers, so both languages run the same steps."""
import math

from scripts.py2js import fdiv, pmod

RANGE = {"d": [-679350, 2936549], "w": [-96720, 418079], "m": [-22320, 96479],
         "q": [-7440, 32159], "h": [-3720, 16079], "y": [100, 9999],
         "c": [-58695840000000, 253717919999999]}
CUM = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]


def ymd(days):
    """[year, month, day, weekday (0 = Monday), day of the year] of the day
    *days* after 01jan1970, in the proleptic Gregorian calendar."""
    z = days + 719468
    era = fdiv(z, 146097)
    doe = z - era * 146097
    yoe = fdiv(doe - fdiv(doe, 1460) + fdiv(doe, 36524) - fdiv(doe, 146096), 365)
    doy = doe - (365 * yoe + fdiv(yoe, 4) - fdiv(yoe, 100))
    mp = fdiv(5 * doy + 2, 153)
    day = doy - fdiv(153 * mp + 2, 5) + 1
    month = mp + 3
    if mp >= 10:
        month = mp - 9
    year = yoe + era * 400
    if month <= 2:
        year += 1
    leap = 0
    if pmod(year, 4) == 0 and (pmod(year, 100) != 0 or pmod(year, 400) == 0):
        leap = 1
    yday = CUM[month - 1] + day
    if month > 2:
        yday += leap
    return [year, month, day, pmod(days + 3, 7), yday]


def first_weekday(year, month):
    """The weekday (0 = Monday) of the first of *month* in *year*."""
    y = year
    if month <= 2:
        y -= 1
    era = fdiv(y, 400)
    yoe = y - era * 400
    mp = month - 3
    if month <= 2:
        mp = month + 9
    doy = fdiv(153 * mp + 2, 5)
    doe = yoe * 365 + fdiv(yoe, 4) - fdiv(yoe, 100) + doy
    return pmod(era * 146097 + doe - 719468 + 3, 7)


def calendar(v, tkind):
    if not math.isfinite(v):
        return None
    if tkind == "c" or tkind == "C":
        if not (v >= RANGE["c"][0] and v <= RANGE["c"][1]):
            return None
        ms = math.floor(v)
        unix = ms - 315619200000
        days = fdiv(unix, 86400000)
        p = ymd(days)
        rest = unix - days * 86400000
        return {"year": p[0], "month": p[1], "day": p[2],
                "hour": fdiv(rest, 3600000),
                "minute": fdiv(pmod(rest, 3600000), 60000),
                "second": fdiv(pmod(rest, 60000), 1000),
                "ms": pmod(ms, 1000), "weekday": p[3], "doy": p[4],
                "quarter": fdiv(p[1] - 1, 3) + 1,
                "half": fdiv(p[1] - 1, 6) + 1, "week": None}
    if tkind == "d":
        if not (v >= RANGE["d"][0] and v <= RANGE["d"][1]):
            return None
        n = math.floor(v)
        p = ymd(n - 3653)
        return {"year": p[0], "month": p[1], "day": p[2],
                "hour": 0, "minute": 0, "second": 0, "ms": 0,
                "weekday": p[3], "doy": p[4],
                "quarter": fdiv(p[1] - 1, 3) + 1,
                "half": fdiv(p[1] - 1, 6) + 1,
                "week": pmod(fdiv(n, 7), 52) + 1}
    if tkind == "w":
        if not (v >= RANGE["w"][0] and v <= RANGE["w"][1]):
            return None
        n = math.floor(v)
        p = ymd(n * 7 - 3653)
        return {"year": 1960 + fdiv(n, 52), "month": p[1], "day": p[2],
                "hour": 0, "minute": 0, "second": 0, "ms": 0,
                "weekday": p[3], "doy": p[4],
                "quarter": fdiv(p[1] - 1, 3) + 1,
                "half": fdiv(p[1] - 1, 6) + 1, "week": pmod(n, 52) + 1}
    if tkind == "m":
        if not (v >= RANGE["m"][0] and v <= RANGE["m"][1]):
            return None
        n = math.floor(v)
        year = 1960 + fdiv(n, 12)
        month = pmod(n, 12) + 1
        return {"year": year, "month": month, "day": 1,
                "hour": 0, "minute": 0, "second": 0, "ms": 0,
                "weekday": first_weekday(year, month), "doy": None,
                "quarter": fdiv(month - 1, 3) + 1,
                "half": fdiv(month - 1, 6) + 1, "week": None}
    if tkind == "q":
        if not (v >= RANGE["q"][0] and v <= RANGE["q"][1]):
            return None
        n = math.floor(v)
        year = 1960 + fdiv(n, 4)
        quarter = pmod(n, 4) + 1
        month = (quarter - 1) * 3 + 1
        return {"year": year, "month": month, "day": 1,
                "hour": 0, "minute": 0, "second": 0, "ms": 0,
                "weekday": first_weekday(year, month), "doy": None,
                "quarter": quarter, "half": fdiv(month - 1, 6) + 1,
                "week": None}
    if tkind == "h":
        if not (v >= RANGE["h"][0] and v <= RANGE["h"][1]):
            return None
        n = math.floor(v)
        year = 1960 + fdiv(n, 2)
        half = pmod(n, 2) + 1
        month = (half - 1) * 6 + 1
        return {"year": year, "month": month, "day": 1,
                "hour": 0, "minute": 0, "second": 0, "ms": 0,
                "weekday": first_weekday(year, month), "doy": None,
                "quarter": fdiv(month - 1, 3) + 1, "half": half, "week": None}
    if tkind == "y":
        if not (v >= RANGE["y"][0] and v <= RANGE["y"][1]):
            return None
        year = math.floor(v)
        return {"year": year, "month": 1, "day": 1,
                "hour": 0, "minute": 0, "second": 0, "ms": 0,
                "weekday": first_weekday(year, 1), "doy": 1, "quarter": 1,
                "half": 1, "week": None}
    return None
