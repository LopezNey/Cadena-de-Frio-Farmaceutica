-- schema.sql
-- Base de datos local SQLite del sistema de Cadena de Frío Farmacéutica.
-- Se crea automáticamente al ejecutar servidor/puente.py.

-- Lecturas periódicas de sensores (telemetría)
CREATE TABLE IF NOT EXISTS lecturas (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    dispositivo       TEXT    NOT NULL,
    ts_dispositivo    INTEGER NOT NULL,          -- Timestamp Unix (UTC) puesto por la Pico vía NTP
    fecha_dispositivo TEXT,                      -- Misma marca en formato ISO 8601
    recibido_en       TEXT    DEFAULT (datetime('now')),  -- Hora (UTC) en que llegó al servidor
    temperatura       REAL,
    humedad           REAL,
    lux               INTEGER,
    puerta_abierta    INTEGER,                   -- 0/1
    rele              INTEGER,                   -- 0/1 compresor
    alarma            INTEGER,                   -- 0/1
    condicion         TEXT,                      -- OK, FRIO, CALIENTE, PUERTA, ERROR
    modo              TEXT,                      -- AUTO / MANUAL
    -- Evita duplicados si Store & Forward reenvía una lectura ya recibida
    UNIQUE (dispositivo, ts_dispositivo)
);

-- Eventos asíncronos: alarmas, accesos (PIR), ACK del botón, respuestas a comandos
CREATE TABLE IF NOT EXISTS eventos (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    dispositivo       TEXT NOT NULL,
    ts_dispositivo    INTEGER,
    fecha_dispositivo TEXT,
    recibido_en       TEXT DEFAULT (datetime('now')),
    tipo              TEXT NOT NULL,             -- ALARMA, NORMALIZADO, ACCESO, ACK_ALARMA, COMANDO...
    detalle           TEXT
);

-- Comandos enviados desde la nube (TalkBack) o la consola hacia el dispositivo
CREATE TABLE IF NOT EXISTS comandos (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    enviado_en  TEXT DEFAULT (datetime('now')),
    origen      TEXT NOT NULL,                   -- thingspeak / consola
    cmd         TEXT NOT NULL,
    valor       TEXT
);

CREATE INDEX IF NOT EXISTS idx_lecturas_ts ON lecturas (ts_dispositivo);
CREATE INDEX IF NOT EXISTS idx_eventos_tipo ON eventos (tipo);
