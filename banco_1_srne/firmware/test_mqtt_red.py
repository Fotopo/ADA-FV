"""
============================================================================
 PRUEBA DE RED / MQTT DESDE LA ESP32
============================================================================

Para que sirve:
   Saber si el problema de "sin CONNACK valido: b''" es de la red Wi-Fi
   (puerto 8883 bloqueado) o del TLS/MQTT de la placa.

Que hace, en orden:
   1. Se conecta al Wi-Fi con los datos de config.py.
   2. Resuelve el nombre del broker (DNS).
   3. Prueba TCP al puerto 8883 y al 8884.
   4. Prueba el handshake TLS en ambos puertos.
   5. En el 8883 envia un CONNECT MQTT crudo y muestra el CONNACK.
   6. En el 8884 pide el upgrade WebSocket y muestra la respuesta HTTP.
   7. Prueba el cliente MQTT del firmware con un client id unico.

COMO USARLO EN THONNY:
   1. Suba config.py, wifi_mqtt.py y mqtt_min.py a la placa.
   2. Suba este archivo como test_mqtt_red.py.
   3. Ejecutelo (Run) y espere. Tarda menos de 1 minuto.
   4. Copie toda la salida de la consola.

INTERPRETACION RAPIDA:
   - "TCP 8883: OK" y "TLS 8883: OK" pero "CONNACK: b''"
        -> el broker/red cierra MQTT; pruebe un client id unico o el 8884.
   - "TCP 8883: ERROR" o "TLS 8883: ERROR"
        -> la red de la universidad bloquea el puerto 8883.
   - "WS 8884: HTTP/1.1 101" y "CONNACK: b''"
        -> el 8884 funciona; habria que publicar por WebSockets.
   - DNS con error
        -> la placa no tiene salida a Internet (portal cautivo).
============================================================================
"""

import gc
import socket
import time

try:
    import ssl
except ImportError:
    ssl = None

try:
    import machine
except ImportError:
    machine = None

import config as cfg
from wifi_mqtt import GestorWiFi


# ============================================================================
# Utilidades
# ============================================================================
def cadena(texto):
    if isinstance(texto, str):
        texto = texto.encode()
    return bytes((len(texto) >> 8, len(texto) & 0xFF)) + texto


def longitud_variable(valor):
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


def paquete_connect(client_id, usuario, password, keepalive=60):
    banderas = 0x02
    if usuario:
        banderas |= 0x80
    if password:
        banderas |= 0x40
    variable = cadena("MQTT") + bytes((4, banderas)) + \
        bytes((keepalive >> 8, keepalive & 0xFF))
    carga = cadena(client_id)
    if usuario:
        carga += cadena(usuario)
    if password:
        carga += cadena(password)
    return bytes((0x10,)) + longitud_variable(len(variable) + len(carga)) + \
        variable + carga


def sufijo_unico():
    if machine is None:
        return "0001"
    try:
        return "".join("%02X" % b for b in machine.unique_id())[-6:]
    except Exception:
        return "0001"


def probar_tcp(host, puerto, timeout=10):
    print("  TCP %d ..." % puerto)
    try:
        datos = socket.getaddrinfo(host, puerto)
        print("    DNS: %s" % (datos,))
        direccion = None
        for dato in datos:
            if dato[0] == socket.AF_INET:
                direccion = dato[-1]
                break
        if direccion is None:
            direccion = datos[0][-1]
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(timeout)
        sock.connect(direccion)
        print("    TCP %d: OK  (%s)" % (puerto, direccion))
        return sock
    except Exception as e:
        print("    TCP %d: ERROR: %s" % (puerto, e))
        return None


def probar_tls(sock, host, timeout=12):
    if ssl is None:
        print("    TLS: modulo ssl no disponible")
        return None
    try:
        if cfg.MQTT_TLS_VERIFICAR:
            tls = ssl.wrap_socket(sock, server_hostname=host)
        else:
            tls = ssl.wrap_socket(sock, server_hostname=host,
                                  cert_reqs=ssl.CERT_NONE)
        tls.settimeout(timeout)
        print("    TLS: OK")
        return tls
    except Exception as e:
        print("    TLS: ERROR: %s" % e)
        try:
            sock.close()
        except Exception:
            pass
        return None


def leer_tls(sock, cantidad, timeout_s=5):
    """Lee hasta 'cantidad' bytes de un socket TLS, tolerando timeouts."""
    buffer = b""
    inicio = time.ticks_ms()
    while len(buffer) < cantidad:
        if time.ticks_diff(time.ticks_ms(), inicio) >= timeout_s * 1000:
            break
        try:
            trozo = sock.read(cantidad - len(buffer))
        except OSError:
            time.sleep_ms(20)
            continue
        if trozo is None:
            time.sleep_ms(20)
            continue
        if trozo == b"":
            break
        buffer += trozo
    return buffer


def probar_mqtt_crudo(sock, client_id):
    print("  MQTT crudo por 8883 ...")
    try:
        paquete = paquete_connect(client_id, cfg.MQTT_USER, cfg.MQTT_PASS,
                                  cfg.MQTT_KEEPALIVE_S)
        sock.write(paquete)
        print("    CONNECT enviado (%d bytes)" % len(paquete))
        respuesta = leer_tls(sock, 4, 8)
        print("    CONNACK: %r" % (respuesta,))
        if respuesta and len(respuesta) >= 4 and respuesta[0] == 0x20:
            codigo = respuesta[3]
            print("    codigo MQTT: %d %s" %
                  (codigo, "OK" if codigo == 0 else "RECHAZADO"))
    except Exception as e:
        print("    MQTT crudo: ERROR: %s" % e)


