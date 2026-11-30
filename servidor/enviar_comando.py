# enviar_comando.py
# Envía un comando al dispositivo directamente por MQTT (respaldo para la demo).
# Ejemplos:
#   python enviar_comando.py MODO MANUAL
#   python enviar_comando.py RELE 1
#   python enviar_comando.py SILENCIAR
#   python enviar_comando.py TEMP_MAX 7.5
#   python enviar_comando.py PRUEBA_OFFLINE 30
#   python enviar_comando.py RELE 1 --token MALO     (prueba de acceso denegado)
import argparse
import json

import paho.mqtt.publish as publish

import config
import db

parser = argparse.ArgumentParser(description="Enviar comando a la cámara fría")
parser.add_argument("cmd")
parser.add_argument("valor", nargs="?")
parser.add_argument("--token", default=config.AUTH_TOKEN)
args = parser.parse_args()

comando = {"auth_token": args.token, "cmd": args.cmd.upper(),
           "valor": args.valor.upper() if args.valor else None}
publish.single(config.TOPIC_CONTROL, json.dumps(comando),
               hostname=config.MQTT_BROKER, port=config.MQTT_PUERTO)

conexion = db.conectar()
db.inicializar(conexion)
db.guardar_comando(conexion, "consola", comando["cmd"], comando["valor"])
conexion.close()
print("Enviado a", config.TOPIC_CONTROL, "->", comando)
