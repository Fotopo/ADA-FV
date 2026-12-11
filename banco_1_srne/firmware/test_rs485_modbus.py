"""
============================================================================
 PRUEBA 2 - LECTURA MODBUS COMPLETA DEL INVERSOR SRNE
============================================================================

Para que sirve:
  Verificar que las 3 lecturas por bloques funcionan y que los valores
  tienen sentido (SOC, voltajes, potencias, temperaturas, energia).

Que hace:
  - Cada 2 segundos lee los bloques documentados:
      0x0100..0x0111  (18 reg)  bateria + paneles PV
      0x0210..0x0223  (20 reg)  estado + red AC + temperaturas
      0xF02F..0xF030  ( 2 reg)  energia generada/consumida hoy
  - Valida CRC, esclavo, funcion y cantidad de bytes.
  - Imprime una tabla con los valores ya escalados.

COMO USARLO EN THONNY:
  1. Sube config.py, modbus_crc.py y srne_modbus.py.
  2. Sube este archivo como test_rs485_modbus.py.
  3. Ejecutalo. Ctrl+C para detener.

SI NO HAY RESPUESTA:
  - Ejecuta primero test_rs485_raw.py.
  - Prueba ESCANEAR = True para buscar la direccion Modbus del inversor.
============================================================================
"""

import time

import config as cfg
from srne_modbus import SRNEInverter, estado_texto, carga_texto


# Poner en True solo si no se sabe la direccion Modbus del inversor.
# Prueba las direcciones 1..16 leyendo el registro SOC (0x0100).
ESCANEAR = False

INTERVALO_MS = 2000


def imprimir_tabla(datos, errores):
    t = time.localtime()
    print("")
    print("=" * 66)
    print(" LECTURA SRNE HF2430U80-H   %04d-%02d-%02d %02d:%02d:%02d" % (
        t[0], t[1], t[2], t[3], t[4], t[5]))
    print("=" * 66)

    def linea(etiqueta, nombre, unidad="", decimales=None):
        valor = datos.get(nombre)
        if valor is None:
            texto = "--"
        elif decimales is not None:
            texto = ("%." + str(decimales) + "f") % valor
        else:
            texto = str(valor)
        print("  %-14s %10s %-6s" % (etiqueta, texto, unidad))

    print("  --- BATERIA ---")
    linea("SOC", "SOC", "%", 0)
    linea("Vbat", "Vbat", "V", 1)
    linea("Ibat", "Ibat", "A", 1)
    linea("Temperatura", "Tbat", "C", 1)

    print("  --- PANELES SOLARES ---")
    linea("PV1 voltaje", "PV1_V", "V", 1)
    linea("PV1 corriente", "PV1_I", "A", 1)
    linea("PV1 potencia", "PV1_P", "W", 0)
    linea("PV2 voltaje", "PV2_V", "V", 1)
    linea("PV2 corriente", "PV2_I", "A", 1)
    linea("PV2 potencia", "PV2_P", "W", 0)
    linea("PV total", "PV_P", "W", 0)
    linea("Carga bat.", "Chg_P", "W", 0)
    linea("PV hoy", "PV_hoy", "kWh", 1)

    print("  --- RED AC ---")
    linea("Grid voltaje", "Grid_V", "V", 1)
    linea("Grid corriente", "Grid_I", "A", 1)
    linea("Grid frecuencia", "Grid_Hz", "Hz", 2)

    print("  --- SALIDA INVERSOR ---")
    linea("Inv voltaje", "Inv_V", "V", 1)
    linea("Inv corriente", "Inv_I", "A", 1)
    linea("Inv frecuencia", "Inv_Hz", "Hz", 2)
    linea("Carga potencia", "Load_P", "W", 0)
    linea("Carga aparente", "Load_VA", "VA", 0)
    linea("Carga factor", "Load_PF", "", 2)
    linea("Carga porcentaje", "Load_Pct", "%", 0)
    linea("Consumo hoy", "Load_hoy", "kWh", 1)

    print("  --- TEMPERATURAS ---")
    linea("DC-DC", "T_DCDC", "C", 1)
    linea("DC-AC", "T_DCAC", "C", 1)
    linea("Transformador", "T_Trafo", "C", 1)
    linea("Ambiente", "T_Amb", "C", 1)

    print("  --- ESTADO ---")
    print("  Estado maquina : %s" % estado_texto(datos.get("Estado")))
    print("  Estado carga   : %s" % carga_texto(datos.get("Carga")))

    if errores:
        print("")
        print("  ERRORES:")
        for error in errores:
            print("   - %s" % error)

    print("=" * 66)


def main():
    print("=" * 66)
    print(" PRUEBA MODBUS SRNE - UART%d TX=GPIO%d RX=GPIO%d" % (
        cfg.RS485_UART, cfg.RS485_TX_PIN, cfg.RS485_RX_PIN))
    print("=" * 66)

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

    if ESCANEAR:
        print("")
        print("Escaneando direcciones Modbus 1..16 ...")
        encontrados = inversor.escanear_esclavos(1, 16)
        if not encontrados:
            print("No se encontro ningun esclavo.")
            print("Revise el cableado con test_rs485_raw.py")
            return
        print("")
        print("Usar MODBUS_SLAVE = %d en config.py" % encontrados[0][0])
        return

    while True:
        datos, errores = inversor.leer_todo()
        imprimir_tabla(datos, errores)
        time.sleep_ms(INTERVALO_MS)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("")
        print("Prueba detenida.")
