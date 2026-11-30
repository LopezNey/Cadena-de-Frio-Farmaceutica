# Configuración de la plataforma en la nube (ThingSpeak)

## 1. Canal (dashboard en tiempo real)
1. Crear cuenta gratis en <https://thingspeak.mathworks.com>.
2. **Channels > My Channels > New Channel**. Nombre: `Camara Fria UTP 1GS232`.
3. Activar los 8 campos:

| Campo | Nombre | Valores |
|---|---|---|
| Field 1 | Temperatura (°C) | número |
| Field 2 | Humedad (%) | número |
| Field 3 | Luz (lux) | número |
| Field 4 | Compresor | 0 apagado / 1 encendido |
| Field 5 | Alarma | 0 / 1 |
| Field 6 | Puerta abierta | 0 / 1 |
| Field 7 | Condición | 0 OK, 1 FRIO, 2 CALIENTE, 3 PUERTA, 4 ERROR |
| Field 8 | Modo | 0 AUTO / 1 MANUAL |

4. Guardar. En la pestaña **API Keys** copiar la **Write API Key** → variable `TS_WRITE_KEY`.
5. En **Private View** agregar widgets (**Add Widgets**):
   - **Gauge** para Field 1 (rango 0 a 15, zona roja sobre 8 y bajo 2).
   - **Lamp Indicator** para Field 5 (Alarma) y Field 4 (Compresor).
   - **Numeric Display** para Field 2 y Field 3.
   - Las gráficas de línea de cada campo aparecen solas.
6. Opcional: en **Sharing** marcar el canal como público para mostrarlo en la sustentación sin iniciar sesión.

> El plan gratis acepta 1 actualización cada 15 s. Por eso el puente sube la última lectura cada 20 s; todas las lecturas (cada 5 s) quedan en SQLite.

## 2. TalkBack (comandos de la nube al dispositivo)
1. **Apps > TalkBack > New TalkBack**. Nombre: `Comandos Camara Fria`.
2. Guardar. Copiar el **TalkBack ID** → `TS_TALKBACK_ID` y la **API Key** → `TS_TALKBACK_KEY`.
3. Para enviar un comando: abrir el TalkBack, **Add a new command**, escribir por ejemplo `MODO MANUAL` y guardar. Luego `RELE 1`.
4. El puente revisa la cola cada 5 s, toma el comando (ThingSpeak lo saca de la cola), le agrega el token y lo publica por MQTT. En la Pico se verá "Comando ... -> OK" y el LCD cambiará.

## 3. Broker MQTT
Se usa el broker público **HiveMQ** (`broker.hivemq.com:1883`), sin registro. Para ver el tráfico en vivo durante la demo:
- Abrir <https://www.hivemq.com/demos/websocket-client/>, **Connect** y suscribirse a `utp/fisc/ds8/1gs232/camarafria01/#`.

Tópicos:

| Tópico | Dirección | Contenido |
|---|---|---|
| `.../telemetria` | Pico → nube | Lectura cada 5 s |
| `.../eventos` | Pico → nube | ALARMA, NORMALIZADO, ACCESO, ACK_ALARMA, COMANDO, ACCESO_DENEGADO, INICIO, RECONEXION |
| `.../control` | nube → Pico | `{"auth_token": "...", "cmd": "RELE", "valor": "1"}` |

Ejemplo de telemetría:
```json
{"temperatura": 5.2, "humedad": 45.0, "lux": 6, "puerta_abierta": false,
 "rele": false, "condicion": "OK", "modo": "AUTO", "alarma": false,
 "device_id": "camarafria01", "ts": 1794095267, "fecha": "2026-11-07T23:47:47Z"}
```
