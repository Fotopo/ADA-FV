"""
CRC-16 / MODBUS RTU
----------------------------------------------------------------------------
Polinomio 0xA001 (reflejo de 0x8005), valor inicial 0xFFFF.
El CRC se envia al final de la trama con el byte bajo primero.

Uso:
    from modbus_crc import crc16, agregar_crc, verificar_crc
"""


def crc16(datos):
    """Calcula el CRC-16 Modbus de un bytes/bytearray."""
    crc = 0xFFFF
    for byte in datos:
        crc ^= byte
        for _ in range(8):
            if crc & 0x0001:
                crc = (crc >> 1) ^ 0xA001
            else:
                crc >>= 1
    return crc & 0xFFFF


def agregar_crc(trama):
    """Devuelve la trama con los dos bytes de CRC al final (bajo, alto)."""
    crc = crc16(trama)
    return bytes(trama) + bytes((crc & 0xFF, (crc >> 8) & 0xFF))


def verificar_crc(trama):
    """Comprueba el CRC de una trama completa (datos + CRC)."""
    if len(trama) < 3:
        return False
    crc_recibido = trama[-2] | (trama[-1] << 8)
    return crc16(trama[:-2]) == crc_recibido
