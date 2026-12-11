# App de monitoreo

Muestra los dos bancos en vivo y el historial de cada día. La versión actual es la 1.8.

## Instalar

Descargar [ada-fv-monitor.apk](ada-fv-monitor.apk) en un teléfono con Android 7 o superior y abrirlo. Android pedirá permiso para instalar aplicaciones de origen desconocido.

En un computador se puede abrir directamente `visor/analisis_srne.html` en el navegador.

## Qué muestra

- Flujo de energía entre paneles, batería y consumo.
- Gráficas de potencia y estado de carga de cada día.
- Energía generada y consumida por día.
- Alarmas: banco desconectado, inversor sin salida, MPPT sin respuesta, batería baja y paneles sin generar.
- Avisos en el teléfono cuando un banco se desconecta o vuelve. Falta probarlos en un equipo real.

![BANCO_2, 10 de diciembre](../fotos/capturas_app/banco_2_2026-12-10.png)

## Compilar

`android/build.sh` genera el APK. Requiere Android SDK 34 con build-tools 34.0.0 y JDK 11.
