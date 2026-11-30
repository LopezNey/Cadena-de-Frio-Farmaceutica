# red.py
# Conectividad: Wi-Fi con timeout, hora NTP y cliente MQTT.
import network
import time
import ntptime
import ubinascii
import machine
try:
    from umqtt.simple import MQTTClient       # Si el firmware la trae
except ImportError:
    from umqttsimple import MQTTClient        # Si no, se usa la copia incluida

import config


def conectar_wifi():
    """Conecta a Wi-Fi con un límite de tiempo (Regla #1). Retorna True/False."""
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if wlan.isconnected():
        return True

    print("Conectando a Wi-Fi:", config.WIFI_SSID)
    wlan.connect(config.WIFI_SSID, config.WIFI_PASSWORD)
    inicio = time.time()
    while not wlan.isconnected():
        if time.time() - inicio > config.WIFI_TIMEOUT_S:
            print("ERROR: timeout de Wi-Fi")
            return False
        time.sleep(0.5)

    print("Wi-Fi conectado. IP:", wlan.ifconfig()[0])
    return True


def sincronizar_ntp(intentos=3):
    """Ajusta el reloj interno con hora atómica UTC (Regla #2).
    Reintenta porque el primer paquete UDP a veces se pierde."""
    ntptime.timeout = 5          # Segundos de espera por respuesta (por defecto es 1)
    for intento in range(1, intentos + 1):
        try:
            ntptime.settime()
            print("Hora NTP sincronizada:", time.localtime())
            return True
        except OSError as err:
            print("FALLO NTP (intento {} de {}): {}".format(intento, intentos, err))
    print("Se sigue sin NTP: el servidor pondrá la hora de llegada")
    return False


def crear_cliente_mqtt(callback):
    """Crea el cliente con CLIENT_ID único (Regla #5).
    Usa el ID del chip + un sufijo con la hora de arranque, porque en Wokwi el ID
    del chip es siempre 0000... y dos simulaciones a la vez chocarían en el broker."""
    chip = ubinascii.hexlify(machine.unique_id()).decode()
    sufijo = (int(time.time()) ^ time.ticks_us()) & 0xFFFFFF
    client_id = "utp_pico_{}_{:06x}".format(chip[-6:], sufijo)
    cliente = MQTTClient(client_id, config.MQTT_BROKER,
                         port=config.MQTT_PUERTO,
                         keepalive=config.MQTT_KEEPALIVE)
    cliente.set_callback(callback)
    print("CLIENT_ID:", client_id)
    return cliente


def conectar_mqtt(cliente):
    """Conecta y se suscribe ANTES del bucle principal (Regla #6)."""
    try:
        cliente.connect()
        cliente.subscribe(config.TOPIC_CONTROL)
        print("MQTT conectado. Suscrito a:", config.TOPIC_CONTROL)
        return True
    except Exception as err:
        print("Error de conexión MQTT:", err)
        return False
