"""Wi-Fi connection helper shared by the network test and integrated loop."""

import config as cfg


def connect_wifi(wlan):
    if wlan.isconnected():
        return True
    if not wlan.active():
        wlan.active(True)
    if cfg.WIFI_PASSWORD:
        wlan.connect(cfg.WIFI_SSID, cfg.WIFI_PASSWORD)
    else:
        wlan.connect(cfg.WIFI_SSID)
    return wlan.isconnected()
