# main.py
# Sistema IoT Ciberfísico - Cadena de Frío Farmacéutica (Raspberry Pi Pico W)
# Programación orientada a eventos:
#   - Timer de hardware  -> marca que toca leer sensores (Regla #7)
#   - IRQ del PIR        -> acceso de personal a la cámara (Regla #8)
#   - IRQ del botón      -> reconocimiento (ACK) de alarma (Regla #8)
#   - Callback MQTT      -> comandos remotos desde la nube (Regla #4)
# Los manejadores solo levantan "banderas"; el trabajo pesado se hace en el bucle.
import time
import ujson
from machine import Pin, Timer

import config
import red
import sensores
import actuadores
import almacenamiento
from control import ControladorCamaraFria

# ---------------- Estado global ----------------
ctrl = ControladorCamaraFria(config.TEMP_MIN, config.TEMP_MAX, config.HISTERESIS,
                             config.LUX_PUERTA_ABIERTA, config.LECTURAS_PUERTA_ALARMA)

flag_muestreo = False
flag_pir = False
flag_boton = False
ultimo_pir_ms = 0
ultimo_boton_ms = 0

mqtt_conectado = False
ultimo_reintento_ms = 0
offline_hasta_ms = None        # Para la prueba de desconexión (Store & Forward)
eventos_pendientes = []        # Eventos generados dentro del callback MQTT
ultima_lectura = {}


# ---------------- Manejadores de eventos ----------------
def timer_muestreo(t):
    global flag_muestreo
    flag_muestreo = True


def isr_pir(pin):
    global flag_pir, ultimo_pir_ms
    ahora = time.ticks_ms()
    if time.ticks_diff(ahora, ultimo_pir_ms) > config.DEBOUNCE_MS:
        ultimo_pir_ms = ahora
        flag_pir = True


def isr_boton(pin):
    global flag_boton, ultimo_boton_ms
    ahora = time.ticks_ms()
    if time.ticks_diff(ahora, ultimo_boton_ms) > config.DEBOUNCE_MS:
        ultimo_boton_ms = ahora
        flag_boton = True


def callback_mqtt(topic, msg):
    """Recibe comandos de la nube. Decodifica, valida token y aplica (Reglas #4 y #11)."""
    global offline_hasta_ms
    try:
        comando = ujson.loads(msg.decode("utf-8"))
        cmd = comando.get("cmd")
        valor = comando.get("valor")
    except (ValueError, AttributeError) as err:
        print("Comando corrupto:", err)
        return

    if comando.get("auth_token") != config.AUTH_TOKEN:
        print("ACCESO DENEGADO: token inválido")
        almacenamiento.registrar_auditoria(topic.decode(), "Token inválido, cmd=" + str(cmd))
        eventos_pendientes.append(("ACCESO_DENEGADO", "cmd=" + str(cmd)))
        return

    if cmd == "PRUEBA_OFFLINE":
        # Simula una caída de red por N segundos para demostrar Store & Forward
        offline_hasta_ms = time.ticks_add(time.ticks_ms(), int(valor) * 1000)
        eventos_pendientes.append(("COMANDO", "PRUEBA_OFFLINE {} s: OK".format(valor)))
        return

    try:
        ok, mensaje = ctrl.aplicar_comando(cmd, valor)
    except (ValueError, TypeError):
        ok, mensaje = False, "Valor inválido"
    print("Comando", cmd, valor, "->", mensaje)
    eventos_pendientes.append(("COMANDO", "{} {}: {}".format(cmd, valor, mensaje)))
    if ok:
        aplicar_actuadores()


# ---------------- Funciones de apoyo ----------------
def marca_tiempo():
    """Timestamp Unix (UTC) y fecha ISO legible."""
    t = time.localtime()
    iso = "{:04d}-{:02d}-{:02d}T{:02d}:{:02d}:{:02d}Z".format(t[0], t[1], t[2], t[3], t[4], t[5])
    return time.time(), iso


def publicar(topic, datos):
    """Publica en JSON (Regla #3). Si falla, guarda en la cola local (Regla #13)."""
    global mqtt_conectado
    ts, iso = marca_tiempo()
    datos["device_id"] = "camarafria01"
    datos["ts"] = ts
    datos["fecha"] = iso
    payload = ujson.dumps(datos)

    if mqtt_conectado:
        try:
            cliente.publish(topic, payload)
            return
        except OSError as err:
            print("Fallo al publicar:", err)
            mqtt_conectado = False
    almacenamiento.guardar_en_cola(topic, payload)


def publicar_evento(tipo, detalle):
    print("EVENTO:", tipo, "-", detalle)
    publicar(config.TOPIC_EVENTOS, {"tipo": tipo, "detalle": detalle})


