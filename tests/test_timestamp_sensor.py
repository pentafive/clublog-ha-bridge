"""The Last Upload sensor, tested through the production code."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
from homeassistant.components.sensor import SensorDeviceClass, SensorEntity

from custom_components.clublog import sensor as sensor_module
from custom_components.clublog.sensor import parse_clublog_time


def _description(key: str):
    for value in vars(sensor_module).values():
        if isinstance(value, tuple):
            for item in value:
                if getattr(item, "key", None) == key:
                    return item
    raise AssertionError(f"no sensor description with key {key}")


def _data(last_upload) -> SimpleNamespace:
    return SimpleNamespace(watch={"clublog_info": {"last_clublog_upload": last_upload}})


def test_last_upload_is_an_aware_datetime() -> None:
    description = _description("watch_last_upload")
    assert description.device_class is SensorDeviceClass.TIMESTAMP

    value = description.value_fn(_data("2026-02-01 14:30:00"))

    assert value == datetime(2026, 2, 1, 14, 30, tzinfo=UTC)
    assert value.tzinfo is not None


@pytest.mark.parametrize("raw", [None, "", "0000-00-00 00:00:00", "Unknown", "not a date"])
def test_unreadable_last_upload_is_none(raw) -> None:
    assert _description("watch_last_upload").value_fn(_data(raw)) is None


def test_no_watch_data_is_none() -> None:
    assert _description("watch_last_upload").value_fn(SimpleNamespace(watch=None)) is None


def test_zone_in_the_value_is_kept() -> None:
    plus_two = timezone(timedelta(hours=2))
    assert parse_clublog_time("2026-02-01T14:30:00+02:00") == datetime(
        2026, 2, 1, 14, 30, tzinfo=plus_two
    )
    naive = datetime(2026, 2, 1, 14, 30)
    assert parse_clublog_time(naive) == datetime(2026, 2, 1, 14, 30, tzinfo=UTC)


def test_home_assistant_accepts_what_the_sensor_returns() -> None:
    """Home Assistant takes the parsed value and rejects what v0.3.0 returned."""
    description = _description("watch_last_upload")

    class Probe(SensorEntity):
        _attr_device_class = description.device_class

    probe = Probe()
    probe._attr_native_value = description.value_fn(_data("2026-02-01 14:30:00"))
    assert probe.state == "2026-02-01T14:30:00+00:00"

    probe._attr_native_value = "2026-02-01 14:30:00"  # the raw API string
    with pytest.raises(ValueError, match="timestamp device class"):
        _ = probe.state


def test_date_only_value_is_midnight_utc() -> None:
    assert parse_clublog_time("2026-02-01") == datetime(2026, 2, 1, tzinfo=UTC)


def test_production_entity_returns_the_parsed_value() -> None:
    """ClubLogSensor.native_value hands on what the description computes."""
    description = _description("watch_last_upload")
    sensor = sensor_module.ClubLogSensor.__new__(sensor_module.ClubLogSensor)
    sensor.entity_description = description
    sensor.coordinator = SimpleNamespace(data=_data("2026-02-01 14:30:00"))
    assert sensor.native_value == datetime(2026, 2, 1, 14, 30, tzinfo=UTC)

    sensor.coordinator = SimpleNamespace(data=None)
    assert sensor.native_value is None


async def test_naive_time_is_utc_whatever_the_home_assistant_zone(hass) -> None:
    """ClubLog's times are UTC. They must not be read as local time."""
    await hass.config.async_set_time_zone("America/Chicago")
    value = _description("watch_last_upload").value_fn(_data("2026-02-01 14:30:00"))
    assert value.utcoffset() == timedelta(0)
    assert value == datetime(2026, 2, 1, 14, 30, tzinfo=UTC)


def test_padding_is_ignored() -> None:
    assert parse_clublog_time("  2026-02-01 14:30:00 \n") == datetime(2026, 2, 1, 14, 30, tzinfo=UTC)


def test_aware_datetime_passes_through_unchanged() -> None:
    plus_two = timezone(timedelta(hours=2))
    aware = datetime(2026, 2, 1, 14, 30, tzinfo=plus_two)
    result = parse_clublog_time(aware)
    assert result is aware
    assert result.utcoffset() == timedelta(hours=2)


def test_seconds_are_kept() -> None:
    assert parse_clublog_time("2026-02-01 14:30:45") == datetime(2026, 2, 1, 14, 30, 45, tzinfo=UTC)
