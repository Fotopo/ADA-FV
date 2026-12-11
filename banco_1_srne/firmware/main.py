"""
============================================================================
 ADA-FV - Inversor SRNE HF2430U80-H
 Firmware MicroPython para ESP32-C3 SuperMini / ESP32-C5
============================================================================

QUE HACE:
  1. Inicializa el UART en GPIO1 (TX) y GPIO0 (RX) a 9600 8N1.
  2. Lee por Modbus RTU los registros del inversor SRNE.
  3. Se conecta a Wi-Fi y publica por MQTT/TLS y Firebase Realtime Database.
  4. Si se cae la red, sigue leyendo el RS485 y reintenta
     la conexion sin reiniciar la placa.

TOPICOS:
  ada-fv/srne/data    -> telemetria JSON
  ada-fv/srne/status  -> online / offline

ARCHIVOS NECESARIOS EN LA PLACA:
  config.py, modbus_crc.py, srne_modbus.py, mqtt_min.py,
  wifi_mqtt.py, firebase_rtdb.py, main.py
============================================================================
"""

import time
import gc
import json

import config as cfg
from srne_modbus import SRNEInverter, estado_texto, carga_texto
from wifi_mqtt import GestorWiFi, PublicadorMQTT
from firebase_rtdb import FirebaseRTDB


# ============================================================================
# UTILIDADES
# ============================================================================
def log(texto):
    if cfg.DEBUG:
        t = time.localtime()
        print("[%02d:%02d:%02d] %s" % (t[3], t[4], t[5], texto))


def log_error(texto):
    t = time.localtime()
    print("[%02d:%02d:%02d] [ERROR] %s" % (t[3], t[4], t[5], texto))


def sincronizar_reloj():
    """Intenta poner la hora por NTP (para enviar timestamp Unix)."""
    if not cfg.NTP_SINCRONIZAR:
        return False
    try:
        import ntptime
        ntptime.host = cfg.NTP_HOST
        ntptime.settime()
        log("NTP sincronizado: %s" % str(time.localtime()[:6]))
        return True
    except Exception as e:
        log("NTP no disponible (%s); se enviara uptime_ms" % e)
        return False


def timestamp_ms():
    """Timestamp Unix en milisegundos, o 0 si el reloj no esta sincronizado."""
    try:
        # En ESP32 MicroPython la epoca suele ser 2000; en CPython, 1970.
        # Primero se valida el calendario para no aceptar un reloj sin NTP.
        if time.gmtime()[0] < 2023:
            return 0
        epoca = time.gmtime(0)[0]
        segundos = time.time()
        if epoca == 2000:
            segundos += 946684800
        elif epoca != 1970:
            return 0
        return int(segundos * 1000)
    except Exception:
        pass
    return 0


def resumen_consola(datos, errores):
    """Imprime un resumen legible de la lectura del inversor."""
    if datos is None:
        log_error("sin datos del inversor")
        return

    def v(nombre, unidad=""):
        valor = datos.get(nombre)
        if valor is None:
            return "--"
        return "%s%s" % (valor, unidad)

    log("SOC %s%%  Vbat %sV  Ibat %sA  PV %sW  Grid %sV/%sHz  Carga %sW  %s" % (
        v("SOC"), v("Vbat"), v("Ibat"), v("PV_P"),
        v("Grid_V"), v("Grid_Hz"), v("Load_P"),
        estado_texto(datos.get("Estado"))))

    if errores:
        for error in errores:
            log_error(error)


