"""Tests for const.py helpers (no Home Assistant needed)."""
import importlib.util
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
FIXTURES = Path(__file__).parent / "fixtures"

_spec = importlib.util.spec_from_file_location(
    "navien_const", ROOT / "custom_components" / "navien_water_heater" / "const.py"
)
const = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(const)


@pytest.mark.parametrize(
    "raw,expected",
    [
        (0, "idle"),
        (16, "space_heating"),
        (32, "hot_water"),
        (8, "preheat"),
        (12345, "other"),
        (None, None),
    ],
)
def test_get_operation_mode(raw, expected):
    assert const.get_operation_mode(raw) == expected


def test_every_mapped_mode_is_an_option():
    assert set(const.OPERATION_MODES.values()) | {const.OPERATION_MODE_OTHER} == set(const.OPERATION_MODE_OPTIONS)


@pytest.mark.parametrize(
    "code,sub_code,is_combi,expected",
    [
        (352, 0, True, "High water pressure"),          # combi-only code
        (205, 0, True, "Heating supply temperature sensor"),
        (110, 3, True, "Exhaust blockage"),             # combi table ignores sub-codes
        (110, 3, False, "Exhaust blockage (using space heating)"),  # tankless keeps sub-code detail
        (352, 0, False, None),                          # not in the tankless table
        (0, 0, True, None),                             # no error
        (0, 0, False, None),
    ],
)
def test_get_error_description(code, sub_code, is_combi, expected):
    assert const.get_error_description(code, sub_code, is_combi=is_combi) == expected


def test_error_description_defaults_to_tankless_table():
    assert const.get_error_description(3, 0) == "Ignition failure"


def test_combi_error_table_size():
    # NCB-H User's Information Manual, section 5.2, lists 39 codes.
    assert len(const.COMBI_ERROR_CODE_DESCRIPTIONS) == 39


@pytest.mark.parametrize(
    "fixture,expected",
    [
        ("ncb_h_status_idle.json", "idle"),
        ("ncb_h_status_dhw.json", "hot_water"),
        ("ncb_h_status_space_heat.json", "space_heating"),
    ],
)
def test_captured_payloads_decode_to_expected_mode(fixture, expected):
    payload = json.loads((FIXTURES / fixture).read_text(encoding="utf-8"))
    raw = payload["response"]["channelStatus"]["channel"]["unitInfo"]["unitStatusList"][0]["operationMode"]
    assert const.get_operation_mode(raw) == expected