def aplicar_actuadores():
    """Lleva el estado lógico del controlador al hardware."""
    actuadores.set_rele(ctrl.rele)
    actuadores.set_buzzer(ctrl.buzzer_debe_sonar())
    actuadores.set_led(ctrl.condicion)
    temp = ultima_lectura.get("temperatura")
    hum = ultima_lectura.get("humedad")
    linea1 = "T:{:.1f}C H:{:.0f}%".format(temp, hum) if temp is not None else "Sensor DHT22 ERR"
    linea2 = "{:<9}C:{} {}".format(ctrl.condicion, "ON " if ctrl.rele else "OFF", ctrl.modo[0])
    actuadores.mostrar_lcd(linea1, linea2)


def leer_y_procesar():
    """Lee sensores, decide (control autónomo), acciona y publica telemetría."""
    global ultima_lectura
    temp, hum = sensores.leer_dht22()
    lux = sensores.leer_lux()
    cambio = ctrl.evaluar(temp, lux)

    ultima_lectura = {
        "temperatura": temp,
        "humedad": hum,
        "lux": lux,
        "puerta_abierta": ctrl.contador_puerta > 0,
        "rele": ctrl.rele,
        "condicion": ctrl.condicion,
        "modo": ctrl.modo,
        "alarma": ctrl.hay_alarma(),
    }
    aplicar_actuadores()
    print("Lectura: T={} C | H={} % | Luz={} lux | {} | Compresor {} | {}".format(
        temp, hum, lux, ctrl.condicion, "ON" if ctrl.rele else "OFF", ctrl.modo))
    publicar(config.TOPIC_TELEMETRIA, dict(ultima_lectura))

    if cambio:
        tipo = "ALARMA" if ctrl.hay_alarma() else "NORMALIZADO"
        publicar_evento(tipo, "Condicion: " + ctrl.condicion)


def gestionar_conexion():
    """Reconecta MQTT cada 10 s sin bloquear el resto del sistema."""
    global mqtt_conectado, ultimo_reintento_ms, offline_hasta_ms
    ahora = time.ticks_ms()

    # ¿Estamos en la prueba de desconexión?
    if offline_hasta_ms is not None:
        if time.ticks_diff(offline_hasta_ms, ahora) > 0:
            if mqtt_conectado:
                try:
                    cliente.disconnect()
                except OSError:
                    pass
                mqtt_conectado = False
                print("PRUEBA: MQTT desconectado a propósito")
            return
        offline_hasta_ms = None

    if mqtt_conectado or time.ticks_diff(ahora, ultimo_reintento_ms) < 10000:
        return
    ultimo_reintento_ms = ahora

    if red.conectar_wifi() and red.conectar_mqtt(cliente):
        mqtt_conectado = True
        publicar_evento("RECONEXION", "MQTT restablecido")
        almacenamiento.reenviar_cola(cliente)


# ---------------- Arranque ----------------
time.sleep(0.1)   # Esperar a que el USB (consola) esté listo
print("Iniciando sistema Camara Fria UTP...")
actuadores.mostrar_lcd("Camara Fria UTP", "Iniciando...")
actuadores.set_led("PUERTA")

if red.conectar_wifi():
    red.sincronizar_ntp()

cliente = red.crear_cliente_mqtt(callback_mqtt)   # set_callback antes del bucle
mqtt_conectado = red.conectar_mqtt(cliente)       # connect + subscribe antes del bucle
if mqtt_conectado:
    publicar_evento("INICIO", "Dispositivo en linea")
    almacenamiento.reenviar_cola(cliente)          # Lo que quedó de una sesión anterior

Pin(config.PIN_PIR, Pin.IN).irq(trigger=Pin.IRQ_RISING, handler=isr_pir)
Pin(config.PIN_BOTON, Pin.IN, Pin.PULL_DOWN).irq(trigger=Pin.IRQ_RISING, handler=isr_boton)
Timer().init(period=config.PERIODO_MUESTREO_MS, mode=Timer.PERIODIC, callback=timer_muestreo)

leer_y_procesar()   # Primera lectura inmediata

# ---------------- Bucle principal (no bloqueante) ----------------
while True:
    gestionar_conexion()

    if mqtt_conectado:
        try:
            cliente.check_msg()   # Revisa si llegó un comando, sin esperar
        except OSError as err:
            print("Conexión MQTT perdida:", err)
            mqtt_conectado = False

    while eventos_pendientes:
        tipo, detalle = eventos_pendientes.pop(0)
        publicar_evento(tipo, detalle)

    if flag_boton:
        flag_boton = False
        ctrl.silenciar()
        aplicar_actuadores()
        publicar_evento("ACK_ALARMA", "Alarma reconocida con boton local")

    if flag_pir:
        flag_pir = False
        publicar_evento("ACCESO", "Movimiento detectado en la camara")

    if flag_muestreo:
        flag_muestreo = False
        leer_y_procesar()

    time.sleep_ms(20)   # Pausa mínima para no saturar la CPU (no bloquea eventos)
