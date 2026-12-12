# Variables registradas

Qué significa cada dato que guardan los dos bancos. Los nombres son los mismos en Firebase y en los archivos CSV de [datos](datos/).

**Dónde ver los datos**

- **Historial completo:** archivos CSV por semana en [datos](datos/). GitHub los muestra como tabla.
- **Un día específico, incluido el de hoy:** botón "Descargar CSV del día" del [visor web](app/visor/analisis_srne.html). No está disponible en la app Android.

Si un término no queda claro, está explicado en el [glosario](GLOSARIO.md).

Todos los registros incluyen `fecha_hora` (hora de Colombia) y `timestamp` (milisegundos desde 1970, UTC). Una celda vacía significa que esa variable no se pudo leer; no equivale a cero.

## Cómo se leen los registros

Cada variable medida sale de un registro Modbus RTU del equipo. La columna **Registro** indica su dirección y el factor por el que se multiplica el valor leído; sin factor, el valor se usa tal cual. Por ejemplo, si `0x0101` devuelve 266, `Vbat` = 266 × 0,1 = 26,6 V.

| Equipo | Función Modbus | Comunicación |
|---|---|---|
| Inversor SRNE (BANCO_1) | `0x03`, lectura de registros | 9600 baudios, 8N1, esclavo 1 |
| Regulador MPPT (BANCO_2) | `0x03`, un registro por petición | 9600 baudios, 8N1, esclavo 1 |
| PZEM-004T (BANCO_2) | `0x04`, 10 registros desde `0x0000` | 9600 baudios, 8N1, dirección 1 |

- Cada registro tiene 16 bits. "Con signo" significa que se interpreta en complemento a dos, así que puede ser negativo.
- En el PZEM, los valores de 32 bits ocupan dos registros, con la parte baja en el primero.
- Los registros del SRNE vienen de su protocolo Modbus, versión 2.08. Los del MPPT se identificaron comparando lecturas con su pantalla y una pinza; **el fabricante no los ha confirmado**.
- El nodo solo lee: no escribe registros ni cambia la configuración de los equipos.

## BANCO_1

El inversor SRNE entrega todos estos valores por Modbus.

### Batería y paneles

