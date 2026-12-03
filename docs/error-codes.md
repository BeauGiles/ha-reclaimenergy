# Reclaim V2 error and fault codes

Extracted from the Reclaim iOS app 1.05. None of these faults has been observed on a real unit.

## Current error code (register 202)

`32381` (0x7E7D) means no error. The app shows no text for a value that is not listed.

| Value | Hex | Message |
|---|---|---|
| 32902 | 0x8086 | Abnormal revolution of compressor |
| 32904 | 0x8088 | Current detection error |
| 32905 | 0x8089 | Outdoor temp. sensor error |
| 32908 | 0x808C | Outgoing water temp. sensor error |
| 32909 | 0x808D | Water Circulation system failure |
| 32913 | 0x8091 | Main PCB failure |
| 32914 | 0x8092 | Control PCB failure |
| 32918 | 0x8096 | Start-up failure of compressor |
| 32919 | 0x8097 | Outdoor fan lock |
| 32920 | 0x8098 | Stop by detecting input overcurrent |
| 32921 | 0x8099 | Heating pump error |
| 32924 | 0x809C | Stop by outgoing water temperature error |
| 32931 | 0x80A3 | Stop by Discharge temperature error |
| 32933 | 0x80A5 | Communication error between main PCB and control PCB |
| 32948 | 0x80B4 | Module sensor error |
| 32979 | 0x80D3 | Discharge temp. sensor error |
| 32981 | 0x80D5 | Suction temp. sensor error |
| 32982 | 0x80D6 | Defrost sensor error |
| 32984 | 0x80D8 | Return water temp. sensor error |
| 32996 | 0x80E4 | Module temperature error |
| 32997 | 0x80E5 | Detecting output overcurrent |
| 33008 | 0x80F0 | Stop by detecting gas leakage |
| 33010 | 0x80F2 | Power voltage error |

## Fault flags 1 (register 48)

Bit field: several can be set at once.

| Bit | Mask | Message |
|---|---|---|
| 0 | 1 | Heat Pump Sensor Error |
| 1 | 2 | Compressor Error/Refrigerant Shortage |
| 2 | 4 | PCB Error |
| 3 | 8 | Circulation Failure |
| 4 | 16 | Pump Error |
| 5 | 32 | Fan Motor Error |
| 6 | 64 | Discharge Temperature Error |

## Fault flags 2 (register 49)

Bit field: several can be set at once.

| Bit | Mask | Message |
|---|---|---|
| 0 | 1 | Modbus Error |
| 11 | 2048 | Tank Temperature Limit Not Reached |
| 12 | 4096 | Thermistor Open Fault |
| 13 | 8192 | Thermistor Short Fault |
| 14 | 16384 | Thermistor Loose Fault |
| 15 | 32768 | Ambient Temperature Sensor Fault |

## Confidence

- Message text, error values and bit numbers come directly from the app tables and decoder.
- That table 1 belongs to register 48 and table 2 to register 49 is inferred from the order of the app's fields, not traced.
- Error history (registers 203-210) reads 32381 on an unfaulted unit. It is assumed to use the same values.
- Register 202 read 0 on the test unit, which the app's decoder does not list. Treat 0 as no error too.
