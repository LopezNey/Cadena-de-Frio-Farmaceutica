# puente.py
# Servidor puente entre el dispositivo y la nube.
#
#   Pico W --MQTT--> HiveMQ --MQTT--> [puente.py] --> SQLite (histórico local)
#                                               \--> ThingSpeak (dashboard)
#   ThingSpeak TalkBack --HTTP--> [puente.py] --MQTT--> Pico W (comandos)
#
# Uso:  python puente.py
import json
import time
import uuid

import paho.mqtt.client as mqtt

import config
import db
import thingspeak

conexion = db.conectar()
db.inicializar(conexion)

ultima_lectura = None   # Se sube a ThingSpeak cada TS_INTERVALO_S


# ---------------- Callbacks MQTT ----------------
def al_conectar(cliente, userdata, flags, reason_code, properties):
    print("Conectado al broker:", reason_code)
    cliente.subscribe(config.TOPIC_BASE + "/#")   # telemetria, eventos y control


def al_recibir(cliente, userdata, msg):
    global ultima_lectura
    try:
        datos = json.loads(msg.payload.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        print("Mensaje inválido en", msg.topic)
        return

    if msg.topic == config.TOPIC_TELEMETRIA:
        db.guardar_lectura(conexion, datos)
        ultima_lectura = datos
        print("Lectura: {temperatura} °C | {humedad} % | {lux} lux | {condicion}".format(**datos))
    elif msg.topic == config.TOPIC_EVENTOS:
        db.guardar_evento(conexion, datos)
        print("Evento:", datos["tipo"], "-", datos.get("detalle"))


# ---------------- Comandos hacia el dispositivo ----------------
def enviar_comando(cliente, texto, origen):
    """Convierte 'RELE 1' en JSON con token y lo publica en el tópico de control."""
    partes = texto.strip().split()
    if not partes:
        return
    cmd = partes[0].upper()
    valor = partes[1].upper() if len(partes) > 1 else None
    comando = {"auth_token": config.AUTH_TOKEN, "cmd": cmd, "valor": valor}
    cliente.publish(config.TOPIC_CONTROL, json.dumps(comando))
    db.guardar_comando(conexion, origen, cmd, valor)
    print("Comando enviado ({}): {} {}".format(origen, cmd, valor or ""))


def main():
    global ultima_lectura
    cliente = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,
                          client_id="utp_puente_" + uuid.uuid4().hex[:8])
    cliente.on_connect = al_conectar
    cliente.on_message = al_recibir
    cliente.connect(config.MQTT_BROKER, config.MQTT_PUERTO, keepalive=30)

    if not config.TS_WRITE_KEY:
        print("AVISO: sin TS_WRITE_KEY, no se enviará a ThingSpeak")

    ultimo_envio_ts = 0
    ultima_revision_tb = 0
    print("Puente en ejecución. Ctrl+C para salir.")
    try:
        while True:
            # 1) Atender MQTT (recibe telemetría/eventos). Reconecta si se cayó.
            if cliente.loop(timeout=1.0) != mqtt.MQTT_ERR_SUCCESS:
                print("Broker desconectado, reintentando...")
                time.sleep(2)
                try:
                    cliente.reconnect()
                except OSError:
                    pass

            ahora = time.time()

            # 2) Subir la última lectura a ThingSpeak respetando el límite de 15 s
            if ultima_lectura and ahora - ultimo_envio_ts >= config.TS_INTERVALO_S:
                if thingspeak.enviar_lectura(ultima_lectura):
                    print("  -> ThingSpeak actualizado")
                ultimo_envio_ts = ahora
                ultima_lectura = None

            # 3) Revisar si hay comandos nuevos en ThingSpeak TalkBack
            if ahora - ultima_revision_tb >= config.TALKBACK_INTERVALO_S:
                ultima_revision_tb = ahora
                texto = thingspeak.leer_comando()
                if texto:
                    enviar_comando(cliente, texto, "thingspeak")
    except KeyboardInterrupt:
        print("Puente detenido")
    finally:
        cliente.disconnect()
        conexion.close()


if __name__ == "__main__":
    main()
