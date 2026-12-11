"""
Cliente MQTT 3.1.1 minimo para MicroPython (TLS opcional)
----------------------------------------------------------------------------
Implementa solo lo necesario para publicar telemetria:

  - CONNECT  (usuario / contrasena / clean session)
  - PUBLISH  QoS 0
  - PINGREQ  / PINGRESP (keepalive)
  - DISCONNECT

No requiere la libreria umqtt: es autocontenido, para que funcione en
cualquier firmware MicroPython sin subir dependencias extra.

Uso:
    from mqtt_min import MQTTClient
    c = MQTTClient("broker", 8883, client_id=b"esp32", user="u", password="p")
    if c.connect():
        c.publish(b"tema", b'{"valor":1}')
        c.loop()
"""

import socket
import struct
import time

try:
    import ssl
except ImportError:
    ssl = None


# Tipos de paquete MQTT
CONNECT = 0x10
CONNACK = 0x20
PUBLISH = 0x30
PINGREQ = 0xC0
PINGRESP = 0xD0
DISCONNECT = 0xE0


# ============================================================================
# Codificacion de campos MQTT
# ============================================================================
def _longitud_variable(valor):
    """Codifica la 'remaining length' de MQTT (1 a 4 bytes)."""
    salida = bytearray()
    while True:
        byte = valor % 128
        valor //= 128
        if valor > 0:
            byte |= 0x80
        salida.append(byte)
        if valor == 0:
            break
    return bytes(salida)


def _cadena(texto):
    """Codifica una cadena MQTT: 2 bytes de longitud + UTF-8."""
    if isinstance(texto, str):
        texto = texto.encode()
    return bytes((len(texto) >> 8, len(texto) & 0xFF)) + texto


