# ADA-FV — Arquitectura de Datos para Aulas Fotovoltaicas

Prototipo que mide, en tiempo real, cuánta energía generan y consumen las Aulas Abiertas Sostenibles de la Universidad del Magdalena.

Proyecto de grado de **Carlos Forero, Sebastián Martínez y Ricardo Franco**.

**Estado al 11 de diciembre de 2026:** los dos bancos de prueba envían datos y la app los muestra en vivo. El historial de avances está en [AVANCES.md](AVANCES.md).

![App mostrando el BANCO_1 en vivo](fotos/capturas_app/banco_1_en_vivo.png)

## Ver los datos en vivo

No se necesita usuario ni contraseña, solo conexión a Internet.

- **En un teléfono Android:** abrir [ada-fv-monitor.apk](app/ada-fv-monitor.apk), pulsar el botón de descarga e instalarlo.
- **En un computador:** abrir [analisis_srne.html](app/visor/analisis_srne.html), pulsar el botón de descarga y abrir el archivo descargado con el navegador. GitHub muestra el código, no la página.

**Si un término técnico no queda claro,** está explicado en el [glosario](GLOSARIO.md).

**Para revisar todos los datos:** el historial completo está en [datos](datos/) y el significado de cada variable en [VARIABLES.md](VARIABLES.md).

## Cómo funciona

```mermaid
flowchart LR
  A[Sistema fotovoltaico] -->|RS485 y UART| B[Nodo ESP32-C5]
  B -->|Wi-Fi| C[(Firebase)]
  C --> D[App Android y visor web]
```

Cada banco tiene un nodo ESP32 que lee los equipos, publica una lectura cada 5 segundos y guarda una en el historial cada 5 minutos.

## Los dos bancos

| BANCO_1 | BANCO_2 |
|---|---|
| ![Tablero del BANCO_1](banco_1_srne/tablero.png) | ![Tablero del BANCO_2](banco_2_mppt/tablero.png) |

**Montaje real.** Los nodos están armados en protoboard, junto a cada equipo:

| BANCO_1 | BANCO_2 |
|---|---|
| ![Nodo del BANCO_1 sobre el inversor SRNE](fotos/montaje/banco_1_nodo_sobre_inversor.jpg) | ![Nodo del BANCO_2 sobre la batería](fotos/montaje/banco_2_nodo_sobre_bateria.jpg) |

Se probaron los dos tipos de instalación que existen en las aulas:

| | [BANCO_1](banco_1_srne/) | [BANCO_2](banco_2_mppt/) |
|---|---|---|
| Instalación | Inversor multifunción SRNE HF2430U80-H | Regulador MPPT PROCET ML4860 e inversor BELTTT de 600 W |
| Cómo se mide | El inversor entrega todos los datos por RS485 | MPPT por RS485 y medidor PZEM-004T para el consumo |
| Batería | Litio, 25,6 V y 200 Ah | Plomo-ácido, 12 V y 200 Ah |
| Dato de batería | Medido por el inversor | Balance **estimado**; el inversor no tiene puerto de datos |
| Publica desde | 17 de noviembre de 2026 | 7 de diciembre de 2026 |

La [comparación completa](COMPARACION.md) detalla qué mide cada banco, cómo se instala y qué tan confiables son sus datos.

## Resultados

Datos tomados del historial de la app. Un día completo tiene 288 lecturas.

| Banco | Día | Generada | Consumida | Lecturas |
|---|---|---|---|---|
| BANCO_1 | 19 nov | 5,24 kWh | 5,38 kWh | 287 |
| BANCO_1 | 20 nov | 4,48 kWh | 2,63 kWh | 288 |
| BANCO_1 | 21 nov | 3,25 kWh | 2,49 kWh | 287 |
| BANCO_1 | 24 nov | 2,33 kWh | 2,87 kWh | 287 |
| BANCO_1 | 26 nov | 3,30 kWh | 2,64 kWh | 287 |
| BANCO_1 | 3 dic | 1,03 kWh | 0,84 kWh | 285 |
| BANCO_2 | 10 dic | 0,32 kWh (parcial) | 0,67 kWh | 290 |

