"""Calendar helpers. A month is the text 'YYYY-MM'."""
import calendar
import datetime
import re

_MONTH = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")


def valid_month(value) -> bool:
    return isinstance(value, str) and bool(_MONTH.match(value)) and value >= "0001-01"


def split_month(month: str):
    return int(month[:4]), int(month[5:7])


def add_months(month: str, n: int) -> str:
    y, m = split_month(month)
    idx = y * 12 + (m - 1) + n
    return f"{idx // 12:04d}-{idx % 12 + 1:02d}"


def month_range(end: str, count: int) -> list:
    """The `count` months ending with `end`, oldest first."""
    return [add_months(end, -i) for i in range(count - 1, -1, -1)]


def last_day(month: str) -> int:
    y, m = split_month(month)
    return calendar.monthrange(y, m)[1]


def parse_date(value) -> str:
    """Return the date text when it is a real calendar date, else raise ValueError(message)."""
    if not isinstance(value, str) or not _DATE.match(value):
        raise ValueError("date must be written YYYY-MM-DD")
    try:
        datetime.date(int(value[:4]), int(value[5:7]), int(value[8:10]))
    except ValueError:
        raise ValueError(f"{value} is not a real date") from None
    return value


def month_name(month: str) -> str:
    y, m = split_month(month)
    return f"{calendar.month_name[m]} {y}"