# ============================================================================
# Cliente
# ============================================================================
class MQTTClient:
    def __init__(self, host, port=8883, client_id=b"micropython",
                 user=None, password=None, keepalive=60, tls=True,
                 tls_verify=False, timeout=10, debug=False):
        self.host = host
        self.port = port
        self.client_id = client_id
        self.user = user
        self.password = password
        self.keepalive = keepalive
        self.tls = tls
        self.tls_verify = tls_verify
        self.timeout = timeout
        self.debug = debug

        self.sock = None
        self.conectado = False
        self.ultimo_envio = 0
        self.ultimo_error = None

    # ------------------------------------------------------------------
    # Utilidades internas
    # ------------------------------------------------------------------
    def _log(self, texto):
        if self.debug:
            print("[MQTT] %s" % texto)

    def _abrir_socket(self):
        datos = socket.getaddrinfo(self.host, self.port)
        if not datos:
            raise OSError("DNS sin resultado para %s" % self.host)

        # Prefiere una direccion IPv4; el socket se crea AF_INET.
        direccion = None
        for dato in datos:
            if dato[0] == socket.AF_INET:
                direccion = dato[-1]
                break
        if direccion is None:
            direccion = datos[0][-1]

        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            sock.settimeout(self.timeout)
            sock.connect(direccion)

            if self.tls:
                if ssl is None:
                    raise OSError("modulo ssl no disponible en este firmware")
                if self.tls_verify:
                    sock = ssl.wrap_socket(sock, server_hostname=self.host)
                else:
                    sock = ssl.wrap_socket(sock, server_hostname=self.host,
                                           cert_reqs=ssl.CERT_NONE)
                # Asegura que el socket TLS herede el tiempo maximo de espera
                try:
                    sock.settimeout(self.timeout)
                except Exception:
                    pass
            return sock
        except Exception:
            # Evita dejar sockets abiertos cuando falla connect o el TLS.
            try:
                sock.close()
            except Exception:
                pass
            raise

    def _enviar(self, paquete):
        """Escribe todo el paquete, aunque el socket acepte escrituras parciales."""
        enviado = 0
        while enviado < len(paquete):
            n = self.sock.write(paquete[enviado:])
            if not n:
                raise OSError("el socket no acepto datos")
            enviado += n
        self.ultimo_envio = time.ticks_ms()

    def _recibir(self, cantidad, timeout_s=None):
        """Lee exactamente 'cantidad' bytes del socket."""
        if timeout_s is None:
            timeout_s = self.timeout
        # Ajusta el timeout del socket al de esta lectura (importante para
        # el PINGRESP, que usa 5 s y no los 10 s de la conexion).
        try:
            self.sock.settimeout(timeout_s)
        except Exception:
            pass
        buffer = b""
        inicio = time.ticks_ms()
        limite_ms = int(timeout_s * 1000)
        while len(buffer) < cantidad:
            if time.ticks_diff(time.ticks_ms(), inicio) >= limite_ms:
                break
            try:
                trozo = self.sock.read(cantidad - len(buffer))
            except OSError as e:
                # EAGAIN (11) / ETIMEDOUT (110): aún no hay datos, seguir esperando
                if e.args and e.args[0] in (11, 110):
                    time.sleep_ms(20)
                    continue
                raise
            if trozo is None:          # sin datos todavía
                time.sleep_ms(20)
                continue
            if trozo == b"":           # el broker cerró la conexión
                raise OSError("socket cerrado durante la lectura MQTT (%d/%d bytes)" %
                              (len(buffer), cantidad))
            buffer += trozo
        return buffer

    # ------------------------------------------------------------------
    # API publica
    # ------------------------------------------------------------------
    def connect(self):
        """Abre TLS, envia CONNECT y valida el CONNACK."""
        # Si habia una conexion vieja, se descarta sin intentar despedirse:
        # puede estar muerta y el DISCONNECT bloquearia el bucle.
        self.close(enviar=False)

        try:
            self._log("conectando a %s:%d ..." % (self.host, self.port))
            self.sock = self._abrir_socket()
            self._log("socket TLS abierto, enviando CONNECT ...")

            banderas = 0x02                      # clean session
            if self.user:
                banderas |= 0x80
            if self.password:
                banderas |= 0x40

            variable = _cadena("MQTT") + bytes((4, banderas)) + \
                struct.pack("!H", self.keepalive)
            carga = _cadena(self.client_id)
            if self.user:
                carga += _cadena(self.user)
            if self.password:
                carga += _cadena(self.password)

            paquete = bytes((CONNECT,)) + _longitud_variable(len(variable) + len(carga)) + \
                variable + carga
            self._enviar(paquete)

            respuesta = self._recibir(4, self.timeout)
            if len(respuesta) < 4 or respuesta[0] != CONNACK:
                raise OSError("CONNACK ausente o invalido tras %d s: %r" %
                              (self.timeout, respuesta))

            codigo = respuesta[3]
            if codigo != 0:
                motivos = {
                    1: "version de protocolo no aceptada",
                    2: "client id rechazado",
                    3: "servidor no disponible",
                    4: "usuario o contrasena incorrectos",
                    5: "no autorizado",
                }
                raise OSError("MQTT rechazo (%d): %s" %
                              (codigo, motivos.get(codigo, "desconocido")))

            self.conectado = True
            self.ultimo_error = None
            self._log("CONECTADO")
            return True

        except Exception as e:
            self.ultimo_error = str(e)
            self._log("fallo de conexion: %s" % e)
            self.close(enviar=False)
            return False

    def publish(self, topic, payload, retain=False):
        """Publica un mensaje QoS 0. Devuelve True si se envio."""
        if not self.conectado or self.sock is None:
            return False
        try:
            variable = _cadena(topic)
            banderas = PUBLISH | (0x01 if retain else 0x00)
            paquete = bytes((banderas,)) + \
                _longitud_variable(len(variable) + len(payload)) + \
                variable + payload
            self._enviar(paquete)
            return True
        except Exception as e:
            self.ultimo_error = str(e)
            self._log("error publicando: %s" % e)
            self.close(enviar=False)
            return False

    def loop(self):
        """
        Mantiene la sesion: envia PINGREQ cuando hace falta.
        Devuelve False si detecta que la conexion se perdio.
        """
        if not self.conectado or self.sock is None:
            return False

        # Keepalive: un PINGREQ cada keepalive/2. Si el broker ya cerro la
        # conexion, el PINGRESP no llega y se detecta aqui.
        transcurrido = time.ticks_diff(time.ticks_ms(), self.ultimo_envio)
        if transcurrido > (self.keepalive * 1000) // 2:
            try:
                self._enviar(bytes((PINGREQ, 0x00)))
                respuesta = self._recibir(2, 5)
                if len(respuesta) < 2 or respuesta[0] != PINGRESP:
                    self.close(enviar=False)
                    return False
            except Exception as e:
                self.ultimo_error = str(e)
                self.close(enviar=False)
                return False
        return True

    def close(self, enviar=True):
        """Cierra la conexion. 'enviar=False' evita el DISCONNECT."""
        if self.sock is not None:
            try:
                if enviar and self.conectado:
                    self.sock.write(bytes((DISCONNECT, 0x00)))
            except Exception:
                pass
            try:
                self.sock.close()
            except Exception:
                pass
        self.sock = None
        self.conectado = False