Las corrientes y voltajes de los dos bancos se contrastaron con una pinza amperimétrica Fluke 375 FC, en DC y AC. Según el equipo, la diferencia fue menor al 3 %.

La energía se calcula con las lecturas de cada 5 minutos; el consumo del BANCO_2 sale del contador del PZEM. El valor generado del BANCO_2 es parcial porque faltan 5,9 horas de datos de ese día ([motivo](AVANCES.md#10-de-diciembre-lecturas-del-mppt-durante-el-día)).

![BANCO_1, 20 de noviembre](fotos/capturas_app/banco_1_2026-11-20.png)

*BANCO_1, 20 de noviembre. Amarillo: paneles. Azul: consumo. Verde: batería; negativo significa que está cargando.*

Más días en [fotos/capturas_app](fotos/capturas_app/).

## Ficha técnica

| Dato | BANCO_1 | BANCO_2 |
|---|---|---|
| Publicación en vivo | Cada 5 s | Cada 5 s |
| Guardado en el historial | Cada 5 min | Cada 5 min |
| Tamaño de una lectura | ~850 bytes | ~200 bytes |
| Historial por día | ~245 KB | ~56 KB |
| Disponibilidad | 98,2 % en 24 días | 99,2 % en 4 días |

La app se actualiza cada 15 s. Tiempos, consumo de datos, límites de Firebase y qué pasa ante fallas en [FICHA_TECNICA.md](FICHA_TECNICA.md).

## Qué muestran los datos

En el [análisis de los primeros 24 días del BANCO_1](ANALISIS.md):

- **Los paneles producen lo que se consume, no lo que podrían dar:** cuando la batería se llena, el inversor los frena.
- **El consumo bajó desde el 28 de noviembre**, de entre 2 y 5 kWh diarios a menos de 1 kWh, porque terminaron las actividades del semestre.
- **El SOC que reporta el inversor se calcula a partir del voltaje,** porque el inversor no está comunicado con el BMS de la batería. No sirve para medir su energía.

## Placas de circuito

Los nodos funcionan hoy con cableado de prototipo. Ya están diseñadas las dos placas que lo reemplazarán; **todavía no se han fabricado**. Detalles en [pcb](pcb/).

| BANCO_1 | BANCO_2 |
|---|---|
| ![Placa del BANCO_1](pcb/banco_1/banco_1_3d.png) | ![Placa del BANCO_2](pcb/banco_2/banco_2_3d.png) |

## Qué falta

- Mudar el nodo del BANCO_2 a otro banco del mismo tipo: el inversor actual se protege con unos 200 W, aunque es de 600 W.
- Verificar el encaje de los módulos y fabricar las placas.

## Contenido

| Carpeta | Qué tiene |
|---|---|
| [banco_1_srne](banco_1_srne/) | Tablero, componentes, conexiones y firmware del BANCO_1 |
| [banco_2_mppt](banco_2_mppt/) | Tablero, componentes, conexiones y firmware del BANCO_2 |
| [pcb](pcb/) | Esquemáticos y placas en KiCad |
| [app](app/) | App Android y visor web |
| [datos](datos/) | Historial completo en CSV |
| [FICHA_TECNICA.md](FICHA_TECNICA.md) | Tiempos, tamaño de los datos, disponibilidad y fallas |
| [GLOSARIO.md](GLOSARIO.md) | Significado de los términos técnicos |
| [ANALISIS.md](ANALISIS.md) | Qué muestran los datos del BANCO_1 |
| [COMPARACION.md](COMPARACION.md) | Qué mide cada banco, cómo se instala y qué tan confiables son sus datos |
| [VARIABLES.md](VARIABLES.md) | Significado, unidad y origen de cada variable |
| [fotos](fotos/) | Montaje real y capturas de la app |