# ============================================================================
# PROGRAMA PRINCIPAL
# ============================================================================
def main():
    print("=" * 68)
    print("  ADA-FV - Inversor SRNE HF2430U80-H")
    print("  ESP32 MicroPython - RS485 Modbus RTU + Wi-Fi + MQTT/TLS")
    print("=" * 68)

    # ------------------------------------------------------------------
    # 1) UART / RS485 (primero, para que funcione aunque no haya Wi-Fi)
    # ------------------------------------------------------------------
    log("UART%d: TX=GPIO%d  RX=GPIO%d  %d %dN%d" % (
        cfg.RS485_UART, cfg.RS485_TX_PIN, cfg.RS485_RX_PIN,
        cfg.RS485_BAUDRATE, cfg.RS485_BITS,
        cfg.RS485_STOP))

    try:
        inversor = SRNEInverter(
            uart_num=cfg.RS485_UART,
            tx_pin=cfg.RS485_TX_PIN,
            rx_pin=cfg.RS485_RX_PIN,
            baudrate=cfg.RS485_BAUDRATE,
            slave=cfg.MODBUS_SLAVE,
            timeout_ms=cfg.MODBUS_TIMEOUT_MS,
            pausa_ms=cfg.MODBUS_PAUSA_MS,
            de_pin=cfg.RS485_DE_PIN,
            debug_hex=cfg.DEBUG_RS485_HEX,
        )
        log("UART inicializado correctamente")
    except Exception as e:
        log_error("no se pudo inicializar el UART: %s" % e)
        raise

    # Primera lectura: sirve para validar el cableado antes de la red
    datos, errores = inversor.leer_todo()
    if datos and datos.get("SOC") is not None:
        log("Inversor detectado (SOC=%s%%)" % datos.get("SOC"))
    else:
        log_error("no hay respuesta del inversor. Revise A/B, GND y baudios.")
        for error in errores:
            log_error(error)

    # ------------------------------------------------------------------
    # 2) Wi-Fi
    # ------------------------------------------------------------------
    wifi = GestorWiFi(
        cfg.WIFI_SSID, cfg.WIFI_PASSWORD, cfg.WIFI_HOSTNAME,
        timeout_s=cfg.WIFI_TIMEOUT_S,
        reintento_ms=cfg.REINTENTO_RED_MS,
        debug=cfg.DEBUG,
    )
    wifi.conectar()

    # ------------------------------------------------------------------
    # 3) Reloj (NTP) y MQTT
    # ------------------------------------------------------------------
    if wifi.conectado():
        sincronizar_reloj()

    publicador = PublicadorMQTT(
        cfg.MQTT_SERVER, cfg.MQTT_PORT, cfg.MQTT_USER, cfg.MQTT_PASS,
        cfg.MQTT_CLIENT_ID, cfg.TOPIC_DATA, cfg.TOPIC_STATUS,
        tls=cfg.MQTT_TLS, tls_verify=cfg.MQTT_TLS_VERIFICAR,
        keepalive=cfg.MQTT_KEEPALIVE_S,
        reintento_ms=cfg.REINTENTO_RED_MS,
        debug=cfg.DEBUG,
    )
    if wifi.conectado():
        publicador.conectar()

    firebase = FirebaseRTDB(
        cfg.FIREBASE_URL, cfg.FIREBASE_BANK_ID, cfg.FIREBASE_TIMEOUT_S)

    # ------------------------------------------------------------------
    # 4) Bucle principal
    # ------------------------------------------------------------------
    log("Iniciando bucle: lectura cada %d ms, publicacion cada %d ms" % (
        cfg.INTERVALO_LECTURA_MS, cfg.INTERVALO_PUBLICACION_MS))

    ultima_lectura = time.ticks_ms()
    ultima_publicacion = ultima_lectura
    proximo_fb_vivo = time.ticks_add(ultima_lectura, cfg.FIREBASE_LIVE_INTERVAL_MS)
    proximo_fb_historial = time.ticks_add(
        ultima_lectura, cfg.FIREBASE_HISTORY_INTERVAL_MS)
    ultimo_diagnostico = ultima_lectura
    ultimos_datos = datos if datos and datos.get("SOC") is not None else None
    secuencia = 0
    lecturas_ok = 0
    lecturas_fallo = 0
    wifi_anterior = wifi.conectado()

    while True:
        ahora = time.ticks_ms()

        # --- Mantenimiento de red (no bloqueante) ---
        wifi_ahora = wifi.conectado()

        if not wifi_ahora:
            # Si habia una conexion MQTT abierta, se descarta sin bloquear
            if publicador.conectado():
                publicador.descartar()
            # Inicia un intento de reconexion como maximo cada REINTENTO_RED_MS
            wifi.asegurar()
        elif not wifi_anterior:
            # El Wi-Fi acaba de volver: refrescar hora y reconectar MQTT
            log("Wi-Fi recuperado. Reconectando MQTT ...")
            sincronizar_reloj()
            publicador.conectar()
        wifi_anterior = wifi_ahora

        if wifi_ahora:
            if not publicador.conectado():
                publicador.asegurar()
            elif not publicador.mantener():
                log_error("conexion MQTT perdida")

        # --- Lectura RS485 ---
        if time.ticks_diff(ahora, ultima_lectura) >= cfg.INTERVALO_LECTURA_MS:
            ultima_lectura = ahora

            datos, errores = inversor.leer_todo()

            if datos and datos.get("SOC") is not None:
                ultimos_datos = datos
                lecturas_ok += 1
            else:
                lecturas_fallo += 1
                ultimos_datos = None  # no publicar una lectura anterior como actual

            if errores:
                for error in errores:
                    log_error(error)

        # --- Publicacion MQTT ---
        if time.ticks_diff(ahora, ultima_publicacion) >= cfg.INTERVALO_PUBLICACION_MS:
            ultima_publicacion = ahora

            if ultimos_datos is not None and publicador.conectado() and wifi_ahora:
                secuencia += 1
                mensaje = {
                    "ts": timestamp_ms(),
                    "uptime_ms": time.ticks_ms(),
                    "seq": secuencia,
                    "rssi": wifi.rssi(),
                    "ip": wifi.ip(),
                    "wifi_ok": wifi.conectado(),
                    "lecturas_ok": lecturas_ok,
                    "lecturas_fallo": lecturas_fallo,
                    "data": ultimos_datos,
                }
                payload = json.dumps(mensaje).encode()
                if publicador.publicar_datos(payload):
                    log("MQTT publicado seq=%d (%d bytes)" % (secuencia, len(payload)))
                else:
                    log_error("fallo al publicar MQTT")

        # Firebase is independent of MQTT: failure of either destination must
        # not prevent the other from receiving the latest valid reading.
        if ultimos_datos is not None and wifi_ahora:
            if time.ticks_diff(ahora, proximo_fb_vivo) >= 0:
                proximo_fb_vivo = time.ticks_add(ahora, cfg.FIREBASE_LIVE_INTERVAL_MS)
                try:
                    firebase.put_live(ultimos_datos)
                    log("Firebase vivo publicado")
                except Exception as e:
                    log_error("Firebase vivo: %s" % e)
                    proximo_fb_vivo = time.ticks_add(
                        time.ticks_ms(), cfg.FIREBASE_REINTENTO_MS)
                gc.collect()

            if time.ticks_diff(ahora, proximo_fb_historial) >= 0:
                proximo_fb_historial = time.ticks_add(
                    ahora, cfg.FIREBASE_HISTORY_INTERVAL_MS)
                try:
                    firebase.post_history(ultimos_datos)
                    log("Firebase historial publicado")
                except Exception as e:
                    log_error("Firebase historial: %s" % e)
                    proximo_fb_historial = time.ticks_add(
                        time.ticks_ms(), cfg.FIREBASE_REINTENTO_MS)
                gc.collect()

        # --- Diagnostico periodico ---
        if time.ticks_diff(ahora, ultimo_diagnostico) >= cfg.INTERVALO_DIAGNOSTICO_MS:
            ultimo_diagnostico = ahora
            resumen_consola(ultimos_datos, [])
            log("WiFi:%s  MQTT:%s  RSSI:%s dBm  lecturas ok=%d fallos=%d  RAM:%d" % (
                "OK" if wifi.conectado() else "CAIDO",
                "OK" if publicador.conectado() else "CAIDO",
                wifi.rssi(), lecturas_ok, lecturas_fallo, gc.mem_free()))

        time.sleep_ms(50)


# ============================================================================
if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("")
        print("Detenido por el usuario.")
    except Exception as e:
        print("")
        print("[ERROR FATAL] %s" % e)
        import sys
        sys.print_exception(e)
