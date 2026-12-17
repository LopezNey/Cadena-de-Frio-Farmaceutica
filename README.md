# Proyecto Final DS8: Cadena de Frío Farmacéutica IoT

**Universidad Tecnológica de Panamá, FISC**
Desarrollo de Software VIII: IoT y Sistemas Embebidos, Grupo 1GS-232

Escenario elegido: **4. Cadena de Frío Farmacéutica y Registro de Biológicos.**

Repositorio en GitHub: <https://github.com/LopezNey/Cadena-de-Frio-Farmaceutica>

Simulación en Wokwi: <https://wokwi.com/projects/481448769703397377>

Sistema ciberfísico que vigila una cámara fría de vacunas (rango seguro **2 °C a 8 °C**). Controla el compresor por su cuenta, avisa si alguien deja la puerta abierta o entra a la cámara, guarda todo con hora atómica (NTP) y se puede operar a distancia desde la nube.

## Integrantes y aportes

| Integrante | Rol | Aporte |
|---|---|---|
| Martín Torres | Hardware y circuito | Circuito en Wokwi (`diagram.json`), sensores, actuadores y LCD (`sensores.py`, `actuadores.py`, `lcd_i2c.py`, `config.py`) |
| María González | Firmware y control | Programa orientado a eventos y control autónomo (`main.py`, `control.py`) y pruebas unitarias |
| Neishany López | Comunicación y seguridad | MQTT, NTP, token de comandos, Store & Forward (`red.py`, `umqttsimple.py`, `almacenamiento.py`) y configuración de ThingSpeak |
| Einer González | Datos, nube y entrega | Servidor puente, SQLite y consultas (`servidor/`, `sql/`), repositorio y entrega |

## Componentes

| Tipo | Componente | Pin | Uso en el escenario |
|---|---|---|---|
| Sensor | DHT22 | GP15 | Temperatura y humedad dentro de la cámara |
| Sensor | Fotoresistor (LDR) | GP26 (ADC0) | Si hay luz dentro, la puerta está abierta |
| Sensor | PIR | GP14 (IRQ) | Detecta acceso de personal |
| Sensor | Botón ACK | GP13 (IRQ) | El operador reconoce (silencia) la alarma |
| Actuador | Módulo relé | GP16 | Compresor de refrigeración |
| Actuador | Buzzer | GP17 (PWM) | Alarma sonora |
| Actuador | LED RGB | GP18/19/20 | Semáforo: verde OK, azul frío, rojo caliente, amarillo puerta, magenta error |
| Actuador | LCD 16x2 I2C | GP4 SDA / GP5 SCL | Temperatura, humedad, estado, compresor y modo |

## Estructura

```
dispositivo/          Código MicroPython para la Pico W (proyecto Wokwi)
  main.py             Programa principal orientado a eventos
  config.py           Pines, umbrales, tópicos y token
  red.py              Wi-Fi con timeout, NTP y MQTT
  sensores.py         DHT22 y LDR
  actuadores.py       Relé, buzzer PWM, LED RGB y LCD
  control.py          Lógica de control autónomo (sin hardware, se puede probar)
  almacenamiento.py   Store & Forward y log de auditoría en la flash
  lcd_i2c.py          Driver mínimo del LCD I2C
  umqttsimple.py      Cliente MQTT (el firmware actual de la Pico W no trae umqtt)
  diagram.json        Circuito de Wokwi
servidor/             Python 3 en la PC
  puente.py           MQTT -> SQLite + ThingSpeak; TalkBack -> MQTT
  db.py               Funciones de base de datos
  thingspeak.py       API de ThingSpeak
  consultar.py        Reportes de históricos
  enviar_comando.py   Envía comandos por consola (respaldo para la demo)
sql/                  schema.sql y consultas.sql
docs/                 Arquitectura, flujo de datos, configuración de la nube y guía de sustentación
tests/                Pruebas unitarias de control.py
capturas/             Evidencias: capturas y salidas reales de consola (ver capturas/README.md)
```

## Cómo ejecutarlo

