"""BANCO_2: MPPT RS485 + PZEM AC + Firebase on one ESP32-C5.

Run on MicroPython v1.29.0. UART1 is remapped sequentially between the
MPPT and PZEM; UART0 remains available to Thonny. Read-only for both devices.
No readings are reused after a failed acquisition.
"""

import gc
import time
from machine import Pin, UART
import network

import config as cfg
from firebase_rtdb import firebase_send
from balance import battery_balance
from mppt import read_mppt
from pzem import read_pzem
from wifi_red import connect_wifi

_MARKS = set()


def mark(tag):
    """Append a one-time diagnostic marker to /bootlog.txt (best effort)."""
    try:
        if tag in _MARKS:
            return
        _MARKS.add(tag)
        with open("/bootlog.txt", "a") as log:
            log.write("  %s\n" % tag)
    except Exception:
        pass


def main():
    direction = Pin(cfg.RS485_DE_RE, Pin.OUT, value=0)
    uart = UART(cfg.UART_ID, baudrate=9600, bits=8, parity=None, stop=1,
                tx=Pin(cfg.RS485_TX), rx=Pin(cfg.RS485_RX), timeout=0)
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    next_sample = time.ticks_ms()
    next_live = next_sample
    next_history = next_sample
    next_wifi = next_sample
    current = None
    print("BANCO_2: MPPT + PZEM. Only read operations.")
    mark("main_start")
    try:
        while True:
            now = time.ticks_ms()
            if time.ticks_diff(now, next_sample) >= 0:
                next_sample = time.ticks_add(now, cfg.SAMPLE_INTERVAL_MS)
                current = {"mppt_ok": False, "pzem_ok": False}
                try:
                    current.update(read_mppt(uart, direction))
                    current["mppt_ok"] = True
                except Exception as error:
                    print("[MPPT]", error)
                try:
                    current.update(read_pzem(uart))
                    current["pzem_ok"] = True
                except Exception as error:
                    print("[PZEM]", error)
                if current["mppt_ok"] and current["pzem_ok"]:
                    try:
                        current.update(battery_balance(
                            current["Vbat"], current["Charge_I"],
                            current["Load_P"]))
                    except Exception as error:
                        print("[Balance]", error)
                if current["mppt_ok"] or current["pzem_ok"]:
                    mark("sample_ok")
                print("[BANCO_2]", current)

            if not wlan.isconnected() and time.ticks_diff(now, next_wifi) >= 0:
                next_wifi = time.ticks_add(now, cfg.NETWORK_RETRY_MS)
                try:
                    connect_wifi(wlan)
                    if wlan.isconnected():
                        mark("wifi_ok")
                except Exception as error:
                    print("[Wi-Fi]", error)

            if wlan.isconnected():
                mark("wifi_ok")

            if current and (current["mppt_ok"] or current["pzem_ok"]) and wlan.isconnected():
                for section, method, due, interval in (
                    ("vivo", "PUT", next_live, cfg.LIVE_INTERVAL_MS),
                    ("historial", "POST", next_history, cfg.HISTORY_INTERVAL_MS),
                ):
                    if time.ticks_diff(now, due) < 0:
                        continue
                    try:
                        firebase_send(method, section, current)
                        mark("publish_ok")
                        print("[Firebase]", section, cfg.BANK_ID)
                        next_due = time.ticks_add(time.ticks_ms(), interval)
                    except Exception as error:
                        print("[Firebase]", section, error)
                        next_due = time.ticks_add(time.ticks_ms(), cfg.FIREBASE_RETRY_MS)
                    if section == "vivo":
                        next_live = next_due
                    else:
                        next_history = next_due
                    gc.collect()
            time.sleep_ms(50)
    finally:
        direction.value(0)
        uart.deinit()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Stopped.")
    except Exception as error:
        try:
            import sys
            with open("/crashlog.txt", "w") as log:
                sys.print_exception(error, log)
        except Exception:
            pass
        print("CRASH:", error)
