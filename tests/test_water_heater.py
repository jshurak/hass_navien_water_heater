"""Tests for the water_heater entity. Skipped unless homeassistant is installed."""
import asyncio
import copy
import json
import sys
import types
from pathlib import Path

import pytest

pytest.importorskip("homeassistant")

from homeassistant.const import ATTR_TEMPERATURE, UnitOfTemperature  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from custom_components.navien_water_heater import navien_api  # noqa: E402
from custom_components.navien_water_heater.water_heater import NavienWaterHeaterEntity  # noqa: E402

FIXTURES = Path(__file__).parent / "fixtures"


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


class RecordingChannel(navien_api.NavilinkChannel):
    async def set_temperature(self, temp):
        self.sent = temp


def make_entity(temperature_type):
    info = load("ncb_h_channel_info.json")["response"]["channelInfo"]["channelList"][0]["channel"]
    info["temperatureType"] = temperature_type
    status = load("ncb_h_status_idle.json")["response"]["channelStatus"]["channel"]
    nav = types.SimpleNamespace(device_info={"deviceInfo": {"macAddress": "x", "deviceName": "boiler"}}, connected=True)
    channel = RecordingChannel(1, info, nav)
    channel.update_channel_status(copy.deepcopy(status))
    return NavienWaterHeaterEntity(None, channel, nav), channel


def test_native_properties_fahrenheit():
    entity, _ = make_entity(2)
    assert entity.native_temperature_unit == UnitOfTemperature.FAHRENHEIT
    assert entity.native_current_temperature == 105
    assert entity.native_target_temperature == 122


def test_native_temperature_unit_celsius():
    entity, _ = make_entity(1)
    assert entity.native_temperature_unit == UnitOfTemperature.CELSIUS


@pytest.mark.parametrize(
    "temperature_type,requested,sent",
    [
        (2, 120, 120),       # Fahrenheit device: whole degrees
        (2, 120.4, 120),
        (1, 50, 100),        # Celsius device: half-degree steps, sent x2
        (1, 48.9, 98),       # e.g. 120 F already converted to C by Home Assistant
    ],
)
def test_set_temperature_encoding(temperature_type, requested, sent):
    entity, channel = make_entity(temperature_type)
    asyncio.run(entity.async_set_temperature(**{ATTR_TEMPERATURE: requested}))
    assert channel.sent == sent


def test_no_deprecated_temperature_properties_overridden():
    for name in ("temperature_unit", "current_temperature", "target_temperature"):
        assert name not in NavienWaterHeaterEntity.__dict__