def probar_websocket(sock, host):
    print("  WebSocket 8884 (ruta /mqtt) ...")
    try:
        peticion = (
            "GET /mqtt HTTP/1.1\r\n"
            "Host: %s:8884\r\n"
            "Upgrade: websocket\r\n"
            "Connection: Upgrade\r\n"
            "Sec-WebSocket-Key: dGhlIHNhbXBsZSBub25jZQ==\r\n"
            "Sec-WebSocket-Version: 13\r\n"
            "Sec-WebSocket-Protocol: mqtt\r\n"
            "\r\n" % host
        )
        sock.write(peticion.encode())
        respuesta = b""
        inicio = time.ticks_ms()
        while time.ticks_diff(time.ticks_ms(), inicio) < 3000:
            try:
                trozo = sock.read(128)
            except OSError:
                time.sleep_ms(20)
                continue
            if trozo:
                respuesta += trozo
                if b"\r\n\r\n" in respuesta:
                    break
            else:
                time.sleep_ms(20)
        primera = respuesta.split(b"\r\n")[0] if respuesta else b"(vacio)"
        try:
            texto = primera.decode()
        except Exception:
            texto = repr(primera)
        print("    WS 8884: %s" % texto)
        if b"101" in primera:
            print("    WebSocket/TLS 8884: OK (ruta /mqtt aceptada)")
    except Exception as e:
        print("    WS 8884: ERROR: %s" % e)


def main():
    print("=" * 68)
    print(" DIAGNOSTICO DE RED / MQTT - ADA-FV")
    print("=" * 68)
    print(" Broker: %s" % cfg.MQTT_SERVER)
    print(" Libre al inicio: %d bytes" % gc.mem_free())
    print("")

    wifi = GestorWiFi(
        cfg.WIFI_SSID, cfg.WIFI_PASSWORD, cfg.WIFI_HOSTNAME,
        timeout_s=cfg.WIFI_TIMEOUT_S, debug=True,
    )
    if not wifi.conectar():
        print("")
        print("RESULTADO: no hay Wi-Fi. Revise la red y vuelva a intentar.")
        return

    print("")
    print("Wi-Fi OK  IP=%s  RSSI=%s dBm" % (wifi.ip(), wifi.rssi()))
    print("Libre con Wi-Fi: %d bytes" % gc.mem_free())
    print("")

    # ------------------------------------------------------------------
    # 8883: MQTT sobre TLS
    # ------------------------------------------------------------------
    print("-" * 68)
    print("1) PUERTO 8883 (MQTT/TLS)")
    print("-" * 68)
    sock = probar_tcp(cfg.MQTT_SERVER, 8883)
    if sock is not None:
        tls = probar_tls(sock, cfg.MQTT_SERVER)
        if tls is not None:
            client_id = ("ESP32C5-DIAG-" + sufijo_unico()).encode()
            print("    client id de prueba: %s" % client_id)
            probar_mqtt_crudo(tls, client_id)
            try:
                tls.close()
            except Exception:
                pass
        else:
            try:
                sock.close()
            except Exception:
                pass

    print("")

    # ------------------------------------------------------------------
    # 8884: MQTT sobre WebSockets/TLS
    # ------------------------------------------------------------------
    print("-" * 68)
    print("2) PUERTO 8884 (WebSockets/TLS)")
    print("-" * 68)
    sock = probar_tcp(cfg.MQTT_SERVER, 8884)
    if sock is not None:
        tls = probar_tls(sock, cfg.MQTT_SERVER)
        if tls is not None:
            probar_websocket(tls, cfg.MQTT_SERVER)
            try:
                tls.close()
            except Exception:
                pass
        else:
            try:
                sock.close()
            except Exception:
                pass

    print("")

    # ------------------------------------------------------------------
    # Cliente del firmware
    # ------------------------------------------------------------------
    print("-" * 68)
    print("3) CLIENTE MQTT DEL FIRMWARE (8883)")
    print("-" * 68)
    try:
        from mqtt_min import MQTTClient
        client_id = ("ESP32C5-DIAG-" + sufijo_unico()).encode()
        cliente = MQTTClient(
            cfg.MQTT_SERVER, cfg.MQTT_PORT,
            client_id=client_id,
            user=cfg.MQTT_USER, password=cfg.MQTT_PASS,
            keepalive=cfg.MQTT_KEEPALIVE_S,
            tls=cfg.MQTT_TLS, tls_verify=cfg.MQTT_TLS_VERIFICAR,
            debug=True,
        )
        if cliente.connect():
            print("    RESULTADO: CONECTADO Y PUBLICANDO ESTADO ONLINE")
            cliente.publish(cfg.TOPIC_STATUS, b'{"status":"diagnostico"}')
            cliente.close()
        else:
            print("    RESULTADO: FALLO  (%s)" % cliente.ultimo_error)
    except Exception as e:
        print("    RESULTADO: ERROR: %s" % e)

    print("")
    print("Libre al final: %d bytes" % gc.mem_free())
    print("=" * 68)


if __name__ == "__main__":
    main()
