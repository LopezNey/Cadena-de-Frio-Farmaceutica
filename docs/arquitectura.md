# Documentación de la arquitectura IoT

![Arquitectura](arquitectura.png)

## Capas

| Capa | Elementos | Responsabilidad |
|---|---|---|
| Percepción y control | Pico W, DHT22, LDR, PIR, botón, relé, buzzer, LED RGB, LCD | Medir, decidir localmente y actuar aunque no haya Internet |
| Red | Wi-Fi, broker MQTT HiveMQ, servidor NTP | Transportar mensajes y dar la hora atómica |
| Procesamiento | `puente.py`, SQLite | Guardar el histórico y conectar MQTT con la nube |
| Aplicación | ThingSpeak Channel y TalkBack | Dashboard en tiempo real y envío de comandos |

**Decisión clave: el control es local.** El compresor y las alarmas los decide la Pico (`control.py`). Si se cae Internet, la cámara sigue protegida. La nube solo observa y, en modo MANUAL, ordena.

**¿Por qué un puente en la PC?** La Pico no puede correr SQLite y ThingSpeak limita a 1 envío cada 15 s. El puente guarda *todas* las lecturas en SQLite y sube a ThingSpeak solo la más reciente cada 20 s.

## Flujo de datos

![Flujo de datos](flujo_datos.png)

1. **Ascendente (telemetría):** Timer 5 s → leer DHT22 y LDR → `evaluar()` → actuadores → JSON con timestamp NTP → MQTT `/telemetria` → puente → SQLite (`lecturas`) y ThingSpeak.
2. **Eventos asíncronos:** IRQ del PIR o del botón, o un cambio de condición → MQTT `/eventos` → SQLite (`eventos`).
3. **Descendente (comandos):** operador escribe en TalkBack → puente lo toma por HTTPS → JSON con token → MQTT `/control` → `callback_mqtt()` valida el token → `aplicar_comando()` → actuadores → evento `COMANDO` con el resultado.
4. **Resiliencia:** si `publish()` falla, el JSON se guarda en `cola_mqtt.jsonl` en la flash. Al reconectar, `reenviar_cola()` lo publica con su timestamp original. SQLite ignora duplicados con `UNIQUE(dispositivo, ts_dispositivo)`.

## Lógica de control autónomo

| Condición | Regla | LED | Buzzer |
|---|---|---|---|
| OK | 2 °C ≤ T ≤ 8 °C y puerta cerrada | Verde | No |
| CALIENTE | T > 8 °C | Rojo | Sí |
| FRIO | T < 2 °C (congela la vacuna) | Azul | Sí |
| PUERTA | Luz > 200 lux por 3 lecturas seguidas (15 s) | Amarillo | Sí |
| ERROR | El DHT22 no responde | Magenta | Sí |

Compresor con histéresis (modo AUTO): enciende si T > 7.5 °C, apaga si T < 2.5 °C y entre esos valores conserva su estado. Así no se enciende y apaga a cada rato cerca del límite.

## Base de datos

Tablas en `sql/schema.sql`: `lecturas`, `eventos`, `comandos`. Consultas de históricos en `sql/consultas.sql` y `servidor/consultar.py`: últimas lecturas, resumen por hora, excursiones fuera de rango, % de tiempo con puerta abierta, eventos por tipo, comandos y lecturas recuperadas por Store & Forward.
