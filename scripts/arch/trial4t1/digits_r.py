"""The number-format trial, second half: the digits.

Every numeric format starts from the exact decimal expansion of a double.
Today's Python gets it from `decimal.Decimal' (C code); today's JavaScript
from BigInt.  Neither is in the restricted form, which has whole numbers
below 2**53 and lists.  This module writes the expansion the only way the
form allows -- a list of decimal digits, doubled or halved once per binary
place -- so that its cost in Python can be measured against Decimal's.

It is correct (run.py checks it against Decimal) and it is slow, which is
the finding.  It is not proposed for the product.
"""
import math

from scripts.py2js import fdiv, pmod


def exact_digits(a):
    """[integer digits, fraction digits] of the finite, non-negative double
    *a*, each a list of whole numbers 0 to 9, exact."""
    # a = m * 2**e with m a whole number: scale by exact halvings/doublings
    m = a
    e = 0
    while m != math.floor(m):
        m = m * 2
        e -= 1
    ip = []
    if m == 0:
        ip.append(0)
    while m > 0:
        d = math.floor(pmod(m, 10))
        ip.append(d)
        m = fdiv(m - d, 10)
    # ip holds the integer m, least digit first; halve it -e times
    fp = []
    for step in range(-e):
        carry = 0
        nip = []
        for i in range(len(ip) - 1, -1, -1):
            cur = carry * 10 + ip[i]
            nip.append(fdiv(cur, 2))
            carry = pmod(cur, 2)
        # nip is most digit first; the fraction is halved with the carry in
        nfp = []
        for d in fp:
            cur = carry * 10 + d
            nfp.append(fdiv(cur, 2))
            carry = pmod(cur, 2)
        if carry != 0:
            nfp.append(5)
        fp = nfp
        ip = []
        for i in range(len(nip) - 1, -1, -1):
            ip.append(nip[i])
        while len(ip) > 1 and ip[len(ip) - 1] == 0:
            ip.pop()
    out = []
    for i in range(len(ip) - 1, -1, -1):
        out.append(ip[i])
    return [out, fp]
