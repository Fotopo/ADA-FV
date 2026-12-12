# Análisis de los datos

Qué muestran los primeros 24 días completos del BANCO_1, del 18 de noviembre al 11 de diciembre de 2026. El BANCO_2 todavía no tiene días suficientes con el MPPT funcionando bien para analizarlo.

Las cifras y gráficas se calcularon con los CSV de [datos](datos/), con un script del equipo que permite repetir el análisis cuando haya más datos.

## Resumen

| Resultado | Valor |
|---|---|
| Energía generada | 54,9 kWh en 24 días; mediana de 1,6 kWh por día |
| Energía consumida | 38,3 kWh en 24 días; mediana de 0,8 kWh por día |
| Consumo promedio por día | 3,2 kWh con clases; 0,5 kWh sin clases |
| Día de mayor consumo | 19 de noviembre: 5,1 kWh |
| Potencia máxima de los paneles | 1058 W, el 19 de noviembre |
| Días en que la batería llegó al 100 % | 22 de 24 |

1. **Los paneles producen lo que se consume, no lo que podrían dar.** Cuando la batería se llena, el inversor frena los paneles.
2. **El consumo bajó mucho desde el 28 de noviembre,** porque terminaron las actividades del semestre.
3. **El SOC que reporta el inversor no sirve para medir energía:** se calcula a partir del voltaje, porque el inversor no se comunica con el BMS de la batería.

## 1. Energía por día

![Energía generada y consumida por día](analisis/energia_diaria.png)

La energía diaria sale de los contadores del propio inversor (`PV_hoy` y `Load_hoy`), que tienen resolución de 0,1 kWh. Calculada con las lecturas de cada 5 minutos, da una diferencia mediana de 0,18 kWh por día: las lecturas espaciadas no captan todos los picos de potencia.

**El consumo bajó desde el 28 de noviembre:** pasó de entre 2 y 5 kWh diarios a menos de 1 kWh. La generación bajó con él, por lo que se explica en el punto 2. Coincide con el fin de las actividades del semestre: desde entonces el aula no tiene uso continuo. Por eso los datos cubren dos situaciones distintas, con clases (18 al 27 de noviembre) y sin clases (desde el 28 de noviembre).

<details>
<summary>Valores por día</summary>

| Día | Generada (kWh) | Consumida (kWh) | Horas con la batería al 100 % | Potencia máxima de paneles (W) |
|---|---|---|---|---|
| 18 nov | 5,1 | 4,1 | 0,0 | 600 |
| 19 nov | 5,3 | 5,1 | 0,0 | 1058 |
| 20 nov | 5,3 | 4,1 | 1,4 | 1043 |
| 21 nov | 4,7 | 2,8 | 3,8 | 960 |
| 22 nov | 3,3 | 2,3 | 5,4 | 864 |
| 23 nov | 2,1 | 1,8 | 6,7 | 756 |
| 24 nov | 2,3 | 2,7 | 4,2 | 839 |
| 25 nov | 4,2 | 3,8 | 1,8 | 1022 |
| 26 nov | 4,2 | 2,9 | 3,2 | 924 |
| 27 nov | 3,3 | 1,9 | 6,0 | 1031 |
| 28 nov | 2,0 | 0,8 | 6,7 | 924 |
| 29 nov | 1,6 | 0,9 | 6,3 | 947 |
| 30 nov | 1,6 | 0,8 | 6,6 | 876 |
| 1 dic | 1,1 | 0,2 | 6,7 | 973 |
| 2 dic | 0,7 | 0,2 | 6,6 | 828 |
| 3 dic | 1,0 | 0,8 | 6,5 | 828 |
| 4 dic | 1,0 | 0,8 | 6,6 | 984 |
| 5 dic | 0,9 | 0,2 | 6,3 | 708 |
| 6 dic | 0,6 | 0,1 | 6,3 | 525 |
| 7 dic | 0,6 | 0,1 | 6,8 | 722 |
| 8 dic | 0,6 | 0,1 | 6,6 | 875 |
| 9 dic | 0,6 | 0,4 | 6,5 | 815 |
| 10 dic | 1,4 | 0,8 | 5,8 | 960 |
| 11 dic | 1,4 | 0,6 | 6,6 | 830 |

El 18 de noviembre solo tiene 189 de 288 lecturas, pero sus totales vienen del contador del inversor y están completos. Las horas al 100 % y la potencia máxima de ese día salen de las lecturas, así que pueden estar incompletas.

