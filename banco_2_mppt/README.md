# BANCO_2 — Regulador MPPT y medidor PZEM

Aquí el regulador y el inversor son equipos separados, y el inversor no tiene puerto de datos. Por eso se usan dos fuentes: el MPPT informa sobre paneles y batería, y un PZEM-004T mide el consumo en la salida AC.

## Tablero

![Plano del tablero del BANCO_2](tablero.png)

Plano de referencia, sin escala ([PDF](tablero.pdf)). No incluye el nodo de medición.

## Limitación del inversor

El inversor de este banco no cumple su potencia nominal: se protege al llegar a unos 200 W, aunque es de 600 W, y después hay que encenderlo a mano. Lo comprobó el equipo con cargas sin picos (focos LED y una laptop), con las borneras y el calibre de los cables revisados. También se apaga cuando la batería baja a unos 10,5 V.

Mientras el inversor está apagado, el PZEM no tiene alimentación y las variables de consumo quedan vacías. En ese caso el consumo real es 0 W, porque las cargas no reciben energía. El nodo se mudará a otro banco del mismo tipo; los datos de este se conservan para la comparación.

## Componentes

| Componente | Función |
|---|---|
| Regulador MPPT PROCET Scientific ML4860, 60 A | Carga la batería; mide paneles y batería |
| Inversor BELTTT de 12 V, 600 W nominales | Alimenta las cargas AC; en la práctica se protege con unos 200 W |
| Batería Oetion NPD12-200Ah, 12 V y 200 Ah, plomo-ácido | Almacena la energía |
| PZEM-004T v3.0 | Mide voltaje, corriente, potencia y energía AC |
| ESP32-C5 GOOUUU | Lee los dos equipos y envía los datos por Wi-Fi |
| Módulo MAX485, a 5 V | Adapta la señal del MPPT a la ESP32 |

## Conexiones

| Desde | Hasta | Función |
|---|---|---|
| ESP32 GPIO23 | MAX485 DI | Transmitir al MPPT |
| MAX485 RO | ESP32 GPIO24 | Recibir del MPPT |
| ESP32 GPIO10 | MAX485 DE y /RE, unidos | Elegir entre transmitir y recibir |
| MAX485 A y B | Puerto RS485 del MPPT | Bus RS485 |
| ESP32 GPIO9 | PZEM RX | Transmitir al PZEM |
| PZEM TX | ESP32 GPIO8 | Recibir del PZEM |

MAX485 y PZEM trabajan a 5 V y la ESP32 a 3,3 V. En la placa diseñada, un divisor de 1 kΩ y 2 kΩ baja el voltaje de las dos señales que entran a la ESP32.

**Seguridad:** los 110 VAC se conectan solo en las borneras del PZEM, nunca en la placa. La pinza de corriente va alrededor de un solo conductor.

Comunicación con ambos equipos: Modbus RTU, 9600 baudios, 8N1, dirección 1.

![Esquemático del BANCO_2](esquematico.png)

## Qué mide y qué estima

| Dato | Origen |
|---|---|
| Voltaje, corriente y potencia de paneles | Medido por el MPPT |
| Voltaje, estado de carga y corriente de carga de la batería | Medido por el MPPT |
| Voltaje, corriente, potencia y energía del consumo | Medido por el PZEM |
| Consumo del inversor y balance de la batería | **Estimado** |

La estimación usa una eficiencia del 89 % y un consumo en reposo de 6,15 W. Se calibró con dos puntos de carga, de unos 65 W y 101 W, así que no conviene extrapolarla lejos de ese rango.

Los registros del MPPT se identificaron comparando lecturas con su pantalla y una pinza; el fabricante no los ha confirmado.

## Cargar el firmware

1. Grabar MicroPython en la ESP32-C5.
2. Escribir los datos de la red en `firmware/config.py`.
3. Copiar los archivos de `firmware/` a la placa, menos los que empiezan con `test_`.
4. Reiniciar la placa.

Para probar cada equipo por separado: `test_mppt.py`, `test_pzem.py` y `test_wifi.py`. `test_main.py` corre en el computador, sin hardware: `python3 test_main.py`.
