"""Tests for payload conversion in navien_api, using captured NCB-H payloads."""
import copy
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"

# Load navien_api.py directly so the tests don't need Home Assistant installed.
_spec = importlib.util.spec_from_file_location(
    "navien_api", ROOT / "custom_components" / "navien_water_heater" / "navien_api.py"
)
navien_api = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(navien_api)


def load(name):
    return json.loads((FIXTURES / name).read_text(encoding="utf-8"))


def channel_info():
    return load("ncb_h_channel_info.json")["response"]["channelInfo"]["channelList"][0]["channel"]


def status(name):
    return load(name)["response"]["channelStatus"]["channel"]


def make_channel(info=None):
    return navien_api.NavilinkChannel(1, info if info is not None else channel_info(), hub=None)


def unit(channel):
    return channel.channel_status["unitInfo"]["unitStatusList"][0]


def test_ncb_h_space_heating_conversion():
    ch = make_channel()
    ch.update_channel_status(status("ncb_h_status_space_heat.json"))
    s = ch.channel_status
    assert s["powerStatus"] is True
    assert s["onDemandUseFlag"] is False
    assert s["avgCalorie"] == 48.0  # raw 96 -> percent
    assert unit(ch)["gasInstantUsage"] == round(2390 * 10 * 3.968, 1)  # BTU/h
    assert unit(ch)["accumulatedGasUsage"] == round(274 * 35.314667 / 10.0, 1)  # ft3
    # Fahrenheit temperatures pass through unchanged, including combi-only fields.
    assert unit(ch)["currentSupplyTemp"] == 135
    assert unit(ch)["currentReturnTemp"] == 106
    assert s["heatSettingTemp"] == 180
    assert s["outdoorTemperature"] == 48


def test_ncb_h_dhw_flow_conversion():
    ch = make_channel()
    ch.update_channel_status(status("ncb_h_status_dhw.json"))
    assert unit(ch)["DHWFlowRate"] == round(60 / 37.85, 1)  # gal/min
    assert unit(ch)["operationMode"] == 32


def test_raw_payloads_are_preserved():
    ch = make_channel()
    raw = status("ncb_h_status_idle.json")
    ch.update_channel_status(copy.deepcopy(raw))
    assert ch.raw_channel_status == raw
    assert ch.raw_channel_info == channel_info()


@pytest.mark.parametrize("missing", ["powerStatus", "onDemandUseFlag", "avgCalorie", "unitInfo"])
def test_missing_channel_keys_do_not_raise(missing):
    s = status("ncb_h_status_idle.json")
    del s[missing]
    make_channel().update_channel_status(s)


@pytest.mark.parametrize("missing", ["gasInstantUsage", "accumulatedGasUsage", "DHWFlowRate"])
@pytest.mark.parametrize("temperature_type", [1, 2])
def test_missing_unit_keys_do_not_raise(missing, temperature_type):
    info = channel_info()
    info["temperatureType"] = temperature_type
    s = status("ncb_h_status_idle.json")
    del s["unitInfo"]["unitStatusList"][0][missing]
    make_channel(info).update_channel_status(s)


def test_unit_count_larger_than_unit_list_does_not_raise():
    s = status("ncb_h_status_idle.json")
    s["unitCount"] = 3
    make_channel().update_channel_status(s)


def test_celsius_conversion():
    info = channel_info()
    info["temperatureType"] = 1
    info["setupDHWTempMin"] = 70
    info["setupDHWTempMax"] = 120
    ch = make_channel(info)
    assert ch.channel_info["setupDHWTempMin"] == 35.0
    assert ch.channel_info["setupDHWTempMax"] == 60.0

    s = status("ncb_h_status_dhw.json")
    s["DHWSettingTemp"] = 100
    u = s["unitInfo"]["unitStatusList"][0]
    u["currentOutletTemp"] = 99
    u["gasInstantUsage"] = 123
    u["DHWFlowRate"] = 60
    ch.update_channel_status(s)
    assert ch.channel_status["DHWSettingTemp"] == 50.0
    assert unit(ch)["currentOutletTemp"] == 49.5
    assert unit(ch)["gasInstantUsage"] == round(123 * 100 / 10.0, 1)  # NCB-H uses GIU factor 100
    assert unit(ch)["DHWFlowRate"] == 6.0


def test_celsius_conversion_of_combi_fields():
    info = channel_info()
    info["temperatureType"] = 1
    info["setupHeatTempMin"] = 80
    info["setupHeatTempMax"] = 164
    ch = make_channel(info)
    assert ch.channel_info["setupHeatTempMin"] == 40.0
    assert ch.channel_info["setupHeatTempMax"] == 82.0

    s = status("ncb_h_status_space_heat.json")
    s["heatSettingTemp"] = 164
    s["outdoorTemperature"] = 17
    u = s["unitInfo"]["unitStatusList"][0]
    u["currentSupplyTemp"] = 120
    u["currentReturnTemp"] = 101
    ch.update_channel_status(s)
    assert ch.channel_status["heatSettingTemp"] == 82.0
    assert ch.channel_status["outdoorTemperature"] == 8.5
    assert unit(ch)["currentSupplyTemp"] == 60.0
    assert unit(ch)["currentReturnTemp"] == 50.5


@pytest.mark.parametrize("unit_type,expected", [(13, True), (2, True), (1, False), (14, False), (None, False)])
def test_is_combi(unit_type, expected):
    info = channel_info()
    s = status("ncb_h_status_idle.json")
    if unit_type is None:
        del info["unitType"]
        del s["unitType"]
    else:
        info["unitType"] = unit_type
        s["unitType"] = unit_type
    ch = make_channel(info)
    assert ch.is_combi() == expected  # from channel_info before any status arrives
    ch.update_channel_status(s)
    assert ch.is_combi() == expected


def test_tankless_gas_factor_unchanged():
    s = status("ncb_h_status_space_heat.json")
    s["unitType"] = navien_api.DeviceSorting.NPE.value
    ch = make_channel()
    ch.update_channel_status(s)
    assert unit(ch)["gasInstantUsage"] == round(2390 * 1 * 3.968, 1)


def test_unknown_unit_type_is_not_scaled():
    s = status("ncb_h_status_space_heat.json")
    s["unitType"] = 99
    ch = make_channel()
    ch.update_channel_status(s)
    assert unit(ch)["gasInstantUsage"] == 2390
