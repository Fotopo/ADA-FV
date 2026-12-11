"""Wi-Fi-only hardware check. No RS485, PZEM, or Firebase writes."""

import network
import time

import config as cfg
from wifi_red import connect_wifi


def run():
    wlan = network.WLAN(network.STA_IF)
    print("Connecting to Wi-Fi:", cfg.WIFI_SSID)
    try:
        connect_wifi(wlan)
        start = time.ticks_ms()
        while not wlan.isconnected() and time.ticks_diff(time.ticks_ms(), start) < 20000:
            time.sleep_ms(250)
        if wlan.isconnected():
            print("Wi-Fi OK:", wlan.ifconfig()[0])
        else:
            print("Wi-Fi ERROR: connection timed out")
    except Exception as error:
        print("Wi-Fi ERROR:", error)


if __name__ == "__main__":
    run()
