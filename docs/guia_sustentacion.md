# Guía de sustentación (50 % de la nota)

## Antes de empezar (5 min antes)
- Wokwi abierto con la simulación corriendo (DHT22 en 5 °C, LDR en 10 lux).
- Thonny (intérprete Local Python 3) con `servidor/puente.py` corriendo y `servidor/claves.py` con las claves de ThingSpeak.
- Pestañas abiertas: canal de ThingSpeak, TalkBack y el cliente web de HiveMQ suscrito a `utp/fisc/ds8/1gs232/camarafria01/#`.
- HiveMQ abierto también en la sección **Publish**, con el tópico `/control` listo para el comando con token falso.

## Guion de la demo (unos 8 minutos)

| # | Acción | Qué se debe ver | Qué explicar |
|---|---|---|---|
| 1 | Mostrar consola de arranque | Wi-Fi, NTP, CLIENT_ID, MQTT | Reglas 1, 2, 5 y 6 |
| 2 | Subir el DHT22 a 7.8 °C | Relé ON, LED sigue verde | Histéresis: enfría antes de llegar a 8 |
| 3 | Subir a 9.5 °C | LED rojo, buzzer, LCD "CALIENTE", evento ALARMA | Control autónomo local |
| 4 | Presionar botón ACK | Buzzer se calla, evento ACK_ALARMA | Interrupción con debounce |
| 5 | Bajar a 5 °C | LED verde, evento NORMALIZADO | El silencio se rearma |
| 6 | Subir LDR a 500 lux y esperar 15 s | LED amarillo, "PUERTA" | 3 lecturas seguidas evitan falsas alarmas |
| 7 | Clic en el PIR | Evento ACCESO al instante | IRQ: no espera al Timer |
| 8 | TalkBack: `MODO MANUAL`, luego `RELE 1` | LCD "C:ON M" | Flujo nube → puente → MQTT → Pico |
| 9 | HiveMQ Publish: `{"auth_token":"HACKER","cmd":"RELE","valor":"1"}` | ACCESO_DENEGADO, el relé no cambia | Regla 11 y log de auditoría |
| 10 | TalkBack: `PRUEBA_OFFLINE 30` | "Guardado en cola local"; a los 30 s "Cola reenviada: N" | Store & Forward, cero pérdida |
| 11 | Stop al puente y Run a `consultar.py` en Thonny | Tablas con históricos | SQLite y consultas |
| 12 | Mostrar dashboard de ThingSpeak | Gráficas y lámparas | Plataforma en la nube |

## Preguntas probables y respuesta corta

**¿Por qué programación orientada a eventos y no `time.sleep()`?**
Con `sleep(5)` la Pico no escucharía comandos ni el PIR durante esos 5 s. El Timer y las IRQ solo levantan una bandera y el bucle queda libre para `check_msg()`.

**¿Por qué las ISR solo cambian una bandera?**
Una interrupción debe durar microsegundos. Publicar por MQTT o escribir en archivo dentro de la ISR puede bloquear o fallar. El trabajo pesado se hace en el bucle.

**¿Qué es el debounce y por qué 250 ms?**
Un botón rebota mecánicamente y genera varios flancos en una pulsación. Se ignoran los flancos que llegan antes de 250 ms del anterior, usando `ticks_diff` (que maneja el desbordamiento del contador).

**¿Qué es la histéresis?**
Dos umbrales distintos para encender (7.5 °C) y apagar (2.5 °C). Sin ella, cerca del límite el relé se encendería y apagaría a cada lectura y dañaría el compresor.

**¿Por qué NTP? ¿Qué pasa si falla?**
La Pico no tiene batería de reloj; arranca en 1970. NTP da hora UTC real para que las lecturas en cola conserven su hora original. Si falla, el `try/except` evita que el programa se caiga y el servidor guarda además `recibido_en`.

**¿Cómo se evita que cualquiera controle el relé si el broker es público?**
Cada comando debe traer `auth_token`. Si no coincide, se rechaza y se guarda en `auditoria.log`. Además, `RELE` solo se acepta en modo MANUAL. Limitación honesta: el token viaja sin cifrar; en producción se usaría MQTT sobre TLS (puerto 8883) con usuario y contraseña.

**¿Por qué el CLIENT_ID usa `machine.unique_id()`?**
Si dos clientes usan el mismo ID, el broker desconecta a uno cada vez que el otro se conecta. El ID del chip es único.

**¿Cómo funciona Store & Forward? ¿Y los duplicados?**
Si `publish()` lanza error, el JSON va a `cola_mqtt.jsonl`. Al reconectar se reenvía en orden y se borra lo enviado. Si algo se reenvía dos veces, SQLite lo ignora por `UNIQUE(dispositivo, ts_dispositivo)` con `INSERT OR IGNORE`. La cola tiene tope de 200 líneas para no llenar la flash.

**¿Por qué un puente y no enviar directo de la Pico a ThingSpeak?**
SQLite no corre en la Pico y ThingSpeak gratis acepta 1 dato cada 15 s. El puente guarda todo localmente y sube a la nube a su ritmo. También separa responsabilidades.

**¿Por qué `control.py` no importa `machine`?**
Para separar la decisión del hardware. Así se prueba con `unittest` en la PC (7 pruebas) y la misma lógica serviría con otros sensores.

**¿Qué pasa si se cae el Wi-Fi?**
El control local sigue funcionando (compresor, alarmas, LCD). Las lecturas van a la cola. Cada 10 s se intenta reconectar sin detener el resto.

**¿Cómo se calcula la luz?**
El ADC da 0-65535. Se pasa a voltaje, luego a la resistencia de la LDR con el divisor de tensión y a lux con la curva de la LDR (gamma 0.7). Más luz = menos resistencia.

**¿Por qué QoS 0?**
`umqtt.simple` publica con QoS 0 por defecto (sin confirmación). La pérdida se cubre con Store & Forward cuando falla la conexión. Mejora posible: QoS 1.

**¿Qué mejorarían?**
TLS en MQTT, QoS 1, MicroSD real en lugar de la flash, servidor web embebido (reglas 9-10) con hardware real, y alertas por correo con ThingSpeak React.
