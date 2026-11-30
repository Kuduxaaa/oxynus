"""
Engagement rules on their own: windows across midnight and time zones,
engagement dates, the daily budget, active testing off, and validation.
"""

from datetime import date, datetime, timezone

import pytest

from app.core.engagement import rules_from
from app.core.exceptions import InvalidValueError


def at(text: str) -> datetime:
    return datetime.fromisoformat(text).replace(tzinfo=timezone.utc)


def test_empty_rules_allow_everything() -> None:
    assert rules_from(None).refusal(at('2026-11-30T03:00:00'), 10**9) is None
    assert rules_from({}).to_json()['active_testing'] is True


def test_windows_follow_the_zone_and_cross_midnight() -> None:
    office = rules_from({'timezone': 'Asia/Tbilisi', 'windows': [{'days': ['mon', 'tue', 'wed', 'thu', 'fri'], 'start': '09:00', 'end': '18:00'}]})

    assert office.refusal(at('2026-11-30T05:30:00'), 0) is None
    assert office.refusal(at('2026-11-30T04:30:00'), 0).code == 'outside_window'
    assert office.refusal(at('2026-11-29T08:00:00'), 0).code == 'outside_window'

    night = rules_from({'windows': [{'days': ['fri'], 'start': '22:00', 'end': '02:00'}]})

    assert night.refusal(at('2026-12-04T23:00:00'), 0) is None
    assert night.refusal(at('2026-12-05T01:00:00'), 0) is None
    assert night.refusal(at('2026-12-05T03:00:00'), 0).code == 'outside_window'


def test_dates_budget_and_switch() -> None:
    rules = rules_from({'starts_on': '2026-12-01', 'ends_on': '2026-12-10', 'daily_budget': 100})

    assert rules.refusal(at('2026-11-30T12:00:00'), 0).code == 'before_engagement'
    assert rules.refusal(at('2026-12-11T12:00:00'), 0).code == 'after_engagement'
    assert rules.refusal(at('2026-12-05T12:00:00'), 99) is None
    assert rules.refusal(at('2026-12-05T12:00:00'), 100).code == 'budget_spent'
    assert rules.day(at('2026-12-05T23:30:00')) == date(2026, 12, 5)
    assert rules_from({'active_testing': False}).refusal(at('2026-12-05T12:00:00'), 0).code == 'active_testing_off'


@pytest.mark.parametrize('data', [
    {'timezone': 'Mars/Olympus'},
    {'daily_budget': 0},
    {'daily_budget': True},
    {'windows': [{'days': [], 'start': '09:00', 'end': '10:00'}]},
    {'windows': [{'days': ['mon'], 'start': '9', 'end': '10:00'}]},
    {'windows': [{'days': ['moon'], 'start': '09:00', 'end': '10:00'}]},
    {'windows': [{'days': ['mon'], 'start': '09:00', 'end': '09:00'}]},
    {'starts_on': '2026-12-10', 'ends_on': '2026-12-01'},
])
def test_malformed_rules_are_refused(data) -> None:
    with pytest.raises(InvalidValueError):
        rules_from(data)


def test_round_trip() -> None:
    data = {'active_testing': True, 'windows': [{'days': ['mon', 'fri'], 'start': '09:00', 'end': '17:30'}], 'timezone': 'Europe/Berlin', 'starts_on': '2026-12-01', 'ends_on': None, 'daily_budget': 5000}

    assert rules_from(data).to_json() == data
