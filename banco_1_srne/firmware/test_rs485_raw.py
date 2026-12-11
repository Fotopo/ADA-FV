"""
============================================================================
 PRUEBA 1 - RS485 EN CRUDO (sin interpretar Modbus)
============================================================================

Para que sirve:
  Comprobar el cableado A/B, la alimentacion del modulo RS485 y los pines
  TX/RX antes de pelear con registros o CRC.

Que hace:
  1. Escucha el bus y muestra en hexadecimal todo lo que llegue.
  2. Cada 2 segundos envia una peticion Modbus valida al esclavo 1
     (leer 1 registro: 0x0100 = SOC) y muestra la respuesta cruda.
  3. Si no llega nada, el problema es fisico: A/B invertidos, sin GND,
     modulo sin alimentacion, TX/RX cruzados o baudios incorrectos.

COMO USARLO EN THONNY:
  1. Sube config.py y modbus_crc.py a la placa.
  2. Sube este archivo como test_rs485_raw.py.
  3. Ejecutalo (Run). Deja que corra 30 segundos.
  4. Detenlo con Ctrl+C en la consola de Thonny.

INTERPRETACION:
  TX -> 01 03 01 00 00 01 85 F6      (peticion que enviamos)
  RX -> 01 03 02 00 5A 38 7F         (respuesta: SOC = 0x005A = 90 %)
============================================================================
"""

import time
from machine import UART, Pin

import config as cfg
from modbus_crc import agregar_crc


def hex_texto(datos):
    if not datos:
        return "(nada)"
    return " ".join("%02X" % b for b in datos)


def main():
    print("=" * 68)
    print(" PRUEBA RS485 EN CRUDO - SRNE HF2430U80-H")
    print("=" * 68)
    print(" UART%d  TX=GPIO%d  RX=GPIO%d  %d 8N1  esclavo=%d" % (
        cfg.RS485_UART, cfg.RS485_TX_PIN, cfg.RS485_RX_PIN,
        cfg.RS485_BAUDRATE, cfg.MODBUS_SLAVE))
    print("")
    print(" Escuchando el bus. Ctrl+C para detener.")
    print("")

    uart = UART(
        cfg.RS485_UART,
        baudrate=cfg.RS485_BAUDRATE,
        bits=cfg.RS485_BITS,
        parity=cfg.RS485_PARITY,
        stop=cfg.RS485_STOP,
        tx=Pin(cfg.RS485_TX_PIN),
        rx=Pin(cfg.RS485_RX_PIN),
        timeout=50,
    )

    de = None
    if cfg.RS485_DE_PIN is not None:
        de = Pin(cfg.RS485_DE_PIN, Pin.OUT)
        de.value(0)

    # Peticion: leer 1 registro desde 0x0100 (SOC)
    peticion = agregar_crc(bytes((
        cfg.MODBUS_SLAVE, 0x03, 0x01, 0x00, 0x00, 0x01,
    )))

    print(" Peticion que se enviara cada 2 s:")
    print("   %s" % hex_texto(peticion))
    print("")

    try:
        uart.read()  # vaciar buffer
    except Exception:
        pass

    while True:
        # --- 1) Escuchar pasivamente 1 segundo ---
        print("[ESCUCHA] esperando tramas del inversor ...")
        inicio = time.ticks_ms()
        recibido = b""
        while time.ticks_diff(time.ticks_ms(), inicio) < 1000:
            if uart.any():
                trozo = uart.read(64)
                if trozo:
                    recibido += trozo
            else:
                time.sleep_ms(20)
        if recibido:
            print("[ESCUCHA] RX: %s" % hex_texto(recibido))
        else:
            print("[ESCUCHA] RX: (silencio)")

        # --- 2) Enviar peticion y leer respuesta ---
        try:
            uart.read()
        except Exception:
            pass
        time.sleep_ms(cfg.MODBUS_PAUSA_MS)

        if de is not None:
            de.value(1)
        print("[TX] %s" % hex_texto(peticion))
        uart.write(peticion)
        if hasattr(uart, "flush"):
            uart.flush()
        if de is not None:
            time.sleep_ms(2)
            de.value(0)

        inicio = time.ticks_ms()
        respuesta = b""
        while time.ticks_diff(time.ticks_ms(), inicio) < cfg.MODBUS_TIMEOUT_MS:
            if uart.any():
                trozo = uart.read(64)
                if trozo:
                    respuesta += trozo
                    # Respuesta esperada: 7 bytes (1 reg) o 5 (excepcion)
                    if len(respuesta) >= 7:
                        break
            else:
                time.sleep_ms(5)

        if respuesta:
            print("[RX] %s   (%d bytes)" % (hex_texto(respuesta), len(respuesta)))
        else:
            print("[RX] SIN RESPUESTA")
            print("     Revise, en este orden:")
            print("       1) A/B del inversor invertidos (pruebe cambiarlos)")
            print("       2) GND comun entre ESP32, modulo e inversor")
            print("       3) VCC del modulo (3V3 si el modulo es de 3.3 V)")
            print("       4) GPIO1 -> TXD/DI y GPIO0 -> RXD/RO")
            print("          (si no funciona, intercambie GPIO0 y GPIO1)")
            print("       5) baudios 9600 8N1 y esclavo Modbus 1")

        print("-" * 68)
        time.sleep_ms(1000)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("")
        print("Prueba detenida.")
