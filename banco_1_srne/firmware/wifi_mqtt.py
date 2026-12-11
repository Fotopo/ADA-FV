"""
Wi-Fi + MQTT para el firmware del inversor SRNE
----------------------------------------------------------------------------
- Conexion Wi-Fi con reintentos y reconexion no bloqueante
- Publicacion MQTT por TLS (HiveMQ Cloud)
- Sin reinicios cuando se cae la red: solo reintenta

Requiere: config.py, mqtt_min.py
"""

import time
import network

from mqtt_min import MQTTClient


# ============================================================================
# WI-FI
# ============================================================================
class GestorWiFi:
    def __init__(self, ssid, password="", hostname=None, timeout_s=20,
                 reintento_ms=15000, debug=True):
        self.ssid = ssid
        self.password = password
        self.hostname = hostname
        self.timeout_s = timeout_s
        self.reintento_ms = reintento_ms
        self.debug = debug

        self.wlan = network.WLAN(network.STA_IF)
        self.ultimo_intento = 0
        self._configurar()

    def _log(self, texto):
        if self.debug:
            print("[WIFI] %s" % texto)

    def _configurar(self):
        try:
            if not self.wlan.active():
                self.wlan.active(True)
        except Exception:
            pass

        if self.hostname:
            try:
                self.wlan.config(hostname=self.hostname)
            except Exception:
                # En ESP32-C5 'config' solo permite consultar; se ignora.
                pass

    def conectado(self):
        try:
            return self.wlan.isconnected()
        except Exception:
            return False

    def ip(self):
        try:
            return self.wlan.ifconfig()[0]
        except Exception:
            return "0.0.0.0"

    def rssi(self):
        """RSSI en dBm. El C5 lo expone por status(); otros por config()."""
        try:
            valor = self.wlan.status("rssi")
            if isinstance(valor, int):
                return valor
        except Exception:
            pass
        try:
            valor = self.wlan.config("rssi")
            if isinstance(valor, int):
                return valor
        except Exception:
            pass
        return None

    def canal(self):
        try:
            return self.wlan.config("channel")
        except Exception:
            return None

    def conectar(self, timeout_s=None):
        """Intenta conectar y espera hasta 'timeout_s' segundos."""
        if self.conectado():
            return True

        if timeout_s is None:
            timeout_s = self.timeout_s

        self._configurar()
        self._log("conectando a '%s' ..." % self.ssid)
        self.ultimo_intento = time.ticks_ms()

        try:
            # Red abierta: connect(ssid) sin contrasena
            if self.password:
                self.wlan.connect(self.ssid, self.password)
            else:
                self.wlan.connect(self.ssid)
        except Exception as e:
            self._log("error al iniciar conexion: %s" % e)
            return False

        inicio = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), inicio) < timeout_s * 1000:
            if self.conectado():
                self._log("conectado. IP: %s  RSSI: %s dBm  canal: %s" %
                          (self.ip(), self.rssi(), self.canal()))
                return True
            time.sleep_ms(250)

        self._log("sin conexion tras %d s" % timeout_s)
        try:
            self.wlan.disconnect()
        except Exception:
            pass
        return False

    def asegurar(self):
        """
        Reconexion no bloqueante: si se perdio la red, inicia un intento
        como maximo cada 'reintento_ms' y sigue atendiendo el RS485.
        Devuelve el estado actual.
        """
        if self.conectado():
            return True

        ahora = time.ticks_ms()
        if time.ticks_diff(ahora, self.ultimo_intento) < self.reintento_ms:
            return False

        self.ultimo_intento = ahora
        self._configurar()
        try:
            if self.password:
                self.wlan.connect(self.ssid, self.password)
            else:
                self.wlan.connect(self.ssid)
            self._log("reintentando conexion en segundo plano ...")
        except Exception as e:
            self._log("no se pudo reintentar: %s" % e)
        return False


# ============================================================================
# MQTT
# ============================================================================
class PublicadorMQTT:
    def __init__(self, servidor, puerto, usuario, password, client_id,
                 topic_data, topic_status, tls=True, tls_verify=False,
                 keepalive=60, reintento_ms=15000, debug=True):
        self.topic_data = topic_data
        self.topic_status = topic_status
        self.reintento_ms = reintento_ms
        self.debug = debug

        self.cliente = MQTTClient(
            servidor, puerto,
            client_id=client_id,
            user=usuario,
            password=password,
            keepalive=keepalive,
            tls=tls,
            tls_verify=tls_verify,
            debug=debug,
        )
        self.ultimo_intento = 0

    def _log(self, texto):
        if self.debug:
            print("[MQTT] %s" % texto)

    def conectado(self):
        return self.cliente.conectado

    def conectar(self):
        self.ultimo_intento = time.ticks_ms()
        if self.cliente.connect():
            self.publicar_estado("online")
            return True
        return False

    def asegurar(self):
        """Reintenta la conexion como maximo cada 'reintento_ms'."""
        if self.cliente.conectado:
            return True

        ahora = time.ticks_ms()
        if time.ticks_diff(ahora, self.ultimo_intento) < self.reintento_ms:
            return False

        self._log("reintentando conexion ...")
        return self.conectar()

    def mantener(self):
        """Keepalive. Devuelve False si se perdio la conexion."""
        return self.cliente.loop()

    def publicar_datos(self, payload):
        if not self.cliente.conectado:
            return False
        return self.cliente.publish(self.topic_data, payload)

    def publicar_estado(self, estado, extra=""):
        if not self.cliente.conectado:
            return False
        if extra:
            mensaje = '{"status":"%s","detalle":"%s"}' % (estado, extra)
        else:
            mensaje = '{"status":"%s"}' % estado
        return self.cliente.publish(self.topic_status, mensaje.encode())

    def cerrar(self):
        self.publicar_estado("offline")
        self.cliente.close()

    def descartar(self):
        """Cierra el socket sin publicar (por ejemplo si se cayo el Wi-Fi)."""
        try:
            self.cliente.close(enviar=False)
        except Exception:
            pass
