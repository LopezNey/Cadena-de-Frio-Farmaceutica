# sensores.py
# Lectura de los 3 sensores analógicos/digitales del sistema.
#   - DHT22: temperatura y humedad interna de la cámara fría
#   - Fotoresistor (LDR): luz interna -> indica puerta abierta
#   - PIR: movimiento -> se atiende por interrupción en main.py
import dht
from machine import Pin, ADC

import config

# Constantes del módulo fotoresistor de Wokwi (curva de la LDR)
GAMMA = 0.7
RL10 = 50          # Resistencia (kΩ) de la LDR a 10 lux
R_FIJA = 2000      # Resistencia fija del divisor (Ω)
VCC = 3.3

_dht = dht.DHT22(Pin(config.PIN_DHT22))
_ldr = ADC(Pin(config.PIN_LDR))


def leer_dht22():
    """Retorna (temperatura °C, humedad %). Retorna (None, None) si falla."""
    try:
        _dht.measure()
        return _dht.temperature(), _dht.humidity()
    except OSError as err:
        print("Error leyendo DHT22:", err)
        return None, None


def leer_lux():
    """Convierte el valor del ADC (0-65535) a lux usando la curva de la LDR."""
    voltaje = _ldr.read_u16() / 65535 * VCC
    if voltaje >= VCC - 0.01:      # Oscuridad total: evita división entre 0
        return 0
    resistencia = R_FIJA * voltaje / (1 - voltaje / VCC)
    if resistencia <= 0:           # Luz máxima
        return 100000
    lux = (RL10 * 1000 * (10 ** GAMMA) / resistencia) ** (1 / GAMMA)
    return round(lux)
