"""Money in whole cents (BR-1). No floating-point arithmetic on money anywhere in this package."""
import re

_MONEY = re.compile(r"^(-)?(\d+)(?:\.(\d+))?$")


def parse_cents(value) -> int:
    """'12.50' -> 1250. Raises ValueError('number') or ValueError('decimals')."""
    if isinstance(value, bool) or value is None:
        raise ValueError("number")
    # numbers are read through their text form only to find the digits; no float arithmetic happens
    text = str(value).strip() if not isinstance(value, float) else repr(value)
    m = _MONEY.match(text)
    if not m:
        raise ValueError("number")
    sign, whole, frac = m.group(1), m.group(2), m.group(3) or ""
    if len(frac) > 2:
        if frac[2:].strip("0"):
            raise ValueError("decimals")
        frac = frac[:2]
    cents = int(whole) * 100 + int(frac.ljust(2, "0") or 0)
    return -cents if sign else cents


def fmt_cents(cents: int) -> str:
    sign = "-" if cents < 0 else ""
    whole, frac = divmod(abs(cents), 100)
    return f"{sign}{whole}.{frac:02d}"


def round_div(n: int, d: int) -> int:
    """n / d rounded half away from zero, integers only."""
    if d == 0:
        raise ZeroDivisionError
    sign = -1 if (n < 0) != (d < 0) else 1
    q, r = divmod(abs(n), abs(d))
    if 2 * r >= abs(d):
        q += 1
    return sign * q


def pct(num: int, den: int, decimals: int = 1) -> str:
    """num / den * 100 rounded half up to `decimals`, as text (BR-4, BR-5, BR-7, BR-8)."""
    scaled = round_div(num * 100 * 10 ** decimals, den)
    sign = "-" if scaled < 0 else ""
    whole, frac = divmod(abs(scaled), 10 ** decimals)
    return f"{sign}{whole}.{frac:0{decimals}d}" if decimals else f"{sign}{whole}"
