"""Independent ESP32-C5 configuration for the MPPT + PZEM prototype."""

# Use the same Wi-Fi network as BANCO_1. Fill only this board's credentials
# if that network changes; do not copy MQTT client IDs or secrets from BANCO_1.
WIFI_SSID = "TU_RED_WIFI"
WIFI_PASSWORD = "TU_CLAVE_WIFI"

FIREBASE_URL = "https://prueba---srne-1-default-rtdb.firebaseio.com"
BANK_ID = "BANCO_2"

RS485_TX = 23
RS485_RX = 24
RS485_DE_RE = 10
PZEM_TX = 9
PZEM_RX = 8
PZEM_ADDRESS = 0x01
UART_ID = 1

# Inverter calibration (2026-12-07, two operating points).
# DC clamp zeroed: 0.5 A idle at 12.3 V (6.15 W), 6.5 A at 65.5 W AC and
# 9.9 A at ~101 W AC. Implied efficiency is 88.5-88.8%, so 0.89 fits both
# points within 1 W. Do not fit idle and efficiency together from only two
# points: that drops idle to 5.46 W, below the measured 0.5 A.
INVERSOR_REPOSO_W = 6.15
INVERSOR_EFICIENCIA = 0.89
BALANCE_DEADBAND_A = 0.1

SAMPLE_INTERVAL_MS = 5000
LIVE_INTERVAL_MS = 5000
HISTORY_INTERVAL_MS = 300000
NETWORK_RETRY_MS = 15000
FIREBASE_RETRY_MS = 30000
