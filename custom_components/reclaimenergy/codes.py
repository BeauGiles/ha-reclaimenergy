"""Error and fault messages, see docs/error-codes.md."""

# register 202 values that mean there is no error
NO_ERROR = (0, 32381)

ERROR_CODES = {
    32902: "Abnormal revolution of compressor",
    32904: "Current detection error",
    32905: "Outdoor temp. sensor error",
    32908: "Outgoing water temp. sensor error",
    32909: "Water Circulation system failure",
    32913: "Main PCB failure",
    32914: "Control PCB failure",
    32918: "Start-up failure of compressor",
    32919: "Outdoor fan lock",
    32920: "Stop by detecting input overcurrent",
    32921: "Heating pump error",
    32924: "Stop by outgoing water temperature error",
    32931: "Stop by Discharge temperature error",
    32933: "Communication error between main PCB and control PCB",
    32948: "Module sensor error",
    32979: "Discharge temp. sensor error",
    32981: "Suction temp. sensor error",
    32982: "Defrost sensor error",
    32984: "Return water temp. sensor error",
    32996: "Module temperature error",
    32997: "Detecting output overcurrent",
    33008: "Stop by detecting gas leakage",
    33010: "Power voltage error",
}

# bit number to message, register 48
FAULT_FLAGS_1 = {
    0: "Heat Pump Sensor Error",
    1: "Compressor Error/Refrigerant Shortage",
    2: "PCB Error",
    3: "Circulation Failure",
    4: "Pump Error",
    5: "Fan Motor Error",
    6: "Discharge Temperature Error",
}

# bit number to message, register 49
FAULT_FLAGS_2 = {
    0: "Modbus Error",
    11: "Tank Temperature Limit Not Reached",
    12: "Thermistor Open Fault",
    13: "Thermistor Short Fault",
    14: "Thermistor Loose Fault",
    15: "Ambient Temperature Sensor Fault",
}
