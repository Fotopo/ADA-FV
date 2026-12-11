# ============================================================================
#  boot.py - se ejecuta automaticamente al arrancar la ESP32
# ============================================================================
#  No hace falta tocar nada aqui. La conexion Wi-Fi y MQTT la maneja main.py,
#  de modo que si la red falla el RS485 sigue funcionando igual.
#
#  Se deja este archivo para:
#    - mostrar un mensaje claro en el monitor serie
#    - liberar memoria antes de arrancar el programa
# ============================================================================

import gc

gc.collect()

print("")
print("=" * 60)
print("  ADA-FV / SRNE HF2430U80-H")
print("  ESP32 MicroPython - arranque")
print("=" * 60)
print("  RAM libre al arrancar: %d bytes" % gc.mem_free())
print("  Ejecutando main.py ...")
print("")
