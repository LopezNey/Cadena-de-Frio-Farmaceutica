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
        print("Guardado en cola local (Store & Forward) -> {} ({} pendientes)".format(
            config.ARCHIVO_COLA, contar_cola()))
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

    if not lineas:
        return 0  # Cola vacía: nada que reenviar

    mostrar_archivo(config.ARCHIVO_COLA)   # Evidencia: lo que se guardó sin red

    enviados = 0
    descartadas = 0
    pendientes = []
    for i, linea in enumerate(lineas):
        if "|" not in linea:
            descartadas += 1   # Línea dañada (ej. corte de luz al escribir): se salta
            continue
        topic, payload = linea.strip().split("|", 1)
        try:
            cliente.publish(topic, payload)
            enviados += 1
        except Exception:
            pendientes = lineas[i:]   # Se cayó otra vez la red: guardar desde aquí
            break

    try:
        with open(config.ARCHIVO_COLA, "w") as f:
            for linea in pendientes:
                f.write(linea)
    except OSError as err:
        print("Error actualizando cola:", err)
    print("Cola reenviada:", enviados, "| pendientes:", len(pendientes),
          "| dañadas descartadas:", descartadas)
    return enviados


def mostrar_archivo(nombre):
    """Imprime el contenido de un archivo de la flash (para mostrarlo en la demo)."""
    print("----- Contenido de", nombre, "-----")
    try:
        with open(nombre) as f:
            print(f.read() or "(vacío)")
    except OSError:
        print("(el archivo no existe)")
    print("----- Fin de", nombre, "-----")


def registrar_auditoria(origen, motivo):
    try:
        with open(config.ARCHIVO_AUDITORIA, "a") as f:
            f.write("{} | ORIGEN: {} | MOTIVO: {}\n".format(time.time(), origen, motivo))
    except OSError as err:
        print("Error escribiendo auditoría:", err)
