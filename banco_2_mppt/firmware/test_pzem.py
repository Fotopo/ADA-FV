"""PZEM-only hardware check. Does not touch MPPT, Wi-Fi or Firebase."""

from machine import Pin, UART

import config as cfg
from pzem import read_pzem


def run():
    uart = UART(cfg.UART_ID, baudrate=9600, bits=8, parity=None, stop=1,
                tx=Pin(cfg.PZEM_TX), rx=Pin(cfg.PZEM_RX), timeout=0)
    try:
        print("PZEM OK:", read_pzem(uart))
    except Exception as error:
        print("PZEM ERROR:", error)
    finally:
        uart.deinit()


if __name__ == "__main__":
    run()
