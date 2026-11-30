# thingspeak.py
# Integración con la nube ThingSpeak:
#   - enviar_lectura(): sube telemetría al canal (dashboard en tiempo real)
#   - leer_comando():   saca el siguiente comando de la cola TalkBack (nube -> dispositivo)
import requests

import config

URL_UPDATE = "https://api.thingspeak.com/update.json"
URL_TALKBACK = "https://api.thingspeak.com/talkbacks/{}/commands/execute.json"

# La condición es texto; ThingSpeak solo grafica números
CODIGO_CONDICION = {"OK": 0, "FRIO": 1, "CALIENTE": 2, "PUERTA": 3, "ERROR": 4}


def enviar_lectura(d):
    """Sube una lectura a los 8 campos del canal. Retorna True si ThingSpeak la aceptó."""
    if not config.TS_WRITE_KEY:
        return False
    datos = {
        "api_key": config.TS_WRITE_KEY,
        "field1": d.get("temperatura"),
        "field2": d.get("humedad"),
        "field3": d.get("lux"),
        "field4": int(d.get("rele", False)),
        "field5": int(d.get("alarma", False)),
        "field6": int(d.get("puerta_abierta", False)),
        "field7": CODIGO_CONDICION.get(d.get("condicion"), 4),
        "field8": 1 if d.get("modo") == "MANUAL" else 0,
        "status": "{} | modo {}".format(d.get("condicion"), d.get("modo")),
    }
    try:
        r = requests.post(URL_UPDATE, data=datos, timeout=5)
        # ThingSpeak responde "0" si rechazó el dato (por ejemplo, por enviar muy seguido)
        return r.status_code == 200 and r.text.strip() != "0"
    except requests.RequestException as err:
        print("ThingSpeak no disponible:", err)
        return False


def leer_comando():
    """Retorna el texto del siguiente comando TalkBack (ej. 'RELE 1') o None."""
    if not (config.TS_TALKBACK_ID and config.TS_TALKBACK_KEY):
        return None
    try:
        r = requests.post(URL_TALKBACK.format(config.TS_TALKBACK_ID),
                          data={"api_key": config.TS_TALKBACK_KEY}, timeout=5)
        if r.status_code != 200:
            return None
        return r.json().get("command_string")   # Cola vacía -> {} -> None
    except (requests.RequestException, ValueError) as err:
        print("TalkBack no disponible:", err)
        return None
