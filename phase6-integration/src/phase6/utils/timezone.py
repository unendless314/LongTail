from __future__ import annotations

import re
from datetime import datetime, timezone, timedelta
from dateutil import parser as dtparser


def now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def compact_ts(iso_ts: str) -> str:
    dt = dtparser.isoparse(iso_ts)
    dt = dt.astimezone(timezone.utc)
    return dt.strftime("%Y%m%dT%H%M%SZ")


def parse_tz_offset(offset_str: str) -> timezone:
    m = re.fullmatch(r"([+-])(\d{2}):(\d{2})", (offset_str or "+00:00").strip())
    if not m:
        return timezone.utc
    sign = 1 if m.group(1) == "+" else -1
    hh = int(m.group(2))
    mm = int(m.group(3))
    return timezone(sign * timedelta(hours=hh, minutes=mm))


def parse_datetime_or_default(iso_str: str, default_dt: datetime) -> datetime:
    """Parse ISO datetime string, return default if parsing fails."""
    try:
        return dtparser.isoparse(iso_str)
    except Exception:
        return default_dt


def normalize_time(value: str, fallback_tz: str) -> str | None:
    if value is None:
        return None
    s = str(value).strip()
    if not s:
        return None
    try:
        dt = dtparser.parse(s)
    except Exception:
        return None
    if dt.tzinfo is None:
        tz = parse_tz_offset(fallback_tz)
        dt = dt.replace(tzinfo=tz)
    return dt.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

