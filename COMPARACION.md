# Comparación de los dos bancos

En las aulas hay dos tipos de instalación fotovoltaica, y el prototipo probó un nodo en cada una:

- **BANCO_1:** un inversor multifunción SRNE hace todo (regula la carga, convierte a AC y mide) y entrega sus datos por un solo puerto RS485.
- **BANCO_2:** un regulador MPPT y un inversor son equipos separados, y el inversor no tiene puerto de datos. El consumo se mide con un PZEM-004T agregado.

Los dos nodos usan la misma ESP32-C5, el mismo protocolo (Modbus RTU) y la misma nube (Firebase). Lo que cambia es **de dónde sale cada dato**.

Esta comparación se basa en el diseño de los nodos y en los datos tomados hasta el 12 de diciembre de 2026. La comparación con números se completará cuando el nodo del BANCO_2 esté en su nuevo banco y tenga al menos una semana de datos.

## Qué mide cada banco

| Dato | BANCO_1 | BANCO_2 |
|---|---|---|
| Paneles: voltaje, corriente y potencia | Medido por el inversor | Medido por el MPPT |
| Voltaje de la batería | Medido por el inversor | Medido por el MPPT |
| Corriente de la batería | Medida por el inversor, en carga y descarga (resolución 0,1 A) | Solo la corriente de carga, medida por el MPPT; la de descarga se **estima** |
| Estado de carga (SOC) | Estimado por el inversor a partir del voltaje | Estimado por el MPPT a partir del voltaje |
| Consumo AC: voltaje, corriente y potencia | Medido por el inversor | Medido por el PZEM |
| Energía consumida | Contador diario del inversor (`Load_hoy`) | Contador acumulado del PZEM (`Load_E_Wh`) |
| Energía generada | Contador diario del inversor (`PV_hoy`) | **No hay contador**; se calcula sumando las lecturas de potencia |
| Temperaturas | Cuatro internas del inversor | Ninguna |
| Estado del equipo | Código de estado del inversor y etapa de carga | Ninguno; solo si cada equipo respondió (`mppt_ok`, `pzem_ok`) |

**El BANCO_1 entrega más información con menos hardware.** El BANCO_2 cubre lo esencial (paneles, batería y consumo), pero el balance de la batería es estimado y no conoce el estado del inversor.

## El nodo

| | BANCO_1 | BANCO_2 |
|---|---|---|
| Equipos que lee | 1: el inversor | 2: el MPPT y el PZEM |
| Hardware agregado | Conversor RS485 | Módulo MAX485, PZEM-004T con su pinza y divisores de voltaje |
| Conexión a la red eléctrica | Ninguna: solo el cable de datos | El PZEM se conecta a la salida de 110 VAC |
| Origen de los registros | Protocolo publicado por el fabricante | Identificados por el equipo comparando con la pantalla y una pinza; el fabricante no los confirmó |
| Variables por lectura | 31 | 20 |
| Tamaño de una lectura | ~850 bytes, con variables duplicadas | ~200 bytes |

El BANCO_2 es más complejo de instalar, y el PZEM exige trabajar con 110 VAC. El BANCO_1 depende de que el inversor tenga un puerto de datos libre: en este banco el único puerto RS485 se reservó para el nodo, y por eso la batería no se comunica con el inversor ([detalle](ANALISIS.md#3-el-soc-se-calcula-a-partir-del-voltaje)).

## Calidad de los datos

**Estado de carga.** En los dos bancos el SOC se calcula a partir del voltaje de la batería, así que ninguno sirve para medir cuánta energía tiene la batería:

- En el BANCO_1 el SOC salta en pasos de 5 % y llega a 100 % con muy poca energía cargada ([análisis](ANALISIS.md#3-el-soc-se-calcula-a-partir-del-voltaje)).
- En el BANCO_2 cada voltaje corresponde siempre a un rango estrecho de SOC: 11,9 V da entre 34 y 40 %, 12,5 V entre 64 y 68 % y 13,4 V da 100 %.

**Balance de la batería.** El BANCO_1 lo mide directamente, aunque con resolución de 0,1 A no capta consumos pequeños. El BANCO_2 lo estima con una eficiencia del inversor calibrada entre unos 65 y 101 W ([detalle](banco_2_mppt/README.md#qué-mide-y-qué-estima)); fuera de ese rango la estimación es menos confiable.

**Energía generada.** En el BANCO_1 sale del contador del inversor. En el BANCO_2 hay que sumar las lecturas de potencia guardadas cada 5 minutos: el 11 de diciembre dan unos 0,8 kWh. Ese cálculo puede perder variaciones rápidas, como el paso de una nube.

**Cuando el inversor se apaga.** En el BANCO_1 el inversor es la única fuente: si se apaga, no hay ningún dato. En el BANCO_2 el MPPT sigue informando sobre paneles y batería, y solo se pierde el consumo, que en ese caso es 0 W ([detalle](VARIABLES.md#medidas-por-el-pzem-004t)).

## Lo que mostró cada banco

| | BANCO_1 | BANCO_2 |
|---|---|---|
| Días con datos | Desde el 17 de noviembre de 2026 | Desde el 7 de diciembre de 2026 |
| Disponibilidad | 98,2 % en 24 días completos | 99,2 % en 4 días completos |
| Problemas del nodo | Ninguno registrado | Reinicios por caída de voltaje con una fuente externa de 5 V (causa por confirmar); ruido en el bus RS485 que rechazaba las lecturas del MPPT de día, corregido en el firmware |
| Problemas de la instalación | Variables que el inversor publica pero no aportan información ([lista](VARIABLES.md#variables-que-no-conviene-usar)) | Inversor que se protege con unos 200 W aunque es de 600 W |

El BANCO_2 tuvo más problemas, en parte porque su nodo tiene más piezas: dos equipos que leer y un bus RS485 propio. La limitación del inversor, en cambio, es del equipo y no del nodo ([detalle](AVANCES.md#12-de-diciembre-mppt-verificado-y-límite-del-inversor-del-banco_2)).

## Qué implica para replicar el sistema

- **Con inversor multifunción con puerto de datos:** basta un conversor RS485 y la ESP32. Es la opción más simple y la que da más información, siempre que el puerto no se necesite para otra cosa, como la comunicación con la batería.
- **Con regulador e inversor separados:** hay que medir el consumo por aparte con un PZEM y aceptar que el balance de la batería sea estimado. Antes de usar un regulador de otro modelo hay que identificar sus registros, como se hizo con el MPPT.

**Pendiente:** comparar con números la energía generada, la consumida y la calidad de las lecturas de los dos bancos durante el mismo período, cuando el BANCO_2 esté en su nuevo banco.