### 1. Dispositivo en Wokwi
1. Abrir el proyecto ya armado: <https://wokwi.com/projects/481448769703397377> (o crear uno nuevo en <https://wokwi.com/projects/new/micropython-pi-pico-w> y seguir los pasos 2 y 3).
2. Reemplazar el contenido de `diagram.json` con el de `dispositivo/diagram.json`.
3. Crear en Wokwi un archivo por cada `.py` de `dispositivo/` (botón **+** junto a las pestañas) y pegar su contenido.
4. Presionar **Play**. En la consola deben aparecer "Wi-Fi conectado", "Hora NTP sincronizada" y "MQTT conectado".
5. Para probar: clic en el DHT22 y mover la temperatura; clic en la LDR y subir los lux (más de 200 = puerta abierta); clic en el PIR para simular movimiento; presionar el botón verde para silenciar la alarma.
6. Descargar el zip del proyecto (menú **⋮ > Download project ZIP**) y guardarlo en el repositorio.

### 2. Servidor puente (PC)
Con **Thonny** (intérprete "Local Python 3"):
1. **Tools > Manage packages**: instalar `paho-mqtt` y `requests`.
2. Copiar `servidor/claves_ejemplo.py` como `servidor/claves.py` y pegar las claves de ThingSpeak (ver `docs/configuracion_cloud.md`). Este archivo no se sube a GitHub.
3. Abrir `servidor/puente.py` y presionar **Run** (F5). Se detiene con **Stop**.

Desde terminal: `pip install -r requirements.txt` y luego `python puente.py` dentro de `servidor/`.

### 3. Consultas de históricos
```bash
python consultar.py                 # todos los reportes
python consultar.py excursiones     # solo lecturas fuera de 2-8 °C
```

### 4. Comandos remotos
Desde ThingSpeak **Apps > TalkBack > Add a new command**, o desde la consola:

| Comando | Efecto |
|---|---|
| `MODO MANUAL` / `MODO AUTO` | Quién controla el compresor: la nube o el sistema |
| `RELE 1` / `RELE 0` | Enciende/apaga el compresor (solo en modo MANUAL) |
| `SILENCIAR` | Silencia el buzzer (igual que el botón ACK) |
| `TEMP_MAX 7.5` | Cambia el umbral superior de alarma |
| `PRUEBA_OFFLINE 30` | Desconecta MQTT 30 s para demostrar Store & Forward |

```bash
python enviar_comando.py MODO MANUAL
python enviar_comando.py RELE 1 --token MALO    # prueba de acceso denegado
```

### 5. Pruebas unitarias
```bash
python -m unittest discover tests
```

## Evidencias

![Alarma en Wokwi](capturas/01_wokwi_alarma_caliente_y_ack.png)

![Dashboard en ThingSpeak](capturas/07_thingspeak_dashboard_widgets.png)

Todas las capturas y las salidas de consola están en [`capturas/`](capturas/README.md).

## Buenas prácticas aplicadas (guía del curso)

| Regla | Dónde |
|---|---|
| 1. Wi-Fi con timeout | `red.conectar_wifi()` |
| 2. NTP en try/except | `red.sincronizar_ntp()` |
| 3. JSON con timestamp | `main.publicar()` |
| 4. Decodificar y validar payload | `main.callback_mqtt()` |
| 5. Tópicos jerárquicos y CLIENT_ID único | `config.py`, `red.crear_cliente_mqtt()` |
| 6. Callback, connect y subscribe antes del bucle | Arranque de `main.py` |
| 7. Timer en vez de `sleep` | `timer_muestreo()` |
| 8. IRQ con debounce | `isr_pir()`, `isr_boton()` |
| 11. Token en comandos | `main.callback_mqtt()` |
| 12. Log de auditoría | `almacenamiento.registrar_auditoria()` |
| 13. Store & Forward | `almacenamiento.guardar_en_cola()` / `reenviar_cola()` |

Las reglas 9 y 10 (servidor web embebido) no se usan: en Wokwi web la Pico no recibe conexiones entrantes desde el navegador sin el *Private IoT Gateway*. El control remoto se hace por MQTT y ThingSpeak.
