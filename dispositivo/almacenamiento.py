# almacenamiento.py
# Persistencia local resiliente en la flash de la Pico W.
#   - Cola Store & Forward: si MQTT falla, la lectura se guarda y se reenvía luego (Regla #13)
#   - Log de auditoría: comandos rechazados por token inválido (Regla #12)
# En hardware real con MicroSD bastaría cambiar las rutas a "/sd/...".
import time

import config


def guardar_en_cola(topic, payload):
    """Agrega un mensaje pendiente al final del archivo (una línea por mensaje)."""
    try:
        if contar_cola() >= config.MAX_COLA:
            print("Cola llena: se descarta la lectura más nueva")
            return
        with open(config.ARCHIVO_COLA, "a") as f:
            f.write(topic + "|" + payload + "\n")
        print("Guardado en cola local (Store & Forward)")
    except OSError as err:
        print("Error escribiendo cola:", err)


def contar_cola():
    try:
        with open(config.ARCHIVO_COLA) as f:
            return sum(1 for _ in f)
    except OSError:
        return 0  # El archivo aún no existe


def reenviar_cola(cliente):
    """Publica todo lo pendiente. Si vuelve a fallar, conserva lo no enviado."""
    try:
        with open(config.ARCHIVO_COLA) as f:
            lineas = f.readlines()
    except OSError:
        return 0  # No hay cola

    enviados = 0
    for linea in lineas:
        topic, payload = linea.strip().split("|", 1)
        try:
            cliente.publish(topic, payload)
            enviados += 1
        except Exception:
            break  # Se cayó otra vez la red: detener y guardar el resto

    pendientes = lineas[enviados:]
    with open(config.ARCHIVO_COLA, "w") as f:
        for linea in pendientes:
            f.write(linea)
    print("Cola reenviada:", enviados, "| pendientes:", len(pendientes))
    return enviados


def registrar_auditoria(origen, motivo):
    try:
        with open(config.ARCHIVO_AUDITORIA, "a") as f:
            f.write("{} | ORIGEN: {} | MOTIVO: {}\n".format(time.time(), origen, motivo))
    except OSError as err:
        print("Error escribiendo auditoría:", err)
