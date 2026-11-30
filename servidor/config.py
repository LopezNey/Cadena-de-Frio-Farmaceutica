# config.py
# Configuración del servidor puente (corre en la PC con Python 3).
# Las claves de ThingSpeak se leen de variables de entorno para no subirlas a GitHub.
import os

MQTT_BROKER = "broker.hivemq.com"
MQTT_PUERTO = 1883

TOPIC_BASE = "utp/fisc/ds8/1gs232/camarafria01"
TOPIC_TELEMETRIA = TOPIC_BASE + "/telemetria"
TOPIC_EVENTOS = TOPIC_BASE + "/eventos"
TOPIC_CONTROL = TOPIC_BASE + "/control"

AUTH_TOKEN = "UTP_DS8_2026"   # Debe coincidir con dispositivo/config.py

# Base de datos SQLite (se crea sola junto a este archivo)
CARPETA = os.path.dirname(os.path.abspath(__file__))
RUTA_DB = os.path.join(CARPETA, "camara_fria.db")
RUTA_SCHEMA = os.path.join(CARPETA, "..", "sql", "schema.sql")

# ThingSpeak (Channels > API Keys y Apps > TalkBack)
# Las claves se leen de claves.py (no se sube a GitHub) o de variables de entorno.
try:
    import claves
    TS_WRITE_KEY = claves.TS_WRITE_KEY
    TS_TALKBACK_ID = claves.TS_TALKBACK_ID
    TS_TALKBACK_KEY = claves.TS_TALKBACK_KEY
except ImportError:
    TS_WRITE_KEY = os.getenv("TS_WRITE_KEY", "")
    TS_TALKBACK_ID = os.getenv("TS_TALKBACK_ID", "")
    TS_TALKBACK_KEY = os.getenv("TS_TALKBACK_KEY", "")

TS_INTERVALO_S = 20          # Plan gratuito: mínimo 15 s entre envíos
TALKBACK_INTERVALO_S = 5     # Cada cuánto se revisa la cola de comandos
