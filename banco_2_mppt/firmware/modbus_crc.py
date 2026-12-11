"""Shared Modbus RTU CRC and bounded UART receive for both read-only devices."""

import time


def crc16(data):
    crc = 0xFFFF
    for byte in data:
        crc ^= byte
        for _ in range(8):
            crc = (crc >> 1) ^ (0xA001 if crc & 1 else 0)
    return crc


def with_crc(frame):
    crc = crc16(frame)
    return frame + bytes((crc & 0xFF, crc >> 8))


def receive(uart, expected_length, exception_function, timeout_ms, address):
    raw = bytearray()
    start = time.ticks_ms()
    while time.ticks_diff(time.ticks_ms(), start) < timeout_ms:
        available = uart.any()
        if available:
            raw.extend(uart.read(available))
            # The RS485 adapter may produce one zero before the slave address.
            frame = raw[1:] if raw[:2] == bytes((0, address)) else raw
            if len(frame) >= 5 and frame[1] == exception_function:
                break
            if len(frame) >= expected_length:
                break
        time.sleep_ms(2)
    return raw


def find_frame(raw, header, length):
    """Return the first CRC-valid frame starting with header, or None."""
    for start in range(len(raw) - length + 1):
        frame = raw[start:start + length]
        if (frame[:len(header)] == header
                and crc16(frame[:-2]) == (frame[-2] | frame[-1] << 8)):
            return frame
    return None
