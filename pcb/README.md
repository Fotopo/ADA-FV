# Placas de los nodos

Diseño en KiCad 10 de las dos placas que reemplazarán el cableado de prototipo.

**Estado:** diseño terminado y revisado en KiCad, sin errores ni conexiones pendientes. **Sin fabricar:** falta comprobar con la plantilla impresa que los módulos encajen.

| | BANCO_1 | BANCO_2 |
|---|---|---|
| Tamaño | 76 × 42 mm | 72 × 86 mm |
| Controlador | ESP32-C5 MINI | ESP32-C5 GOOUUU |
| Conversor RS485 | DevEBox, a 3,3 V | MAX485, a 5 V |
| Alimentación | 5 V del puerto RS485 del SRNE | Batería de 12 V con regulador 7805 |
| Cobre | Solo cara inferior | Solo cara inferior |
| Esquemático | [PDF](banco_1/banco_1_esquematico.pdf) | [PDF](banco_2/banco_2_esquematico.pdf) |
| Plantilla 1:1 | [PDF](banco_1/banco_1_plantilla_1a1.pdf) | [PDF](banco_2/banco_2_plantilla_1a1.pdf) |

## Vistas 3D

![Placa del BANCO_1](banco_1/banco_1_3d.png)

![Placa del BANCO_2](banco_2/banco_2_3d.png)

## Puntos abiertos

- El encaje de los módulos no se ha comprobado con piezas reales.
- No se ha medido cuánta corriente entrega el puerto del SRNE.
- La placa del BANCO_2 no tiene fusible ni protección contra polaridad invertida. Hay que instalar un fusible de 1 A en el cable positivo, cerca de la batería.

Para abrir un proyecto, usar `banco_N/banco_N.kicad_pro`. La carpeta `biblioteca/` debe quedar junto a las de los bancos.
