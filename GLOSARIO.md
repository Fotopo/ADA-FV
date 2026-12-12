# Glosario

Términos técnicos que aparecen en este repositorio, en orden alfabético.

| Término | Qué significa |
|---|---|
| **APK** | Archivo de instalación de una aplicación Android. |
| **A y B** | Los dos cables del bus RS485. Si se invierten, los equipos no se entienden. |
| **Balance estimado** | Cuánta energía entra o sale de la batería del BANCO_2, calculado a partir de lo que carga el MPPT y lo que consume el inversor. No se mide directamente. |
| **Baudios** | Velocidad de una comunicación serial. A 9600 baudios se envían unos 960 caracteres por segundo. |
| **BMS** | Circuito que protege una batería de litio: la desconecta si se descarga, se sobrecarga o se calienta demasiado. |
| **Complemento a dos** | Forma de guardar números negativos en binario. Permite que una corriente o temperatura sea negativa. |
| **CRC** | Código de verificación que acompaña cada mensaje. Si no coincide, el mensaje llegó alterado y se descarta. |
| **CSV** | Archivo de texto con datos en columnas separadas por comas. Se abre en Excel. |
| **Diagrama unifilar** | Esquema simplificado de una instalación eléctrica: muestra cada equipo como un bloque y cómo fluye la energía entre ellos. |
| **Divisor de voltaje** | Dos resistencias que reducen un voltaje. Se usa para bajar señales de 5 V a los 3,3 V que tolera la ESP32. |
| **DPS** | Dispositivo de protección contra sobretensiones, por ejemplo por rayos. |
| **Eficiencia** | Qué parte de la energía que recibe un equipo entrega como energía útil. Un inversor con 89 % de eficiencia pierde el 11 % como calor. |
| **DI, RO, DE y /RE** | Pines del módulo MAX485. DI recibe lo que la ESP32 quiere enviar, RO entrega lo que llega del bus, y DE y /RE eligen si el módulo transmite o escucha. |
| **Esclavo** | En Modbus, el equipo que responde. La ESP32 pregunta y el inversor, el MPPT o el PZEM responden. Cada uno tiene una dirección; aquí es 1. |
| **ESP32-C5** | Microcontrolador con Wi-Fi. Es el corazón de cada nodo: lee los equipos y envía los datos a Internet. |
| **Factor de potencia** | Qué parte de la potencia aparente se convierte en trabajo útil. Va de 0 a 1; cuanto más cerca de 1, mejor. |
| **GPIO** | Pin de propósito general de la ESP32. Se identifica por su número, como GPIO23. |
| **GND** | Tierra o referencia común de voltaje: el negativo del circuito. Todos los módulos deben compartirla. |
| **Firebase** | Base de datos de Google en Internet. Los nodos guardan ahí las lecturas y la app las lee de ahí. |
| **Flotación** | Etapa final de la carga de una batería: ya está llena y se mantiene con una corriente mínima. |
| **Inversor** | Equipo que convierte la corriente continua de la batería (12 V o 24 V) en corriente alterna de 120 V para los enchufes. |
| **Inversor híbrido** | Inversor que además incluye el regulador de carga de los paneles. El SRNE del BANCO_1 es de este tipo. |
| **KiCad** | Programa gratuito para diseñar circuitos y placas. |
| **kWh y Wh** | Unidades de energía. 1 kWh es lo que consume un equipo de 1000 W durante una hora; 1 kWh = 1000 Wh. |
| **L7805** | Regulador que convierte los 12 V de la batería en 5 V estables para el nodo del BANCO_2. |
| **MQTT** | Protocolo para enviar datos a un servidor en Internet. El BANCO_1 lo usó antes que Firebase y aún lo mantiene. |
| **MicroPython** | Versión de Python para microcontroladores. Es el lenguaje del firmware de los nodos. |
| **MAX485** | Módulo que convierte las señales de la ESP32 en señales RS485 y viceversa. |
| **Modbus RTU** | Protocolo con el que la ESP32 pide datos a los equipos: envía una pregunta con un número de registro y el equipo responde con su valor. |
| **MPPT** | Regulador de carga que extrae la máxima potencia posible de los paneles y con ella carga la batería. |
| **Nodo** | El conjunto de ESP32 y conversores instalado en cada banco. |
| **Off-grid** | Sistema aislado, sin conexión a la red eléctrica. Así son los dos bancos. |
| **PCB** | Placa de circuito impreso: reemplaza los cables de la protoboard por pistas de cobre. |
| **Plantilla 1:1** | Impresión de la placa a tamaño real, para comprobar que los módulos encajan antes de fabricarla. |
| **Potencia activa (W)** | La potencia que realmente consume una carga. |
| **Potencia aparente (VA)** | Voltaje por corriente. Es mayor que la activa cuando el factor de potencia es menor que 1. |
| **Prensaestopa** | Pasacables que sella la entrada de cables a un gabinete. |
| **Protoboard** | Placa para armar circuitos de prueba sin soldar. Los nodos están armados así por ahora. |
| **PV y PV1** | Paneles fotovoltaicos. PV1 es la primera entrada de paneles del equipo. |
| **PZEM-004T** | Medidor de energía de corriente alterna. Mide lo que consumen las cargas del BANCO_2. |
| **Registro** | Casilla numerada dentro de un equipo Modbus que guarda un dato, por ejemplo el voltaje de la batería. Se identifica por su dirección, como `0x0101`. |
| **RJ45** | Conector de 8 pines, como el de los cables de red. El SRNE lo usa para su puerto RS485. |
| **Riel DIN** | Perfil metálico estándar donde se montan interruptores y protecciones. |
| **RS485** | Tipo de conexión por cable que usan los equipos industriales para comunicarse, resistente al ruido y a distancias largas. |
| **8N1** | Formato de cada carácter enviado: 8 bits de datos, sin bit de paridad y 1 bit de parada. |
| **SOC** | Estado de carga de la batería, en porcentaje: 100 % es llena y 0 % es vacía. |
| **SDK y JDK** | Herramientas de programación de Android y Java, necesarias solo para compilar la app. |
| **Spark** | Plan gratuito de Firebase. |
| **Timestamp** | Marca de tiempo: el momento exacto de una lectura, en milisegundos desde el 1 de enero de 1970. |
| **UART** | Puerto serial de la ESP32, por donde salen y entran los mensajes hacia los equipos. |
| **TX y RX** | Pines de transmisión y recepción de un puerto serial. El TX de un equipo se conecta al RX del otro. TXD y RXD son lo mismo. |
| **UTC** | Hora universal. La hora de Colombia es UTC menos 5 horas. |
| **VCC y 3V3** | Pines de alimentación. 3V3 entrega 3,3 V. |
| **VRLA** | Batería de plomo-ácido sellada, que no necesita mantenimiento. La del BANCO_2 es de este tipo. |
| **Watchdog** | Temporizador que reinicia el nodo si el programa se queda trabado. Está pendiente de agregar. |
| **0x** | Prefijo de los números en hexadecimal, la forma habitual de escribir direcciones de registros. `0x0101` equivale a 257. |
