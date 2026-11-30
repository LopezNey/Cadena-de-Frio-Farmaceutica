# config.py
# Configuración central del dispositivo (Raspberry Pi Pico W - MicroPython).
# Escenario: Cadena de Frío Farmacéutica y Registro de Biológicos.
# Todo valor "mágico" vive aquí para que el resto del código sea legible.

# ---------- Red Wi-Fi (Wokwi usa esta red simulada con salida a Internet) ----------
WIFI_SSID = "Wokwi-GUEST"
WIFI_PASSWORD = ""
WIFI_TIMEOUT_S = 15

# ---------- Broker MQTT público (HiveMQ) ----------
MQTT_BROKER = "broker.hivemq.com"
MQTT_PUERTO = 1883
MQTT_KEEPALIVE = 30

# Taxonomía jerárquica: institucion/facultad/curso/grupo/dispositivo/tipo
TOPIC_BASE = "utp/fisc/ds8/1gs232/camarafria01"
TOPIC_TELEMETRIA = TOPIC_BASE + "/telemetria"   # Pico -> nube (lecturas)
TOPIC_EVENTOS = TOPIC_BASE + "/eventos"         # Pico -> nube (alarmas, IRQ, ACK)
TOPIC_CONTROL = TOPIC_BASE + "/control"         # nube -> Pico (comandos)

# Token que debe venir en cada comando remoto (Regla #11)
AUTH_TOKEN = "UTP_DS8_2026"

# ---------- Pines GPIO ----------
PIN_DHT22 = 15        # Sensor temperatura/humedad (digital)
PIN_PIR = 14          # Sensor de movimiento (acceso a la cámara)
PIN_BOTON = 13        # Botón de reconocimiento de alarma (ACK)
PIN_LDR = 26          # Fotoresistor (ADC0): luz = puerta abierta
PIN_RELE = 16         # Relé del compresor de refrigeración
PIN_BUZZER = 17       # Buzzer piezoeléctrico (PWM)
PIN_LED_R = 18        # LED RGB (cátodo común)
PIN_LED_G = 19
PIN_LED_B = 20
PIN_I2C_SDA = 4       # LCD 16x2 I2C
PIN_I2C_SCL = 5
LCD_DIRECCION = 0x27

# ---------- Tiempos (ms) ----------
PERIODO_MUESTREO_MS = 5000    # Timer de lectura de sensores
DEBOUNCE_MS = 250             # Filtro de rebotes para IRQ

# ---------- Umbrales de la cadena de frío (vacunas: 2 °C a 8 °C) ----------
TEMP_MIN = 2.0
TEMP_MAX = 8.0
HISTERESIS = 0.5              # Evita que el relé "tiemble" en el límite
LUX_PUERTA_ABIERTA = 200      # Más de 200 lux dentro = puerta abierta
LECTURAS_PUERTA_ALARMA = 3    # 3 muestras seguidas (15 s) abierta -> alarma

# ---------- Almacenamiento local (flash de la Pico) ----------
ARCHIVO_COLA = "cola_mqtt.jsonl"     # Store & Forward (Regla #13)
ARCHIVO_AUDITORIA = "auditoria.log"  # Accesos denegados (Regla #12)
MAX_COLA = 200                       # Límite para no llenar la flash
