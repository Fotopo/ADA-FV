"""MPPT-only hardware check. Does not touch PZEM, Wi-Fi or Firebase."""

from machine import Pin, UART

import config as cfg
from mppt import read_mppt


def run():
    direction = Pin(cfg.RS485_DE_RE, Pin.OUT, value=0)
    uart = UART(cfg.UART_ID, baudrate=9600, bits=8, parity=None, stop=1,
                tx=Pin(cfg.RS485_TX), rx=Pin(cfg.RS485_RX), timeout=0)
    try:
        data = read_mppt(uart, direction)
        print("MPPT OK:", data)
        print("Charging power is estimated; 0x0111 is not used.")
    except Exception as error:
        print("MPPT ERROR:", error)
    finally:
        direction.value(0)
        uart.deinit()


if __name__ == "__main__":
    run()
