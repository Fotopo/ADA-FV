# Ficha técnica

Cifras de funcionamiento del prototipo. Las que dicen "medido" se obtuvieron de Firebase o del historial el 12 de diciembre de 2026; las demás salen de la configuración del firmware y de la app.

## Tiempos

| Dato | BANCO_1 | BANCO_2 |
|---|---|---|
| Lectura de los equipos | Cada 2 s | Cada 5 s |
| Publicación en vivo (`/vivo`) | Cada 5 s | Cada 5 s |
| Guardado en el historial (`/historial`) | Cada 5 min, 288 por día | Cada 5 min, 288 por día |
| Espera máxima de respuesta Modbus | 0,4 s | 0,45 s el MPPT y 0,9 s el PZEM |
| Espera máxima de respuesta de Firebase | 8 s | 8 s |

| Dato de la app | Valor |
|---|---|
| Actualización de los datos en vivo | Cada 15 s |
| Recarga del historial del día actual | Cada 5 min |
| Un banco se marca desconectado | Tras 45 s sin lecturas nuevas |
| Aviso de desconexión en el teléfono | Revisa cada 15 min aproximadamente; avisa tras 10 min sin datos |
| Descargar un día de historial | Alrededor de 1 s (medido) |

## Tamaño de los datos

Medido en Firebase.

| Dato | BANCO_1 | BANCO_2 |
|---|---|---|
| Variables por lectura | 31 | 20 |
| Tamaño de una lectura | ~850 bytes | ~200 bytes |
| Historial de un día | ~245 KB | ~56 KB |
| Historial de un año | ~90 MB | ~20 MB |
| Datos enviados en vivo por día | ~15 MB | ~3,5 MB |

El tamaño de una lectura del BANCO_2 varía: cuando un equipo no responde, la lectura se guarda sin sus campos.

Cada lectura del BANCO_1 envía cada variable dos veces, con dos nombres (por ejemplo `Vbat` y `bat_v`), para mantener compatibilidad con una versión anterior. Sin los duplicados, ocuparía cerca de la mitad.

## Capacidad del plan gratuito de Firebase

Límites del plan Spark según [la página de precios de Firebase](https://firebase.google.com/pricing):

| Límite | Valor | Uso actual |
|---|---|---|
| Almacenamiento | 1 GB | ~6 MB; crece unos 110 MB por año con los dos bancos |
| Descarga | 10 GB por mes | Depende de cuántas apps estén abiertas |
| Conexiones simultáneas | 100 | Dos nodos más las apps abiertas |

- **Almacenamiento:** al ritmo actual, los dos bancos tardarían varios años en llenar 1 GB.
- **Descarga:** lo que suben las ESP32 no cuenta. Una app abierta todo el día descarga unos 50 MB, la mayor parte por recargar el historial del día cada 5 minutos. Con eso alcanza para unas 6 apps abiertas sin pausa durante todo el mes. Es la estimación más ajustada y la primera que conviene mejorar si se suman tableros.

## Disponibilidad

Porcentaje de los 288 intervalos de 5 minutos de cada día que tienen al menos una lectura en el historial. Se cuentan intervalos y no filas, porque a veces entra una lectura extra (11 en total) y contar filas inflaría el resultado. Solo se usan días completos; se calculó con los CSV de [datos](datos/).

| Banco | Días | Disponibilidad | Peor día |
|---|---|---|---|
| BANCO_1 | 18 nov al 11 dic de 2026 (24 días) | 98,2 % | 18 nov: 189 de 288 |
| BANCO_2 | 8 al 11 dic de 2026 (4 días) | 99,2 % | 10 dic: 285 de 288 |

Que llegue la lectura no garantiza que traiga todos los datos. En el BANCO_2 el MPPT respondió en el 71 % de las lecturas de esos días por la [falla del 10 de diciembre](AVANCES.md#10-de-diciembre-lecturas-del-mppt-durante-el-día). Desde la corrección respondió en todas las lecturas guardadas (433 hasta el 12 de diciembre), incluido un día completo, de día y de noche.

## Qué pasa cuando algo falla

| Situación | Comportamiento |
|---|---|
| Se cae el Wi-Fi | El nodo sigue leyendo los equipos y reintenta la conexión cada 15 s |
| Firebase no responde | Reintenta a los 30 s |
| Un equipo no responde | Se publica la lectura sin sus datos; nunca se repiten valores viejos |
| Error inesperado en el programa | El programa se detiene y el BANCO_2 lo anota en la placa; hay que reiniciar el nodo |

**Limitaciones actuales:**

- Las lecturas que no se pudieron enviar mientras no había conexión **se pierden**: el nodo no las guarda para enviarlas después.
- Ningún nodo se reinicia solo después de un error inesperado. Agregar un reinicio automático está pendiente.
