# db.py
# Acceso a la base de datos SQLite: crear tablas, insertar y consultar históricos.
import sqlite3
import time

import config

HORA_MINIMA = 1700000000   # Nov 2023: un ts menor indica que la Pico no sincronizó NTP


def hora_valida(d):
    """Si la Pico no tenía hora real, se usa la hora de llegada al servidor."""
    if not d.get("ts") or d["ts"] < HORA_MINIMA:
        d["ts"] = int(time.time())
        d["fecha"] = None
    return d


def conectar():
    conexion = sqlite3.connect(config.RUTA_DB)
    conexion.row_factory = sqlite3.Row   # Permite leer columnas por nombre
    return conexion


def inicializar(conexion):
    """Ejecuta sql/schema.sql (crea tablas si no existen)."""
    with open(config.RUTA_SCHEMA, encoding="utf-8") as f:
        conexion.executescript(f.read())


def guardar_lectura(conexion, d):
    hora_valida(d)
    # INSERT OR IGNORE: si Store & Forward reenvía una lectura repetida, no se duplica
    conexion.execute(
        """INSERT OR IGNORE INTO lecturas
           (dispositivo, ts_dispositivo, fecha_dispositivo, temperatura, humedad,
            lux, puerta_abierta, rele, alarma, condicion, modo)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
        (d["device_id"], d["ts"], d.get("fecha"), d.get("temperatura"), d.get("humedad"),
         d.get("lux"), int(d.get("puerta_abierta", False)), int(d.get("rele", False)),
         int(d.get("alarma", False)), d.get("condicion"), d.get("modo")),
    )
    conexion.commit()


def guardar_evento(conexion, d):
    hora_valida(d)
    conexion.execute(
        """INSERT INTO eventos (dispositivo, ts_dispositivo, fecha_dispositivo, tipo, detalle)
           VALUES (?, ?, ?, ?, ?)""",
        (d["device_id"], d.get("ts"), d.get("fecha"), d["tipo"], d.get("detalle")),
    )
    conexion.commit()


def guardar_comando(conexion, origen, cmd, valor):
    conexion.execute(
        "INSERT INTO comandos (origen, cmd, valor) VALUES (?, ?, ?)",
        (origen, cmd, None if valor is None else str(valor)),
    )
    conexion.commit()


# ---------------- Consultas de históricos ----------------
def ultimas_lecturas(conexion, limite=20):
    return conexion.execute(
        """SELECT datetime(ts_dispositivo, 'unixepoch', 'localtime') AS fecha,
                  temperatura, humedad, lux, condicion, rele, modo
           FROM lecturas ORDER BY ts_dispositivo DESC LIMIT ?""", (limite,)).fetchall()


def resumen_por_hora(conexion):
    return conexion.execute(
        """SELECT strftime('%Y-%m-%d %H:00', ts_dispositivo, 'unixepoch', 'localtime') AS hora,
                  COUNT(*) AS lecturas, ROUND(AVG(temperatura), 2) AS promedio,
                  MIN(temperatura) AS minima, MAX(temperatura) AS maxima
           FROM lecturas GROUP BY hora ORDER BY hora DESC""").fetchall()


def excursiones(conexion, temp_min=2.0, temp_max=8.0):
    return conexion.execute(
        """SELECT datetime(ts_dispositivo, 'unixepoch', 'localtime') AS fecha,
                  temperatura, condicion
           FROM lecturas WHERE temperatura < ? OR temperatura > ?
           ORDER BY ts_dispositivo""", (temp_min, temp_max)).fetchall()


def ultimos_eventos(conexion, limite=20):
    return conexion.execute(
        """SELECT datetime(ts_dispositivo, 'unixepoch', 'localtime') AS fecha, tipo, detalle
           FROM eventos ORDER BY id DESC LIMIT ?""", (limite,)).fetchall()


def ultimos_comandos(conexion, limite=20):
    return conexion.execute(
        """SELECT datetime(enviado_en, 'localtime') AS enviado_en, origen, cmd, valor
           FROM comandos ORDER BY id DESC LIMIT ?""",
        (limite,)).fetchall()
