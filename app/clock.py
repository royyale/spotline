"""Injectable clock so reminders and tests can time-travel (simulator "jump to date")."""

from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

CHICAGO = ZoneInfo("America/Chicago")


class Clock:
    """Real time plus an optional offset. The simulator moves the offset; prod never does."""

    def __init__(self) -> None:
        self._offset = timedelta(0)

    def now(self) -> datetime:
        return datetime.now(UTC) + self._offset

    def today(self):
        return self.now().astimezone(CHICAGO).date()

    def set_now(self, when: datetime) -> None:
        if when.tzinfo is None:
            when = when.replace(tzinfo=CHICAGO)
        self._offset = when - datetime.now(UTC)

    def advance(self, **kwargs) -> None:
        self._offset += timedelta(**kwargs)

    def reset(self) -> None:
        self._offset = timedelta(0)


def to_chicago(dt: datetime) -> datetime:
    """Display helper. SQLite drops tzinfo, so a naive datetime is taken to be UTC."""
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(CHICAGO)


_clock = Clock()


def get_clock() -> Clock:
    return _clock
