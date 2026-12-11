"""Read the experimentally identified MPPT holding registers."""

import time
from machine import Pin

import config as cfg
from modbus_crc import find_frame, with_crc

RESPONSE_TIMEOUT_MS = 450


def mppt_register(uart, direction, address):
    request = with_crc(bytes((1, 3, address >> 8, address & 0xFF, 0, 1)))
    uart.read()
    time.sleep_ms(10)
    direction.value(1)
    try:
        uart.write(request)
        uart.flush()
        time.sleep_us(1250)
    finally:
        direction.value(0)

    # An undriven bus yields a variable run of noise before the response, so
    # search for a CRC-valid frame instead of assuming where it starts.
    raw = bytearray()
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < RESPONSE_TIMEOUT_MS:
        available = uart.any()
        if available:
            raw.extend(uart.read(available))
            frame = find_frame(raw, b"\x01\x03\x02", 7)
            if frame:
                return (frame[3] << 8) | frame[4]
            frame = find_frame(raw, b"\x01\x83", 5)
            if frame:
                raise OSError("MPPT exception 0x%02X at 0x%04X" % (frame[2], address))
        time.sleep_ms(2)
    if not any(raw):
        raise OSError("MPPT timeout at 0x%04X" % address)
    raise OSError("MPPT invalid response at 0x%04X" % address)


def read_mppt(uart, direction):
    uart.init(baudrate=9600, bits=8, parity=None, stop=1,
              tx=Pin(cfg.RS485_TX), rx=Pin(cfg.RS485_RX), timeout=0)
    direction.value(0)
    # An incomplete set of registers is discarded; never reuse older values.
    addresses = (0x0100, 0x0101, 0x0102, 0x0107, 0x0108, 0x0109)
    values = {}
    for address in addresses:
        values[address] = mppt_register(uart, direction, address)
        time.sleep_ms(40)
    if values[0x0100] > 100:
        raise ValueError("MPPT SOC outside 0..100")
    result = {
        "SOC": values[0x0100],
        "Vbat": values[0x0101] / 10,
        "Charge_I": values[0x0102] / 100,
        "PV1_V": values[0x0107] / 10,
        "PV1_I": values[0x0108] / 100,
        "PV1_P": values[0x0109],
    }
    # Estimated charge only, not signed net battery flow.
    result["Charge_P_est"] = round(result["Vbat"] * result["Charge_I"], 2)
    return result
