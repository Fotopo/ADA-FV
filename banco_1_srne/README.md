# BANCO_1 — Inversor SRNE

El inversor SRNE HF2430U80-H ya mide paneles, batería y consumo. El nodo le pide esos datos por RS485 y los publica.

## Tablero

![Plano del tablero del BANCO_1](tablero.png)

Plano de referencia, sin escala ([PDF](tablero.pdf)). No incluye el nodo de medición. Falta confirmar en campo cuáles protecciones son AC y cuáles DC.

**Aclaración:** el cable de comunicación BMS que aparece en el plano (ítem 18) **no está instalado ni se instalará**. La batería y el inversor tienen puerto para esa comunicación, pero el equipo decidió reservar el único puerto RS485 del inversor para el nodo ADA-FV. Por eso el inversor controla la batería solo por voltaje y estima el SOC a partir de él ([detalle](../ANALISIS.md#3-el-soc-se-calcula-a-partir-del-voltaje)).

## Componentes

| Componente | Función |
|---|---|
| Inversor SRNE HF2430U80-H, 3000 W | Equipo medido |
| Batería de litio GreenPoint, 25,6 V y 200 Ah | Almacena la energía |
| ESP32-C5 MINI | Lee los datos y los envía por Wi-Fi |
| Conversor RS485 DevEBox, a 3,3 V | Adapta la señal del inversor a la ESP32 |

## Conexiones

| Desde | Hasta | Función |
|---|---|---|
| ESP32 GPIO1 | Conversor TXD | Transmitir |
| ESP32 GPIO0 | Conversor RXD | Recibir |
| ESP32 3V3 y GND | Conversor VCC y GND | Alimentación |
| Conversor A | RJ45 del SRNE, pin 7 | RS485 A |
| Conversor B | RJ45 del SRNE, pin 8 | RS485 B |

Comunicación: Modbus RTU, 9600 baudios, 8N1, dirección 1.

El esquemático corresponde a la placa diseñada, que además toma 5 V y GND de los pines 1 y 2 del RJ45.

![Esquemático del BANCO_1](esquematico.png)

## Qué mide

- **Paneles:** voltaje, corriente y potencia.
- **Batería:** estado de carga, voltaje y corriente.
- **Salida AC:** voltaje, corriente, frecuencia y potencia.
- **Inversor:** estado y temperaturas.

## Cargar el firmware

1. Grabar MicroPython en la ESP32-C5.
2. Escribir los datos de la red y del servidor MQTT en `firmware/config.py`. En este repositorio están reemplazados por valores de ejemplo.
3. Copiar los archivos de `firmware/` a la placa, menos los que empiezan con `test_`.
4. Reiniciar la placa.

Para probar solo la comunicación con el inversor: `test_rs485_raw.py` y luego `test_rs485_modbus.py`.
