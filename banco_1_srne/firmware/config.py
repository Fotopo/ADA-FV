# ============================================================================
#  ADA-FV - Inversor SRNE HF2430U80-H
#  Configuracion del firmware MicroPython (ESP32-C3 SuperMini / ESP32-C5)
# ============================================================================
#  >>> ESTE ES EL UNICO ARCHIVO QUE DEBES EDITAR <<<
# ============================================================================

# ----------------------------------------------------------------------------
# 1) RED WI-FI
# ----------------------------------------------------------------------------
#  "Wi-Fi Unimagdalena" es una red abierta (sin contrasena).
#  Deje WIFI_PASSWORD = "" si la red no tiene clave.
#
#  IMPORTANTE:
#    - ESP32-C3 SuperMini  -> SOLO 2.4 GHz. No puede conectarse a una red 5 GHz.
#    - ESP32-C5            -> 2.4 GHz + 5 GHz (WiFi 6 dual band).
#  Si la red "Wi-Fi Unimagdalena" es 5G y usas la C3, debes usar la variante
#  de 2.4 GHz de la universidad. Con la C5 funciona en 5 GHz.
WIFI_SSID = "TU_RED_WIFI"
WIFI_PASSWORD = "TU_CLAVE_WIFI"

# Nombre del dispositivo en la red (solo si el firmware lo soporta)
WIFI_HOSTNAME = "esp32-srne"

# Tiempo maximo de conexion inicial (segundos)
WIFI_TIMEOUT_S = 20

# ----------------------------------------------------------------------------
# 2) MQTT - HiveMQ Cloud (TLS)
# ----------------------------------------------------------------------------
MQTT_SERVER = "4325883770dc4f9a99235e7224ec5bb2.s1.eu.hivemq.cloud"
MQTT_PORT = 8883
MQTT_USER = "TU_USUARIO_MQTT"
MQTT_PASS = "TU_CLAVE_MQTT"

# Identificador unico del cliente. Si conectas varias placas, cambia el final
# (por ejemplo b"ESP32C5-SRNE-02"); dos clientes con el mismo ID se
# desconectan entre si.
MQTT_CLIENT_ID = b"ESP32C5-SRNE-01"

TOPIC_DATA = b"ada-fv/srne/data"
TOPIC_STATUS = b"ada-fv/srne/status"

# Firebase Realtime Database (REST HTTPS). Requires write access for these paths.
FIREBASE_URL = "https://prueba---srne-1-default-rtdb.firebaseio.com"
FIREBASE_BANK_ID = "BANCO_1"
FIREBASE_LIVE_INTERVAL_MS = 5000
FIREBASE_HISTORY_INTERVAL_MS = 300000
FIREBASE_TIMEOUT_S = 8
FIREBASE_REINTENTO_MS = 30000

# TLS: HiveMQ Cloud usa certificado valido, pero MicroPython no trae el
# almacen de CA completo. Con CERT_NONE la conexion es cifrada igual.
MQTT_TLS = True
MQTT_TLS_VERIFICAR = False      # True solo si subes el certificado raiz
MQTT_KEEPALIVE_S = 60

# ----------------------------------------------------------------------------
# 3) RS485 / MODBUS RTU
# ----------------------------------------------------------------------------
#  Cableado (lado TTL del conversor RS485):
#     ESP32 3V3  -> VCC del modulo
#     ESP32 GND  -> GND del modulo
#     ESP32 GPIO1 (TX) -> TXD/DI del modulo   (transmision)
#     ESP32 GPIO0 (RX) <- RXD/RO del modulo   (recepcion)
#
#  NOTA: en ESP32-C3 y ESP32-C5, GPIO0 y GPIO1 no son pines de strapping
#  (en el C5 los de arranque son GPIO2, 7, 25, 27 y 28). Si usa una placa
#  ESP32 clasica, GPIO0 si es strapping: desconecte el modulo al grabar.
RS485_UART = 1
RS485_TX_PIN = 1
RS485_RX_PIN = 0

# Parametros del inversor SRNE HF2430U80-H (segun protocolo V2.08)
RS485_BAUDRATE = 9600
RS485_BITS = 8
RS485_PARITY = None            # None = sin paridad (8N1)
RS485_STOP = 1
MODBUS_SLAVE = 1               # Direccion Modbus del inversor (0x01)

# Tiempo maximo de espera de la respuesta del inversor (ms)
MODBUS_TIMEOUT_MS = 400

# Pausa entre transacciones Modbus (ms). El protocolo exige >= 3.5
# caracteres de silencio; a 9600 baudios son ~3.7 ms.
MODBUS_PAUSA_MS = 8

# Pin DE/RE del modulo RS485, si el modulo lo necesita.
#   None  -> modulo con auto-direccion (solo VCC/GND/TX/RX)  [caso actual]
#   numero-> GPIO que controla DE/RE (se pone en alto al transmitir)
RS485_DE_PIN = None

# ----------------------------------------------------------------------------
# 4) FRECUENCIAS DE TRABAJO
# ----------------------------------------------------------------------------
# Cada cuanto se lee el inversor por RS485
INTERVALO_LECTURA_MS = 2000

# Cada cuanto se publica por MQTT (puede ser igual o mayor que la lectura)
INTERVALO_PUBLICACION_MS = 5000

# Cada cuanto se imprime un resumen por el puerto serie de depuracion
INTERVALO_DIAGNOSTICO_MS = 10000

# Reintento de Wi-Fi / MQTT cuando se caen (no bloquea la lectura RS485)
REINTENTO_RED_MS = 15000

# ----------------------------------------------------------------------------
# 5) DIAGNOSTICO
# ----------------------------------------------------------------------------
DEBUG = True                   # False = solo errores
DEBUG_RS485_HEX = False        # True = imprime tramas hex (muy verboso)

# Reloj: intenta sincronizar por NTP para enviar timestamp real.
# Si falla, se envia el uptime y el PC calcula igual la latencia.
NTP_SINCRONIZAR = True
NTP_HOST = "pool.ntp.org"
