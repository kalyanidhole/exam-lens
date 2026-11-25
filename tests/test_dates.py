import pytest
from utils.helpers import format_local_datetime


@pytest.mark.parametrize(("timestamp", "expected"), [
    ("2026-11-25T16:55:41.719923+00:00", "25 11 2026, 10:25 PM"),
    ("2026-11-25T18:45:00Z", "26 11 2026, 12:15 AM"),
    ("2026-11-25T22:25:00+05:30", "25 11 2026, 10:25 PM"),
    ("2026-11-25T16:55:00", "25 11 2026, 10:25 PM"),
    (None, "-"),
    ("", "-"),
    ("invalid", "-"),
])
def test_local_date_display(timestamp, expected):
    assert format_local_datetime(timestamp) == expected