| Variable | Significado | Unidad | Registro |
|---|---|---|---|
| `SOC` | Estado de carga de la batería, estimado por el inversor a partir del voltaje ([detalle](ANALISIS.md#3-el-soc-se-calcula-a-partir-del-voltaje)) | % | `0x0100` |
| `Vbat` | Voltaje de la batería | V | `0x0101` ×0,1 |
| `Ibat` | Corriente de la batería: **positiva al descargar, negativa al cargar** | A | `0x0102` ×0,1 (con signo) |
| `Tbat` | Temperatura de la batería | °C | `0x0103` ×0,1 (con signo) |
| `PV1_V`, `PV1_I`, `PV1_P` | Voltaje, corriente y potencia de los paneles | V, A, W | `0x0107` ×0,1 · `0x0108` ×0,1 · `0x0109` |
| `PV2_V`, `PV2_I`, `PV2_P` | Segunda entrada de paneles | V, A, W | `0x010F` ×0,1 · `0x0110` ×0,1 · `0x0111` |
| `PV_P` | Potencia total de paneles según el inversor | W | `0x010A` |
| `Chg_P` | Potencia de carga según el inversor | W | `0x010E` |
| `Carga` | Etapa de carga (ver códigos) | Código | `0x010B` |

### Inversor, red y consumo

| Variable | Significado | Unidad | Registro |
|---|---|---|---|
| `Estado` | Estado del inversor (ver códigos) | Código | `0x0210` |
| `Grid_V`, `Grid_I`, `Grid_Hz` | Voltaje, corriente y frecuencia de la red eléctrica | V, A, Hz | `0x0213` ×0,1 · `0x0214` ×0,1 · `0x0215` ×0,01 |
| `Inv_V`, `Inv_I`, `Inv_Hz` | Voltaje, corriente y frecuencia de salida del inversor | V, A, Hz | `0x0216` ×0,1 · `0x0217` ×0,1 · `0x0218` ×0,01 |
| `Load_I` | Corriente del consumo | A | `0x0219` ×0,1 |
| `Load_P` | Potencia activa del consumo | W | `0x021B` |
| `Load_VA` | Potencia aparente del consumo | VA | `0x021C` |
| `Load_PF` | Factor de potencia | Sin unidad | `0x021A` ×0,01 (con signo) |
| `Load_Pct` | Uso de la capacidad del inversor | % | `0x021F` |
| `T_DCDC`, `T_DCAC`, `T_Trafo`, `T_Amb` | Temperaturas internas: etapa DC-DC, etapa DC-AC, transformador y ambiente | °C | `0x0220` a `0x0223` ×0,1 (con signo) |
| `PV_hoy`, `Load_hoy` | Energía generada y consumida en el día, según el inversor | kWh | `0xF02F` ×0,1 · `0xF030` ×0,1 |

### Códigos de estado

Dos variables del SRNE no son medidas sino **códigos**: el inversor envía un número y cada número representa una situación. La app y los CSV guardan el número; estas tablas dicen qué significa.

#### `Estado`: qué está haciendo el inversor

| Valor | Estado | Qué significa |
|---|---|---|
| 0 | Retardo de encendido | Acaba de encenderse y espera unos segundos antes de operar |
| 1 | En espera | Está encendido pero no entrega energía a las cargas |
| 2 | Inicialización | Revisa sus circuitos antes de arrancar |
| 3 | Arranque suave | Sube el voltaje de salida de a poco, para no generar picos |
| 4 | Operación con la red | Las cargas se alimentan de la red eléctrica, no de la batería |
| 5 | Operación como inversor | Las cargas se alimentan desde la batería y los paneles |
| 6 | Cambio de inversor a red | Está pasando de alimentar desde la batería a hacerlo desde la red |
| 7 | Cambio de red a inversor | Está pasando de la red a la batería |
| 8 | Activación de batería | Intenta reactivar una batería que se desconectó, por ejemplo por descarga profunda |
| 9 | Apagado manual | Alguien lo apagó desde sus botones |
| 10 | Falla | Detectó un problema y dejó de operar |

**En los datos:** desde el 17 de noviembre, `Estado` siempre vale **5**. Es lo esperado: el aula no está conectada a la red eléctrica, así que el inversor siempre alimenta las cargas desde la batería y los paneles.

#### `Carga`: en qué etapa está la carga de la batería

Las baterías no se cargan a ritmo fijo: el cargador pasa por etapas para llenarlas sin dañarlas.

| Valor | Etapa | Qué significa |
|---|---|---|
| 0 | Sin carga | El cargador está detenido |
| 1 | Carga rápida | Entrega toda la corriente disponible mientras la batería está lejos de llenarse |
| 2 | Voltaje constante | La batería está casi llena: se mantiene el voltaje fijo y la corriente baja de a poco |
| 4 | Flotación | La batería está llena: se mantiene con una corriente mínima para compensar su descarga natural |
| 6 | Activación de batería de litio | Intenta reactivar la batería después de que su protección interna la desconectó |
| 8 | Completa | Terminó la carga |

**En los datos aparecen solo 0, 1 y 2, y no siempre como se esperaría:**

- **1 aparece también de noche, sin sol.** El inversor deja programada la carga rápida aunque no haya energía para cargar. Por eso `Carga` = 1 **no prueba** que la batería esté cargando: para saberlo hay que mirar `Ibat`, que es negativa cuando carga.
- **0 aparece al mediodía con la batería al 100 %.** El cargador se detiene porque la batería ya está llena, aunque los paneles tengan sol.
- **2 aparece pocas veces**, en la mañana, justo antes de llegar al 100 %.

### Variables que no conviene usar

Hasta el 11 de diciembre de 2026, estas variables se publican pero no aportan información:

| Variable | Qué ocurre | Alternativa |
|---|---|---|
| `Tbat` | Siempre 0 °C | Ninguna |
| `PV_P` | Siempre 0 W, aunque haya generación | `PV1_P` |
| `Load_PF` | Siempre 0 | Dividir `Load_P` entre `Load_VA` |
| `PV2_V`, `PV2_I`, `PV2_P` | Voltaje en 0; corriente y potencia sin lectura | Ninguna |
| `Grid_V`, `Grid_I`, `Grid_Hz` | Siempre 0: no se ha registrado red eléctrica | Ninguna |
| `Chg_P` | Coincide casi siempre con `PV1_P`, no con lo que recibe la batería | `Vbat` × `Ibat` |

`T_Amb` registra entre 47 y 61 °C: no representa la temperatura del aula.

## BANCO_2

### Medidas por el regulador MPPT

| Variable | Significado | Unidad | Registro |
|---|---|---|---|
| `mppt_ok` | Indica si el MPPT respondió en esa lectura | Sí/No | — |
| `SOC` | Estado de carga de la batería | % | `0x0100` |
| `Vbat` | Voltaje de la batería | V | `0x0101` ×0,1 |
| `Charge_I` | Corriente de carga que entrega el MPPT | A | `0x0102` ×0,01 |
| `PV1_V`, `PV1_I`, `PV1_P` | Voltaje, corriente y potencia de los paneles | V, A, W | `0x0107` ×0,1 · `0x0108` ×0,01 · `0x0109` |

Estas variables están vacías de día hasta el 10 de diciembre de 2026 a las 12:29 ([motivo](AVANCES.md#10-de-diciembre-lecturas-del-mppt-durante-el-día)).

### Medidas por el PZEM-004T

| Variable | Significado | Unidad | Registro |
|---|---|---|---|
| `pzem_ok` | Indica si el PZEM respondió en esa lectura | Sí/No | — |
| `Load_V`, `Load_I`, `Load_P` | Voltaje, corriente y potencia del consumo | V, A, W | `0x0000` ×0,1 · `0x0001`–`0x0002` ×0,001 · `0x0003`–`0x0004` ×0,1 |
| `Load_PF` | Factor de potencia | Sin unidad | `0x0008` ×0,01 |
| `Load_Hz` | Frecuencia | Hz | `0x0007` ×0,1 |
| `Load_E_Wh` | Energía acumulada; no se reinicia cada día | Wh | `0x0005`–`0x0006` |
| `PZEM_alarm_raw` | Alarma interna del PZEM; 0 significa sin alarma | Código | `0x0009` |

El PZEM se alimenta de la salida AC: si el inversor se apaga, deja de responder y estas variables quedan vacías. Cómo interpretar esos vacíos:

- **Vacío largo y continuo, de horas:** el inversor está apagado. Las cargas no reciben energía, así que **el consumo real es 0 W**.
- **Vacío suelto, de una o dos lecturas:** falla de comunicación con el inversor encendido. El consumo es desconocido.

### Estimadas

Se calculan en la ESP32; **no son mediciones directas**.

| Variable | Significado | Cálculo | Unidad |
|---|---|---|---|
| `Charge_P_est` | Potencia de carga | `Vbat` × `Charge_I` | W |
| `Inverter_draw_est_A` | Corriente que toma el inversor | (`Load_P` / 0,89 + 6,15) / `Vbat` | A |
| `Bat_net_est_A` | Balance de la batería: **positivo al cargar, negativo al descargar** | `Charge_I` − `Inverter_draw_est_A` | A |
| `Bat_net_est_W` | Balance de la batería en potencia | `Bat_net_est_A` × `Vbat` | W |
| `Bat_mode_est` | Carga, descarga o reposo | Según el signo del balance | `charging`, `discharging`, `idle` |

**Al comparar bancos, el signo es opuesto:** en el BANCO_1 una corriente positiva es descarga; en el BANCO_2 un balance positivo es carga.
