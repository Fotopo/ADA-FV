"""Read the PZEM-004T v3.0 AC output measurements."""

from machine import Pin

import config as cfg
from modbus_crc import crc16, receive, with_crc


def decode_pzem(frame, address):
    if (len(frame) != 25 or frame[0] != address or frame[1:3] != b"\x04\x14"
            or crc16(frame[:-2]) != (frame[-2] | frame[-1] << 8)):
        raise OSError("PZEM invalid response")
    data = frame[3:23]

    def word(index):
        return (data[index * 2] << 8) | data[index * 2 + 1]

    def two_words(index):
        return word(index) | word(index + 1) << 16

    return {
        "Load_V": word(0) / 10,
        "Load_I": two_words(1) / 1000,
        "Load_P": two_words(3) / 10,
        "Load_E_Wh": two_words(5),
        "Load_Hz": word(7) / 10,
        "Load_PF": word(8) / 100,
        "PZEM_alarm_raw": word(9),
    }


def read_pzem(uart):
    uart.init(baudrate=9600, bits=8, parity=None, stop=1,
              tx=Pin(cfg.PZEM_TX), rx=Pin(cfg.PZEM_RX), timeout=0)
    uart.read()
    uart.write(with_crc(bytes((cfg.PZEM_ADDRESS, 4, 0, 0, 0, 10))))
    uart.flush()
    raw = receive(uart, 25, 0x84, 900, cfg.PZEM_ADDRESS)
    if raw[:2] == bytes((0, cfg.PZEM_ADDRESS)):
        raw = raw[1:]
    if len(raw) == 5 and raw[0] == cfg.PZEM_ADDRESS and raw[1] == 0x84:
        if crc16(raw[:-2]) == (raw[-2] | raw[-1] << 8):
            raise OSError("PZEM exception 0x%02X" % raw[2])
    return decode_pzem(raw, cfg.PZEM_ADDRESS)