</details>

## 2. Los paneles se frenan cuando la batería se llena

![Potencia de los paneles y SOC el 2 de diciembre](analisis/bateria_llena.png)

En un sistema aislado, la energía de los paneles solo puede ir a las cargas o a la batería. Cuando la batería está llena y el consumo es bajo, el inversor reduce la potencia de los paneles. El 2 de diciembre, por ejemplo, los paneles llegaron a 828 W a las 9:18 y a las 9:33 ya estaban en cero, cuando la batería llegó al 100 %, a media mañana y con un consumo de 6 W. El pico de las 13:50 no es consumo, que seguía en 6 W: el SOC bajó a 95 % y el inversor volvió a cargar unos minutos.

![Día típico de paneles y consumo](analisis/dia_tipico.png)

Por eso el día típico muestra generación solo entre las 7:15 y las 10:00, con una mediana máxima de 756 W. No es que no haya sol en la tarde: en la mayoría de los días la batería ya está llena.

**Consecuencia:** la energía "generada" de este banco mide lo que el sistema pudo aprovechar, **no lo que los paneles son capaces de producir**. Para conocer su capacidad real habría que medir con la batería descargada o con más consumo.

## 3. El SOC se calcula a partir del voltaje

![SOC reportado según el voltaje de la batería](analisis/soc_y_voltaje.png)

Cada punto es una lectura (6795 en total). El SOC sigue casi exactamente al voltaje: de 25,5 V a 20 %, de 26,5 V a 45 % y de 27,5 V a 70 %, aproximadamente. Los puntos al 100 % con voltajes de 26,9 a 28,3 V corresponden a los ratos en que la batería está cargando o recién cargada.

Hay tres señales de que no es una medida de la energía almacenada:

- **Cambia más que la energía que entra.** El 2 de diciembre el SOC pasó de 45 % a 100 %, pero se generaron solo 0,5 kWh más de los que se consumieron. Para subir un 55 % de verdad, la batería de 5,12 kWh habría necesitado unos 2,8 kWh.
- **Cae sin consumo.** Cuando termina la carga, en la tarde, baja del 100 % a cerca del 45 % en pocos minutos, con la corriente de la batería en cero.
- **Avanza de 5 en 5 la mayor parte del tiempo.** El 96 % de las lecturas son múltiplos de 5.

**Causa:** el inversor está configurado para controlar la batería por voltaje, sin comunicación con su BMS. Sin esa comunicación, el inversor no sabe cuánta energía entra y sale de la batería y estima el SOC con una tabla de voltajes. La batería y el inversor tienen puerto para comunicarse, pero el equipo decidió reservar el único puerto RS485 del inversor para el nodo ADA-FV, así que esa configuración es definitiva. Con comunicación por BMS, el SOC lo calcularía la propia batería midiendo la corriente.

**Consecuencia:** el SOC sirve como indicador aproximado, pero **no para calcular cuánta energía tiene la batería** ni la autonomía. Para eso conviene usar los contadores de energía del inversor (`PV_hoy` y `Load_hoy`) y el voltaje de la batería.

## Autonomía

Con la capacidad nominal de la batería (25,6 V × 200 Ah = 5,12 kWh) y suponiendo que se usa hasta el 80 %:

| Escenario | Consumo diario | Días sin sol |
|---|---|---|
| Promedio con clases (18 al 27 nov) | 3,2 kWh | 1,3 días |
| Promedio sin clases (desde el 28 nov) | 0,5 kWh | 8,4 días |
| Día de mayor consumo (19 nov) | 5,1 kWh | 0,8 días |

Es una **cota optimista**: no incluye lo que consume el propio inversor, que no se pudo medir. Pesa sobre todo sin clases: con apenas 0,5 kWh de cargas al día, el consumo propio del inversor puede ser comparable, así que los 8,4 días son el valor menos confiable de la tabla. La corriente de la batería tiene resolución de 0,1 A (unos 2,6 W) y de noche marca 0 A con cargas de 6 W, así que no capta consumos pequeños.

## Limitaciones

- Son 24 días, todos de noviembre y diciembre, y solo 10 con clases. Faltan otras épocas del año y más semanas de uso normal.
- La energía generada está limitada por la batería llena (punto 2).
- El SOC no mide energía, porque el inversor no está comunicado con el BMS (punto 3).
- El consumo propio del inversor no se conoce.
