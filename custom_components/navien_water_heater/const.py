"""Constants for Navien Water Heater integration."""

DOMAIN = "navien_water_heater"

# Source: Navien NPE Service Manual, section 5.1 "Error Code List" (v2.21)
ERROR_CODE_DESCRIPTIONS = {
    3: {0: "Ignition failure"},
    4: {0: "False flame detection"},
    12: {0: "Flame loss"},
    16: {0: "Overheating of heat exchanger"},
    30: {0: "Exhaust overheat: flue temperature exceeded 230°F (110°C) for more than 10 seconds"},
    47: {1: "Abnormal exhaust thermistor (open)", 2: "Abnormal exhaust thermistor (short)"},
    60: {
        1: "Abnormal Dual Venturi limit switch operation (ON)",
        2: "Abnormal Dual Venturi limit switch operation (Close OFF)",
        3: "Abnormal Dual Venturi limit switch operation (Open ON)",
    },
    109: {0: "Abnormal fan motor activity"},
    110: {
        1: "Exhaust blockage (checking the fan)",
        2: "Exhaust blockage (using hot water)",
        3: "Exhaust blockage (using space heating)",
    },
    407: {1: "Abnormal hot water outlet thermistor (open)", 2: "Abnormal hot water outlet thermistor (short)"},
    421: {1: "Abnormal cold water inlet thermistor (open)", 2: "Abnormal cold water inlet thermistor (short)"},
    432: {1: "Abnormal cold water inlet 2 thermistor (open)", 2: "Abnormal cold water inlet 2 thermistor (short)"},
    434: {1: "Abnormal water adjustment valve (open)", 2: "Abnormal water adjustment valve (close)"},
    438: {0: 'Abnormal circulation pump ("A" models only)'},
    439: {0: "Abnormal flow sensor"},
    441: {1: "Abnormal hot water inlet 2 thermistor (open)", 2: "Abnormal hot water inlet 2 thermistor (short)"},
    445: {1: "Abnormal mixing valve (open)", 2: "Abnormal mixing valve (close)"},
    515: {
        **{i: "Abnormal communication between PCB and igniter" for i in range(1, 9)},
        9: "Abnormal communication between PCB and fan",
        10: "Abnormal monitoring device of PCB",
        **{i: "Abnormal communication between PCB and Dual Venturi" for i in (11, 12)},
    },
    517: {0: "Abnormal dip switch setting"},
    593: {1: "Abnormal panel key"},
    594: {
        0: "Abnormal input data from high limit switch of heat exchanger",
        1: "Abnormal input data from exhaust sensor",
        2: "Abnormal input data from flame rod",
        **{i: "Abnormal memory of PCB" for i in range(3, 15)},
        15: "Below the range of input data from pressure sensor",
        16: "Over the range of input data from pressure sensor",
    },
    615: {
        0: "Abnormal input data from high limit switch of heat exchanger",
        1: "Abnormal input data from exhaust sensor",
        2: "Abnormal input data from flame rod",
        **{i: "Abnormal memory of PCB" for i in range(3, 15)},
        15: "Below the range of input data from pressure sensor",
        16: "Over the range of input data from pressure sensor",
    },
    736: {0: "Abnormal cascade communication"},
    740: {
        1: "Abnormal outdoor temperature sensor (open, outdoor reset curve enabled)",
        2: "Abnormal outdoor temperature sensor (short, outdoor reset curve enabled)",
    },
    760: {0: "Flushing/service alarm"},
    782: {0: "Abnormal Main-Panel communication"},
    785: {0: "Abnormal flow switch operation"},
}


# Combi boiler unit operationMode values, observed on an NCB-H.
# 32 persists for a few minutes after a hot water draw ends (pump overrun).
# 8 is inferred to be combi pre-heat (NCB-H I&O manual 3.6.7, on by default
# without external recirculation): a short low-fire burn with no DHW flow and
# return tracking supply, i.e. no flow through the heating loop. Unconfirmed.
OPERATION_MODE_IDLE = "idle"
OPERATION_MODE_PREHEAT = "preheat"
OPERATION_MODE_SPACE_HEATING = "space_heating"
OPERATION_MODE_HOT_WATER = "hot_water"
OPERATION_MODE_OTHER = "other"
OPERATION_MODES = {
    0: OPERATION_MODE_IDLE,
    8: OPERATION_MODE_PREHEAT,
    16: OPERATION_MODE_SPACE_HEATING,
    32: OPERATION_MODE_HOT_WATER,
}
OPERATION_MODE_OPTIONS = [
    OPERATION_MODE_IDLE,
    OPERATION_MODE_PREHEAT,
    OPERATION_MODE_SPACE_HEATING,
    OPERATION_MODE_HOT_WATER,
    OPERATION_MODE_OTHER,
]


def get_operation_mode(raw_mode):
    """Map a raw unit operationMode to an operation mode option, or None if missing."""
    if raw_mode is None:
        return None
    return OPERATION_MODES.get(raw_mode, OPERATION_MODE_OTHER)


# Source: Navien NCB-H User's Information Manual, section 5.2
# "Understanding Error Codes". The manual lists codes only, no sub-codes.
COMBI_ERROR_CODE_DESCRIPTIONS = {
    1: "Heat exchanger overheat",
    3: "Ignition failure",
    4: "False flame",
    12: "Flame loss",
    16: "Heat exchanger overheat",
    30: "Exhaust overheat",
    31: "Burner overheat",
    46: "Heat exchanger thermistor",
    47: "Exhaust thermistor",
    60: "Abnormal Dual Venturi",
    109: "Abnormal fan motor",
    110: "Exhaust blockage",
    205: "Heating supply temperature sensor",
    218: "Heating return temperature sensor",
    278: "External supply sensor not detected",
    279: "External return sensor not detected",
    351: "Abnormal auto feeder valve",
    352: "High water pressure",
    353: "Water pressure sensor",
    407: "Domestic hot water outlet sensor",
    421: "Domestic cold water inlet sensor",
    434: "Abnormal water adjustment valve",
    439: "No domestic water flow detected",
    441: "Domestic hot water outlet 2 sensor",
    445: "Abnormal mixing valve",
    515: "Abnormal PCB",
    517: "Abnormal DIP switch",
    594: "Abnormal EEPROM",
    615: "Abnormal memory",
    736: "Cascade communication",
    740: "Outdoor sensor not detected",
    761: "Pump aquastat not detected",
    762: "Vent pipe not fully inserted",
    773: "Improper gas type detected",
    777: "Low water cutoff activated",
    782: "Front panel communication",
    784: "Zone controller communication",
    786: "Improper front panel",
    788: "Incorrect gas type setting",
}


def get_error_description(error_code, sub_error_code, is_combi=False):
    """Look up the human-readable description for an error/sub-error code pair.

    Combi boilers use the NCB-H table, which has no sub-codes. Tankless units
    use the NPE table, which describes each sub-code.
    """
    if is_combi:
        return COMBI_ERROR_CODE_DESCRIPTIONS.get(error_code)
    return ERROR_CODE_DESCRIPTIONS.get(error_code, {}).get(sub_error_code)
