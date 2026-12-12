# Avances

Lo más reciente va primero. Las fechas anteriores a diciembre se reconstruyeron a partir de los archivos del proyecto.

## Diciembre de 2026

### 12 de diciembre: MPPT verificado y límite del inversor del BANCO_2

- **MPPT:** desde la corrección del 10 de diciembre respondió en todas las lecturas guardadas (433), incluido el 11 de diciembre completo, de día y de noche. El problema quedó resuelto.
- **Inversor BELTTT:** aunque es de 600 W, en las pruebas del equipo se protege al llegar a unos 200 W, solo con focos LED y una laptop, sin picos de corriente. Se revisaron las borneras y el calibre de los cables, y están bien. Después de cada protección hay que encenderlo a mano. La carga más alta registrada en el historial es 197,7 W.
- **Próximo paso:** mudar el nodo del BANCO_2, que hoy está frente al Café del Lago, a otro banco con el mismo tipo de instalación, para medir con un inversor que funcione bien. Los datos de este banco se conservan para la comparación.


### 11 de diciembre: validación con pinza y fotos del montaje

- Las corrientes y voltajes, en DC y AC, se compararon con una pinza Fluke 375 FC. La diferencia fue menor al 3 %.
- La app 1.8 se probó en un teléfono y funciona correctamente.

![Medición con la pinza en el tablero del BANCO_1](fotos/montaje/banco_1_medicion_con_pinza.jpg)

### 11 de diciembre: planos de los tableros

- Vista frontal, lista de componentes y diagrama unifilar de los dos bancos.

### 10 de diciembre: lecturas del MPPT durante el día

- **Problema:** el BANCO_2 perdía los datos de paneles y batería. El historial mostró que las lecturas fallaban todos los días mientras había sol y volvían de noche.
- **Causa:** el MPPT sí respondía, pero antes de cada respuesta llegaban de 11 a 13 bytes de ruido y el firmware descartaba la trama completa.
- **Solución:** el firmware ahora busca la respuesta válida dentro de lo recibido y la acepta solo si su código de verificación (CRC) es correcto.
- **Resultado:** 12 de 12 ciclos correctos en la primera prueba con el equipo real.
- **Consecuencia:** el BANCO_2 no tiene datos de generación solar anteriores al 10 de diciembre a las 12:29.
- **Pendiente:** encontrar el origen eléctrico del ruido.

### 10 de diciembre: app 1.8

- Descarga solo el día consultado; antes descargaba todo el historial.
- Muestra la energía generada y consumida por día.
- Incluye alarmas en pantalla y avisos de desconexión de cada banco.

### 10 de diciembre: el inversor del BANCO_2 se quedó sin salida

- La app detectó el corte a las 7:38 p. m., con un consumo de 97 W y la batería reportada en 0 %.
- **Causa:** batería descargada. En los cinco cortes de esa noche la batería estaba entre 10,1 y 10,6 V, el nivel en que un inversor de 12 V se protege, y la carga era de unos 97 W. Al día siguiente los paneles recargaron la batería, pero el inversor siguió apagado hasta encenderlo a mano.

![Alarma del inversor en la app](fotos/capturas_app/banco_2_alarma_inversor.png)

### 10 de diciembre: diseño de las placas

- Esquemático y placa terminados para los dos bancos, sin fabricar.

### 7 al 9 de diciembre: reinicios por alimentación en el BANCO_2

- Con una fuente externa de 5 V, el nodo se reiniciaba: el registro de arranque mostró 39 reinicios por caída de voltaje seguidos.
- Se agregó al firmware un registro de arranque para diagnosticarlo.
- **Pendiente:** confirmar la causa y medir el consumo del nodo.

### 7 de diciembre: BANCO_2 en funcionamiento

- El nodo lee el MPPT y el PZEM, y publica en Firebase.
- Se calibró el balance estimado de la batería con dos puntos de carga medidos con pinza.

## Noviembre de 2026

- **19 de noviembre:** primera versión de la app Android.
- **17 de noviembre:** el BANCO_1 empieza a guardar su historial en Firebase.

## Octubre de 2026

- Firmware del BANCO_1 en MicroPython.
- Puesta en marcha de la ESP32-C5 y pruebas de conexión Wi-Fi.

## Septiembre de 2026

- Pruebas del medidor PZEM-004T por separado.
- Primer diseño de placa, con una ESP32-S3. Lo reemplazaron las placas actuales con ESP32-C5.

## Agosto de 2026

- Primer firmware de lectura del SRNE con una ESP32-C3 y envío de datos por MQTT.

## Julio de 2026

- **28 de julio:** primera lectura real del inversor SRNE desde un computador: batería al 100 % y 27,9 V, paneles a 129 W y carga de 165 W.
