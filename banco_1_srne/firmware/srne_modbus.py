"""
SRNE HF2430U80-H - Modbus RTU sobre RS485 (MicroPython)
----------------------------------------------------------------------------
Implementa la funcion Modbus 0x03 (Read Holding Registers) con:
  - Tramas con CRC-16
  - Validacion de esclavo, funcion, cantidad de bytes y CRC
  - Deteccion de respuestas de excepcion (funcion | 0x80)
  - Lectura por bloques contiguos (3 transacciones en vez de 25)

Mapa de registros tomado de:
  01_INVESTIGACION/Notas_Tecnicas/SRNE_Modbus_Register_Map.md
  SRNE Solar MODBUS Protocol for Energy Storage Inverter V2.08

NO se inventan direcciones: todas salen del mapa documentado y ya fueron
probadas con el inversor real en el prototipo anterior.
"""

import time
from machine import UART, Pin

from modbus_crc import agregar_crc, verificar_crc


# ============================================================================
# BLOQUES CONTIGUOS A LEER
# ============================================================================
# El inversor admite hasta 32 registros por lectura. Se agrupan por areas
# para minimizar el trafico en el bus (3 lecturas por ciclo en vez de 25).
BLOQUES = (
    (0x0100, 18),   # P01 DC Data: 0x0100..0x0111 (bateria + PV1/PV2)
    (0x0210, 20),   # P02 Inverter: 0x0210..0x0223 (estado + red + temps)
    (0xF02F, 2),    # P09 Energia de hoy: 0xF02F..0xF030
)


# ============================================================================
# CAMPOS DEL JSON
# ============================================================================
# (direccion, nombre, factor, con_signo)
# Los nombres coinciden con los que ya usaba el firmware Arduino y el
# dashboard anterior, para no romper compatibilidad.
CAMPOS = (
    # --- Bateria (P01) ---
    (0x0100, "SOC",       1.0,  False),
    (0x0101, "Vbat",      0.1,  False),
    (0x0102, "Ibat",      0.1,  True),
    (0x0103, "Tbat",      0.1,  True),

    # --- Paneles PV (P01) ---
    (0x0107, "PV1_V",     0.1,  False),
    (0x0108, "PV1_I",     0.1,  False),
    (0x0109, "PV1_P",     1.0,  False),
    (0x010A, "PV_P",      1.0,  False),
    (0x010B, "Carga",     1.0,  False),
    (0x010E, "Chg_P",     1.0,  False),
    (0x010F, "PV2_V",     0.1,  False),
    (0x0110, "PV2_I",     0.1,  False),
    (0x0111, "PV2_P",     1.0,  False),

    # --- Estado del inversor (P02) ---
    (0x0210, "Estado",    1.0,  False),

    # --- Red AC (P02) ---
    (0x0213, "Grid_V",    0.1,  False),
    (0x0214, "Grid_I",    0.1,  False),
    (0x0215, "Grid_Hz",   0.01, False),

    # --- Salida del inversor (P02) ---
    (0x0216, "Inv_V",     0.1,  False),
    (0x0217, "Inv_I",     0.1,  False),
    (0x0218, "Inv_Hz",    0.01, False),

    # --- Carga (P02) ---
    (0x0219, "Load_I",    0.1,  False),
    (0x021A, "Load_PF",   0.01, True),
    (0x021B, "Load_P",    1.0,  False),
    (0x021C, "Load_VA",   1.0,  False),
    (0x021F, "Load_Pct",  1.0,  False),

    # --- Temperaturas (P02) ---
    (0x0220, "T_DCDC",    0.1,  True),
    (0x0221, "T_DCAC",    0.1,  True),
    (0x0222, "T_Trafo",   0.1,  True),
    (0x0223, "T_Amb",     0.1,  True),

    # --- Energia de hoy (P09) ---
    (0xF02F, "PV_hoy",    0.1,  False),
    (0xF030, "Load_hoy",  0.1,  False),
)


# ============================================================================
# TABLAS DE DECODIFICACION (solo para mostrar en pantalla)
# ============================================================================
ESTADOS_MAQUINA = {
    0: "Power-on delay", 1: "Standby", 2: "Initialization",
    3: "Soft start", 4: "AC power operation", 5: "Inverter operation",
    6: "Inverter to AC power", 7: "AC power to inverter",
    8: "Battery activation", 9: "Manual shutdown", 10: "Fault",
}

ESTADOS_CARGA = {
    0: "Charge off", 1: "Quick charge", 2: "Constant voltage charge",
    4: "Float charge", 6: "Li battery activate", 8: "Full",
}


def estado_texto(codigo):
    if codigo is None:
        return "?"
    return ESTADOS_MAQUINA.get(int(codigo), "Desconocido(%s)" % codigo)


