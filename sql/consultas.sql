-- consultas.sql
-- Consultas de históricos. Se pueden correr con:
--   sqlite3 servidor/camara_fria.db < sql/consultas.sql
-- o con el script servidor/consultar.py

-- 1. Últimas 20 lecturas (hora local de Panamá)
SELECT datetime(ts_dispositivo, 'unixepoch', 'localtime') AS fecha,
       temperatura, humedad, lux, condicion, rele, modo
FROM lecturas
ORDER BY ts_dispositivo DESC
LIMIT 20;

-- 2. Resumen por hora: promedio, mínimo y máximo de temperatura
SELECT strftime('%Y-%m-%d %H:00', ts_dispositivo, 'unixepoch', 'localtime') AS hora,
       COUNT(*)                   AS lecturas,
       ROUND(AVG(temperatura), 2) AS temp_promedio,
       MIN(temperatura)           AS temp_min,
       MAX(temperatura)           AS temp_max
FROM lecturas
GROUP BY hora
ORDER BY hora DESC;

-- 3. Excursiones de temperatura (fuera del rango 2 °C - 8 °C)
SELECT datetime(ts_dispositivo, 'unixepoch', 'localtime') AS fecha,
       temperatura, condicion
FROM lecturas
WHERE temperatura < 2 OR temperatura > 8
ORDER BY ts_dispositivo;

-- 4. Porcentaje del tiempo con puerta abierta
SELECT ROUND(100.0 * SUM(puerta_abierta) / COUNT(*), 1) AS pct_puerta_abierta
FROM lecturas;

-- 5. Cantidad de eventos por tipo
SELECT tipo, COUNT(*) AS total
FROM eventos
GROUP BY tipo
ORDER BY total DESC;

-- 6. Últimos eventos (alarmas, accesos, respuestas a comandos)
SELECT datetime(ts_dispositivo, 'unixepoch', 'localtime') AS fecha, tipo, detalle
FROM eventos
ORDER BY id DESC
LIMIT 20;

-- 7. Historial de comandos enviados y su respuesta del dispositivo
SELECT datetime(c.enviado_en, 'localtime') AS enviado_en, c.origen, c.cmd, c.valor
FROM comandos c
ORDER BY c.id DESC
LIMIT 20;

-- 8. Lecturas que llegaron tarde (enviadas por Store & Forward tras una caída)
SELECT datetime(ts_dispositivo, 'unixepoch', 'localtime') AS medida_en,
       datetime(recibido_en, 'localtime')                 AS recibida_en,
       CAST(strftime('%s', recibido_en) AS INTEGER) - ts_dispositivo AS retraso_s
FROM lecturas
WHERE retraso_s > 10
ORDER BY ts_dispositivo;
