# Variables registradas

Qué significa cada dato que guardan los dos bancos. Los nombres son los mismos en Firebase y en los archivos CSV de [datos](datos/).

**Dónde ver los datos**

- **Historial completo:** archivos CSV por semana en [datos](datos/). GitHub los muestra como tabla.
- **Un día específico, incluido el de hoy:** botón "Descargar CSV del día" del [visor web](app/visor/analisis_srne.html). No está disponible en la app Android.

Todos los registros incluyen `fecha_hora` (hora de Colombia) y `timestamp` (milisegundos desde 1970, UTC). Una celda vacía significa que esa variable no se pudo leer; no equivale a cero.

## BANCO_1

El inversor SRNE entrega todos estos valores por Modbus.

### Batería y paneles

| Variable | Significado | Unidad |
|---|---|---|
| `SOC` | Estado de carga de la batería | % |
| `Vbat` | Voltaje de la batería | V |
| `Ibat` | Corriente de la batería: **positiva al descargar, negativa al cargar** | A |
| `Tbat` | Temperatura de la batería | °C |
| `PV1_V`, `PV1_I`, `PV1_P` | Voltaje, corriente y potencia de los paneles | V, A, W |
| `PV2_V`, `PV2_I`, `PV2_P` | Segunda entrada de paneles | V, A, W |
| `PV_P` | Potencia total de paneles según el inversor | W |
| `Chg_P` | Potencia de carga según el inversor | W |
| `Carga` | Etapa de carga (ver códigos) | Código |

### Inversor, red y consumo

| Variable | Significado | Unidad |
|---|---|---|
| `Estado` | Estado del inversor (ver códigos) | Código |
| `Grid_V`, `Grid_I`, `Grid_Hz` | Voltaje, corriente y frecuencia de la red eléctrica | V, A, Hz |
| `Inv_V`, `Inv_I`, `Inv_Hz` | Voltaje, corriente y frecuencia de salida del inversor | V, A, Hz |
| `Load_I` | Corriente del consumo | A |
| `Load_P` | Potencia activa del consumo | W |
| `Load_VA` | Potencia aparente del consumo | VA |
| `Load_PF` | Factor de potencia | Sin unidad |
| `Load_Pct` | Uso de la capacidad del inversor | % |
| `T_DCDC`, `T_DCAC`, `T_Trafo`, `T_Amb` | Temperaturas internas: etapa DC-DC, etapa DC-AC, transformador y ambiente | °C |
| `PV_hoy`, `Load_hoy` | Energía generada y consumida en el día, según el inversor | kWh |

### Códigos

| Valor | `Estado` |
|---|---|
| 0 | Retardo de encendido |
| 1 | En espera |
| 2 | Inicialización |
| 3 | Arranque suave |
| 4 | Operación con la red |
| 5 | Operación como inversor |
| 6 | Cambio de inversor a red |
| 7 | Cambio de red a inversor |
| 8 | Activación de batería |
| 9 | Apagado manual |
| 10 | Falla |

| Valor | `Carga` |
|---|---|
| 0 | Sin carga |
| 1 | Carga rápida |
| 2 | Voltaje constante |
| 4 | Flotación |
| 6 | Activación de batería de litio |
| 8 | Completa |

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

| Variable | Significado | Unidad |
|---|---|---|
| `mppt_ok` | Indica si el MPPT respondió en esa lectura | Sí/No |
| `SOC` | Estado de carga de la batería | % |
| `Vbat` | Voltaje de la batería | V |
| `Charge_I` | Corriente de carga que entrega el MPPT | A |
| `PV1_V`, `PV1_I`, `PV1_P` | Voltaje, corriente y potencia de los paneles | V, A, W |

Estas variables están vacías de día hasta el 10 de diciembre de 2026 a las 12:29 ([motivo](AVANCES.md#10-de-diciembre-lecturas-del-mppt-durante-el-día)).

### Medidas por el PZEM-004T

| Variable | Significado | Unidad |
|---|---|---|
| `pzem_ok` | Indica si el PZEM respondió en esa lectura | Sí/No |
| `Load_V`, `Load_I`, `Load_P` | Voltaje, corriente y potencia del consumo | V, A, W |
| `Load_PF` | Factor de potencia | Sin unidad |
| `Load_Hz` | Frecuencia | Hz |
| `Load_E_Wh` | Energía acumulada; no se reinicia cada día | Wh |
| `PZEM_alarm_raw` | Alarma interna del PZEM; 0 significa sin alarma | Código |

El PZEM se alimenta de la salida AC: si el inversor se apaga, deja de responder y estas variables quedan vacías.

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