def carga_texto(codigo):
    if codigo is None:
        return "?"
    return ESTADOS_CARGA.get(int(codigo), "Desconocido(%s)" % codigo)


# ============================================================================
# INVERSOR
# ============================================================================
class SRNEInverter:
    """Cliente Modbus RTU minimo para el inversor SRNE HF2430U80-H."""

    def __init__(self, uart_num=1, tx_pin=1, rx_pin=0, baudrate=9600,
                 slave=1, timeout_ms=400, pausa_ms=8, de_pin=None,
                 debug_hex=False):
        self.slave = slave
        self.timeout_ms = timeout_ms
        self.pausa_ms = pausa_ms
        self.debug_hex = debug_hex
        self._p01_individual = False
        self._p01_grupos_rechazados = set()
        self._p01_registros_no_disponibles = set()

        self.de = None
        if de_pin is not None:
            self.de = Pin(de_pin, Pin.OUT)
            self.de.value(0)      # 0 = recepcion (RE), 1 = transmision (DE)

        # UART con pines explicitos (matriz GPIO del ESP32)
        self.uart = UART(
            uart_num,
            baudrate=baudrate,
            bits=8,
            parity=None,
            stop=1,
            tx=Pin(tx_pin),
            rx=Pin(rx_pin),
            timeout=50,
        )
        # Limpia cualquier byte de basura que haya quedado en el buffer
        time.sleep_ms(50)
        try:
            self.uart.read()
        except Exception:
            pass

    # ------------------------------------------------------------------
    # Bajo nivel
    # ------------------------------------------------------------------
    def _leer_exacto(self, cantidad, timeout_ms=None):
        """Lee exactamente 'cantidad' bytes o hasta agotar el tiempo."""
        if timeout_ms is None:
            timeout_ms = self.timeout_ms
        buffer = b""
        inicio = time.ticks_ms()
        while len(buffer) < cantidad:
            if time.ticks_diff(time.ticks_ms(), inicio) >= timeout_ms:
                break
            disponible = self.uart.any()
            if disponible:
                trozo = self.uart.read(cantidad - len(buffer))
                if trozo:
                    buffer += trozo
                    # Una excepcion Modbus ocupa 5 bytes, aunque la lectura
                    # normal esperada sea mucho mas larga.
                    if len(buffer) >= 5 and buffer[1] == 0x83:
                        break
            else:
                time.sleep_ms(2)
        return buffer

    def _imprimir_hex(self, etiqueta, datos):
        if self.debug_hex:
            print("[RS485] %s: %s" % (etiqueta, " ".join("%02X" % b for b in datos)))

    def leer_bloque(self, direccion, cantidad):
        """
        Lee 'cantidad' holding registers desde 'direccion'.
        Devuelve (lista_de_enteros, error) o (None, mensaje_de_error).
        """
        peticion = bytes((
            self.slave,
            0x03,
            (direccion >> 8) & 0xFF,
            direccion & 0xFF,
            0x00,
            cantidad & 0xFF,
        ))
        peticion = agregar_crc(peticion)

        # Silencio de 3.5 caracteres antes de transmitir
        try:
            self.uart.read()          # descarta eco o basura
        except Exception:
            pass
        time.sleep_ms(self.pausa_ms)

        if self.de is not None:
            self.de.value(1)          # DE = 1 -> transmitir

        self._imprimir_hex("TX", peticion)
        self.uart.write(peticion)
        if hasattr(self.uart, "flush"):
            self.uart.flush()

        if self.de is not None:
            time.sleep_ms(2)
            self.de.value(0)          # DE = 0 -> recibir

        # Respuesta normal: addr + func + nbytes + datos(2*n) + crc(2)
        # Respuesta de error: addr + (func|0x80) + codigo + crc(2) = 5 bytes
        esperado = 3 + (2 * cantidad) + 2
        respuesta = self._leer_exacto(esperado)
        self._imprimir_hex("RX", respuesta)

        if len(respuesta) == 0:
            return None, "sin respuesta (timeout %d ms)" % self.timeout_ms

        if len(respuesta) < 5:
            return None, "respuesta incompleta (%d bytes)" % len(respuesta)

        if respuesta[0] != self.slave:
            return None, "esclavo inesperado 0x%02X" % respuesta[0]

        # Excepcion Modbus
        if respuesta[1] == (0x03 | 0x80):
            if not verificar_crc(respuesta[:5]):
                return None, "CRC invalido en excepcion Modbus"
            return None, "excepcion Modbus 0x%02X" % respuesta[2]

        if respuesta[1] != 0x03:
            return None, "funcion inesperada 0x%02X" % respuesta[1]

        nbytes = respuesta[2]
        if nbytes != 2 * cantidad:
            return None, "cantidad de bytes inesperada: %d" % nbytes

        if len(respuesta) < 3 + nbytes + 2:
            return None, "trama corta (%d/%d bytes)" % (len(respuesta), 3 + nbytes + 2)

        if not verificar_crc(respuesta):
            return None, "CRC invalido"

        valores = []
        for i in range(cantidad):
            alto = respuesta[3 + (2 * i)]
            bajo = respuesta[4 + (2 * i)]
            valores.append((alto << 8) | bajo)
        return valores, None

    # ------------------------------------------------------------------
    # Alto nivel
    # ------------------------------------------------------------------
    def _leer_p01_individual(self):
        """Prueba grupos P01 documentados y, si hay 0x02, registros sueltos."""
        valores = {}
        errores = []
        for inicio, cantidad in ((0x0100, 4), (0x0107, 5), (0x010E, 4)):
            if inicio in self._p01_grupos_rechazados:
                error = "excepcion Modbus 0x02"
            else:
                lectura, error = self.leer_bloque(inicio, cantidad)
            if not error:
                for indice, crudo in enumerate(lectura):
                    valores[inicio + indice] = crudo
            elif error == "excepcion Modbus 0x02":
                self._p01_grupos_rechazados.add(inicio)
                for direccion, nombre, factor, con_signo in CAMPOS:
                    if not (inicio <= direccion < inicio + cantidad):
                        continue
                    if direccion in self._p01_registros_no_disponibles:
                        continue
                    dato, fallo = self.leer_bloque(direccion, 1)
                    if fallo:
                        errores.append("registro 0x%04X (%s): %s" %
                                       (direccion, nombre, fallo))
                        if fallo == "excepcion Modbus 0x02":
                            self._p01_registros_no_disponibles.add(direccion)
                            print("[RS485] registro 0x%04X (%s) no disponible; se omitira hasta reiniciar" %
                                  (direccion, nombre))
                    else:
                        valores[direccion] = dato[0]
                    time.sleep_ms(self.pausa_ms)
            else:
                errores.append("bloque 0x%04X: %s" % (inicio, error))
            time.sleep_ms(self.pausa_ms)
        return valores, errores

    def leer_todo(self):
        """
        Lee todos los bloques y devuelve (datos, errores).

        datos  : dict con los nombres de CAMPOS. Los campos de un bloque que
                 fallo quedan en None.
        errores: lista de textos con los bloques que fallaron.
        """
        datos = {}
        errores = []

        for base, cantidad in BLOQUES:
            individuales = None
            if base == 0x0100 and self._p01_individual:
                individuales, fallos = self._leer_p01_individual()
                errores.extend(fallos)
            else:
                valores, error = self.leer_bloque(base, cantidad)
                if base == 0x0100 and error == "excepcion Modbus 0x02":
                    # Algunos modelos aceptan 0x0100 solo, pero rechazan
                    # 0x0100..0x0111 como rango. No insistir con ese bloque.
                    self._p01_individual = True
                    print("[RS485] bloque P01 rechazado; probando grupos documentados mas pequenos")
                    individuales, fallos = self._leer_p01_individual()
                    errores.extend(fallos)
                elif error:
                    errores.append("bloque 0x%04X: %s" % (base, error))

            for direccion, nombre, factor, con_signo in CAMPOS:
                if not (base <= direccion < base + cantidad):
                    continue

                if individuales is not None:
                    crudo = individuales.get(direccion)
                    if crudo is None:
                        datos[nombre] = None
                        continue
                elif valores is None:
                    datos[nombre] = None
                    continue
                else:
                    crudo = valores[direccion - base]
                if con_signo and crudo >= 0x8000:
                    crudo -= 0x10000

                if factor == 1.0:
                    datos[nombre] = int(crudo)
                elif factor == 0.1:
                    datos[nombre] = round(crudo * 0.1, 1)
                elif factor == 0.01:
                    datos[nombre] = round(crudo * 0.01, 2)
                else:
                    datos[nombre] = round(crudo * factor, 2)

            time.sleep_ms(self.pausa_ms)

        return datos, errores

    def escanear_esclavos(self, desde=1, hasta=16):
        """Prueba direcciones Modbus 1..hasta leyendo el registro 0x0100."""
        encontrados = []
        esclavo_original = self.slave
        for direccion in range(desde, hasta + 1):
            self.slave = direccion
            valores, error = self.leer_bloque(0x0100, 1)
            if valores is not None:
                encontrados.append((direccion, valores[0]))
                print("  [SCAN] Esclavo encontrado: %d (SOC=%d%%)" % (direccion, valores[0]))
            time.sleep_ms(20)
        self.slave = esclavo_original
        return encontrados
